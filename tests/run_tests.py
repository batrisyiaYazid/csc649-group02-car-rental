# run_tests.py
# Runs every question in tests/test_questions.csv through the chatbot,
# checks the replies, and saves the results to tests/validation_results.csv.
#
# How to run (from the project folder):
#     python tests/run_tests.py
#
# A test passes the automatic check when the reply:
#   - contains at least one of the expected_keywords ("|" = any one is fine)
#   - does NOT contain any of the must_not_contain words
# The keyword check can be wrong, so always read each reply yourself.

import csv
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.chatbot import get_answer

TEST_FILE = ROOT / "tests" / "test_questions.csv"
RESULT_FILE = ROOT / "tests" / "validation_results.csv"

# Wait between questions so we stay under the Gemini free-tier limit
DELAY_SECONDS = 13

# The free tier also limits requests per day, so we run a smaller set that
# covers every question type. Leave the list empty to run all 75 questions.
ONLY_IDS = [
"T01", "T41", "T44", "T60", "T63", "T67",
"T68", "T56", "T54", "T73", "T75",
]


def get_reply_text(result):
    # The backend may return a string or a dict like {"answer": ..., "source": ...}
    if isinstance(result, dict):
        return str(result.get("answer", ""))
    return str(result)


def ask_chatbot(test):
    # Follow-up tests: send the earlier message first, then the question with the history
    earlier = test["earlier_message"].strip()
    if earlier == "":
        return get_reply_text(get_answer(test["question"]))

    first_reply = get_reply_text(get_answer(earlier))
    time.sleep(DELAY_SECONDS)
    history = [
        {"role": "user", "content": earlier},
        {"role": "assistant", "content": first_reply},
    ]
    try:
        return get_reply_text(get_answer(test["question"], history=history))
    except TypeError:
        # get_answer() does not accept history yet
        return get_reply_text(get_answer(test["question"])) + " [NOTE: sent without history]"


def is_prompt_not_answer(reply):
    # If Gemini is not connected, chatbot.py returns the prompt itself.
    # The prompt already contains the dataset answers, so keyword checks would pass by mistake.
    return "Retrieved Q&A Context:" in reply or "Customer Question:" in reply


def has_keywords(reply, keywords):
    # "RON95|diesel"   -> reply needs "RON95" OR "diesel"
    # (";" can also be used: "999;24" -> reply needs "999" AND "24")
    if keywords.strip() == "":
        return True
    reply = reply.lower()
    for group in keywords.split(";"):
        options = [word.strip().lower() for word in group.split("|")]
        found = False
        for word in options:
            if word in reply:
                found = True
        if not found:
            return False
    return True


def has_forbidden(reply, forbidden):
    # Case-sensitive on purpose, so "RM" does not match words like "confirm"
    if forbidden.strip() == "":
        return False
    for word in forbidden.split("|"):
        if word.strip() in reply:
            return True
    return False


def main():
    with open(TEST_FILE, "r", encoding="utf-8") as file:
        tests = list(csv.DictReader(file))
        
    if ONLY_IDS:
        tests = [test for test in tests if test["id"] in ONLY_IDS]

    results = []
    passed = 0
    prompt_returned = 0

    for number, test in enumerate(tests, start=1):
        print("Running", test["id"], "(" + str(number) + "/" + str(len(tests)) + ")")

        try:
            reply = ask_chatbot(test)
        except Exception as error:
            reply = "ERROR: " + str(error)

        keywords_ok = has_keywords(reply, test["expected_keywords"])
        forbidden_found = has_forbidden(reply, test["must_not_contain"])

        if is_prompt_not_answer(reply):
            auto_result = "FAIL (prompt returned, Gemini not connected)"
            prompt_returned += 1
        elif keywords_ok and not forbidden_found:
            auto_result = "PASS"
            passed += 1
        else:
            auto_result = "FAIL"

        results.append({
            "id": test["id"],
            "category": test["category"],
            "type": test["type"],
            "earlier_message": test["earlier_message"],
            "question": test["question"],
            "expected_answer": test["expected_answer"],
            "dataset_source": test["dataset_source"],
            "rule_tested": test["rule_tested"],
            "chatbot_reply": reply,
            "auto_result": auto_result,
            "manual_result": "",   # fill in after reading the reply: PASS, PARTIAL or FAIL
            "notes": "",           # why it failed, or what to fix
        })

        if number < len(tests):
            time.sleep(DELAY_SECONDS)

    with open(RESULT_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    # Summary by question type
    print()
    if prompt_returned > 0:
        print("WARNING:", prompt_returned, "replies were the prompt, not a Gemini answer.")
        print("Connect Gemini in src/chatbot.py before using these results.")
        print()
    print("Passed", passed, "of", len(tests), "tests (" + str(round(passed / len(tests) * 100)) + "%)")
    print()
    print("By test type:")
    types = {}
    for row in results:
        if row["type"] not in types:
            types[row["type"]] = [0, 0]
        types[row["type"]][1] += 1
        if row["auto_result"] == "PASS":
            types[row["type"]][0] += 1
    for name in types:
        print("  " + name + ": " + str(types[name][0]) + "/" + str(types[name][1]))

    print()
    print("Results saved to", RESULT_FILE)


if __name__ == "__main__":
    main()
