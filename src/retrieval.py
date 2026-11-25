
import csv
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# --------------------------------------------------
# 1. LOAD QUESTION AND ANSWER DATA
# --------------------------------------------------

def load_qa_data(csv_path):
    """Load questions and answers from a CSV dataset."""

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


# --------------------------------------------------
# 2. CHECK UNSUPPORTED VEHICLE TYPES
# --------------------------------------------------

def has_unsupported_vehicle(question):
    """Reject explicitly requested vehicle types not supported by the dataset."""

    unsupported_vehicles = [
        "helicopter",
        "airplane",
        "aircraft",
        "motorcycle",
        "motorbike",
        "boat",
        "yacht",
        "bicycle"
    ]

    words = question.lower().replace("-", " ").split()

    return any(vehicle in words for vehicle in unsupported_vehicles)


# --------------------------------------------------
# 3. NORMALIZE MALAY AND ENGLISH QUESTIONS
# --------------------------------------------------

def normalize_question(question):
    """
    Normalize English, Malay and Manglish expressions
    before performing TF-IDF retrieval.
    """

    question = question.lower().strip()

    # Common Malay and Manglish expressions
    replacements = {
        r"\bkereta\b": "car",
        r"\bkereta kereta\b": "cars",
        r"\bsewa\b": "rent",
        r"\bmenyewa\b": "rent",
        r"\bsewa kereta\b": "car rental",
        r"\bnak\b": "want",
        r"\bmau\b": "want",
        r"\bmacam mana\b": "how",
        r"\bbagaimana\b": "how",
        r"\bberapa\b": "how much",
        r"\bharga\b": "price",
        r"\bbayaran\b": "payment",
        r"\bbayar\b": "pay",
        r"\btempah\b": "book",
        r"\bbooking\b": "book",
        r"\bpembatalan\b": "cancellation",
        r"\bbatal\b": "cancel",
        r"\bboleh\b": "can",
        r"\btak\b": "not",
        r"\bkat mana\b": "where",
        r"\bdi mana\b": "where",
        r"\bambil\b": "collect",
        r"\bpickup\b": "collect",
        r"\bambil kereta\b": "collect car",
        r"\bkereta apa\b": "what car",
        r"\bapa\b": "what",
        r"\bada\b": "available",
        r"\btakde\b": "not available",
        r"\btak ada\b": "not available",
        r"\bmacam\b": "like",
        r"\bni\b": "this",
        r"\bini\b": "this",
        r"\btu\b": "that",
        r"\bitu\b": "that",
        r"\bkat\b": "at",
    }

    for pattern, replacement in replacements.items():
        question = re.sub(pattern, replacement, question)

    # Remove punctuation
    question = re.sub(r"[^a-z0-9\s]", " ", question)

    # Remove extra spaces
    question = re.sub(r"\s+", " ", question)

    return question.strip()


# --------------------------------------------------
# 4. RETRIEVE RELEVANT ANSWERS
# --------------------------------------------------

def retrieve_answer(question, csv_path, top_k=3, threshold=0.35):
    """
    Retrieve relevant answers using TF-IDF
    and cosine similarity.

    Supports normalized Malay, English and Manglish
    expressions.
    """

    # Check empty question
    if not question or not question.strip():
        return []

    # Check top_k value
    if top_k < 1:
        return []

    # Check unsupported vehicle types
    if has_unsupported_vehicle(question):
        return []

    # Load CSV dataset
    questions, answers = load_qa_data(csv_path)

    if not questions:
        return []

    # Normalize dataset questions
    normalized_questions = [
        normalize_question(q) for q in questions
    ]

    # Normalize user's question
    normalized_user_question = normalize_question(question)

    # Create TF-IDF vectorizer
    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2)
    )

    # Convert dataset questions into TF-IDF vectors
    question_vectors = vectorizer.fit_transform(normalized_questions)

    # Convert user's question into a vector
    user_vector = vectorizer.transform([normalized_user_question])

    # Check whether there are common words
    if user_vector.nnz == 0:
        return []

    # Calculate cosine similarity
    similarities = cosine_similarity(
        user_vector,
        question_vectors
    )[0]

    # Rank questions by similarity score
    ranked_indices = similarities.argsort()[::-1]

    results = []

    for index in ranked_indices:

        score = similarities[index]

        # Stop when similarity is below threshold
        if score < threshold:
            break

        results.append({
            "question": questions[index],
            "answer": answers[index],
            "score": float(score)
        })

        # Stop after retrieving top_k results
        if len(results) >= top_k:
            break

    return results
