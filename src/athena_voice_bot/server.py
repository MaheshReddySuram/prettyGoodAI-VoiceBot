from __future__ import annotations

import html
import json
import time
from pathlib import Path

from fastapi import FastAPI, Request, WebSocket
from fastapi.responses import PlainTextResponse, Response

from .artifacts import ArtifactStore
from .config import Settings
from .realtime_bridge import RealtimeBridge
from .scenarios import get_scenario


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    store = ArtifactStore(settings.artifact_dir)
    bridge = RealtimeBridge(settings, store)
    app = FastAPI(title="Athena Patient Voice Bot")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/twilio/answer/{run_id}/{call_id}/{scenario_id}")
    async def answer(run_id: str, call_id: str, scenario_id: str) -> Response:
        settings.assert_test_number_only()
        scenario = get_scenario(scenario_id)
        ws_url = f"{settings.ws_base_url}/media/{run_id}/{call_id}/{scenario.id}"
        twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Connect>
    <Stream url="{html.escape(ws_url)}">
      <Parameter name="scenario_id" value="{html.escape(scenario.id)}" />
    </Stream>
  </Connect>
</Response>"""
        return Response(content=twiml, media_type="application/xml")

    @app.websocket("/media/{run_id}/{call_id}/{scenario_id}")
    async def media(ws: WebSocket, run_id: str, call_id: str, scenario_id: str) -> None:
        scenario = get_scenario(scenario_id)
        await bridge.run(ws, run_id, call_id, scenario)

    @app.post("/twilio/status/{run_id}/{call_id}")
    async def call_status(run_id: str, call_id: str, request: Request) -> PlainTextResponse:
        form = dict(await request.form())
        store.append_event(run_id, call_id, {"source": "twilio", "event": "call_status", "detail": form})
        return PlainTextResponse("ok")

    @app.post("/twilio/recording/{run_id}/{call_id}")
    async def recording_status(run_id: str, call_id: str, request: Request) -> PlainTextResponse:
        form = dict(await request.form())
        store.append_event(run_id, call_id, {"source": "twilio", "event": "recording_status", "detail": form})
        recording_dir = store.run_dir(run_id) / "recordings"
        metadata_path = recording_dir / f"{call_id}.recording.json"
        payload = {"received_at": time.time(), **form}
        metadata_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return PlainTextResponse("ok")

    return app

