
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai

from .retrieval import retrieve_answer


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables
load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = "models/gemini-3.8-flash"

CSV_PATH = BASE_DIR / "data" / "sample_qa.csv"

FALLBACK_REPLY = (
    "Sorry, I couldn't find an answer to your question. "
    "Please contact our car rental support team for assistance."
)


# --------------------------------------------------
# 2. EXTRACT TEXT FROM GEMINI RESPONSE
# --------------------------------------------------

def extract_response_text(step):

    # Convert SDK response object into a dictionary
    if hasattr(step, "model_dump"):
        step = step.model_dump()

    if isinstance(step, str):
        return step.strip()

    if isinstance(step, dict):

        # Look for generated text
        if isinstance(step.get("text"), str):
            return step["text"].strip()

        # Search nested response content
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

def get_answer(question, csv_path=None):

    if not question or not question.strip():
        return "Please enter a question."

    try:

        # Retrieve information from CSV
        dataset = csv_path if csv_path else CSV_PATH

        print("Searching CSV dataset...")

        context = retrieve_answer(
            question.strip(),
            dataset
        )

        if not context:
            print("No relevant information found.")
            return FALLBACK_REPLY

        print("CSV information retrieved successfully.")

        # Check API key
        if not GEMINI_API_KEY:
            print("WARNING: Gemini API key not found.")
            print("Using CSV answer instead.")
            return context

        # --------------------------------------------------
        # 4. CONNECT TO GEMINI
        # --------------------------------------------------

        print("Connecting to Gemini API...")

        client = genai.Client(
            api_key=GEMINI_API_KEY
        )

        # --------------------------------------------------
        # 5. PROMPT TEMPLATE
        # --------------------------------------------------

        prompt = f"""
You are a helpful AI assistant for a car rental system.

Your job is to answer customers' questions about car rental services.

Use the following information retrieved from the car rental
knowledge base to answer the customer's question.

Knowledge Base:
{context}

Customer Question:
{question}

Instructions:
1. Give a clear and helpful answer.
2. Use simple and friendly language.
3. Do not invent car rental information.
4. Only use information supported by the knowledge base.
5. If the knowledge base does not contain enough information,
   politely explain that the customer should contact support.
6. Do not repeat the prompt or knowledge base.
"""

        # --------------------------------------------------
        # 6. GEMINI INTERACTIONS API
        # --------------------------------------------------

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
        else:
            answer = extract_response_text(
                interaction.steps[-1]
            )

        if answer:
            print("Gemini response received!")
            return answer.strip()

        print("Gemini returned an empty response.")
        return context

    # --------------------------------------------------
    # 7. ERROR HANDLING
    # --------------------------------------------------

    except Exception as error:

        print("Chatbot API error:", error)

        if "context" in locals() and context:
            print("Using CSV answer as fallback.")
            return context

        return FALLBACK_REPLY
