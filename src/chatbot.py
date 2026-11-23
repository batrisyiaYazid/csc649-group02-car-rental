
import os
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

CSV_PATH = BASE_DIR / "data" / "sample_qa.csv"

FALLBACK_REPLY = (
    "Sorry, I couldn't find an answer to your question. "
    "Please contact our car rental support team for assistance."
)

# Set to True when you want to use Gemini again.
# Keep False for faster CSV-first responses.
USE_GEMINI = False


# --------------------------------------------------
# 2. EXTRACT TEXT FROM GEMINI RESPONSE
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
# 3. CHATBOT FUNCTION
# --------------------------------------------------

def get_answer(question, history=None, csv_path=None):

    if not question or not question.strip():
        return "Please enter a question."

    dataset = Path(csv_path) if csv_path else CSV_PATH

    if not dataset.exists():
        return FALLBACK_REPLY

    try:

        # Search CSV dataset
        print("Searching CSV dataset...")

        results = retrieve_answer(
            question.strip(),
            dataset,
            top_k=3,
            threshold=0.60
        )

        if not results:
            print("No relevant information found.")
            return FALLBACK_REPLY

        print("CSV information retrieved successfully.")

        # Get the best matching CSV answer
        fallback_answer = results[0]["answer"]

        # CSV-FIRST MODE
        if not USE_GEMINI:

            print("CSV-first mode enabled.")
            print("Returning CSV answer directly.")

            return fallback_answer

        # Check Gemini API key
        if not GEMINI_API_KEY:

            print("WARNING: Gemini API key not found.")
            print("Using CSV answer instead.")

            return fallback_answer

        # Build Gemini prompt
        prompt = build_prompt(
            question.strip(),
            results
        )

        # Connect to Gemini
        print("Connecting to Gemini API...")

        client = genai.Client(
            api_key=GEMINI_API_KEY
        )

        print("Gemini API is being called...")

        interaction = client.interactions.create(
            model=GEMINI_MODEL,
            input=prompt,
            generation_config={
                "temperature": 0.2,
                "max_output_tokens": 65536,
                "thinking_level": "medium"
            }
        )

        # Extract generated response
        if hasattr(interaction, "output_text"):

            answer = interaction.output_text

        elif getattr(interaction, "steps", None):

            answer = extract_response_text(
                interaction.steps[-1]
            )

        else:

            answer = None

        if answer:

            print("Gemini response received!")

            return answer.strip()

        print("Gemini returned an empty response.")

        return fallback_answer

    except Exception as error:

        print("Chatbot API error:", error)
        print("Using CSV answer as fallback.")

        return (
            fallback_answer
            if "fallback_answer" in locals()
            else FALLBACK_REPLY
        )
