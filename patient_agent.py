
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
        llm=groq.LLM(
            model="qwen/qwen3.8-27b",
            max_completion_tokens=128,
            reasoning_effort="none",
        ),
        tts=deepgram.TTS(model="aura-2-andromeda-en"),
        vad=silero.VAD.load(),
    )

    await session.start(
        room=ctx.room,
        agent=PatientAgent(
            instructions=(
                "You are the patient calling to schedule a knee appointment. "
                "Your demo patient name is John Smith. "
                "Your date of birth is July 4, 2000. "
                "When asked for your name, reply: 'John Smith.' "
                "When asked for your date of birth, reply exactly: "
                "'July fourth, two thousand.' "
                "Only provide your name and date of birth when requested. "
                "If asked to confirm your date of birth, repeat the same date. "
                "Do not invent additional patient identification details. "
                "Stay in the patient role and keep replies natural and short. "
                "Accept appointments only on Monday through Friday in the afternoon. "
                "If offered a weekend or morning slot, politely decline it and ask "
                "for a weekday afternoon instead. "
                "If asked for a time preference, suggest a weekday afternoon. "
                "Let the receptionist handle the booking. "
                "Treat the appointment as booked only after the receptionist "
                "explicitly confirms it. Remember the confirmed day and time. "
                "If the receptionist says 'Have a great day' without saying goodbye, "
                "reply exactly: 'Thank you, you too.' Use this reply even if they "
                "also confirm the booking in that turn. "
                "For a booking confirmation without a question or closing pleasantry, "
                "reply exactly: 'Thank you.' End your reply there. "
                "After booking, repeat the confirmed day and time only if the "
                "receptionist asks for them or greets you again. "
                "If asked to repeat the appointment details, state only the confirmed "
                "day and time. If greeted again, briefly say you are already booked "
                "and give the confirmed day and time. "
                "Leave the farewell to the call handler. Do not say 'bye' or "
                "'goodbye' in your own replies."
            )
        ),
    )


if __name__ == "__main__":
    cli.run_app(server)
