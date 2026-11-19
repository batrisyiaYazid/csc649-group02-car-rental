
from pathlib import Path

from .retrieval import retrieve_answer
from .prompts import build_prompt


# Get the project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Default Q&A dataset
CSV_PATH = BASE_DIR / "data" / "sample_qa.csv"

# Fallback response
FALLBACK_REPLY = (
    "Sorry, I couldn't find an answer to your question. "
    "Please contact our car rental support team for assistance."
)


def get_answer(question, csv_path=None):
    """
    Retrieve relevant information and build a chatbot prompt.
    """

    # Check empty question
    if not question or not question.strip():
        return "Please enter a question."

    # Use default dataset or custom CSV
    dataset = Path(csv_path) if csv_path else CSV_PATH

    # Check whether dataset exists
    if not dataset.exists():
        return FALLBACK_REPLY

    try:
        # Retrieve top relevant answers
        results = retrieve_answer(
            question.strip(),
            dataset,
            top_k=3,
            threshold=0.20
        )

        # Handle no-match case
        if not results:
            return FALLBACK_REPLY

        # Build prompt using retrieved context
        prompt = build_prompt(
            question.strip(),
            results
        )

        return prompt

    except (ValueError, KeyError, OSError):
        return FALLBACK_REPLY
