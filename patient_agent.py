
import asyncio
import logging
import os
import re
import sys
from dataclasses import dataclass

from dotenv import load_dotenv
from livekit.agents import Agent, AgentServer, AgentSession, JobContext, cli
from livekit.agents.llm import ChatContext, ChatMessage, StopResponse
from livekit.plugins import deepgram, groq, silero

load_dotenv()

server = AgentServer()
logger = logging.getLogger(__name__)

LOCAL_CONSOLE = "console" in sys.argv

PATIENT_FULL_NAME = "John Smith"
PATIENT_FIRST_NAME = "John"
PATIENT_LAST_NAME = "Smith"
PATIENT_DOB = "July fourth, two thousand."


SCENARIOS = {
    "schedule": (
        "Hi, I'd like to schedule an appointment for my knee.",
        "Schedule a first visit for a knee issue."
    ),
    "reschedule": (
        "Hi, I'd like to reschedule my knee appointment.",
        "Ask to locate an existing appointment and reschedule it "
        "to a weekday afternoon. If no appointment is found, "
        "ask what to do next. Do not invent a booking."
    ),
    "refill": (
        "Hi, I have a question about getting a prescription refilled.",
        "Ask about the refill process, whether a visit is needed, "
        "and how long the process takes. Do not invent medication "
        "names, doses, pharmacies or medical records."
    ),
    "office": (
        "Hi, could you tell me your office hours and location?",
        "Ask about office hours, location and weekend availability. "
        "Clarify conflicting information."
    ),
    "insurance": (
        "Hi, I have a question about insurance.",
        "Ask how insurance acceptance and coverage can be verified "
        "and whether a referral is needed. Do not invent policy details."
    ),
    "cancel": (
        "Hi, I'd like to cancel my knee appointment.",
        "Ask to locate and cancel an existing appointment. "
        "Confirm which appointment is being canceled. "
        "Do not invent an existing booking."
    ),
    "weekend": (
        "Hi, can I schedule a knee appointment on Sunday?",
        "Request Sunday at 10 AM and clarify whether the office "
        "is open. If closed, request a weekday afternoon instead."
    ),
    "change_availability": (
        "Hi, I'd like to schedule a knee appointment.",
        "Initially request Tuesday afternoon, then explain that "
        "Tuesday no longer works and request Thursday afternoon. "
        "Confirm the final appointment details."
    ),
}

SCENARIO = os.getenv(
    "PATIENT_SCENARIO", "schedule"
).strip().lower()

if SCENARIO not in SCENARIOS:
    raise ValueError(
        f"Unknown patient scenario: {SCENARIO}"
    )


WEEKDAYS = {
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
}

HOUR_WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
}

MINUTE_WORDS = {
    "oh five": 5,
    "five": 5,
    "ten": 10,
    "fifteen": 15,
    "twenty": 20,
    "twenty five": 25,
    "thirty": 30,
    "thirty five": 35,
    "forty": 40,
    "forty five": 45,
    "fifty": 50,
    "fifty five": 55,
}

DAY_PATTERN = re.compile(
    r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
    re.IGNORECASE,
)

NUMERIC_TIME = re.compile(
    r"\b(1[0-2]|[1-9])"
    r"(?::([0-5]\d))?\s*([ap])\.?\s*m\.?(?!\w)",
    re.IGNORECASE,
)

SPOKEN_TIME = re.compile(
    r"\b(one|two|three|four|five|six|seven|eight|nine|"
    r"ten|eleven|twelve)"
    r"(?:\s+(oh five|twenty five|thirty five|forty five|"
    r"fifty five|five|ten|fifteen|twenty|thirty|forty|fifty))?"
    r"\s*([ap])\.?\s*m\.?(?!\w)",
    re.IGNORECASE,
)

FAREWELL = re.compile(
    r"\b(?:goodbye|good bye|bye|bye-bye|take care)"
    r"[.!]*$",
    re.IGNORECASE,
)

RECORDING_NOTICE = re.compile(
    r"\b(?:this|your) call may be recorded",
    re.IGNORECASE,
)

GREETING = re.compile(
    r"\bhow (?:may|can) I (?:help|assist) you",
    re.IGNORECASE,
)

DATE_OF_BIRTH = re.compile(
    r"\b(?:date of birth|birth date|birthdate|birthday|dob)\b",
    re.IGNORECASE,
)

IDENTITY_CONFIRMATION = re.compile(
    r"\b(?:speaking with john|speaking to john|"
    r"is this john|are you john)\b",
    re.IGNORECASE,
)

PATIENT_NAME = re.compile(
    r"\b(?:your (?:full |first |last )?name)\b",
    re.IGNORECASE,
)

VISIT_TYPE = re.compile(
    r"\b(?:first visit|new patient|existing patient|"
    r"follow[- ]?up|new injury|kind of visit)\b",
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

SMS_REQUEST = re.compile(
    r"\b(?:would you like|do you want|would you prefer|"
    r"can i|may i|should i)[^?]*\b(?:text|sms)\b",
    re.IGNORECASE,
)

SMS_CONFIRMATION = re.compile(
    r"\b(?:i have sent|i've sent|i just sent|"
    r"i will send|i'll send|i've texted|"
    r"text message has been sent|"
    r"text has been sent|"
    r"you will receive a text|"
    r"you'll receive a text)\b",
    re.IGNORECASE,
)

PRESENCE_CHECK = re.compile(
    r"\b(?:are you still there|are you there|"
    r"can you hear me|are you still on the line)\b",
    re.IGNORECASE,
)

HOLD_REQUEST = re.compile(
    r"\b(?:one moment|just a moment|please hold|"
    r"bear with me|give me a moment|one second)\b",
    re.IGNORECASE,
)

ADDITIONAL_HELP = re.compile(
    r"\b(?:anything else|something else)"
    r"[^?]*\b(?:help|assist|need|do for you)\b",
    re.IGNORECASE,
)

PLEASANTRY = re.compile(
    r"\b(?:have a great day|have a good day|"
    r"have a wonderful day|have a nice day)\b",
    re.IGNORECASE,
)

QUESTION_START = re.compile(
    r"\b(?:are you|is this|is it|do you|would you|"
    r"what kind|what type|which type|could you|can you)\b",
    re.IGNORECASE,
)

TIME_PREFERENCE = re.compile(
    r"\b(?:prefer|preference|what time|what day|"
    r"which day|which time|what works|availability)\b",
    re.IGNORECASE,
)

BOOKING_OFFER = re.compile(
    r"\b(?:would you like to book|"
    r"would you like to schedule|"
    r"would that work|does that work|"
    r"does that time work|"
    r"shall i book|can i book|"
    r"would you like that appointment|"
    r"would you like me to book)\b",
    re.IGNORECASE,
)

BOOKING_CONFIRMATION = re.compile(
    r"\b(?:your appointment (?:is|has been|'s)\s*"
    r"(?:confirmed|booked|scheduled|set)|"
    r"your appointment's (?:confirmed|booked|scheduled|set)|"
    r"you are (?:confirmed|booked|scheduled|all set)|"
    r"you're (?:confirmed|booked|scheduled|all set)|"
    r"i have (?:booked|scheduled) your appointment|"
    r"i've (?:booked|scheduled) your appointment)\b",
    re.IGNORECASE,
)

APPOINTMENT_RECALL = re.compile(
    r"\b(?:repeat|remind|confirm|recall|remember|"
    r"what day|what time|when is|when was)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Appointment:
    day: str
    hour: int
    minute: int
    period: str

    @property
    def hour_24(self) -> int:
        return self.hour % 12 + (
            12 if self.period == "PM" else 0
        )

    @property
    def allowed(self) -> bool:
        return (
            self.day.lower() in WEEKDAYS
            and 12 <= self.hour_24 < 18
        )

    @property
    def description(self) -> str:
        return (
            f"{self.day} at "
            f"{self.hour}:{self.minute:02d} {self.period}"
        )


def parse_appointment(text: str) -> Appointment | None:
    """
    Extract one unambiguous weekday and appointment time.

    Multiple distinct days or times are treated as ambiguous.
    Unsupported formats are not guessed.
    """

    normalized = text.lower().replace("-", " ")

    days = set(DAY_PATTERN.findall(normalized))

    if len(days) != 1:
        return None

    day = next(iter(days)).capitalize()
    times = set()

    for match in NUMERIC_TIME.finditer(normalized):
        times.add(
            (
                int(match.group(1)),
                int(match.group(2) or 0),
                match.group(3).upper() + "M",
            )
        )

    for match in SPOKEN_TIME.finditer(normalized):
        times.add(
            (
                HOUR_WORDS[match.group(1)],
                MINUTE_WORDS.get(match.group(2), 0),
                match.group(3).upper() + "M",
            )
        )

    if len(times) != 1:
        return None

    hour, minute, period = next(iter(times))

    return Appointment(
        day=day,
        hour=hour,
        minute=minute,
        period=period,
    )


class PatientAgent(Agent):
    def __init__(
        self,
        *,
        job_ctx: JobContext,
        instructions: str,
    ):
        super().__init__(instructions=instructions)

        self.job_ctx = job_ctx

        self.ending_call = False
        self.scenario_started = False
        self.office_weekend_asked = False
        self.office_completed = False
        self.hangup_task = None

        self.proposed_appointment = None
        self.confirmed_appointment = None

        self.sms_requested = False
        self.sms_confirmed = False

    def fixed_reply(
        self,
        text: str,
        reason: str,
    ) -> None:
        logger.info(
            "Deterministic response: %s",
            reason,
        )

        self.session.say(
            text,
            allow_interruptions=False,
            add_to_chat_ctx=True,
        )

        raise StopResponse()

    async def finish_call(self) -> None:
        try:
            if not LOCAL_CONSOLE:
                logger.info(
                    "Deleting room to disconnect telephone call"
                )

                await self.job_ctx.delete_room()

        except Exception:
            logger.exception(
                "Failed to delete telephone room"
            )

        finally:
            self.session.shutdown(drain=True)

    def schedule_hangup(self, _) -> None:
        if LOCAL_CONSOLE:
            self.session.shutdown(drain=True)

        else:
            self.hangup_task = asyncio.create_task(
                self.finish_call()
            )

    def end_call(self) -> None:
        self.ending_call = True

        logger.info("Farewell detected")

        farewell = self.session.say(
            "Thanks, goodbye.",
            allow_interruptions=False,
            add_to_chat_ctx=True,
        )

        farewell.add_done_callback(
            self.schedule_hangup
        )

        raise StopResponse()

    async def on_user_turn_completed(
        self,
        turn_ctx: ChatContext,
        new_message: ChatMessage,
    ) -> None:

        text = (new_message.text_content or "").strip()
        text = text.replace("’", "'")

        if self.ending_call or not text:
            raise StopResponse()

        is_question = (
            "?" in text
            or bool(QUESTION_START.search(text))
        )

        # Ignore automated recording announcements.
        if (
            RECORDING_NOTICE.search(text)
            and not GREETING.search(text)
        ):
            logger.info(
                "Ignoring automated recording announcement"
            )

            raise StopResponse()

        # Extract appointment details.
        appointment = parse_appointment(text)

        # Store explicitly confirmed appointments before
        # handling SMS offers or closing statements.
        booking_confirmed = bool(
            BOOKING_CONFIRMATION.search(text)
        )

        if SCENARIO == "schedule" and booking_confirmed and appointment:
            self.confirmed_appointment = appointment

            logger.info(
                "Confirmed appointment stored: %s",
                appointment.description,
            )

        # Confirm the known demo patient identity.
        if IDENTITY_CONFIRMATION.search(text):
            self.fixed_reply(
                f"Yes, this is {PATIENT_FULL_NAME}.",
                "Patient identity confirmation",
            )

        # Accept appointment details by SMS.
        if SCENARIO == "schedule" and SMS_REQUEST.search(text):
            self.sms_requested = True

            self.fixed_reply(
                "Yes, please text me the appointment details.",
                "SMS acceptance",
            )

        # Handle explicit farewells.
        if FAREWELL.search(text):
            self.end_call()

        # Recover from inactivity checks.
        if PRESENCE_CHECK.search(text):
            self.fixed_reply(
                "Yes, I'm still here.",
                "Presence confirmation",
            )

        # Provide date of birth.
        if DATE_OF_BIRTH.search(text):
            self.fixed_reply(
                PATIENT_DOB,
                "Date of birth",
            )

        # Provide the requested patient name.
        if PATIENT_NAME.search(text):

            if re.search(
                r"\bfirst name\b",
                text,
                re.IGNORECASE,
            ):
                name = f"{PATIENT_FIRST_NAME}."

            elif re.search(
                r"\blast name\b",
                text,
                re.IGNORECASE,
            ):
                name = f"{PATIENT_LAST_NAME}."

            else:
                name = f"{PATIENT_FULL_NAME}."

            self.fixed_reply(
                name,
                "Patient name",
            )

        # Acknowledge availability checks and holds.
        if HOLD_REQUEST.search(text) and not is_question:
            self.fixed_reply(
                "Okay, thank you.",
                "Hold acknowledgment",
            )


        # Reliable office-information conversation.
        if SCENARIO == "office":
            if not self.scenario_started:
                if GREETING.search(text):
                    self.scenario_started = True
                    self.fixed_reply(
                        SCENARIOS["office"][0],
                        "Initial office request",
                    )
                raise StopResponse()

            if self.office_completed:
                self.end_call()

            if self.office_weekend_asked:
                if re.search(
                    r"saturday|sunday|weekends?|monday through friday|"
                    r"weekdays?|not open|closed",
                    text,
                    re.IGNORECASE,
                ):
                    self.office_completed = True
                    self.fixed_reply(
                        "Thank you. That answers my questions.",
                        "Office inquiry completed",
                    )
                raise StopResponse()

            if re.search(
                r"monday|friday|office hours|recovery way|"
                r"austin|our address|more details|anything else",
                text,
                re.IGNORECASE,
            ):
                self.office_weekend_asked = True
                self.fixed_reply(
                    "Are you open on Saturdays or Sundays?",
                    "Weekend availability inquiry",
                )

            raise StopResponse()

        # Other scenarios retain shared identity and call handling,
        # but use the LLM instead of scheduling-specific rules.
        if SCENARIO != "schedule":
            if GREETING.search(text) and not self.scenario_started:
                self.scenario_started = True
                self.fixed_reply(
                    SCENARIOS[SCENARIO][0],
                    f"Initial {SCENARIO} request",
                )

            logger.info(
                "Using LLM for %s scenario",
                SCENARIO,
            )
            return

        # Answer visit-type questions.
        if VISIT_TYPE.search(text) and is_question:
            self.fixed_reply(
                "This is my first visit for my knee.",
                "Visit type",
            )

        # Answer provider preference questions.
        if (
            PROVIDER_PREFERENCE.search(text)
            and is_question
        ):
            self.fixed_reply(
                "Any available provider is fine.",
                "Provider preference",
            )

        # Evaluate appointment offers.
        if (
            BOOKING_OFFER.search(text)
            and not booking_confirmed
        ):

            if appointment:

                if appointment.allowed:
                    self.proposed_appointment = appointment

                    logger.info(
                        "Suitable appointment accepted: %s",
                        appointment.description,
                    )

                    self.fixed_reply(
                        "Yes, that works for me.",
                        "Validated appointment acceptance",
                    )

                else:
                    self.fixed_reply(
                        "I would prefer a weekday afternoon appointment.",
                        "Appointment outside availability",
                    )

            else:
                self.fixed_reply(
                    "Could you confirm the day and time, please?",
                    "Ambiguous appointment offer",
                )

        # Answer general scheduling preferences.
        if (
            TIME_PREFERENCE.search(text)
            and is_question
            and not booking_confirmed
            and not APPOINTMENT_RECALL.search(text)
        ):
            self.fixed_reply(
                "I would prefer a weekday afternoon appointment.",
                "Scheduling preference",
            )

        # Recall the explicitly confirmed appointment.
        if (
            self.confirmed_appointment
            and APPOINTMENT_RECALL.search(text)
            and re.search(
                r"\b(?:appointment|day|time|booking)\b",
                text,
                re.IGNORECASE,
            )
            and is_question
            and not booking_confirmed
        ):
            self.fixed_reply(
                f"{self.confirmed_appointment.description}.",
                "Confirmed appointment recall",
            )

        # Record the receptionist's reported SMS status.
        # This does not prove that the SMS was delivered.
        if SMS_CONFIRMATION.search(text):

            self.sms_confirmed = True

            logger.info(
                "Receptionist reported SMS confirmation"
            )

            if not is_question:
                self.fixed_reply(
                    "Thank you.",
                    "SMS confirmation acknowledgment",
                )

        # Decline additional assistance.
        if ADDITIONAL_HELP.search(text):
            self.fixed_reply(
                "No, that's everything. Thank you.",
                "Additional assistance",
            )

        # Respond to closing pleasantries.
        if PLEASANTRY.search(text) and not is_question:
            self.fixed_reply(
                "Thank you, you too.",
                "Closing pleasantry",
            )

        # Acknowledge booking confirmation.
        if booking_confirmed and not is_question:
            self.fixed_reply(
                "Thank you.",
                "Booking confirmation acknowledgment",
            )

        # Handle initial or repeated greetings.
        if GREETING.search(text):

            if self.confirmed_appointment:
                self.fixed_reply(
                    "I'm already booked for "
                    f"{self.confirmed_appointment.description}.",
                    "Repeated greeting after booking",
                )

            else:
                self.fixed_reply(
                    "Hi, I'd like to schedule an appointment for my knee.",
                    "Initial appointment request",
                )

        # Use the LLM for unmatched conversational turns.
        logger.info(
            "Using LLM for unmatched conversational turn"
        )


@server.rtc_session()
async def patient_session(ctx: JobContext):
    logger.info("Patient scenario: %s", SCENARIO)

    session = AgentSession(
        preemptive_generation=False,

        stt=deepgram.STT(
            model="nova-3",
        ),

        llm=groq.LLM(
            model="qwen/qwen3.8-27b",
            max_completion_tokens=128,
            reasoning_effort="none",
        ),

        tts=deepgram.TTS(
            model="aura-2-andromeda-en",
        ),

        vad=silero.VAD.load(),
    )

    await session.start(
        room=ctx.room,

        agent=PatientAgent(
            job_ctx=ctx,

            instructions=(
                "You are John Smith, a simulated patient "
                "calling to schedule a first visit for a knee issue. "
                "Your date of birth is July 4, 2000. "
                "Do not claim an unverified patient record "
                "or invent identification details. "
                "Any provider is fine. "
                "You are available Monday through Friday "
                "from noon until before 6 PM. "
                "Ask for clarification if an appointment is unclear. "
                "Never accept morning or weekend appointments. "
                "Only consider an appointment booked after "
                "explicit receptionist confirmation. "
                "Accept appointment details by SMS, but never "
                "invent or provide a different phone number. "
                "Stay in the patient role. "
                "Use brief, complete, natural sentences. "
                "Do not repeat information unnecessarily. "
                "Do not respond to recording announcements. "
                "Wait for the receptionist to invite you to speak. "
                "Leave explicit farewells to the call handler."
            ) if SCENARIO == "schedule" else (
                "You are John Smith, a simulated patient calling "
                "a test medical practice. "
                "Your demo date of birth is July 4, 2000. "
                f"Your goal: {SCENARIOS[SCENARIO][1]} "
                "Stay in the patient role. "
                "Use brief, complete, natural sentences. "
                "Ask one question at a time. "
                "Listen carefully to each answer. "
                "Do not invent personal, medical, insurance "
                "or appointment information. "
                "Do not claim that an action succeeded unless "
                "the receptionist explicitly confirms it. "
                "If the receptionist cannot help, ask what "
                "the next step is. "
                "Once your goal is resolved, thank the receptionist "
                "and say you have no further questions. "
                "Wait for the receptionist to invite you to speak. "
                "Leave explicit farewells to the call handler."
            ),
        ),
    )


if __name__ == "__main__":
    cli.run_app(server)
