# test_dataset.py
# Checks the custom dataset and the domain-specific prompts.
# Run from the project folder:  python -m unittest tests.test_dataset

import csv
import unittest
from pathlib import Path

from src.prompts import BOT_NAME, SYSTEM_PROMPT, GREETING_MESSAGE, format_context, build_prompt

DATASET = Path(__file__).resolve().parent.parent / "data" / "car_rental_faq.csv"


class TestDataset(unittest.TestCase):

    def setUp(self):
        with open(DATASET, "r", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            self.headers = reader.fieldnames
            self.rows = list(reader)

    def test_headers_match_retrieval(self):
        # retrieval.py reads row["question"] and row["answer"]
        self.assertIn("question", self.headers)
        self.assertIn("answer", self.headers)
        self.assertIn("category", self.headers)

    def test_at_least_30_pairs(self):
        # Project requirement: at least 30 question-answer pairs
        self.assertGreaterEqual(len(self.rows), 30)

    def test_no_empty_cells(self):
        for row in self.rows:
            self.assertTrue(row["question"].strip())
            self.assertTrue(row["answer"].strip())
            self.assertTrue(row["category"].strip())

    def test_no_duplicate_questions(self):
        questions = [row["question"].strip().lower() for row in self.rows]
        self.assertEqual(len(questions), len(set(questions)))

    def test_eight_categories(self):
        categories = set(row["category"] for row in self.rows)
        self.assertEqual(len(categories), 8)


class TestPrompts(unittest.TestCase):

    def test_bot_name_used(self):
        self.assertIn(BOT_NAME, SYSTEM_PROMPT)
        self.assertIn(BOT_NAME, GREETING_MESSAGE)

    def test_key_rules_in_system_prompt(self):
        self.assertIn("ONLY", SYSTEM_PROMPT)           # answer only from the context
        self.assertIn("999", SYSTEM_PROMPT)            # safety first
        self.assertIn("Bahasa Melayu", SYSTEM_PROMPT)  # reply in the user's language

    def test_context_shows_category(self):
        results = [{"category": "Fuel, mileage and tolls",
                    "question": "What is the fuel policy?",
                    "answer": "Return the car with the same fuel level."}]
        self.assertIn("[Fuel, mileage and tolls]", format_context(results))

    def test_context_without_category(self):
        results = [{"question": "Q1?", "answer": "A1."}]
        self.assertIn("Q: Q1?", format_context(results))

    def test_empty_context(self):
        self.assertEqual(format_context([]), "No relevant information was found.")

    def test_history_in_prompt(self):
        history = [{"role": "user", "content": "Can I return the car at a different location?"},
                   {"role": "assistant", "content": "Yes, with a one-way fee."}]
        prompt = build_prompt("Is there an extra charge for that?", [], history=history)
        self.assertIn("Conversation so far:", prompt)
        self.assertIn("different location", prompt)


if __name__ == "__main__":
    unittest.main()
