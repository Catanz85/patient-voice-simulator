import asyncio
import os
from getpass import getpass
from pathlib import Path

from livekit.agents.utils import http_context
from livekit.plugins.deepgram import TTS


async def main():
    async with http_context.open():
        async with TTS(model="aura-2-andromeda-en") as tts:
            async with tts.synthesize(
                "Hi, I'd like to schedule an appointment for my knee."
            ) as stream:
                audio = await stream.collect()

    output = Path(".venv/tts-smoke.wav")
    output.write_bytes(audio.to_wav_bytes())
    print(f"Saved {audio.duration:.1f} seconds of audio to {output}")


if __name__ == "__main__":
    if not os.environ.get("DEEPGRAM_API_KEY"):
        os.environ["DEEPGRAM_API_KEY"] = getpass("Deepgram API key: ").strip()
    asyncio.run(main())