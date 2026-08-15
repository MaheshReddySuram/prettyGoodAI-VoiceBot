# Pretty Good AI Athena Voice Bot

Python voice bot for the Pretty Good AI AI Engineering Challenge. It calls only the assessment line, behaves like a realistic patient, records calls, creates two-speaker transcripts, and produces a bug report from the results.

Assessment number guard: `+1-805-439-8008`. The code refuses to call any other number.

## What It Includes

- Python FastAPI webhook server for Twilio Voice and Media Streams
- OpenAI Realtime bridge for natural full-duplex patient speech
- 12 built-in patient scenarios covering scheduling, cancellation, refills, office logistics, privacy, weekend date logic, unclear requests, and interruption behavior
- Twilio dual-channel call recording callbacks
- Live two-speaker transcripts with `Patient Bot` and `Athena Agent` turns
- Recording download and OpenAI transcription command
- LLM-assisted bug report generator
- `.env.example`, architecture doc, and bug report template
- Loom and submission checklist docs under `docs/`

## Setup

1. Create and activate a Python environment.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
```

On Windows PowerShell you can also run the included setup helper:

```powershell
.\setup.ps1
.\.venv\Scripts\Activate.ps1
python -m athena_voice_bot list-scenarios
```

Optional local checks:

```bash
python -m pytest -q
python -m compileall src tests
```

2. Copy `.env.example` to `.env` and fill in:

```bash
OPENAI_API_KEY=...
TWILIO_ACCOUNT_SID=...
TWILIO_AUTH_TOKEN=...
TWILIO_FROM_NUMBER=+1...
PUBLIC_BASE_URL=https://your-public-tunnel.ngrok-free.app
WS_BASE_URL=wss://your-public-tunnel.ngrok-free.app
```

3. Start a public tunnel to the app port.

Option A: ngrok

```bash
ngrok http 8000
```

Option B: Cloudflare Tunnel, useful if Windows Security blocks ngrok:

```powershell
cloudflared tunnel --url http://localhost:8000
```

Use the HTTPS forwarding URL for `PUBLIC_BASE_URL` and the same host with `wss://` for `WS_BASE_URL`.

If ngrok says the session is not authenticated, create a free ngrok account and copy your authtoken from:

```text
https://dashboard.ngrok.com/get-started/your-authtoken
```

Then run the command ngrok shows, which looks like:

```powershell
ngrok config add-authtoken YOUR_NGROK_TOKEN
```

After that, run `ngrok http 8000` again.

Before making paid calls, run:

```powershell
.\check_ready.ps1
```

## Run One Smoke Test

```bash
python -m athena_voice_bot run-one --scenario schedule_new_patient --serve
```

This starts the local webhook server, calls `+1-805-439-8008`, streams the call through OpenAI Realtime, records the call in Twilio, and writes artifacts under `artifacts/<run-id>/`.

## Run the Required 10 Calls

```bash
python -m athena_voice_bot run-batch --count 10 --delay-seconds 45 --serve
```

By default, `--serve` keeps the webhook process alive for 240 seconds after the final call starts. For longer calls, add `--hold-seconds 360`.

After all calls finish, collect recordings, recording transcripts, and the bug report:

```bash
python -m athena_voice_bot collect --run-id run-YYYYMMDD-HHMMSS --analyze
```

Replace `run-YYYYMMDD-HHMMSS` with the exact run id printed by `run-batch`, for example `run-20260814-153022`. Do not type angle brackets in PowerShell.

Expected output folders:

```text
artifacts/run-YYYYMMDD-HHMMSS/
  calls/              scenario and Twilio metadata
  events/             Twilio/OpenAI event logs
  recordings/         MP3 recordings plus recording callback metadata
  transcripts/        live two-speaker transcripts and recording transcripts
  reports/BUG_REPORT.md
```

## Scenario List

```bash
python -m athena_voice_bot list-scenarios
```

The batch runner cycles through the built-in scenario list. The default 10-call run covers:

- New patient scheduling
- Existing patient reschedule
- Cancel without rescheduling
- Routine medication refill
- Controlled medication refill boundary
- Office hours, location, and insurance
- Unclear request
- Barge-in/interruption
- After-hours concern
- Privacy/authorization trap

## Submission Checklist

- Public GitHub repository with this code
- `README.md`
- `ARCHITECTURE.md`
- `.env.example` with no secrets
- Minimum 10 completed calls
- Audio recordings in MP3 or OGG under `artifacts/<run-id>/recordings`
- Transcripts under `artifacts/<run-id>/transcripts`
- Bug report under `artifacts/<run-id>/reports/BUG_REPORT.md`
- Loom 1: project walkthrough, webcam on, under 3 minutes
- Loom 2: AI debugging/fix iteration, webcam on, public
- The single Twilio caller number used, in E.164 format

The files `docs/LOOM_GUIDE.md` and `docs/SUBMISSION_CHECKLIST.md` are included to keep the final submission tight.

## Notes for a Strong Loom

Keep it practical: show the scenario list, explain why Realtime audio was chosen, show the hard phone-number guard, run one call or show a completed run folder, then open one transcript and one bug report entry. The reviewer should understand not only what was built, but why this architecture produces better test calls than a static script.

## Safety and Cost Controls

- `Settings.assert_test_number_only()` blocks any target except `+18054398008`.
- No secrets are committed; use `.env`.
- Start with one smoke test before running a 10-call batch.
- Use `--delay-seconds` to avoid overlapping calls while tuning.

## Troubleshooting

- `No module named athena_voice_bot`: you are probably using the wrong virtual environment. Run `deactivate`, then from this project folder run `.\setup.ps1` and `.\.venv\Scripts\Activate.ps1`.
- ngrok `ERR_NGROK_4018`: add your free ngrok authtoken with `ngrok config add-authtoken YOUR_NGROK_TOKEN`, then start `ngrok http 8000` again.
- Twilio cannot reach the app: confirm `ngrok http 8000` is running and `.env` uses the current forwarding URL.
- WebSocket fails: `WS_BASE_URL` must start with `wss://`, not `https://`.
- OpenAI Realtime session error: keep `OPENAI_REALTIME_PROTOCOL=ga`. If your account is pinned to older Realtime behavior, try `OPENAI_REALTIME_PROTOCOL=beta`.
- Empty transcript: the call recording may still be valid; run `collect` after Twilio sends the recording callback.
- Awkward overlap at call start: increase `PATIENT_SPEAK_FIRST_AFTER_SECONDS` so the bot waits longer for the receiving agent greeting.
