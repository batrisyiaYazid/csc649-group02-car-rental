
from pathlib import Path

from .retrieval import retrieve_answer


# Get the project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Default Q&A dataset
CSV_PATH = BASE_DIR / "data" / "qa.csv"

# Fallback response
FALLBACK_REPLY = (
    "Sorry, I couldn't find an answer to your question. "
    "Please contact our car rental support team for assistance."
)


def get_answer(question, csv_path=None):
    """
    Get an answer from the car rental Q&A dataset.
    """

    # Check empty question
    if not question or not question.strip():
        return "Please enter a question."

    # Use the default dataset or a custom CSV for testing
    dataset = Path(csv_path) if csv_path else CSV_PATH

    # Check whether dataset exists
    if not dataset.exists():
        return FALLBACK_REPLY

    try:
        answer = retrieve_answer(
            question.strip(),
            dataset
        )

        if answer is None:
            return FALLBACK_REPLY

        return answer

    except (ValueError, KeyError, OSError):
        return FALLBACK_REPLY
