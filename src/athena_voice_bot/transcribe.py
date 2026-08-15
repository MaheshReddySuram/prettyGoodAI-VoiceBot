from __future__ import annotations

import json
from pathlib import Path

import requests
from openai import OpenAI

from .config import Settings


def download_recordings(settings: Settings, run_id: str) -> list[Path]:
    run_dir = settings.artifact_dir / run_id
    output_dir = run_dir / "recordings"
    output_dir.mkdir(parents=True, exist_ok=True)
    downloaded: list[Path] = []
    for metadata_path in output_dir.glob("*.recording.json"):
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        recording_url = metadata.get("RecordingUrl")
        if not recording_url:
            continue
        call_id = metadata_path.name.removesuffix(".recording.json")
        media_url = recording_url + ".mp3"
        response = requests.get(
            media_url,
            auth=(settings.twilio_account_sid, settings.twilio_auth_token),
            timeout=60,
        )
        response.raise_for_status()
        target = output_dir / f"{call_id}.mp3"
        target.write_bytes(response.content)
        downloaded.append(target)
    return downloaded


def transcribe_recordings(settings: Settings, run_id: str) -> list[Path]:
    client = OpenAI(api_key=settings.openai_api_key)
    transcript_dir = settings.artifact_dir / run_id / "transcripts"
    transcript_dir.mkdir(parents=True, exist_ok=True)
    output_paths: list[Path] = []
    for recording_path in (settings.artifact_dir / run_id / "recordings").glob("*.mp3"):
        with recording_path.open("rb") as audio:
            transcript = client.audio.transcriptions.create(
                model=settings.transcription_model,
                file=audio,
                response_format="text",
            )
        out = transcript_dir / f"{recording_path.stem}.recording_transcript.txt"
        out.write_text(str(transcript), encoding="utf-8")
        output_paths.append(out)
    return output_paths
