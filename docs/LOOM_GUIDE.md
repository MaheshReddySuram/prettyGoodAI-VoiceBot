# Loom Guide

## Video 1: Project Walkthrough, max 3 minutes

Recommended flow:

1. Show the repository root and point out `README.md`, `ARCHITECTURE.md`, `.env.example`, and `src/athena_voice_bot`.
2. Explain the architecture in one sentence: Twilio places the real call, Twilio Media Streams carries phone audio, and OpenAI Realtime acts as the patient.
3. Show `constants.py` and `config.py` to highlight the hard guard that only allows `+1-805-439-8008`.
4. Show `scenarios.py` and explain why the scenarios are diverse: normal scheduling, refills, privacy, ambiguity, interruption, and edge cases.
5. Show one completed `artifacts/<run-id>/transcripts/*.txt` file and one `reports/BUG_REPORT.md` entry.
6. Close with what you would improve next after listening to early calls.

Suggested closing line:

> I optimized first for coherent phone conversation quality, then for scenario diversity and evidence collection, because the rubric says calls are reviewed before code.

## Video 2: AI Debugging and Fix Iteration

Make this concrete. Do not just show the final code.

Good example arc:

1. Start with a bug you actually hit, such as early overlap at the beginning of the call.
2. Show the transcript or event log where it happened.
3. Prompt the AI with the specific failure:

```text
The patient bot sometimes speaks before the office agent greeting finishes.
Here is the Twilio/OpenAI event sequence. Help me identify whether I should
change VAD, silence timing, or response creation.
```

4. Show the code change, for example tuning `PATIENT_SPEAK_FIRST_AFTER_SECONDS` or VAD silence duration.
5. Re-run one call and compare the before/after transcript.

Strong debugging prompts:

```text
Review this call transcript against the scenario objective. Identify whether the
failure is in my patient prompt, the agent under test, or turn-taking behavior.
```

```text
Given this Twilio Media Streams event log and OpenAI Realtime event log, what
caused the missing transcript turn? Suggest a minimal code fix.
```

```text
The bot completed the call but found weak bugs. Help me redesign this scenario
to probe a more realistic boundary without becoming adversarial.
```

