import argparse
import json
from pathlib import Path
from zipfile import ZipFile


def format_turns(turns):
    turns.sort(key=lambda turn: turn[0])
    seen = set()
    lines = []
    for timestamp, speaker, text in turns:
        key = (timestamp, speaker, text)
        if key not in seen:
            seen.add(key)
            lines.append(f"{speaker}: {text}")
    return lines


def export_transcript(report):
    turns = []
    for event in report.get("events", []):
        if event.get("type") == "user_input_transcribed" and event.get("is_final"):
            text = event.get("transcript", "").strip()
            timestamp = event.get("created_at")
            if text and timestamp is not None:
                turns.append((timestamp, "Receptionist", text))

    history = report["chat_history"]
    items = history if isinstance(history, list) else history["items"]
    for item in items:
        if item.get("role") != "assistant":
            continue
        content = item.get("content") or []
        if isinstance(content, str):
            content = [content]
        text = " ".join(part.strip() for part in content if isinstance(part, str)).strip()
        timestamp = item.get("created_at")
        if text and timestamp is not None:
            turns.append((timestamp, "Patient", text))
    return format_turns(turns)


def export_cloud_logs(report):
    turns = []
    for resource in report["resourceLogs"]:
        for scope in resource.get("scopeLogs", []):
            for record in scope.get("logRecords", []):
                message = record.get("body", {}).get("stringValue", "")
                attrs = {
                    attr["key"]: attr["value"].get("stringValue", "")
                    for attr in record.get("attributes", [])
                }
                if message == "received user transcript":
                    speaker = "Receptionist"
                    text = attrs.get("lk.pii.user_transcript", "")
                elif message == "conversation_item_added" and attrs.get("role") == "assistant":
                    speaker = "Patient"
                    text = attrs.get("lk.pii.text", "")
                else:
                    continue
                timestamp = record.get("timeUnixNano")
                if text.strip() and timestamp is not None:
                    turns.append((int(timestamp), speaker, text.strip()))
    return format_turns(turns)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("session", type=Path, help="Local recording folder or LiveKit observability ZIP")
    args = parser.parse_args()
    session = args.session

    if session.is_dir():
        report = json.loads((session / "session_report.json").read_text(encoding="utf-8"))
        lines = export_transcript(report)
        output = session / "transcript.txt"
    elif session.is_file() and session.suffix.lower() == ".zip":
        with ZipFile(session) as archive:
            matches = [name for name in archive.namelist() if name.endswith("_logs.json") or Path(name).name == "logs.json"]
            if len(matches) != 1:
                parser.error("Expected exactly one cloud logs JSON file in the ZIP archive")
            report = json.loads(archive.read(matches[0]))
        lines = export_cloud_logs(report)
        output = session.with_name(session.stem + "-transcript.txt")
    else:
        parser.error("Provide a local recording folder or an existing ZIP archive")

    if not lines:
        parser.error("No dialogue found; inspect the original recording and logs")
    output.write_text("\n\n".join(lines) + "\n", encoding="utf-8")
    print(f"Saved {len(lines)} transcript entries to {output}")
    print("Receptionist entries:", sum(line.startswith("Receptionist:") for line in lines))
    print("Patient entries:", sum(line.startswith("Patient:") for line in lines))


if __name__ == "__main__":
    main()
