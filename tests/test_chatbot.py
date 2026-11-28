# Quick manual check of the chatbot. Run from the project folder:
# python -m tests.test_chatbot

from src.chatbot import get_answer

DATASET = "data/car_rental_faq.csv"

checks = [
    ("TEST 1: Car types", "What types of cars are available for rent?"),
    ("TEST 2: Booking", "How do I book a rental car?"),
    ("TEST 3: Unknown question", "What is the weather today?"),
    ("TEST 4: Empty question", ""),
]

for title, question in checks:
    result = get_answer(question, csv_path=DATASET)
    print("\n" + title)
    print(result["answer"])
    if result.get("source"):
        print("Source:", result["source"])