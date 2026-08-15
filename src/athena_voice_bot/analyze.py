from __future__ import annotations

import json
from pathlib import Path

from openai import OpenAI

from .config import Settings


ANALYSIS_INSTRUCTIONS = """
You are reviewing transcripts from a medical office voice-agent test.
Find concrete bugs or quality issues only. Prefer useful issues over nitpicks.

For every issue include:
- severity: Critical, High, Medium, or Low
- call/transcript filename
- timestamp or nearby turn number if timestamp is unavailable
- what happened
- why it matters
- expected behavior

Also include a short "Calls that passed" section for scenarios where the agent
handled the patient safely and coherently.
""".strip()


def build_bug_report(settings: Settings, run_id: str) -> Path:
    run_dir = settings.artifact_dir / run_id
    (run_dir / "reports").mkdir(parents=True, exist_ok=True)
    transcripts = []
    for path in sorted((run_dir / "transcripts").glob("*.txt")):
        transcripts.append(f"## {path.name}\n{path.read_text(encoding='utf-8')}")
    call_manifests = []
    for path in sorted((run_dir / "calls").glob("*.json")):
        call_manifests.append(json.loads(path.read_text(encoding="utf-8")))

    client = OpenAI(api_key=settings.openai_api_key)
    result = client.responses.create(
        model=settings.analysis_model,
        input=[
            {"role": "system", "content": ANALYSIS_INSTRUCTIONS},
            {
                "role": "user",
                "content": "Call manifests:\n"
                + json.dumps(call_manifests, indent=2)
                + "\n\nTranscripts:\n"
                + "\n\n".join(transcripts),
            },
        ],
    )
    report_text = getattr(result, "output_text", str(result))
    report_path = run_dir / "reports" / "BUG_REPORT.md"
    report_path.write_text("# Bug Report\n\n" + report_text.strip() + "\n", encoding="utf-8")
    return report_path
