import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

from backend_client import FALLBACK_MESSAGE, _validate_result


def test_none_becomes_error():
    result = _validate_result(None)
    assert result["error"] is True
    assert result["answer"] == FALLBACK_MESSAGE


def test_empty_answer_becomes_error():
    assert _validate_result({"answer": "   "})["error"] is True


def test_plain_string_is_accepted():
    result = _validate_result("hello")
    assert result == {"answer": "hello", "source": None, "error": False}


def test_dict_with_source_is_accepted():
    result = _validate_result({"answer": "hi", "source": "Deposit"})
    assert result["error"] is False
    assert result["source"] == "Deposit"