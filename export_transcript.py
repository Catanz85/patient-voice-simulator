import argparse
import json
from pathlib import Path


def export_transcript(report):
    turns = []

    # Recover all final receptionist transcriptions.
    for event in report.get("events", []):
        if (
            event.get("type") == "user_input_transcribed"
            and event.get("is_final")
        ):
            text = event.get("transcript", "").strip()
            timestamp = event.get("created_at")

            if text and timestamp is not None:
                turns.append((timestamp, "Receptionist", text))

    # Recover patient responses from conversation history.
    history = report["chat_history"]
    items = history if isinstance(history, list) else history["items"]

    for item in items:
        if item.get("role") != "assistant":
            continue

        content = item.get("content") or []

        if isinstance(content, str):
            content = [content]

        text = " ".join(
            part.strip()
            for part in content
            if isinstance(part, str)
        ).strip()

        timestamp = item.get("created_at")

        if text and timestamp is not None:
            turns.append((timestamp, "Patient", text))

    # Restore chronological conversation order.
    turns.sort(key=lambda turn: turn[0])

    # Remove exact duplicate events without removing valid repeated replies.
    seen = set()
    lines = []

    for timestamp, speaker, text in turns:
        key = (timestamp, speaker, text)

        if key in seen:
            continue

        seen.add(key)
        lines.append(f"{speaker}: {text}")

    return lines


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "session",
        type=Path,
        help="LiveKit console recording folder",
    )

    session = parser.parse_args().session

    report_path = session / "session_report.json"

    report = json.loads(
        report_path.read_text(encoding="utf-8")
    )

    lines = export_transcript(report)

    output = session / "transcript.txt"

    output.write_text(
        "\n\n".join(lines) + "\n",
        encoding="utf-8",
    )

    print(f"Saved {len(lines)} transcript entries to {output}")

    print(
        "Receptionist entries:",
        sum(line.startswith("Receptionist:") for line in lines),
    )

    print(
        "Patient entries:",
        sum(line.startswith("Patient:") for line in lines),
    )


if __name__ == "__main__":
    main()