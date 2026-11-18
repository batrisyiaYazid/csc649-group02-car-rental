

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

    if isinstance(result, str):
        result = {"answer": result, "source": None}
    result.setdefault("source", None)
    result["error"] = False
    return result
