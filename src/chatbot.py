import os
import re
from pathlib import Path

from dotenv import load_dotenv

from .retrieval import retrieve_answer, has_unsupported_vehicle


# ==================================================
# 1. PROJECT CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = "gemini-3.8-flash"

CSV_PATH = BASE_DIR / "data" / "car_rental_faq.csv"

USE_GEMINI = True

TOP_K = 3
RETRIEVAL_THRESHOLD = 0.60

FALLBACK_REPLY = (
    "Sorry, I couldn't find an answer to your question. "
    "Please contact our car rental support team for assistance."
)

UNSUPPORTED_VEHICLE_REPLY = (
    "Sorry, I only have information about renting cars. "
    "I cannot assist with other vehicles such as motorcycles, "
    "bicycles, boats or aircraft."
)

HISTORY_MESSAGES = 6


# ==================================================
# 2. PERSONAL DATA MASKING
# ==================================================

def mask_personal_data(text):
    """Mask IC numbers and phone numbers."""

    text = re.sub(
        r"\b\d{6}-?\d{2}-?\d{4}\b",
        "[IC number removed]",
        text
    )

    text = re.sub(
        r"(\+?6?0)[\s-]?\d{1,2}[\s-]?\d{3,4}[\s-]?\d{4}\b",
        "[phone number removed]",
        text
    )

    return text


# ==================================================
# 3. CONVERSATION HISTORY
# ==================================================

def clean_history(history):
    """Keep only valid recent user and assistant messages."""

    if not history:
        return []

    cleaned = []

    for message in history:

        if not isinstance(message, dict):
            continue

        role = message.get("role")
        content = message.get("content")

        if (
            role in ("user", "assistant")
            and isinstance(content, str)
            and content.strip()
        ):

            cleaned.append({
                "role": role,
                "content": mask_personal_data(content.strip())[:600]
            })

    return cleaned[-HISTORY_MESSAGES:]


def get_previous_user_message(history):
    """Find the most recent user message."""

    if not history:
        return None

    for message in reversed(history):

        if message.get("role") == "user":
            return message.get("content")

    return None


def build_contextual_question(question, history=None):
    """
    Improve short follow-up questions using conversation history.
    """

    question = question.strip()

    if not history:
        return question

    previous_question = get_previous_user_message(history)

    if not previous_question:
        return question

    reference_words = {
        "it", "that", "this", "they", "them",
        "those", "these", "its", "their",
        "itu", "ini", "tu"
    }

    normalized_question = question.lower()

    words = set(
        re.findall(r"\b\w+\b", normalized_question)
    )

    if words.intersection(reference_words):

        return (
            question + " " + previous_question
        )

    return question


# ==================================================
# 4. EMOTION DETECTION
# ==================================================

def detect_emotion(question):

    message = question.lower()

    emotion_keywords = {

        "frustrated": [
            "annoyed",
            "frustrated",
            "angry",
            "ridiculous",
            "taking so long",
            "why is this not working",
            "fed up",
            "useless"
        ],

        "confused": [
            "confused",
            "don't understand",
            "do not understand",
            "not sure",
            "how do i",
            "i don't know",
            "can you explain",
            "tak faham",
            "keliru"
        ],

        "worried": [
            "worried",
            "scared",
            "afraid",
            "concerned",
            "anxious",
            "risau",
            "takut"
        ],

        "happy": [
            "thank you",
            "thanks",
            "great",
            "awesome",
            "excellent",
            "happy",
            "terima kasih",
            "bagus",
            "terbaik"
        ],

        "sad": [
            "sad",
            "so sad",
            "feeling sad",
            "i feel sad",
            "i am sad",
            "i'm sad",
            "unhappy",
            "feeling down",
            "sedih"
        ]
    }

    for emotion, keywords in emotion_keywords.items():

        if any(keyword in message for keyword in keywords):
            return emotion

    return "neutral"


# ==================================================
# 5. LANGUAGE DETECTION
# ==================================================

def detect_language(question):

    message = question.lower()

    malay_words = [
        "saya", "awak", "anda", "kereta",
        "sewa", "boleh", "tak", "tidak",
        "nak", "mau", "macam", "mana",
        "kat", "dekat", "di mana", "berapa",
        "harga", "bayar", "batal", "ambil",
        "tempah", "terima kasih", "kenapa",
        "bagaimana", "sudah", "belum",
        "ni", "tu", "tak faham", "risau",
        "sedih", "assalamualaikum", "salam",
        "selamat pagi", "selamat petang",
        "selamat malam", "seminggu"
    ]

    english_words = [
        "car", "cars", "booking", "book",
        "pickup", "collect", "cancel",
        "payment", "price", "rental",
        "available", "where", "how",
        "what", "please", "thank you",
        "sad", "hello", "morning",
        "afternoon", "evening", "week",
        "weekly", "days"
    ]

    has_malay = any(
        re.search(
            r"\b" + re.escape(word) + r"\b",
            message
        )
        for word in malay_words
    )

    has_english = any(
        re.search(
            r"\b" + re.escape(word) + r"\b",
            message
        )
        for word in english_words
    )

    if has_malay and has_english:
        return "manglish"

    if has_malay:
        return "malay"

    return "english"


# ==================================================
# 6. GREETING DETECTION
# ==================================================

def detect_greeting(question):

    message = question.lower().strip()

    message = re.sub(r"[!.?,]+$", "", message)

    greetings = [
        "hi",
        "hello",
        "hey",
        "hai",
        "helo",
        "hi there",
        "hello there",
        "good morning",
        "good afternoon",
        "good evening",
        "assalamualaikum",
        "salam",
        "selamat pagi",
        "selamat petang",
        "selamat malam"
    ]

    return message in greetings


def get_greeting_response(language):

    greetings = {

        "english": (
            "Hello! Welcome to RentGPT. "
            "How can I help you today?"
        ),

        "malay": (
            "Hai! Selamat datang ke RentGPT. "
            "Apa yang boleh saya bantu hari ini?"
        ),

        "manglish": (
            "Hi! Welcome to RentGPT. "
            "Nak saya bantu apa hari ini?"
        )
    }

    return greetings.get(
        language,
        greetings["english"]
    )


# ==================================================
# 7. SADNESS RESPONSE
# ==================================================

def get_sad_response(language):

    responses = {

        "english": (
            "It's okay, don't be sad. "
            "I'm here to help you. ❤️"
        ),

        "malay": (
            "Tak apa, jangan sedih. "
            "Saya sedia membantu anda. ❤️"
        ),

        "manglish": (
            "It's okay, jangan sedih. "
            "I'm here to help you. ❤️"
        )
    }

    return responses.get(
        language,
        responses["english"]
    )


# ==================================================
# 8. LANGUAGE-MATCHED ANSWERS
# ==================================================

def translate_answer(answer, language):

    translations = {

        "We offer compact cars, sedans and SUVs.": {
            "malay": "Kami menawarkan kereta kompak, sedan dan SUV.",
            "manglish": "Kami offer kereta compact, sedan dan SUV."
        },

        "You can book a car through our online car rental system.": {
            "malay": (
                "Anda boleh menempah kereta melalui "
                "sistem sewaan kereta dalam talian kami."
            ),
            "manglish": (
                "Anda boleh book kereta melalui "
                "online car rental system kami."
            )
        },

        "Payment methods are displayed during checkout.": {
            "malay": (
                "Kaedah pembayaran akan dipaparkan "
                "semasa proses pembayaran."
            ),
            "manglish": (
                "Payment methods akan dipaparkan masa checkout."
            )
        },

        "Yes, you can request cancellation according to our cancellation policy.": {
            "malay": (
                "Ya, anda boleh memohon pembatalan "
                "mengikut polisi pembatalan kami."
            ),
            "manglish": (
                "Yes, anda boleh request cancellation "
                "mengikut cancellation policy kami."
            )
        },

        "Yes, customers can rent vehicles on a daily basis.": {
            "malay": (
                "Ya, pelanggan boleh menyewa "
                "kenderaan secara harian."
            ),
            "manglish": (
                "Yes, customer boleh rent kereta secara daily."
            )
        },

        "You can collect your rental car at the selected pickup location.": {
            "malay": (
                "Anda boleh mengambil kereta sewa anda "
                "di lokasi pengambilan yang telah dipilih."
            ),
            "manglish": (
                "You boleh collect kereta sewa anda "
                "dekat selected pickup location."
            )
        }
    }

    if language == "english":
        return answer

    return translations.get(answer, {}).get(language, answer)


# ==================================================
# 9. EMOTION-AWARE RESPONSE
# ==================================================

def add_emotion_tone(answer, emotion, language="english"):

    response_prefixes = {

        "english": {
            "happy": "Glad to help! ",
            "confused": "No worries! Let me explain. ",
            "frustrated": "I'm sorry for the frustration. ",
            "worried": "No worries. I'll help you with that. ",
            "sad": "It's okay, don't be sad. ",
            "neutral": ""
        },

        "malay": {
            "happy": "Gembira dapat membantu anda! ",
            "confused": "Jangan risau! Biar saya terangkan. ",
            "frustrated": "Maaf atas kesulitan yang anda alami. ",
            "worried": "Jangan risau. Saya akan cuba membantu anda. ",
            "sad": "Tak apa, jangan sedih. ",
            "neutral": ""
        },

        "manglish": {
            "happy": "Glad dapat membantu! ",
            "confused": "No worries! Saya explain ya. ",
            "frustrated": "Sorry atas kesulitan ini. ",
            "worried": "Don't worry, saya akan cuba bantu. ",
            "sad": "It's okay, jangan sedih. ",
            "neutral": ""
        }
    }

    prefixes = response_prefixes.get(
        language,
        response_prefixes["english"]
    )

    prefix = prefixes.get(emotion, "")

    return prefix + answer


# ==================================================
# 10. UNSUPPORTED VEHICLE DETECTION
# ==================================================

def is_unsupported_vehicle(question):

    try:
        return has_unsupported_vehicle(question)

    except Exception:
        return False


# ==================================================
# 11. GEMINI API
# ==================================================

def ask_gemini(question, results, history=None, language="english"):

    if not GEMINI_API_KEY:
        raise ValueError("Gemini API key is missing.")

    from google import genai

    client = genai.Client(
        api_key=GEMINI_API_KEY
    )

    faq_context = ""

    if results:

        for item in results:

            faq_context += (
                "\nFAQ Question: "
                + item.get("question", "")
                + "\nFAQ Answer: "
                + item.get("answer", "")
                + "\n"
            )

    conversation_context = ""

    if history:

        for message in history:

            role = message.get("role", "")

            content = message.get("content", "")

            if role in ("user", "assistant"):

                conversation_context += (
                    role.capitalize()
                    + ": "
                    + content
                    + "\n"
                )

    language_instructions = {

        "english": "Respond in English.",

        "malay": "Respond in Bahasa Melayu.",

        "manglish": (
            "Respond naturally in Manglish, "
            "mixing Bahasa Melayu and English."
        )
    }

    prompt = f"""
You are RentGPT, a helpful car rental chatbot.

RULES:
1. Answer using the provided car rental FAQ information.
2. Do not invent car rental policies, prices, fees or conditions.
3. If the FAQ does not contain the answer, say you do not have
   enough information and recommend contacting the support team.
4. Keep your answers clear, friendly and concise.
5. Follow the user's language.
6. Use the conversation history to understand follow-up questions.
7. Do not repeat the entire FAQ unnecessarily.

LANGUAGE:
{language_instructions.get(language, "Respond in English.")}

CONVERSATION HISTORY:
{conversation_context}

FAQ INFORMATION:
{faq_context}

CURRENT QUESTION:
{question}

YOUR ANSWER:
"""

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config={
            "temperature": 0.2,
            "max_output_tokens": 2048
        }
    )

    answer = getattr(response, "text", None)

    if answer and answer.strip():

        return answer.strip()

    return None


# ==================================================
# 12. MAIN CHATBOT FUNCTION
# ==================================================

def get_answer(question, history=None, csv_path=None):

    if not question or not question.strip():

        return {
            "answer": "Please enter a question.",
            "source": None
        }

    question = mask_personal_data(
        question.strip()
    )

    history = clean_history(history)

    # Detect emotion and language.
    emotion = detect_emotion(question)

    language = detect_language(question)

    print("Detected emotion:", emotion)

    print("Detected language:", language)

    # Handle greetings.
    if detect_greeting(question):

        return {
            "answer": get_greeting_response(language),
            "source": None
        }

    # Handle unsupported vehicles.
    if is_unsupported_vehicle(question):

        return {
            "answer": UNSUPPORTED_VEHICLE_REPLY,
            "source": None
        }

    # Handle standalone sadness.
    if emotion == "sad":

        rental_words = [
            "car", "cars", "kereta",
            "rental", "sewa", "booking",
            "book", "pickup", "collect",
            "cancel", "payment", "price",
            "available", "tempah", "bayar"
        ]

        has_rental_question = any(
            re.search(
                r"\b" + re.escape(word) + r"\b",
                question.lower()
            )
            for word in rental_words
        )

        if not has_rental_question:

            return {
                "answer": get_sad_response(language),
                "source": None
            }

    dataset = (
        Path(csv_path)
        if csv_path
        else CSV_PATH
    )

    if not dataset.exists():

        return {
            "answer": FALLBACK_REPLY,
            "source": None
        }

    # Build contextual question.
    contextual_question = build_contextual_question(
        question,
        history
    )

    print("Searching FAQ dataset...")

    # Retrieve relevant FAQ information.
    results = retrieve_answer(
        contextual_question,
        dataset,
        top_k=TOP_K,
        threshold=RETRIEVAL_THRESHOLD
    )

    if not results:

        print("No relevant FAQ found.")

        if emotion == "sad":

            answer = get_sad_response(language)

        else:

            answer = add_emotion_tone(
                FALLBACK_REPLY,
                emotion,
                language
            )

        return {
            "answer": answer,
            "source": None
        }

    print("FAQ retrieved successfully.")

    fallback_answer = results[0]["answer"]

    matched_question = results[0].get("question")

    # ==================================================
    # CSV-FIRST MODE
    # ==================================================

    if not USE_GEMINI:

        print("CSV-first mode enabled.")

        translated_answer = translate_answer(
            fallback_answer,
            language
        )

        final_answer = add_emotion_tone(
            translated_answer,
            emotion,
            language
        )

        return {
            "answer": final_answer,
            "source": matched_question
        }

    # ==================================================
    # GEMINI MODE
    # ==================================================

    if not GEMINI_API_KEY:

        print("Gemini API key not found.")

        translated_answer = translate_answer(
            fallback_answer,
            language
        )

        final_answer = add_emotion_tone(
            translated_answer,
            emotion,
            language
        )

        return {
            "answer": final_answer,
            "source": matched_question
        }

    try:

        print("Connecting to Gemini API...")

        answer = ask_gemini(
            contextual_question,
            results,
            history,
            language
        )

        if answer:

            print("Gemini response received.")

            final_answer = add_emotion_tone(
                answer,
                emotion,
                language
            )

            return {
                "answer": final_answer,
                "source": matched_question
            }

        print("Gemini returned an empty response.")

    except Exception as error:

        print("Gemini API error:", error)

        print("Using FAQ fallback.")

    # ==================================================
    # FALLBACK
    # ==================================================

    translated_answer = translate_answer(
        fallback_answer,
        language
    )

    final_answer = add_emotion_tone(
        translated_answer,
        emotion,
        language
    )

    return {
        "answer": final_answer,
        "source": matched_question
    }