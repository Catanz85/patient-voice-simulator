
# Engineering Findings

## Pretty Good AI — Patient Voice Simulator

**Author:** Matthew Catania  
**Date:** December 5, 2026  
**Final application build:** c7d8524

## 1. Executive Summary

The Patient Voice Simulator was developed to automate telephone-based interactions with Pretty Good AI's receptionist and collect evidence for conversational evaluation.

The simulator successfully completed a live appointment scheduling workflow using the existing John Smith demo patient identity.

The final live validation demonstrated:

- Successful outbound telephone integration.
- Patient identity and date-of-birth verification.
- Appointment availability negotiation.
- Rejection of an unsuitable morning appointment.
- Clarification of an ambiguous appointment offer.
- Successful appointment acceptance and confirmation.
- Structured appointment storage.
- SMS offer acceptance.
- Natural conversation closing.
- Audio recording and diagnostic evidence collection.

Testing also identified several limitations involving speech recognition, turn detection, language model responses, and transcript completeness.

## 2. Testing Methodology

Development followed an iterative testing process:

1. Verify individual speech and language model integrations.
2. Test the patient agent in a local voice console.
3. Establish outbound telephone connectivity.
4. Collect live call recordings and diagnostic logs.
5. Investigate observed failures.
6. Implement targeted reliability improvements.
7. Perform regression testing.
8. Validate the final implementation through a live telephone call.

The simulator was evaluated using both expected conversational workflows and unexpected interactions encountered during live testing.

All outbound telephone tests targeted the authorized challenge line.

## 3. Positive Receptionist Findings

### Finding P-01: Inactivity Recovery

During live telephone test #3, the receptionist detected an apparent lack of response and asked whether the patient was still on the line.

This demonstrated conversational resilience and an attempt to recover the interaction rather than immediately terminate the call.

**Assessment:** Positive conversational recovery behavior.

### Finding P-02: Patient Identity Mismatch Handling

During live telephone test #4, an alternate simulated patient identity was used to evaluate how the receptionist handled an unrecognized caller.

The receptionist initially associated the incoming telephone number with John Smith. When the simulator corrected the identity, the receptionist requested a date of birth and subsequently reported that it could not locate the patient's record.

Rather than proceeding with the original patient's appointment workflow, the receptionist offered clinic support assistance and initiated a transfer.

The transferred call reached the Pretty Good AI test line.

**Assessment:** Positive observed identity mismatch handling and escalation behavior.

The underlying patient database operations and transfer destination beyond the test line were not independently verified.

### Finding P-03: Appointment Preference Negotiation

During live testing, the receptionist initially offered a morning appointment.

The patient declined and requested a weekday afternoon appointment.

The receptionist subsequently provided an afternoon alternative.

**Assessment:** Successful adaptation to patient scheduling preferences.

### Finding P-04: Recovery From Ambiguous Scheduling Information

During final live validation, the afternoon appointment offer was separated into multiple transcription turns.

The simulator requested clarification.

The receptionist repeated the appointment details and asked whether the patient wanted to book the slot.

This allowed the conversation to recover and proceed successfully.

**Assessment:** Positive clarification and conversational recovery behavior.

### Finding P-05: Appointment Confirmation and SMS Offer

Following appointment acceptance, the receptionist confirmed the appointment, provided preparation instructions, and offered to send the appointment details by text message.

After the patient accepted, the receptionist reported that the details had been sent.

**Assessment:** Successful conversational completion of the scheduling and SMS workflow.

Actual SMS delivery was not independently verified.

## 4. Simulator Defects and Resolutions

### Defect S-01: Incomplete Date-of-Birth Responses

**Severity:** High  
**Status:** Resolved for tested workflow

Early live telephone testing encountered incomplete patient responses during identity verification.

**Resolution:**

Implemented deterministic responses for patient identification and date-of-birth questions.

**Validation:**

Subsequent local and live tests successfully progressed through identity verification.

### Defect S-02: Reasoning Tags and Incomplete LLM Responses

**Severity:** High  
**Status:** Mitigated

Early testing produced incomplete responses and unintended reasoning-related output.

Several responses consisted of only one or two words.

Diagnostic traces established that some incomplete responses originated from the language model itself rather than being caused by speech synthesis or the configured response token limit.

**Resolution:**

- Disabled language model reasoning.
- Retained a bounded completion token limit.
- Implemented deterministic responses for predictable interactions.
- Shortened system instructions.
- Preserved the language model as a fallback for unmatched interactions.

**Validation:**

The final live scheduling workflow completed with appropriate patient responses at the critical scheduling and SMS stages.

### Defect S-03: Excessive Language Model Requests

**Severity:** Medium  
**Status:** Mitigated

During local regression testing, repeated language model requests contributed to Groq rate-limit errors.

Preemptive generation could initiate requests even when a deterministic response would ultimately be used.

**Resolution:**

- Disabled preemptive generation.
- Reduced repetitive prompt instructions.
- Increased deterministic response coverage.
- Introduced structured appointment memory.

**Validation:**

The extended local regression and final live validation completed without observed Groq rate-limit errors.

### Defect S-04: Unreliable Appointment Recall

**Severity:** Medium  
**Status:** Partially resolved

Language model responses did not consistently recall the correct appointment details.

**Resolution:**

Introduced a structured Python Appointment object containing:

- Day of the week.
- Hour.
- Minute.
- AM or PM designation.

Proposed and confirmed appointments are stored separately.

**Validation:**

Structured appointment recall passed during extended local regression testing.

The final live validation successfully stored the confirmed Tuesday appointment at 2:00 PM.

**Remaining limitation:**

If a confirmation statement is fragmented across separately committed conversation turns, the confirmation handler may not recognize it.

This occurred during the final local regression and prevented deterministic appointment recall.

### Defect S-05: Incomplete Local Transcript Export

**Severity:** Medium  
**Status:** Resolved for tested local sessions

The original transcript exporter relied on ordinary conversation history.

Incoming statements processed through deterministic response handlers were sometimes absent from that history.

**Resolution:**

Updated the transcript exporter to combine final incoming speech transcription events with patient messages.

Entries are sorted chronologically and duplicate entries are removed.

**Validation:**

Extended local regression test #7 produced:

- 46 transcript entries.
- 26 receptionist transcription entries.
- 20 patient response entries.

All major scripted conversational exchanges were preserved.

The cloud conversation history may still omit deterministic incoming turns. Raw session logs provide additional evidence.

### Defect S-06: Telephone Session Did Not Automatically Disconnect

**Severity:** High  
**Status:** Resolved for tested farewell workflow

Earlier telephone sessions relied on remote participant disconnection or the maximum call duration.

**Resolution:**

Implemented farewell detection and a completion callback that initiates room deletion after the patient finishes speaking.

**Validation:**

During live test #4:

- Farewell detected.
- Patient farewell completed.
- Room deletion initiated.
- Telephone audio stream detached.
- Session closed with no session-level error.
- Session report uploaded successfully.

A transport-closed warning occurred during cleanup but did not prevent session completion or report upload.

### Defect S-07: Incomplete SMS Responses

**Severity:** Medium  
**Status:** Mitigated

During earlier live scheduling, the patient produced incomplete responses when offered appointment details by text message.

**Resolution:**

Implemented deterministic SMS acceptance.

**Validation:**

During final live validation, the patient correctly accepted the text message offer.

The receptionist subsequently reported sending the appointment details.

Some confirmation wording is not matched by the internal SMS status tracker. Actual SMS delivery remains unverified.

## 5. Remaining Limitations

| ID | Limitation | Impact |
|---|---|---|
| L-01 | Fragmented speech transcription | May prevent recognition of a complete appointment offer or confirmation. |
| L-02 | Background speech | May trigger unintended conversational responses. |
| L-03 | Limited appointment parser formats | Unsupported or ambiguous appointment wording may require clarification. |
| L-04 | SMS status matching | Some receptionist confirmation phrases are not recognized internally. |
| L-05 | Cloud conversation history | Some deterministic incoming turns may be absent. |
| L-06 | Legacy CLI cleanup warning | Local console shutdown can produce an event-loop-closed exception after successful session closure. |
| L-07 | LiveKit configuration deprecation | Future SDK upgrades may require migration to newer configuration options. |
| L-08 | Adaptive interruption quota | The system may fall back to VAD-based interruption handling. |
| L-09 | Broad visit-type matching | Unexpected escalation questions can trigger an unrelated visit-type response. |

These limitations are documented rather than represented as fully resolved.

The simulator remains an engineering challenge prototype and has not undergone production-level validation.

## 6. Regression Test Results

| Test | Result |
|---|---|
| Speech recognition integration | Passed |
| Speech synthesis integration | Passed |
| Language model integration | Passed |
| Appointment parser tests | 11/11 passed |
| Extended local regression | 20/20 scripted checks passed |
| Final John Smith local regression | 9/10 passed |
| Local transcript export | Passed |
| Live telephone connection | Passed |
| Live identity verification | Passed |
| Live appointment negotiation | Passed |
| Live appointment confirmation | Passed |
| Live structured appointment storage | Passed |
| Live SMS acceptance | Passed |
| Agent-initiated telephone hangup | Demonstrated in live test #4 |
| Recording collection | Passed |

The final local regression failure involved fragmented booking confirmation and appointment recall.

The final live call subsequently demonstrated successful structured appointment storage.

## 7. Final Live Test Evidence

**Date:** December 5, 2026

**Build:** c7d8524

**LiveKit room:** patient-phone-test-6cec428c

**Session ID:** RM_fJK8soPm8EJQ

**Recording archive:** observability-RM_fJK8soPm8EJQ.zip

**Recording duration:** Approximately 164.1 seconds

### Observed Call Sequence

| Local time | Event |
|---|---|
| 13:11:20 | LiveKit job received |
| 13:11:30 | Automated recording announcement ignored |
| 13:11:38 | Appointment request initiated |
| 13:11:49 | Patient identity confirmed |
| 13:11:55 | Date of birth provided |
| 13:12:09 | Visit type provided |
| 13:12:19 | Provider preference provided |
| 13:12:46 | Morning appointment rejected |
| 13:13:04 | Ambiguous appointment offer clarification requested |
| 13:13:16 | Tuesday afternoon appointment accepted |
| 13:13:41 | Confirmed appointment stored |
| 13:13:41 | SMS acceptance initiated |
| 13:13:52 | Receptionist reported sending SMS |
| 13:13:54 | Additional assistance declined |
| 13:14:01 | Closing pleasantry |
| 13:14:06 | Remote participant disconnected |
| 13:14:06 | Session closed without session-level error |
| 13:14:29 | Session report upload completed |

### Appointment Outcome

The receptionist confirmed an appointment for Tuesday, December 8, 2026, at 2:00 PM at Pivot Point Orthopedics.

The patient accepted the appointment and requested the offered SMS details.

The final call ended when the receptionist disconnected.

### Evidence Archive Contents

- Stereo Opus audio recording.
- Conversation history.
- Diagnostic logs.
- Session metrics.
- Execution traces.

Archive integrity was verified, and the audio recording successfully decoded using FFmpeg.

Audio decoding establishes technical integrity but does not replace human listening verification.

## 8. Conclusion

The simulator demonstrates an operational integration of speech recognition, language model processing, speech synthesis, and outbound telephone infrastructure.

The hybrid deterministic and language-model architecture improved consistency in predictable patient interactions while retaining flexibility for unexpected conversational turns.

Testing identified practical limitations involving speech recognition, conversational state management, rate limits, and session lifecycle handling.

The final implementation successfully completed a live appointment scheduling conversation and generated the supporting evidence required for review.

Further improvements could be considered for production deployment, but are outside the scope of this challenge prototype.
