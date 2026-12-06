
# Patient Voice Simulator

An AI-powered telephone patient simulator developed for the Pretty Good AI engineering challenge.

The simulator places an outbound telephone call to the authorized challenge line, acts as a demo patient, conducts configurable patient conversations, and captures audio recordings, transcripts, and diagnostic evidence for evaluation.

## Project Status

The simulator has successfully completed a live appointment scheduling conversation, including patient identification, date-of-birth verification, appointment negotiation, booking confirmation, and SMS acceptance.

The final application build is commit `ec946e6`.

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.13 |
| Voice agent framework | LiveKit Agents 1.8.13 |
| Telephone integration | Telnyx SIP |
| Speech-to-text | Deepgram Nova-3 |
| Text-to-speech | Deepgram Aura-2 Andromeda |
| Language model | Groq Qwen |
| Voice activity detection | Silero VAD |
| Appointment validation | Python regular expressions and dataclasses |
| Observability | LiveKit Cloud |
| Version control | Git and GitHub |

## Architecture

```mermaid
flowchart TD
    A[Pretty Good AI Receptionist] <-->|Telephone Audio| B[Telnyx SIP]
    B <-->|Real-Time Audio| C[LiveKit Agent Session]
    C --> D[Deepgram Speech-to-Text]
    D --> E[Patient Conversation Handler]
    E --> F[Deterministic Response Logic]
    E --> G[Groq LLM Fallback]
    F --> H[Structured Appointment Memory]
    F --> I[Deepgram Text-to-Speech]
    G --> I
    I --> C
    C --> J[Recordings and Diagnostic Evidence]
```

The simulator uses a hybrid conversation architecture. Predictable interactions are handled by deterministic Python logic, while unmatched conversational turns are handled by the language model.

This reduces unnecessary model requests and improves response consistency without eliminating conversational flexibility.

## Demo Patient

The final simulator uses the existing demo patient identity:

- Name: John Smith
- Date of birth: July 4, 2000
- Appointment reason: Initial consultation for a knee issue
- Provider preference: Any available provider
- Availability: Monday through Friday, noon until before 6 PM

The simulator rejects morning, evening, and weekend appointments within its supported scheduling formats and requests clarification when an offer cannot be parsed unambiguously.

An appointment is stored as confirmed only when the receptionist provides a recognized booking confirmation containing an identifiable day and time.

## Features

- Outbound telephone calls through LiveKit and Telnyx.
- Real-time speech recognition and synthesis.
- Automated recording-announcement suppression.
- Patient identification and date-of-birth responses.
- Appointment preference negotiation.
- Deterministic appointment validation.
- Structured appointment memory.
- SMS offer acceptance and acknowledgment handling.
- Recovery from receptionist inactivity checks.
- Farewell detection and automatic session shutdown.
- Agent-initiated telephone disconnection.
- Audio recording and transcript collection.
- Diagnostic logging and session observability.

## Repository Structure

```text
patient-voice-simulator/
├── patient_agent.py
├── export_transcript.py
├── llm_smoke.py
├── stt_smoke.py
├── tts_smoke.py
├── requirements.txt
├── README.md
├── ENGINEERING_FINDINGS.md
└── .gitignore
```

- `patient_agent.py`: Main patient simulator and conversation logic.
- `export_transcript.py`: Exports local and cloud session transcripts.
- `llm_smoke.py`: Language model integration test.
- `stt_smoke.py`: Speech recognition integration test.
- `tts_smoke.py`: Speech synthesis integration test.
- `requirements.txt`: Python dependencies.
- `ENGINEERING_FINDINGS.md`: Test findings and known limitations.

## Installation

Python 3.13 is recommended.

```bash
git clone https://github.com/Catanz85/patient-voice-simulator.git
cd patient-voice-simulator

python3 -m venv .venv
source .venv/bin/activate

python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` and supply your own credentials:

```dotenv
LIVEKIT_URL=
LIVEKIT_API_KEY=
LIVEKIT_API_SECRET=
DEEPGRAM_API_KEY=
GROQ_API_KEY=
SIP_OUTBOUND_TRUNK_ID=
```

Valid service credentials and an appropriately configured LiveKit outbound SIP trunk are required for telephone testing.

Credentials must never be committed to the repository.

## Run Locally

Start the simulator in console mode with recording enabled:

```bash
source .venv/bin/activate
python patient_agent.py console --record
```

Act as the receptionist using the computer microphone.

Example conversation:

1. How may I help you today?
2. Am I speaking with John?
3. Please provide your date of birth.
4. Is this your first visit or a follow-up?
5. Would you prefer a morning appointment?
6. Tuesday at two PM. Would you like to book that time?
7. Your appointment is confirmed for Tuesday at two PM.
8. Would you like me to text you the appointment details?
9. Can you repeat your appointment day and time?
10. Goodbye.

The simulator responds verbally and closes the session after recognizing the farewell.

## Run a Telephone Session

Start the LiveKit worker:

```bash
source .venv/bin/activate
python patient_agent.py dev
```

Wait for the worker registration message.

A telephone session is initiated by creating a LiveKit room and an outbound SIP participant through the configured Telnyx trunk.

During challenge testing, outbound calls were restricted to the authorized challenge telephone number.

Telephone tests used a maximum call duration as a safety and cost-control measure.

## Export a Local Transcript

Local console recordings are saved under:

```text
console-recordings/
```

Export a transcript from a recorded session:

```bash
python export_transcript.py console-recordings/<session-folder>
```

The exporter combines final incoming speech transcription events with patient messages from the session history.

The output is saved as:

```text
transcript.txt
```

This approach preserves receptionist statements handled by deterministic response logic that may not appear in the ordinary conversation history.

## Live Session Evidence

LiveKit Cloud observability provides session recordings and diagnostic exports.

Collected evidence includes:

- Audio recording.
- Conversation history.
- Session metrics.
- Diagnostic logs.
- Execution traces.

Raw transcription evidence is preserved to support investigation of speech recognition and conversation-handling issues.

## Validation Results

Testing included individual service smoke tests, appointment parser tests, local voice regression tests, and live outbound telephone sessions.

| Validation | Result |
|---|---|
| Speech recognition | Passed |
| Speech synthesis | Passed |
| Language model integration | Passed |
| Appointment parser | 11/11 test cases passed |
| Extended local regression | 20/20 scripted checks passed |
| Final John Smith local regression | 9/10 checks passed |
| Live telephone connection | Passed |
| Live patient identity verification | Passed |
| Live appointment negotiation | Passed |
| Live booking confirmation | Passed |
| Live structured appointment storage | Passed |
| Live SMS offer acceptance | Passed |
| Local transcript export | Passed |
| Agent-initiated telephone hangup | Demonstrated in live testing |
| Live recording collection | Passed |

The final local regression exposed a split-transcription issue affecting appointment recall. The limitation is documented in the engineering findings.

## Baseline Scheduling Validation

Date: December 5, 2026

Application build: `c7d8524`

The patient successfully:

1. Waited for the receptionist's greeting.
2. Requested an appointment for a knee consultation.
3. Confirmed the demo patient identity and date of birth.
4. Accepted any available provider.
5. Declined a Monday morning appointment.
6. Requested clarification of a fragmented afternoon offer.
7. Accepted Tuesday, December 8, at 2:00 PM.
8. Stored the confirmed appointment.
9. Accepted the offer of appointment details by SMS.
10. Completed the conversation before the receptionist disconnected.

The receptionist reported sending the appointment details by SMS. Actual message delivery was not independently verified.

The session closed without a session-level error, and the session report was uploaded successfully.

## Known Limitations

- Speech recognition can split a single utterance into multiple turns.
- Fragmented booking confirmations can prevent structured appointment storage.
- Background speech may trigger unintended responses.
- The appointment parser supports common time formats rather than unrestricted natural-language scheduling.
- Some SMS confirmation wording is not recognized by the internal status tracker.
- Cloud conversation history may omit incoming statements handled by deterministic logic.
- Legacy LiveKit CLI and configuration options generate deprecation warnings.
- LiveKit interruption detection may fall back to VAD-based handling when its quota is exceeded.

Additional details are available in `ENGINEERING_FINDINGS.md`.

## Security and Cost Controls

- Service credentials are stored locally.
- API keys are excluded from version control.
- Outbound testing is restricted operationally to the authorized challenge line.
- Maximum telephone call duration is configured.
- Deterministic responses reduce unnecessary model requests.
- The language model response token limit is capped.
- Preemptive language model generation is disabled.

## Scope

This repository is an engineering challenge prototype, not a production healthcare application.

Its purpose is to demonstrate voice integration, automated conversational testing, debugging, evidence collection, and evaluation of a telephone-based AI receptionist.

## Configurable Patient Scenarios

Select a scenario using the PATIENT_SCENARIO environment variable.

| Scenario | Purpose |
|---|---|
| schedule | Schedule a new appointment |
| reschedule | Move an existing appointment |
| refill | Investigate prescription refill requirements |
| office | Obtain hours, location, and weekend availability |
| insurance | Investigate insurance and referral requirements |
| cancel | Cancel an existing appointment |
| weekend | Test weekend scheduling restrictions |
| change_availability | Change availability during negotiation |

The office scenario uses deterministic conversation handling.
Other scenarios retain LLM generation for less predictable interactions.

## Architecture Rationale and Trade-offs

LiveKit Agents manages real-time audio, conversational timing,
SIP connectivity, and observability. Deepgram Nova-3 and Aura-2
provide separate streaming speech recognition and synthesis.
Groq provides language model generation. This modular approach
allows individual processing stages to be diagnosed independently,
unlike a unified realtime speech model.

Deterministic responses improve consistency and reduce unnecessary
LLM requests and associated latency. The trade-off is reduced
flexibility with unexpected wording. Silero VAD and LiveKit turn
detection manage conversational timing. Deterministic responses
disable interruptions to reduce truncated patient statements,
at the expense of natural barge-in behavior. Telnyx SIP provides
telephone connectivity without custom media transport code.

## Recorded Evaluation Evidence

Eighteen telephone sessions were collected during development.
Ten selected audio recordings and matching transcripts are included.

See [Recorded Conversations](evidence/calls/README.md).

Recordings span multiple development revisions. Transcripts
preserve observed recognition errors and incomplete responses.

The final application build is ec946e6.
The evidence package commit is 9957527.

Two consecutive office-information calls successfully completed
after the final reliability patch.

See [Engineering Findings](ENGINEERING_FINDINGS.md) for observed
receptionist behavior, potential defects, and simulator limitations.

## Reproduce a Telephone Test

After installing dependencies, configuring .env, and provisioning
a LiveKit outbound SIP trunk through Telnyx, start the worker:

```bash
PATIENT_SCENARIO=office python patient_agent.py dev
```

In a second activated terminal, run:

```python
import asyncio
import os
import uuid
from dotenv import load_dotenv
from livekit import api

load_dotenv()

async def main():
    room = f"patient-test-{uuid.uuid4().hex[:8]}"
    caller = input("Authorized caller ID: ").strip()

    async with api.LiveKitAPI() as lk:
        await lk.room.create_room(
            api.CreateRoomRequest(name=room, empty_timeout=60)
        )

        request = api.CreateSIPParticipantRequest(
            sip_trunk_id=os.environ["SIP_OUTBOUND_TRUNK_ID"],
            sip_number=caller,
            sip_call_to="+18054398008",
            room_name=room,
            participant_identity="test-receptionist",
            wait_until_answered=True,
        )

        request.ringing_timeout.FromSeconds(25)
        request.max_call_duration.FromSeconds(180)

        try:
            await lk.sip.create_sip_participant(request)
        except Exception:
            await lk.room.delete_room(
                api.DeleteRoomRequest(room=room)
            )
            raise

asyncio.run(main())
```

Save the Python example locally and execute it using Python.
The destination is restricted to the authorized test line.

## Export Cloud Transcripts

Download the session observability ZIP from LiveKit Cloud:

```bash
python export_transcript.py observability-ROOM_ID.zip
```

The exporter preserves incoming receptionist transcription
events and outgoing patient messages in chronological order.
