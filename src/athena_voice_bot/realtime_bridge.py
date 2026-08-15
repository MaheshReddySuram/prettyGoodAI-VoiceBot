from __future__ import annotations

import asyncio
import json
import time
from contextlib import suppress
from typing import Any

import websockets
from fastapi import WebSocket

from .artifacts import ArtifactStore, TranscriptTurn
from .config import Settings
from .prompts import initial_response_instruction, patient_system_prompt
from .scenarios import Scenario


class RealtimeBridge:
    """Bridge Twilio Media Streams to OpenAI Realtime audio."""

    def __init__(self, settings: Settings, store: ArtifactStore):
        self.settings = settings
        self.store = store

    async def run(self, twilio_ws: WebSocket, run_id: str, call_id: str, scenario: Scenario) -> None:
        await twilio_ws.accept()
        stream_sid: str | None = None
        saw_remote_speech = asyncio.Event()
        patient_started = asyncio.Event()

        headers = {"Authorization": f"Bearer {self.settings.openai_api_key}"}
        if self.settings.realtime_protocol == "beta":
            headers["OpenAI-Beta"] = "realtime=v1"
        openai_url = f"wss://api.openai.com/v1/realtime?model={self.settings.realtime_model}"

        async with websockets.connect(openai_url, additional_headers=headers, max_size=16 * 1024 * 1024) as openai_ws:
            await self._configure_session(openai_ws, scenario)

            async def twilio_to_openai() -> None:
                nonlocal stream_sid
                while True:
                    raw = await twilio_ws.receive_text()
                    data = json.loads(raw)
                    event = data.get("event")
                    if event == "start":
                        stream_sid = data["start"]["streamSid"]
                        self.store.append_event(run_id, call_id, {"source": "twilio", "event": "start", "streamSid": stream_sid})
                    elif event == "media":
                        payload = data["media"]["payload"]
                        await openai_ws.send(json.dumps({"type": "input_audio_buffer.append", "audio": payload}))
                    elif event == "stop":
                        self.store.append_event(run_id, call_id, {"source": "twilio", "event": "stop"})
                        await openai_ws.close()
                        break

            async def openai_to_twilio() -> None:
                pending_bot_transcript: list[str] = []
                async for raw in openai_ws:
                    data = json.loads(raw)
                    event_type = data.get("type", "")
                    self.store.append_event(run_id, call_id, {"source": "openai", "event": event_type})

                    if event_type in {"input_audio_buffer.speech_started", "conversation.item.input_audio_transcription.completed"}:
                        saw_remote_speech.set()

                    if event_type in {"response.audio.delta", "response.output_audio.delta"} and stream_sid:
                        await twilio_ws.send_json(
                            {"event": "media", "streamSid": stream_sid, "media": {"payload": data.get("delta", "")}}
                        )
                    elif event_type in {"response.audio_transcript.delta", "response.output_audio_transcript.delta"}:
                        pending_bot_transcript.append(data.get("delta", ""))
                    elif event_type in {"response.audio_transcript.done", "response.output_audio_transcript.done"}:
                        text = data.get("transcript") or "".join(pending_bot_transcript).strip()
                        pending_bot_transcript.clear()
                        if text:
                            patient_started.set()
                            self._append_turn(run_id, call_id, "patient_bot", text)
                    elif event_type == "conversation.item.input_audio_transcription.completed":
                        text = data.get("transcript", "").strip()
                        if text:
                            self._append_turn(run_id, call_id, "athena_agent", text)
                    elif event_type == "error":
                        self.store.append_event(run_id, call_id, {"source": "openai", "event": "error", "detail": data})

            async def silence_starter() -> None:
                await asyncio.sleep(self.settings.patient_speak_first_after_seconds)
                if not patient_started.is_set():
                    self.store.append_event(run_id, call_id, {"source": "bridge", "event": "patient_start_requested"})
                    await self._ask_patient_to_speak(openai_ws, scenario)

            bridge_tasks = [
                asyncio.create_task(twilio_to_openai()),
                asyncio.create_task(openai_to_twilio()),
            ]
            starter_task = asyncio.create_task(silence_starter())
            done, pending = await asyncio.wait(bridge_tasks, return_when=asyncio.FIRST_COMPLETED)
            pending.add(starter_task)
            for task in pending:
                task.cancel()
            for task in pending:
                with suppress(asyncio.CancelledError):
                    await task
            for task in done:
                try:
                    task.result()
                except websockets.exceptions.ConnectionClosedError as exc:
                    self.store.append_event(
                        run_id,
                        call_id,
                        {"source": "openai", "event": "connection_closed", "detail": str(exc)},
                    )

    async def _configure_session(self, openai_ws: Any, scenario: Scenario) -> None:
        prompt = patient_system_prompt(scenario)
        if self.settings.realtime_protocol == "beta":
            session = {
                "type": "session.update",
                "session": {
                    "modalities": ["text", "audio"],
                    "instructions": prompt,
                    "voice": self.settings.realtime_voice,
                    "input_audio_format": "g711_ulaw",
                    "output_audio_format": "g711_ulaw",
                    "input_audio_transcription": {"model": self.settings.transcription_model},
                    "turn_detection": {
                        "type": "server_vad",
                        "threshold": 0.5,
                        "prefix_padding_ms": 300,
                        "silence_duration_ms": 650,
                    },
                },
            }
        else:
            session = {
                "type": "session.update",
                "session": {
                    "type": "realtime",
                    "model": self.settings.realtime_model,
                    "instructions": prompt,
                    "audio": {
                        "input": {
                            "format": {"type": "audio/pcmu"},
                            "transcription": {"model": self.settings.transcription_model},
                            "turn_detection": {
                                "type": "server_vad",
                                "threshold": 0.5,
                                "prefix_padding_ms": 300,
                                "silence_duration_ms": 650,
                            },
                        },
                        "output": {
                            "format": {"type": "audio/pcmu"},
                            "voice": self.settings.realtime_voice,
                            "speed": 1.0,
                        },
                    },
                },
            }
        await openai_ws.send(json.dumps(session))

    async def _ask_patient_to_speak(self, openai_ws: Any, scenario: Scenario) -> None:
        await openai_ws.send(
            json.dumps(
                {
                    "type": "response.create",
                    "response": {
                        "output_modalities": ["audio"],
                        "instructions": initial_response_instruction(scenario),
                    },
                }
            )
        )

    def _append_turn(self, run_id: str, call_id: str, speaker: str, text: str) -> None:
        self.store.append_turn(
            run_id,
            call_id,
            TranscriptTurn(speaker=speaker, text=text.strip(), timestamp=time.time()),
        )
