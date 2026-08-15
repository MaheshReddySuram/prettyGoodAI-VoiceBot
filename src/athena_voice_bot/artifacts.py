from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .scenarios import Scenario


@dataclass
class TranscriptTurn:
    speaker: str
    text: str
    timestamp: float


class ArtifactStore:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def run_dir(self, run_id: str) -> Path:
        path = self.root / run_id
        path.mkdir(parents=True, exist_ok=True)
        for child in ["calls", "recordings", "transcripts", "reports", "events"]:
            (path / child).mkdir(exist_ok=True)
        return path

    def write_run_manifest(self, run_id: str, payload: dict[str, Any]) -> Path:
        path = self.run_dir(run_id) / "run_manifest.json"
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path

    def write_call_manifest(self, run_id: str, call_id: str, scenario: Scenario, payload: dict[str, Any]) -> Path:
        path = self.run_dir(run_id) / "calls" / f"{call_id}.json"
        data = {"scenario": scenario.to_dict(), **payload}
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return path

    def append_event(self, run_id: str, call_id: str, event: dict[str, Any]) -> None:
        path = self.run_dir(run_id) / "events" / f"{call_id}.jsonl"
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"ts": time.time(), **event}) + "\n")

    def append_turn(self, run_id: str, call_id: str, turn: TranscriptTurn) -> None:
        jsonl_path = self.run_dir(run_id) / "transcripts" / f"{call_id}.jsonl"
        with jsonl_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(asdict(turn)) + "\n")
        self.render_transcript_text(run_id, call_id)

    def render_transcript_text(self, run_id: str, call_id: str) -> Path:
        jsonl_path = self.run_dir(run_id) / "transcripts" / f"{call_id}.jsonl"
        txt_path = self.run_dir(run_id) / "transcripts" / f"{call_id}.txt"
        if not jsonl_path.exists():
            return txt_path

        lines = []
        for raw in jsonl_path.read_text(encoding="utf-8").splitlines():
            if not raw.strip():
                continue
            turn = json.loads(raw)
            speaker = turn["speaker"].replace("_", " ").title()
            lines.append(f"[{speaker}] {turn['text']}")
        txt_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        return txt_path

    def write_report(self, run_id: str, name: str, content: str) -> Path:
        path = self.run_dir(run_id) / "reports" / name
        path.write_text(content, encoding="utf-8")
        return path

