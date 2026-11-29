import os
import re
from pathlib import Path

from dotenv import load_dotenv

from .retrieval import has_unsupported_vehicle, load_qa_rows, normalize_question, retrieve_answer
from .prompts import (
    BOOKING_ACTION_MESSAGE,
    EMERGENCY_MESSAGE,
    LEGAL_NOTE,
    GREETING_MESSAGE,
    NO_MATCH_MESSAGE,
    build_prompt,
)


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = "gemini-3.1-flash-lite"

# Our custom dataset (48 Q&A pairs).
CSV_PATH = BASE_DIR / "data" / "car_rental_faq.csv"

FALLBACK_REPLY = (
    "Sorry, I couldn't find an answer to your question. "
    "Please contact our car rental support team for assistance."
)

# Gemini is used whenever an API key is set in .env.
# If there is no key, or the API call fails (for example the free-tier
# limit is reached), the chatbot answers directly from the dataset instead.
USE_GEMINI = True

GENERATION_CONFIG = {
    "temperature": 0.2,         # low, for consistent and factual answers
    "max_output_tokens": 2048,  # answers are short; this also leaves room for thinking
    "thinking_level": "low",    # simple FAQ answers do not need deep reasoning; faster
}

# Retrieval settings
TOP_K = 3                 # entries marked as "most relevant" in the prompt
CANDIDATE_THRESHOLD = 0.10  # low: these entries are only hints for Gemini
ANSWER_THRESHOLD = 0.35     # without Gemini, only answer when the match is this close

# How many earlier messages are sent to Gemini for follow-up questions
HISTORY_MESSAGES = 6

GREETINGS = {
    "hi", "hello", "hey", "hai", "helo", "hello there", "hi there",
    "good morning", "good afternoon", "good evening",
    "assalamualaikum", "salam", "selamat pagi", "selamat petang",
}

EMERGENCY_WORDS = {
    "accident", "crash", "crashed", "bleeding", "injured", "injury",
    "hurt", "kemalangan", "cedera", "berdarah", "langgar",
}

# Words that point back to the previous message ("Is there an extra charge for that?")
REFERENCE_WORDS = {"that", "it", "this", "those", "these", "them", "itu", "ini", "tu"}

LEGAL_WORDS = {"sue", "lawsuit", "lawyer", "court", "legal", "saman mahkamah", "peguam"}

# Requests asking the bot itself to act on a booking, e.g. "Please book a Myvi for me",
# "Can you check my booking?" (prompt rule 10). Questions about HOW to book or cancel
# ("How do I cancel my booking?", "I want to cancel my reservation") are not matched.
BOOKING_ACTION_PATTERN = re.compile(
    r"\b(book|reserve|cancel|change|extend|check|confirm)\b.*\bfor me\b"
    r"|\b(can|could|would|will) you\b.*\b(book|reserve|cancel|change|extend|check|confirm)\b"
)

UNSUPPORTED_VEHICLE_REPLY = (
    "Sorry, I only have information about renting cars, so I can't help with "
    "other vehicles such as motorcycles, bicycles or boats. Please check with a "
    "rental company that offers them."
)

# --------------------------------------------------
# 2. HELPERS
# --------------------------------------------------

def mask_personal_data(text):
    """Hide IC numbers and phone numbers before they are searched or sent to the API (rule 9)."""

    text = re.sub(r"\b\d{6}-?\d{2}-?\d{4}\b", "[IC number removed]", text)
    text = re.sub(r"(\+?6?0)[\s-]?\d{1,2}[\s-]?\d{3,4}[\s-]?\d{4}\b", "[phone number removed]", text)
    return text


def is_greeting(question):
    return normalize_question(question) in GREETINGS


def is_legal_question(question):
    text = " " + normalize_question(question) + " "
    return any(" " + word + " " in text for word in LEGAL_WORDS)


def is_booking_action(question):
    return bool(BOOKING_ACTION_PATTERN.search(normalize_question(question)))


def is_emergency(question):
    words = set(normalize_question(question).split())
    return bool(words & EMERGENCY_WORDS)


def clean_history(history):
    """Keep only the last user/assistant messages, without personal data."""

    if not history:
        return []

    cleaned = []
    for message in history:
        role = message.get("role")
        content = message.get("content")
        if role in ("user", "assistant") and isinstance(content, str) and content.strip():
            cleaned.append({
                "role": role,
                "content": mask_personal_data(content.strip())[:600],
            })

    return cleaned[-HISTORY_MESSAGES:]


def last_user_message(history):
    for message in reversed(history):
        if message["role"] == "user":
            return message["content"]
    return None


def find_entries(question, history, dataset):
    """
    Search the dataset. For short follow-ups such as "Is there an extra
    charge for that?", the question alone has few useful words, so we
    also search with the previous user message and keep the better match.
    This is only done when the question refers back with a word like
    "that" or "it", so a new topic is not mixed up with the old one.
    """

    results = retrieve_answer(
        question, dataset, top_k=TOP_K, threshold=CANDIDATE_THRESHOLD
    )

    top_score = results[0]["score"] if results else 0.0
    previous = last_user_message(history)

    words = set(normalize_question(question).split())

    if previous and top_score < ANSWER_THRESHOLD and words & REFERENCE_WORDS:
        # The new question is repeated so it counts more than the earlier message.
        combined = retrieve_answer(
            question + " " + question + " " + previous,
            dataset, top_k=TOP_K, threshold=CANDIDATE_THRESHOLD
        )
        if combined and combined[0]["score"] > top_score:
            results = combined

    return results


def extract_response_text(step):

    if hasattr(step, "model_dump"):
        step = step.model_dump()

    if isinstance(step, str):
        return step.strip()

    if isinstance(step, dict):

        if isinstance(step.get("text"), str):
            return step["text"].strip()

        for value in step.values():
            result = extract_response_text(value)

            if result:
                return result

    elif isinstance(step, list):

        for item in step:
            result = extract_response_text(item)

            if result:
                return result

    return None


# --------------------------------------------------
# 3. GEMINI
# --------------------------------------------------

_client = None


def get_client():
    """Create the Gemini client once. Imported here so the app still runs without google-genai."""

    global _client

    if _client is None:
        from google import genai
        from google.genai import types
        _client = genai.Client(
            api_key=GEMINI_API_KEY,
            http_options=types.HttpOptions(timeout=30000),  # stop waiting after 30 seconds
            )

    return _client


def ask_gemini(prompt):

    interaction = get_client().interactions.create(
        model=GEMINI_MODEL,
        input=prompt,
        generation_config=GENERATION_CONFIG,
    )

    answer = getattr(interaction, "output_text", None)

    if not answer and getattr(interaction, "steps", None):
        answer = extract_response_text(interaction.steps[-1])

    return answer.strip() if isinstance(answer, str) else None


# --------------------------------------------------
# 4. ANSWER WITHOUT GEMINI (dataset only)
# --------------------------------------------------

def answer_from_dataset(question, results, dataset):

    if has_unsupported_vehicle(question):
        return {"answer": UNSUPPORTED_VEHICLE_REPLY, "source": None}

    if is_booking_action(question):
        return {"answer": BOOKING_ACTION_MESSAGE, "source": None}

    emergency = is_emergency(question)

    if emergency:
        # e.g. "I just crashed the car and my friend is bleeding!" -> use the accident entry
        results = retrieve_answer(
            question + " accident", dataset, top_k=1, threshold=ANSWER_THRESHOLD
        )

    if results and results[0]["score"] >= ANSWER_THRESHOLD:
        answer = results[0]["answer"]
        if emergency and "999" not in answer:
            answer = EMERGENCY_MESSAGE + " " + answer
        if is_legal_question(question):
            answer = LEGAL_NOTE + " " + answer
        return {"answer": answer, "source": results[0]["question"]}

    if emergency:
        return {"answer": EMERGENCY_MESSAGE + " " + NO_MATCH_MESSAGE, "source": None}

    return {"answer": NO_MATCH_MESSAGE, "source": None}

   
# --------------------------------------------------
# 4. ANSWER WITHOUT GEMINI (dataset only)
# --------------------------------------------------

def answer_from_dataset(question, results, dataset):

    if has_unsupported_vehicle(question):
        return {"answer": UNSUPPORTED_VEHICLE_REPLY, "source": None}

    if is_booking_action(question):
        return {"answer": BOOKING_ACTION_MESSAGE, "source": None}

    emergency = is_emergency(question)

    if emergency:
        # e.g. "I just crashed the car and my friend is bleeding!" -> use the accident entry
        results = retrieve_answer(
            question + " accident", dataset, top_k=1, threshold=ANSWER_THRESHOLD
        )

    if results and results[0]["score"] >= ANSWER_THRESHOLD:
        answer = results[0]["answer"]
        if emergency and "999" not in answer:
            answer = EMERGENCY_MESSAGE + " " + answer
        if is_legal_question(question):
            answer = LEGAL_NOTE + " " + answer
        return {"answer": answer, "source": results[0]["question"]}

    if emergency:
        return {"answer": EMERGENCY_MESSAGE + " " + NO_MATCH_MESSAGE, "source": None}

    return {"answer": NO_MATCH_MESSAGE, "source": None}


# --------------------------------------------------
# 5. CHATBOT FUNCTION
# --------------------------------------------------

def get_answer(question, history=None, csv_path=None):
    """
    Answer a customer question.
    Returns a dict: {"answer": text, "source": matched dataset question or None}.
    """

    if not question or not question.strip():
        return {"answer": "Please enter a question.", "source": None}

    question = mask_personal_data(question.strip())
    history = clean_history(history)

    if is_greeting(question):
        return {"answer": GREETING_MESSAGE, "source": None}

    dataset = Path(csv_path) if csv_path else CSV_PATH

    if not dataset.exists():
        return {"answer": FALLBACK_REPLY, "source": None}

    knowledge_base = load_qa_rows(dataset)
    results = find_entries(question, history, dataset)

    if USE_GEMINI and GEMINI_API_KEY:

        try:
            prompt = build_prompt(
                question,
                results,
                history=history,
                knowledge_base=knowledge_base,
            )

            print("Calling Gemini API...")
            reply = ask_gemini(prompt)

            if reply:
                print("Gemini response received.")
                return {"answer": reply, "source": None}

            print("Gemini returned an empty response. Using the dataset instead.")

        except Exception as error:
            print("Gemini API error:", error)
            print("Using the dataset instead.")

    return answer_from_dataset(question, results, dataset)