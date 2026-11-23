
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


# --------------------------------------------------
# 1. CONNECT TO CHATBOT BACKEND
# --------------------------------------------------

try:
    from src.chatbot import get_answer as _backend_get_answer

    BACKEND_AVAILABLE = True

except Exception as exc:
    _backend_get_answer = None
    BACKEND_AVAILABLE = False

    print("Backend import error:", exc)


# --------------------------------------------------
# 2. DEMO MODE
# --------------------------------------------------

def _demo_answer(question: str) -> dict:

    return {
        "answer": (
            "Demo mode: the backend is not connected yet. "
            "Please check the chatbot backend configuration."
        ),
        "source": None,
    }


# --------------------------------------------------
# 3. FALLBACK MESSAGE
# --------------------------------------------------

FALLBACK_MESSAGE = (
    "Sorry, I could not get a valid answer right now. "
    "Please try asking again."
)


# --------------------------------------------------
# 4. VALIDATE BACKEND RESULT
# --------------------------------------------------

def _validate_result(result) -> dict:

    if isinstance(result, str):
        result = {"answer": result}

    if not isinstance(result, dict):

        return {
            "answer": FALLBACK_MESSAGE,
            "source": None,
            "error": True,
            "detail": (
                f"Backend returned {type(result).__name__}, "
                "expected str or dict"
            ),
        }

    answer = result.get("answer")

    if not isinstance(answer, str) or not answer.strip():

        return {
            "answer": FALLBACK_MESSAGE,
            "source": None,
            "error": True,
            "detail": "Backend result has a missing or empty answer",
        }

    source = result.get("source")

    if not isinstance(source, str) or not source.strip():
        source = None

    return {
        "answer": answer.strip(),
        "source": source,
        "error": False,
    }


# --------------------------------------------------
# 5. ASK CHATBOT
# --------------------------------------------------

def ask(question: str, history: list[dict] | None = None) -> dict:

    try:

        if BACKEND_AVAILABLE:

            result = _backend_get_answer(
                question,
                history=history
            )

        else:

            result = _demo_answer(question)

        return _validate_result(result)

    except Exception as exc:

        return {
            "answer": (
                "Sorry, something went wrong while I was "
                "looking for your answer. Please try again."
            ),
            "source": None,
            "error": True,
            "detail": str(exc),
        }
