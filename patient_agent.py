import re

from dotenv import load_dotenv
from livekit.agents import Agent, AgentServer, AgentSession, JobContext, cli
from livekit.agents.llm import ChatContext, ChatMessage, StopResponse
from livekit.plugins import deepgram, groq, silero

load_dotenv()

server = AgentServer()

FAREWELL = re.compile(
    r"(?:^|[.!?,]\s*)(?:(?:okay|thanks|thank you)\s+)?"
    r"(?:goodbye|good bye|bye|bye-bye)[.!]*$",
    re.IGNORECASE,
)


class PatientAgent(Agent):
    async def on_user_turn_completed(
        self, turn_ctx: ChatContext, new_message: ChatMessage
    ) -> None:
        text = (new_message.text_content or "").strip()
        if not FAREWELL.search(text):
            return

        session = self.session
        farewell = session.say("Thanks, goodbye.", allow_interruptions=False)
        farewell.add_done_callback(lambda _: session.shutdown(drain=True))
        raise StopResponse()


@server.rtc_session()
async def patient_session(ctx: JobContext):
    session = AgentSession(
        stt=deepgram.STT(model="nova-3"),
        llm=groq.LLM(model="qwen/qwen3.8-27b"),
        tts=deepgram.TTS(model="aura-2-andromeda-en"),
        vad=silero.VAD.load(),
    )

    await session.start(
        room=ctx.room,
        agent=PatientAgent(
            instructions=(
                "You are the patient calling to schedule a knee appointment. "
                "Stay in the patient role and keep replies natural and short. "
                "Accept appointments only on Monday through Friday in the afternoon. "
                "If offered a weekend or morning slot, politely decline it and ask "
                "for a weekday afternoon instead. "
                "If asked for a time preference, suggest a weekday afternoon. "
                "Let the receptionist handle the booking. "
                "Treat the appointment as booked only after the receptionist "
                "explicitly confirms it. Remember the confirmed day and time. "
                "When the receptionist confirms the booking without asking a question "
                "or saying goodbye, reply exactly: 'Thank you.' End your reply there. "
                "After booking, repeat the confirmed day and time only if the "
                "receptionist asks for them or greets you again. "
                "If asked to repeat the appointment details, state only the confirmed "
                "day and time. If greeted again, briefly say you are already booked "
                "and give the confirmed day and time. "
                "Say goodbye only when the receptionist explicitly says goodbye. "
                "When they do, reply with one brief farewell, such as 'Thanks, goodbye.' "
                "This also applies if they confirm the booking and say goodbye "
                "in the same turn."
            )
        ),
    )


if __name__ == "__main__":
    cli.run_app(server)