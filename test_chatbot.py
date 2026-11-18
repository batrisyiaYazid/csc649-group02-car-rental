
from src.chatbot import get_answer

# Test 1: Car availability
print("TEST 1: Car Availability")
print(get_answer(
    "What cars are available?",
    "data/sample_qa.csv"
))

# Test 2: Booking
print("\nTEST 2: Booking")
print(get_answer(
    "How can I book a car?",
    "data/sample_qa.csv"
))

# Test 3: Unknown question
print("\nTEST 3: Unknown Question")
print(get_answer(
    "What is the weather today?",
    "data/sample_qa.csv"
))

# Test 4: Empty question
print("\nTEST 4: Empty Question")
print(get_answer(
    "",
    "data/sample_qa.csv"
))
