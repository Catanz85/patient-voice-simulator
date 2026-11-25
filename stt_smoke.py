import asyncio
import os
import wave
from getpass import getpass

from livekit import rtc
from livekit.agents.utils import http_context
from livekit.plugins.deepgram import STT


async def main():
    with wave.open(".venv/tts-smoke.wav", "rb") as wav_file:
        audio = rtc.AudioFrame(
            data=wav_file.readframes(wav_file.getnframes()),
            sample_rate=wav_file.getframerate(),
            num_channels=wav_file.getnchannels(),
            samples_per_channel=wav_file.getnframes(),
        )

    api_key = os.environ.get("DEEPGRAM_API_KEY") or getpass("Deepgram API key: ").strip()

    async with http_context.open():
        async with STT(model="nova-3", api_key=api_key) as stt:
            result = await stt.recognize(audio)

    transcript = result.alternatives[0].text if result.alternatives else ""
    print("Transcript:", transcript or "(no speech recognized)")


if __name__ == "__main__":
    asyncio.run(main())

    