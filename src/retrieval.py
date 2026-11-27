
import csv
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def load_qa_data(csv_path):
    """Load questions and answers from the FAQ CSV file."""

    questions = []
    answers = []

    with open(csv_path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames or not {"question", "answer"}.issubset(reader.fieldnames):
            raise ValueError("CSV must contain question and answer columns.")

        for row in reader:
            question = (row.get("question") or "").strip()
            answer = (row.get("answer") or "").strip()

            if question and answer:
                questions.append(question)
                answers.append(answer)

    return questions, answers


def has_unsupported_vehicle(question):
    unsupported_vehicles = [
        "helicopter", "airplane", "aircraft",
        "motorcycle", "motorbike", "boat",
        "yacht", "bicycle"
    ]

    words = question.lower().replace("-", " ").split()

    return any(vehicle in words for vehicle in unsupported_vehicles)


def normalize_question(question):
    """Normalize English, Malay and common Manglish expressions."""

    question = question.lower()

    replacements = {
        "kereta sewa": "rental car",
        "kereta": "car",
        "menyewa": "rent",
        "sewa": "rent",
        "menempah": "book",
        "tempah": "book",
        "booking": "book",
        "bayar": "payment",
        "pembayaran": "payment",
        "harga": "price",
        "berapa": "how much",
        "kat mana": "where",
        "dekat mana": "where",
        "di mana": "where",
        "ambil": "collect",
        "pulangkan": "return",
        "batal": "cancel",
        "pembatalan": "cancel",
        "duit cagaran": "security deposit",
        "lesen": "licence",
        "kad pengenalan": "identity document",
        "tak faham": "do not understand",
        "macam mana": "how",
        "bagaimana": "how",
        "boleh tak": "can",
        "saya nak": "i want",
        "nak": "want",
        "mau": "want",
        "untuk": "for",
        "selama": "for",
        "hari": "days",
        "seminggu": "one week",
        "seminggu?": "one week",
        "tak": "can",
        "boleh": "can", 
    }

    for original, replacement in sorted(
        replacements.items(),
        key=lambda item: len(item[0]),
        reverse=True
    ):
        question = re.sub(
            r"\b" + re.escape(original) + r"\b",
            replacement,
            question
        )

    question = re.sub(r"[^a-z0-9\s]", " ", question)
    question = re.sub(r"\s+", " ", question)

    return question.strip()


def has_weekly_rental_intent(question):
    """Identify questions about renting a car for one week or longer."""

    weekly_patterns = [
        r"\bweek\b",
        r"\bweekly\b",
        r"\b7 days\b",
        r"\bseven days\b"
    ]

    return any(
        re.search(pattern, question.lower())
        for pattern in weekly_patterns
    )


def retrieve_answer(question, csv_path, top_k=3, threshold=0.35):
    """Retrieve relevant FAQs using TF-IDF and cosine similarity."""
    
    if not question or not question.strip():
        return []

            # Special handling for weekly rental questions
    query = normalize_question(question)

    weekly_keywords = [
        "week",
        "weekly",
        "7 days",
        "seven days",
        "one week"
    ]

    is_weekly_question = any(
        keyword in query for keyword in weekly_keywords
    )

    if is_weekly_question:
        questions, answers = load_qa_data(csv_path)

        for index, faq_question in enumerate(questions):
            normalized_faq = normalize_question(faq_question)

            if (
                "weekly rentals" in normalized_faq
                or "one week" in normalized_faq
                or "7 days" in normalized_faq
            ):
                return [{
                    "question": faq_question,
                    "answer": answers[index],
                    "score": 1.0
                }]

    if top_k < 1:
        return []

    if has_unsupported_vehicle(question):
        return []

    questions, answers = load_qa_data(csv_path)

    if not questions:
        return []

    normalized_questions = [
        normalize_question(item) for item in questions
    ]

    normalized_user_question = normalize_question(question)

    vectorizer = TfidfVectorizer(
    ngram_range=(1, 2),
    sublinear_tf=True,
    stop_words="english"

    )

    question_vectors = vectorizer.fit_transform(normalized_questions)
    user_vector = vectorizer.transform([normalized_user_question])

    if user_vector.nnz == 0:
        return []

    similarities = cosine_similarity(
        user_vector,
        question_vectors
    )[0]

    query = normalized_user_question

    # Improve matching for general booking questions.
    general_booking_question = (
        "book" in query
        and ("how" in query or "want" in query)
        and "someone else" not in query
    )

    if general_booking_question:
        for index, faq_question in enumerate(normalized_questions):

            if "how do i book" in faq_question or "how can i book" in faq_question:
                similarities[index] += 0.35

            if "someone else" in faq_question:
                similarities[index] -= 0.20

    # Improve matching for weekly rental questions.
    if has_weekly_rental_intent(query):

        for index, faq_question in enumerate(normalized_questions):

            if (
                "week" in faq_question
                or "weekly" in faq_question
                or "7 days" in faq_question
                or "seven days" in faq_question
            ):
                similarities[index] += 0.80

    ranked_indices = similarities.argsort()[::-1]

    results = []

    for index in ranked_indices:

        score = float(similarities[index])

        if score < threshold:
            break

        results.append({
            "question": questions[index],
            "answer": answers[index],
            "score": score
        })

        if len(results) >= top_k:
            break

    return results
