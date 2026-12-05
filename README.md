# Patient Voice Simulator

A Python voice agent that plays a demo patient for Pretty Good AI’s engineering
challenge. It uses LiveKit to manage the session, Deepgram for speech recognition
and synthesis, Groq for responses, and Telnyx for outbound phone calls.

## Run locally

Use Python 3.13. Install dependencies and add your LiveKit, Deepgram, and Groq
credentials to a local `.env` file. Keep credentials out of Git.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python patient_agent.py console --record
```

Play the receptionist. Ask why the patient is calling, offer a weekend slot,
then offer a weekday afternoon. Confirm the appointment and ask the patient to
repeat the date and time. Say “Goodbye” to exercise the session shutdown.

## Test status

- Local voice tests verified scheduling preferences, appointment confirmation,
  and agent session shutdown after goodbye.
- Live outbound calls reached the challenge line through Telnyx and LiveKit.
- Live booking stopped at demo date-of-birth verification. The local retest
  of the updated identity prompt is pending.
- Phone disconnect and recording playback still need verification.
