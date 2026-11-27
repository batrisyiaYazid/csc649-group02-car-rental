
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from google import genai

from .retrieval import retrieve_answer
from .prompts import build_prompt


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = "models/gemini-3.8-flash"

CSV_PATH = BASE_DIR / "data" / "car_rental_faq.csv"

FALLBACK_REPLY = (
    "Sorry, I couldn't find an answer to your question. "
    "Please contact our car rental support team for assistance."
)

<<<<<<< HEAD
# Keep False for CSV-first mode.
=======
# Keep False for CSV-first responses.
>>>>>>> 8-integrate-ai-modelapi
USE_GEMINI = False


# --------------------------------------------------
# 2. CONVERSATION MEMORY
# --------------------------------------------------

def build_contextual_question(question, history=None):
    """Use previous messages to understand follow-up questions."""

    if not history:
        return question

    previous_user_question = None

    for message in reversed(history):

        if message.get("role") == "user":
            previous_user_question = message.get("content", "")
            break

    if not previous_user_question:
        return question

    previous = previous_user_question.lower()
    current = question.lower().strip()

    car_words = [
        "car", "cars", "kereta", "rental",
        "rent", "vehicle", "sewa"
    ]

    if any(word in previous for word in car_words):

        replacements = {
            r"\bit\b": "the rental car",
            r"\bthat\b": "the rental car",
            r"\bthis\b": "the rental car",
            r"\bthe car\b": "the rental car"
        }

        for pattern, replacement in replacements.items():
            current = re.sub(pattern, replacement, current)

    return current


# --------------------------------------------------
# 3. EMOTION DETECTION
# --------------------------------------------------

def detect_emotion(question):

    message = question.lower()

    emotions = {
        "sad": [
            "sad", "so sad", "feeling down",
            "unhappy", "i feel sad", "i am sad",
            "i'm sad", "sedih"
        ],

        "frustrated": [
            "angry", "annoyed", "frustrated",
            "fed up", "useless", "taking so long"
        ],

        "confused": [
            "confused", "don't understand",
            "do not understand", "tak faham",
            "keliru", "not sure", "can you explain"
        ],

        "worried": [
            "worried", "scared", "afraid",
            "anxious", "risau", "takut"
        ],

        "happy": [
            "thank you", "thanks", "great",
            "awesome", "excellent", "happy",
            "terima kasih", "bagus", "terbaik"
        ]
    }

    for emotion, keywords in emotions.items():

        if any(keyword in message for keyword in keywords):
            return emotion

    return "neutral"


# --------------------------------------------------
# 4. LANGUAGE DETECTION
# --------------------------------------------------

def detect_language(question):

    message = question.lower()

    malay_words = [
        "saya", "awak", "anda", "kereta",
        "sewa", "boleh", "tak", "tidak",
        "nak", "mau", "macam", "mana",
        "kat", "dekat", "berapa", "harga",
        "bayar", "batal", "ambil", "tempah",
        "terima kasih", "kenapa", "bagaimana",
        "sudah", "belum", "sedih", "risau",
        "assalamualaikum", "salam", "selamat",
        "faham", "keliru"
    ]

    english_words = [
        "car", "cars", "booking", "book",
        "pickup", "collect", "cancel",
        "payment", "price", "rental",
        "available", "where", "how",
        "what", "please", "thank", "hello",
        "sad", "understand"
    ]

    has_malay = any(
        re.search(r"\b" + re.escape(word) + r"\b", message)
        for word in malay_words
    )

    has_english = any(
        re.search(r"\b" + re.escape(word) + r"\b", message)
        for word in english_words
    )

    if has_malay and has_english:
        return "manglish"

    if has_malay:
        return "malay"

    return "english"


# --------------------------------------------------
# 5. GREETING DETECTION
# --------------------------------------------------

def detect_greeting(question):

    message = question.lower().strip()
    message = re.sub(r"[!.?,]+$", "", message)

    greetings = [
        "hi", "hello", "hey",
        "hi there", "hello there",
        "good morning", "good afternoon",
        "good evening", "assalamualaikum",
        "salam", "selamat pagi",
        "selamat petang", "selamat malam"
    ]

    return message in greetings


def get_greeting_response(language):

    responses = {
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

    return responses.get(language, responses["english"])


# --------------------------------------------------
# 6. SADNESS RESPONSE
# --------------------------------------------------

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

    return responses.get(language, responses["english"])


# --------------------------------------------------
# 7. EMOTION RESPONSE PREFIX
# --------------------------------------------------

def add_emotion_tone(answer, emotion, language):

    prefixes = {

        "english": {
            "happy": "Glad to help! ",
            "confused": "No worries! Let me explain. ",
            "frustrated": "I'm sorry for the frustration. ",
            "worried": "Don't worry. I'll help you with that. ",
            "sad": "It's okay. I'm here to help. "
        },

        "malay": {
            "happy": "Gembira dapat membantu! ",
            "confused": "Jangan risau! Biar saya terangkan. ",
            "frustrated": "Maaf atas kesulitan ini. ",
            "worried": "Jangan risau. Saya akan cuba membantu. ",
            "sad": "Tak apa. Saya sedia membantu. "
        },

        "manglish": {
            "happy": "Glad dapat membantu! ",
            "confused": "No worries! Saya explain ya. ",
            "frustrated": "Sorry atas kesulitan ini. ",
            "worried": "Don't worry, saya cuba bantu. ",
            "sad": "It's okay. Saya sedia membantu. "
        }
    }

    prefix = prefixes.get(language, prefixes["english"]).get(
        emotion, ""
    )

    return prefix + answer


# --------------------------------------------------
# 8. GEMINI RESPONSE EXTRACTION
# --------------------------------------------------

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
<<<<<<< HEAD
# 9. MAIN CHATBOT FUNCTION
=======
# 3. CONVERSATION MEMORY
# --------------------------------------------------

def build_contextual_question(question, history=None):
    """
    Rewrite follow-up questions using previous conversation.
    """

    if not history:
        return question

    previous_question = None

    for message in reversed(history):

        if message.get("role") == "user":
            previous_question = message.get("content", "").strip()
            break

    if not previous_question:
        return question

    current = question.lower().strip()
    previous = previous_question.lower()

    car_context_words = [
        "car",
        "cars",
        "kereta",
        "rental",
        "sewa",
        "vehicle",
        "vehicles"
    ]

    has_car_context = any(
        re.search(r"\b" + re.escape(word) + r"\b", previous)
        for word in car_context_words
    )

    if has_car_context:

        replacements = {
            r"\bit\b": "the car",
            r"\bthat\b": "the car",
            r"\bthis\b": "the car",
            r"\bthe one\b": "the car",
            r"\bkereta tu\b": "kereta",
            r"\bkereta ni\b": "kereta",
            r"\byang tu\b": "kereta",
            r"\byang ni\b": "kereta"
        }

        contextual_question = current

        for pattern, replacement in replacements.items():

            contextual_question = re.sub(
                pattern,
                replacement,
                contextual_question
            )

        if contextual_question != current:

            print("Previous conversation detected.")
            print("Previous question:", previous_question)
            print("Contextual question:", contextual_question)

            return contextual_question

    return question


# --------------------------------------------------
# 4. EMOTION DETECTION
# --------------------------------------------------

def detect_emotion(question):
    """
    Detect possible emotions from user messages.
    """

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


# --------------------------------------------------
# 5. LANGUAGE DETECTION
# --------------------------------------------------

def detect_language(question):
    """
    Detect English, Bahasa Melayu or Manglish.
    """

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
        "sedih", "assalamualaikum",
        "salam", "selamat pagi",
        "selamat petang", "selamat malam"
    ]

    english_words = [
        "car", "cars", "booking", "book",
        "pickup", "collect", "cancel",
        "payment", "price", "rental",
        "available", "where", "how",
        "what", "please", "thank you",
        "sad", "hello", "morning",
        "afternoon", "evening"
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


# --------------------------------------------------
# 6. GREETING DETECTION
# --------------------------------------------------

def detect_greeting(question):
    """
    Detect greetings without searching the FAQ dataset.
    """

    message = question.lower().strip()

    message = re.sub(r"[!.?,]+$", "", message)

    greetings = [
        "hi",
        "hello",
        "hey",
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


# --------------------------------------------------
# 7. GREETING RESPONSES
# --------------------------------------------------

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

    return greetings.get(language, greetings["english"])


# --------------------------------------------------
# 8. SADNESS RESPONSE
# --------------------------------------------------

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

    return responses.get(language, responses["english"])


# --------------------------------------------------
# 9. LANGUAGE-MATCHED ANSWERS
# --------------------------------------------------

def translate_answer(answer, language):
    """
    Translate existing FAQ answers without changing
    their original meaning.
    """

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


# --------------------------------------------------
# 10. EMOTION-AWARE RESPONSE
# --------------------------------------------------

def add_emotion_tone(answer, emotion, language="english"):
    """
    Adjust response tone based on emotion and language.
    """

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

    prefix = response_prefixes.get(
        language,
        response_prefixes["english"]
    ).get(emotion, "")

    return prefix + answer


# --------------------------------------------------
# 11. MAIN CHATBOT FUNCTION
>>>>>>> 8-integrate-ai-modelapi
# --------------------------------------------------

def get_answer(question, history=None, csv_path=None):

    if not question or not question.strip():
        return "Please enter a question."

    dataset = Path(csv_path) if csv_path else CSV_PATH

<<<<<<< HEAD
=======
    # Detect emotion and language.
>>>>>>> 8-integrate-ai-modelapi
    emotion = detect_emotion(question)
    language = detect_language(question)

    print("Detected emotion:", emotion)
    print("Detected language:", language)

<<<<<<< HEAD
    # Handle greetings.
=======
    # Handle greetings directly.
>>>>>>> 8-integrate-ai-modelapi
    if detect_greeting(question):

        print("Greeting detected.")

        return get_greeting_response(language)

<<<<<<< HEAD
    # Handle standalone sadness.
    rental_words = [
        "car", "rental", "rent", "booking",
        "book", "pickup", "collect", "cancel",
        "payment", "price", "kereta", "sewa",
        "tempah", "bayar", "deposit"
    ]

    has_rental_question = any(
        re.search(r"\b" + re.escape(word) + r"\b", question.lower())
        for word in rental_words
    )

    if emotion == "sad" and not has_rental_question:

        print("Sadness detected.")

        return get_sad_response(language)
=======
    # Handle standalone sadness directly.
    if emotion == "sad":

        print("Sadness detected.")

        # If the user only expresses sadness, respond empathetically.
        # If they also ask a rental question, continue to FAQ retrieval.
        contextual_question = question.lower()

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
                contextual_question
            )
            for word in rental_words
        )

        if not has_rental_question:
            return get_sad_response(language)
>>>>>>> 8-integrate-ai-modelapi

    if not dataset.exists():
        return FALLBACK_REPLY

    try:

<<<<<<< HEAD
        # Build contextual question.
=======
        # Build contextual question using conversation memory.
>>>>>>> 8-integrate-ai-modelapi
        contextual_question = build_contextual_question(
            question.strip(),
            history
        )

<<<<<<< HEAD
=======
        # Search CSV dataset.
>>>>>>> 8-integrate-ai-modelapi
        print("Searching CSV dataset...")

        results = retrieve_answer(
            contextual_question,
            dataset,
            top_k=3,
            threshold=0.35
        )

        if not results:

            print("No relevant information found.")

            if emotion == "sad":
                return get_sad_response(language)

            return add_emotion_tone(
                FALLBACK_REPLY,
                emotion,
                language
            )

        print("CSV information retrieved successfully.")

<<<<<<< HEAD
        fallback_answer = results[0]["answer"]

        # CSV-first mode.
=======
        # Get the best matching CSV answer.
        fallback_answer = results[0]["answer"]

        # CSV-FIRST MODE.
>>>>>>> 8-integrate-ai-modelapi
        if not USE_GEMINI:

            print("CSV-first mode enabled.")
            print("Returning CSV answer directly.")

<<<<<<< HEAD
            return add_emotion_tone(
                fallback_answer,
                emotion,
                language
            )

        # Gemini fallback.
=======
            translated_answer = translate_answer(
                fallback_answer,
                language
            )

            return add_emotion_tone(
                translated_answer,
                emotion,
                language
            )

        # Check Gemini API key.
>>>>>>> 8-integrate-ai-modelapi
        if not GEMINI_API_KEY:

            print("Gemini API key not found.")
            print("Using CSV answer instead.")

<<<<<<< HEAD
            return add_emotion_tone(
                fallback_answer,
                emotion,
                language
            )

=======
            translated_answer = translate_answer(
                fallback_answer,
                language
            )

            return add_emotion_tone(
                translated_answer,
                emotion,
                language
            )

        # Build Gemini prompt.
>>>>>>> 8-integrate-ai-modelapi
        prompt = build_prompt(
            contextual_question,
            results
        )

        language_instructions = {
            "english": "Respond in English.",
            "malay": "Respond in Bahasa Melayu.",
            "manglish": (
                "Respond naturally in Manglish, "
                "mixing Bahasa Melayu and English."
            )
        }
<<<<<<< HEAD
=======

        prompt += (
            "\n\nLanguage instruction: "
            + language_instructions[language]
        )

        # Connect to Gemini.
        print("Connecting to Gemini API...")
>>>>>>> 8-integrate-ai-modelapi

        prompt += (
            "\n\nLanguage instruction: "
            + language_instructions[language]
        )

        print("Connecting to Gemini API...")

        client = genai.Client(api_key=GEMINI_API_KEY)

        interaction = client.interactions.create(
            model=GEMINI_MODEL,
            input=prompt,
            generation_config={
                "temperature": 0.2,
                "max_output_tokens": 65536,
                "thinking_level": "medium"
            }
        )

<<<<<<< HEAD
=======
        # Extract generated response.
>>>>>>> 8-integrate-ai-modelapi
        if hasattr(interaction, "output_text"):
            answer = interaction.output_text

        elif getattr(interaction, "steps", None):
            answer = extract_response_text(interaction.steps[-1])

        else:
            answer = None

        if answer:

            print("Gemini response received!")

            return add_emotion_tone(
                answer.strip(),
                emotion,
                language
            )

<<<<<<< HEAD
        return add_emotion_tone(
            fallback_answer,
=======
        print("Gemini returned an empty response.")

        translated_answer = translate_answer(
            fallback_answer,
            language
        )

        return add_emotion_tone(
            translated_answer,
>>>>>>> 8-integrate-ai-modelapi
            emotion,
            language
        )

    except Exception as error:

        print("Chatbot error:", error)

        fallback = (
            fallback_answer
            if "fallback_answer" in locals()
            else FALLBACK_REPLY
        )

<<<<<<< HEAD
        return add_emotion_tone(
            fallback,
=======
        translated_answer = translate_answer(
            fallback,
            language
        )

        return add_emotion_tone(
            translated_answer,
>>>>>>> 8-integrate-ai-modelapi
            emotion,
            language
        )
