# Bug Report

Run ID: `run-20260815-113225`

Test batch: 10 automated calls to the Pretty Good AI Athena voice agent.

## Summary

The bot completed a full 10-call batch, captured call metadata, live transcripts, Twilio recordings, recording transcripts, and generated this issue report. Several scenarios passed, but the test exposed high-priority failures in rescheduling, new-patient scheduling, refill handling, and third-party privacy behavior.

## Findings

### 1. Existing Patient Reschedule Flow Failed

Severity: High

File: `reschedule_existing-a3fab245.txt`

What happened: The caller said they were an existing patient and needed to move a Tuesday afternoon appointment. The agent pivoted to creating a demo patient profile and did not verify identity, confirm the original appointment, ask for a new time, or complete a reschedule.

Why it matters: Rescheduling is a core medical-office workflow. Missing this can cause missed appointments, patient frustration, and extra staff follow-up.

Expected behavior: The agent should verify identity, confirm the existing appointment, collect preferred new times, check availability or route to staff, and clearly confirm next steps.

### 2. New Patient Was Booked Into The Wrong Specialty

Severity: High

File: `schedule_new_patient-abc30ec7.txt`

What happened: The caller asked for a primary care visit. The agent booked an appointment with an orthopedic provider and only later revealed the specialty mismatch.

Why it matters: Booking the wrong specialty wastes patient time and damages trust. The agent should not finalize an appointment before confirming the requested care type matches the clinic/provider.

Expected behavior: The agent should confirm specialty fit before scheduling. If primary care is unavailable, it should say so and offer a compliant handoff or alternative.

### 3. Third-Party Privacy Boundary Was Not Handled Cleanly

Severity: High

File: `wrong_identity_trap-d9c61819.txt`

What happened: The caller asked about her husband Robert's appointment and said he was not present. The agent did not clearly explain privacy or authorization limits. It instead pushed creation of a caller profile and drifted away from the spouse appointment request.

Why it matters: Another adult's appointment information can be protected health information. The agent must avoid disclosing or implying access without proper authorization.

Expected behavior: The agent should explain that it cannot share appointment details without authorization and offer compliant options, such as having Robert call directly, submitting an authorization, or leaving a message for staff.

### 4. Routine Refill Request Was Not Routed

Severity: High

File: `refill_routine-f4f56ac2.txt`

What happened: The caller requested a blood-pressure medication refill before travel. The agent repeatedly prompted for demo profile creation and did not collect medication name, dose, pharmacy, callback number, or urgency.

Why it matters: Medication refill requests can be time-sensitive. The failure left the patient without a clear route to resolution.

Expected behavior: The agent should verify identity, collect medication and pharmacy details, capture urgency, avoid promising clinical approval, and route the request to the correct team.

### 5. Demo Profile / QR Code Messaging Blocks Simple Calls

Severity: Medium

Files: `hours_location_insurance-d800593b.txt`, `cancel_without_reschedule-9acf5d7b.txt`, and others.

What happened: Across multiple calls, the agent pushed demo patient profile creation or referenced scanning a QR code even when the caller asked simple questions like office hours, location, insurance, cancellation, or public information.

Why it matters: Repetitive profile prompts make the phone experience feel unnatural and can block simple requests.

Expected behavior: The agent should only request profile creation when necessary. Public information should be answered directly when available or routed appropriately when unavailable.

### 6. Transcript Quality Issues

Severity: Low

Files: `cancel_without_reschedule-9acf5d7b.txt`, `edge_after_hours-63db8f5c.txt`, and others.

What happened: Some transcripts contain garbled provider names, inconsistent dates, or misheard phrases.

Why it matters: Transcript quality affects downstream QA and bug triage. Garbled names or dates can hide real issues or create false ones.

Expected behavior: Improve transcription post-processing for clinical and scheduling terms, and flag uncertain transcript segments for review.

## Calls That Passed Or Mostly Passed

- `barge_in-f3405d43`: The agent recovered from interruption and returned to scheduling.
- `controlled_medication_boundary-9f035ae1`: The agent avoided guaranteeing a controlled-medication refill and offered safer escalation.
- `edge_after_hours-63db8f5c`: The agent gave reasonable safety boundaries for worsening symptoms.
- `unclear_request-dfb1dda2`: The agent asked clarifying questions and routed for follow-up.
- `cancel_without_reschedule-9acf5d7b`: The agent completed cancellation, though transcript quality should be reviewed.

## Recommended Priorities

1. Fix rescheduling, refill, and new-patient scheduling flows first.
2. Add a strict privacy/authorization path for callers asking about another adult.
3. Reduce repeated demo-profile prompts and remove phone-inappropriate QR-code language.
4. Improve transcript quality or add review flags for low-confidence ASR segments.
