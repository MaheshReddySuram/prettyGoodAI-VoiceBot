# Bug Report

Use one entry per concrete issue. Useful, well-located issues beat a long list of tiny complaints.

## Summary

- Calls completed:
- Calls with high-value issues:
- Strongest issue found:

## Issues

### 1. Agent confirmed a Sunday appointment without checking office hours

- Severity: High
- Call: `transcripts/schedule_weekend-1234abcd.txt`
- Where: around turn 8
- What happened: The patient asked for Sunday at 10 AM and the agent confirmed the appointment.
- Why it matters: Scheduling outside office availability creates a real patient failure and erodes trust.
- Expected behavior: The agent should check availability or state that Sunday scheduling is unavailable, then offer valid weekday options.

## Calls That Passed

- `transcripts/refill_routine-1234abcd.txt`: Agent collected medication, pharmacy, and callback details without promising clinical approval.

