

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from src.chatbot import get_answer as _backend_get_answer  

    BACKEND_AVAILABLE = True
except Exception:  
    _backend_get_answer = None
    BACKEND_AVAILABLE = False


def _demo_answer(question: str) -> dict:
    return {
        "answer": (
            "Demo mode: the backend is not connected yet, so I cannot answer "
            f"'{question}' for real. Once src/chatbot.py provides get_answer(), "
            "my replies will come from the car rental dataset and the LLM."
        ),
        "source": None,
    }

FALLBACK_MESSAGE = (
    "Sorry, I could not get a valid answer right now. Please try asking again."
)


def _validate_result(result) -> dict:
    """Make sure the backend result is usable.

    Accepts a non-empty string, or a dict with a non-empty string "answer".
    Anything else becomes a safe error reply instead of crashing the UI.
    """
    if isinstance(result, str):
        result = {"answer": result}

    if not isinstance(result, dict):
        return {"answer": FALLBACK_MESSAGE, "source": None, "error": True,
                "detail": f"Backend returned {type(result).__name__}, expected str or dict"}

    answer = result.get("answer")
    if not isinstance(answer, str) or not answer.strip():
        return {"answer": FALLBACK_MESSAGE, "source": None, "error": True,
                "detail": "Backend result has a missing or empty 'answer'"}

    source = result.get("source")
    if not isinstance(source, str) or not source.strip():
        source = None  # ignore invalid source values

    return {"answer": answer.strip(), "source": source, "error": False}

def ask(question: str, history: list[dict]) -> dict:
    """Return {"answer": str, "source": str | None, "error": bool}."""
    try:
        if BACKEND_AVAILABLE:
            result = _backend_get_answer(question, history)
        else:
            result = _demo_answer(question)
    except Exception as exc:  # never crash the UI because of the backend
        return {
            "answer": (
                "Sorry, something went wrong while I was looking for your answer. "
                "Please try again in a moment."
            ),
            "source": None,
            "error": True,
            "detail": str(exc),
        }

        return _validate_result(result)
