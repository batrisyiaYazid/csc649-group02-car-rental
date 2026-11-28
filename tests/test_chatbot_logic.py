# test_chatbot_logic.py
# Checks src/chatbot.py without calling the real Gemini API.
# Run from the project folder:  python -m unittest tests.test_chatbot_logic

import unittest
from types import SimpleNamespace
from unittest import mock

from src import chatbot


class FakeInteractions:
    def __init__(self, reply=None, error=None):
        self.reply = reply
        self.error = error
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(output_text=self.reply)


def fake_client(reply=None, error=None):
    return SimpleNamespace(interactions=FakeInteractions(reply, error))


class TestGeminiPath(unittest.TestCase):

    def run_with(self, client, question, history=None):
        with mock.patch.object(chatbot, "GEMINI_API_KEY", "test-key"), \
             mock.patch.object(chatbot, "get_client", return_value=client):
            return chatbot.get_answer(question, history=history)

    def test_prompt_contains_full_faq_history_and_question(self):
        client = fake_client("A one-way fee usually applies.")
        history = [
            {"role": "assistant", "content": "Hi! I'm RentGPT."},
            {"role": "user", "content": "Can I return the car at a different location?"},
            {"role": "assistant", "content": "Some companies allow one-way rentals."},
        ]
        self.run_with(client, "Is there an extra charge for that?", history)

        prompt = client.interactions.calls[0]["input"]
        self.assertIn("Full FAQ (all entries):", prompt)
        # every dataset question is in the prompt, so Gemini is not limited by keyword search
        for row in chatbot.load_qa_rows(chatbot.CSV_PATH):
            self.assertIn(row["question"], prompt)
        self.assertIn("Customer: Can I return the car at a different location?", prompt)
        self.assertIn("Customer Question:\nIs there an extra charge for that?", prompt)

    def test_gemini_answer_is_returned(self):
        client = fake_client("Yes, a one-way fee usually applies.")
        result = self.run_with(client, "Is there a fee to drop the car somewhere else?")
        self.assertEqual(result["answer"], "Yes, a one-way fee usually applies.")
        self.assertIsNone(result["source"])

    def test_api_error_falls_back_to_dataset(self):
        client = fake_client(error=RuntimeError("429 quota exceeded"))
        result = self.run_with(client, "What is the fuel policy?")
        self.assertIn("same-to-same", result["answer"])
        self.assertEqual(result["source"], "What is the fuel policy?")

    def test_empty_reply_falls_back_to_dataset(self):
        result = self.run_with(fake_client(""), "What is the fuel policy?")
        self.assertIn("same-to-same", result["answer"])

    def test_personal_data_is_not_sent(self):
        client = fake_client("I cannot check bookings.")
        history = [{"role": "user", "content": "My phone is 012-345 6789"}]
        self.run_with(client, "My IC number is 000000-00-0000, can you check my booking?", history)
        prompt = client.interactions.calls[0]["input"]
        self.assertNotIn("000000-00-0000", prompt)
        self.assertNotIn("345 6789", prompt)
        self.assertIn("[IC number removed]", prompt)

    def test_generation_settings(self):
        client = fake_client("ok")
        self.run_with(client, "What is the fuel policy?")
        call = client.interactions.calls[0]
        self.assertEqual(call["model"], chatbot.GEMINI_MODEL)
        self.assertEqual(call["generation_config"]["temperature"], 0.2)

    def test_greeting_does_not_call_api(self):
        client = fake_client("should not be used")
        result = self.run_with(client, "hello")
        self.assertEqual(result["answer"], chatbot.GREETING_MESSAGE)
        self.assertEqual(client.interactions.calls, [])


class TestWithoutGemini(unittest.TestCase):

    def ask(self, question, history=None):
        with mock.patch.object(chatbot, "GEMINI_API_KEY", None):
            return chatbot.get_answer(question, history=history)

    def test_returns_dict_with_source(self):
        result = self.ask("What is the fuel policy?")
        self.assertIn("same-to-same", result["answer"])
        self.assertEqual(result["source"], "What is the fuel policy?")

    def test_no_match_gives_topics_not_wrong_answer(self):
        result = self.ask("What is the capital of France?")
        self.assertEqual(result["answer"], chatbot.NO_MATCH_MESSAGE)
        self.assertIsNone(result["source"])

    def test_follow_up_uses_previous_message(self):
        history = [
            {"role": "user", "content": "Can I return the car at a different location?"},
            {"role": "assistant", "content": "Some companies allow one-way rentals."},
        ]
        result = self.ask("Is there an extra charge for that?", history)
        self.assertIn("one-way fee", result["answer"])

    def test_new_topic_is_not_mixed_with_previous(self):
        history = [
            {"role": "user", "content": "Can I bring my pet in the rental car?"},
            {"role": "assistant", "content": "Pets are only allowed if the rental company agrees."},
        ]
        result = self.ask("What about smoking?", history)
        self.assertNotIn("Pets", result["answer"])

    def test_emergency_mentions_999(self):
        result = self.ask("I just crashed the rental car and my friend is bleeding!")
        self.assertIn("999", result["answer"])
        self.assertEqual(result["source"], "What should I do if I have an accident?")

    def test_cannot_make_bookings(self):
        result = self.ask("Please book a Myvi for me tomorrow at 9am.")
        self.assertEqual(result["answer"], chatbot.BOOKING_ACTION_MESSAGE)

    def test_how_to_cancel_is_still_answered(self):
        result = self.ask("I want to cancel my reservation")
        self.assertEqual(result["source"], "How do I cancel my booking?")

    def test_unsupported_vehicle(self):
        result = self.ask("Can I rent a motorcycle?")
        self.assertEqual(result["answer"], chatbot.UNSUPPORTED_VEHICLE_REPLY)

    def test_empty_question(self):
        self.assertEqual(self.ask("   ")["answer"], "Please enter a question.")


if __name__ == "__main__":
    unittest.main()