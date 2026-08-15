from __future__ import annotations

import argparse
import json
import threading
import time
import uuid
from pathlib import Path

import uvicorn

from .analyze import build_bug_report
from .artifacts import ArtifactStore
from .config import Settings
from .scenarios import all_scenarios, cycle_scenarios, get_scenario
from .server import create_app
from .transcribe import download_recordings, transcribe_recordings
from .twilio_calls import TwilioCallRunner


def serve(settings: Settings) -> None:
    app = create_app(settings)
    uvicorn.run(app, host=settings.app_host, port=settings.app_port, log_level="info")


def start_server_thread(settings: Settings) -> threading.Thread:
    app = create_app(settings)
    config = uvicorn.Config(app, host=settings.app_host, port=settings.app_port, log_level="info")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    time.sleep(2)
    return thread


def run_batch(args: argparse.Namespace, settings: Settings) -> None:
    settings.validate_for_live_calls()
    if args.serve:
        start_server_thread(settings)

    run_id = args.run_id or time.strftime("run-%Y%m%d-%H%M%S")
    store = ArtifactStore(settings.artifact_dir)
    store.write_run_manifest(
        run_id,
        {
            "run_id": run_id,
            "created_at": time.time(),
            "target_phone_number": settings.target_phone_number,
            "count": args.count,
            "scenario_ids": [s.id for s in cycle_scenarios(args.count)],
        },
    )
    runner = TwilioCallRunner(settings, store)

    for index, scenario in enumerate(cycle_scenarios(args.count), start=1):
        call_id = runner.start_call(run_id, scenario)
        print(f"[{index}/{args.count}] started {call_id}: {scenario.title}")
        if index < args.count:
            time.sleep(args.delay_seconds)

    print(f"Run created: {settings.artifact_dir / run_id}")
    print("Wait for calls to complete, then run: python -m athena_voice_bot collect --run-id " + run_id)
    if args.serve:
        print(f"Keeping webhook server alive for {args.hold_seconds} seconds.")
        time.sleep(args.hold_seconds)


def run_one(args: argparse.Namespace, settings: Settings) -> None:
    settings.validate_for_live_calls()
    if args.serve:
        start_server_thread(settings)
    run_id = args.run_id or time.strftime("run-%Y%m%d-%H%M%S")
    store = ArtifactStore(settings.artifact_dir)
    scenario = get_scenario(args.scenario)
    runner = TwilioCallRunner(settings, store)
    call_id = runner.start_call(run_id, scenario)
    print(json.dumps({"run_id": run_id, "call_id": call_id, "scenario": scenario.id}, indent=2))
    if args.serve:
        print(f"Keeping webhook server alive for {args.hold_seconds} seconds.")
        time.sleep(args.hold_seconds)


def collect(args: argparse.Namespace, settings: Settings) -> None:
    settings.validate_for_collection()
    downloaded = download_recordings(settings, args.run_id)
    print(f"Downloaded {len(downloaded)} recording(s).")
    transcribed = transcribe_recordings(settings, args.run_id)
    print(f"Created {len(transcribed)} recording transcript(s).")
    if args.analyze:
        report = build_bug_report(settings, args.run_id)
        print(f"Wrote bug report: {report}")


def list_scenarios() -> None:
    for scenario in all_scenarios():
        print(f"{scenario.id}: {scenario.title}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Pretty Good AI Athena voice bot")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("serve", help="Run the Twilio webhook and media-stream server")

    one = sub.add_parser("run-one", help="Start one scenario call")
    one.add_argument("--scenario", required=True)
    one.add_argument("--run-id")
    one.add_argument("--serve", action="store_true", help="Start the local webhook server in this process")
    one.add_argument("--hold-seconds", type=int, default=240, help="Keep the embedded server alive after starting the call")

    batch = sub.add_parser("run-batch", help="Start a batch of challenge calls")
    batch.add_argument("--count", type=int, default=10)
    batch.add_argument("--delay-seconds", type=int, default=30)
    batch.add_argument("--run-id")
    batch.add_argument("--serve", action="store_true", help="Start the local webhook server in this process")
    batch.add_argument("--hold-seconds", type=int, default=240, help="Keep the embedded server alive after starting the final call")

    collect_parser = sub.add_parser("collect", help="Download recordings, transcribe, and optionally analyze")
    collect_parser.add_argument("--run-id", required=True)
    collect_parser.add_argument("--analyze", action="store_true")

    sub.add_parser("list-scenarios", help="Show built-in scenarios")

    args = parser.parse_args()
    settings = Settings.from_env()
    if args.command == "serve":
        serve(settings)
    elif args.command == "run-one":
        run_one(args, settings)
    elif args.command == "run-batch":
        run_batch(args, settings)
    elif args.command == "collect":
        collect(args, settings)
    elif args.command == "list-scenarios":
        list_scenarios()
