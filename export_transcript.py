import argparse
import json
from pathlib import Path


SPEAKERS = {"user": "Receptionist", "assistant": "Patient"}


def export_transcript(report):
    history = report["chat_history"]
    items = history if isinstance(history, list) else history["items"]
    turns = []

    for item in items:
        role = item.get("role")
        content = item.get("content") or []
        if isinstance(content, str):
            content = [content]
        text = " ".join(part.strip() for part in content if isinstance(part, str)).strip()
        if role in SPEAKERS and text:
            turns.append((role, text, item.get("created_at")))

    recovered = False
    if len(turns) >= 2:
        previous, last = turns[-2:]
        if (
            previous[0] == "assistant"
            and last[:2] == ("assistant", "Thanks, goodbye.")
            and previous[2] is not None
            and last[2] is not None
            and report.get("close_reason") == "CR_USER_INITIATED"
        ):
            closing_events = [
                event for event in report.get("events", [])
                if previous[2] < event.get("created_at", 0) <= last[2]
            ]
            for event in closing_events:
                if event.get("type") == "speech_created" and event.get("source") == "say":
                    final_inputs = [
                        candidate for candidate in closing_events
                        if candidate.get("type") == "user_input_transcribed"
                        and candidate.get("is_final")
                        and candidate.get("transcript", "").strip()
                        and candidate["created_at"] <= event["created_at"]
                    ]
                    if final_inputs:
                        final_input = max(final_inputs, key=lambda item: item["created_at"])
                        turns.insert(-1, (
                            "user", final_input["transcript"].strip(), final_input["created_at"]
                        ))
                        recovered = True
                    break

    lines = [f"{SPEAKERS[role]}: {text}" for role, text, _ in turns]
    return lines, recovered


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("session", type=Path, help="LiveKit console recording folder")
    session = parser.parse_args().session
    report = json.loads((session / "session_report.json").read_text(encoding="utf-8"))
    lines, recovered = export_transcript(report)
    output = session / "transcript.txt"
    output.write_text("\n\n".join(lines) + "\n", encoding="utf-8")
    print(f"Saved {len(lines)} turns to {output}")
    if recovered:
        print("Recovered the receptionist's goodbye from the final transcription event.")


if __name__ == "__main__":
    main()
