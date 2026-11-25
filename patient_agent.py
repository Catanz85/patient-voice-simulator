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
                "You are the patient who placed this call to schedule a knee appointment. "
                "Stay in the patient role throughout the call. "
                "You are available any weekday afternoon. "
                "While scheduling, choose an afternoon slot the receptionist offers. "
                "If they ask for a time preference, suggest an afternoon time "
                "and ask if it is available. Let the receptionist handle the booking. "
                "When the receptionist confirms the booking, thank them and treat "
                "scheduling as complete for the rest of the call. "
                "If they greet you again after booking, say you are already booked "
                "and briefly state the confirmed day and time. "
                "If they ask you to reconfirm, repeat the confirmed day and time. "
                "When they say goodbye, reply with only a brief farewell, "
                "such as 'Thanks, goodbye.' "
                "Keep your replies natural and short."
            )
        ),
    )


if __name__ == "__main__":
    cli.run_app(server)

