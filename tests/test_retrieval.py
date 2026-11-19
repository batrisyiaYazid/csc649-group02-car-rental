
import csv
import tempfile
import unittest
from pathlib import Path

from src.retrieval import load_qa_data, retrieve_answer
from src.prompts import format_context, build_prompt


class TestRetrieval(unittest.TestCase):

    def setUp(self):
        # Create a temporary CSV dataset for testing
        self.temp_dir = tempfile.TemporaryDirectory()
        self.csv_path = Path(self.temp_dir.name) / "test_qa.csv"

        with open(self.csv_path, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["question", "answer"])
            writer.writerow([
                "What cars are available for rental?",
                "We offer compact cars, sedans and SUVs."
            ])
            writer.writerow([
                "Which cars are available?",
                "Customers can choose from several car types."
            ])
            writer.writerow([
                "How can I book a rental car?",
                "You can book through our online system."
            ])

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_load_qa_data(self):
        questions, answers = load_qa_data(self.csv_path)

        self.assertEqual(len(questions), 3)
        self.assertEqual(len(answers), 3)
        self.assertEqual(
            questions[0],
            "What cars are available for rental?"
        )

    def test_top_k_retrieval(self):
        results = retrieve_answer(
            "What cars are available?",
            self.csv_path,
            top_k=2,
            threshold=0.20
        )

        self.assertLessEqual(len(results), 2)
        self.assertGreaterEqual(len(results), 1)
        self.assertIn("question", results[0])
        self.assertIn("answer", results[0])
        self.assertIn("score", results[0])

    def test_similarity_threshold(self):
        results = retrieve_answer(
            "What is the weather today?",
            self.csv_path,
            top_k=3,
            threshold=0.20
        )

        self.assertEqual(results, [])

    def test_unsupported_vehicle(self):
        results = retrieve_answer(
            "Do you provide helicopter rental?",
            self.csv_path
        )

        self.assertEqual(results, [])

    def test_empty_question(self):
        results = retrieve_answer(
            "",
            self.csv_path
        )

        self.assertEqual(results, [])

    def test_prompt_formatting(self):
        results = [
            {
                "question": "What cars are available?",
                "answer": "We offer compact cars, sedans and SUVs.",
                "score": 1.0
            }
        ]

        context = format_context(results)
        prompt = build_prompt("What cars are available?", results)

        self.assertIn("What cars are available?", context)
        self.assertIn("compact cars, sedans and SUVs", context)
        self.assertIn("Customer Question:", prompt)


if __name__ == "__main__":
    unittest.main()
