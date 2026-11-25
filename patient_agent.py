from dotenv import load_dotenv
from livekit.agents import Agent, AgentServer, AgentSession, JobContext, cli
from livekit.plugins import deepgram, groq, silero

load_dotenv()

server = AgentServer()


@server.rtc_session()
async def patient_session(ctx: JobContext):
    session = AgentSession(
        stt=deepgram.STT(model="nova-3"),
        llm=groq.LLM(model="openai/gpt-oss-20b"),
        tts=deepgram.TTS(model="aura-2-andromeda-en"),
        vad=silero.VAD.load(),
    )

    await session.start(
        room=ctx.room,
        agent=Agent(
                        instructions=(
                "You are a patient calling to schedule a knee appointment. "
                "You are available any weekday afternoon. "
                "Choose a weekday the receptionist offers. If asked for a time, "
                "suggest an afternoon time and ask if it is available. "
                "When the receptionist confirms a slot, accept it and thank them. "
                "Let the receptionist handle the booking. "
                "Reply naturally in one or two short sentences."
            )
        ),
    )


if __name__ == "__main__":
    cli.run_app(server)

