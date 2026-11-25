import asyncio
import os
from getpass import getpass

from livekit.agents.llm import ChatContext
from livekit.plugins.groq import LLM


async def main():
    api_key = os.environ.get("GROQ_API_KEY") or getpass("Groq API key: ").strip()

    chat = ChatContext()
    chat.add_message(
        role="system",
        content=(
    "You are a patient calling to schedule a knee appointment. "
    "You can do any weekday afternoon. You have no specific day or time preference. "
    "Use only the availability given here. If asked for an exact time, "
    "ask what appointments are available. "
    "Answer the receptionist in one short, natural sentence."
),
    )
    chat.add_message(role="user", content="What days and times work for you?")

    reply_parts = []
    async with LLM(model="openai/gpt-oss-20b", api_key=api_key) as model:
        async with model.chat(chat_ctx=chat) as stream:
            async for chunk in stream:
                if chunk.delta and chunk.delta.content:
                    reply_parts.append(chunk.delta.content)

    print("Patient:", "".join(reply_parts).strip() or "(empty response)")


if __name__ == "__main__":
    asyncio.run(main())

