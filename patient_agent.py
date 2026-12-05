import logging
import re
import sys

from dotenv import load_dotenv
from livekit.agents import Agent, AgentServer, AgentSession, JobContext, cli
from livekit.agents.llm import ChatContext, ChatMessage, StopResponse
from livekit.plugins import deepgram, groq, silero

load_dotenv()

server = AgentServer()
logger = logging.getLogger(__name__)

LOCAL_CONSOLE = "console" in sys.argv

FAREWELL = re.compile(
    r"(?:^|[.!?,]\s*)(?:(?:okay|thanks|thank you)\s+)?"
    r"(?:goodbye|good bye|bye|bye-bye)[.!]*$",
    re.IGNORECASE,
)

RECORDING_NOTICE = re.compile(
    r"(?:this|your) call may be recorded",
    re.IGNORECASE,
)

GREETING = re.compile(
    r"how (?:may|can) I (?:help|assist) you",
    re.IGNORECASE,
)

DATE_OF_BIRTH = re.compile(
    r"\b(?:date of birth|birth date|birthdate|birthday|dob)\b",
    re.IGNORECASE,
)

PATIENT_NAME = re.compile(
    r"\b(?:your (?:full |first |last )?name|"
    r"speaking with john|speaking to john|"
    r"is this john)\b",
    re.IGNORECASE,
)

VISIT_TYPE = re.compile(
    r"\b(?:first visit|new patient|existing patient|follow[- ]?up)\b",
    re.IGNORECASE,
)

PROVIDER_PREFERENCE = re.compile(
    r"\b(?:specific provider|preferred provider|"
    r"available provider|provider preference|"
    r"specific doctor|preferred doctor|"
    r"someone specific in mind|"
    r"first available appointment)\b",
    re.IGNORECASE,
)


class PatientAgent(Agent):
    def __init__(self, *, job_ctx: JobContext, instructions: str):
        super().__init__(instructions=instructions)
        self.job_ctx = job_ctx
        self.ending_call = False

    def fixed_reply(self, text: str) -> None:
        self.session.say(
            text,
            allow_interruptions=False,
            add_to_chat_ctx=True,
        )
        raise StopResponse()

    async def finish_call(self) -> None:
        try:
            if not LOCAL_CONSOLE:
                logger.info("Deleting room to disconnect telephone call")
                await self.job_ctx.delete_room()
        except Exception:
            logger.exception("Failed to delete telephone room")
        finally:
            self.session.shutdown(drain=True)

    async def on_user_turn_completed(
        self, turn_ctx: ChatContext, new_message: ChatMessage
    ) -> None:
        text = (new_message.text_content or "").strip()

        if self.ending_call:
            raise StopResponse()

        if not text:
            raise StopResponse()

        if FAREWELL.search(text):
            self.ending_call = True

            farewell = self.session.say(
                "Thanks, goodbye.",
                allow_interruptions=False,
            )

            if LOCAL_CONSOLE:
                farewell.add_done_callback(
                    lambda _: self.session.shutdown(drain=True)
                )
            else:
                import asyncio

                farewell.add_done_callback(
                    lambda _: asyncio.create_task(self.finish_call())
                )

            raise StopResponse()

        if RECORDING_NOTICE.search(text) and not GREETING.search(text):
            logger.info("Ignoring automated recording announcement")
            raise StopResponse()

        if DATE_OF_BIRTH.search(text):
            self.fixed_reply("July fourth, two thousand.")

        if PATIENT_NAME.search(text):
            self.fixed_reply("John Smith.")

        if VISIT_TYPE.search(text):
            self.fixed_reply("This is my first visit for my knee.")

        if PROVIDER_PREFERENCE.search(text):
            self.fixed_reply("Any available provider is fine.")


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
            job_ctx=ctx,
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
                "This is your first visit for this knee issue. "
                "You do not have a preferred provider. "
                "Any available provider is fine. "
                "Do not respond to automated call recording announcements. "
                "Wait for the receptionist to invite you to speak. "
                "Stay in the patient role and keep replies natural and short. "
                "Always respond using complete, understandable sentences. "
                "Accept appointments only on Monday through Friday in the afternoon. "
                "If offered a weekend or morning slot, politely decline it and ask "
                "for a weekday afternoon instead. "
                "If asked for a time preference, suggest a weekday afternoon. "
                "When offered a suitable weekday afternoon appointment, "
                "clearly accept it using a complete sentence. "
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
            ),
        ),
    )


if __name__ == "__main__":
    cli.run_app(server)