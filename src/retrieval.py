
import csv
import re
from pathlib import Path 

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# --------------------------------------------------
# 1. LOAD QUESTION AND ANSWER DATA
# --------------------------------------------------


def load_qa_rows(csv_path):
    """Load the dataset as a list of dicts with question, answer and category."""

    rows = []

    with open(csv_path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames or not {"question", "answer"}.issubset(reader.fieldnames):
            raise ValueError("CSV must contain question and answer columns.")

        for row in reader:
            question = (row.get("question") or "").strip()
            answer = (row.get("answer") or "").strip()
            category = (row.get("category") or "").strip()

            if question and answer:
                rows.append({
                    "question": question,
                    "answer": answer,
                    "category": category,
                })

    return rows


def load_qa_data(csv_path):
    """Load questions and answers from a CSV dataset (kept for existing code and tests)."""

    rows = load_qa_rows(csv_path)

    questions = [row["question"] for row in rows]
    answers = [row["answer"] for row in rows]

    return questions, answers

# --------------------------------------------------
# 2. CHECK UNSUPPORTED VEHICLE TYPES
# --------------------------------------------------

def has_unsupported_vehicle(question):
    unsupported_vehicles = [
        "helicopter", "airplane", "aircraft",
        "motorcycle", "motorbike", "boat",
        "yacht", "bicycle"
    ]

    words = normalize_question(question.replace("-", " ")).split()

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


# --------------------------------------------------
# 4. BUILD (AND CACHE) THE SEARCH INDEX
# --------------------------------------------------

# Weight of the match against the dataset question.
# The rest of the score comes from matching the question + answer + category,
# so words that only appear in an answer (e.g. "RON95", "grace period") still help.
QUESTION_WEIGHT = 0.7

# The index is built once per dataset file and rebuilt only if the file changes.
_INDEX_CACHE = {}


def _build_index(csv_path):

    path = Path(csv_path)
    key = str(path.resolve())
    modified = path.stat().st_mtime

    cached = _INDEX_CACHE.get(key)
    if cached and cached["modified"] == modified:
        return cached

    rows = load_qa_rows(path)

    index = {"modified": modified, "rows": rows}

    if rows:
        question_vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        question_matrix = question_vectorizer.fit_transform(
            [normalize_question(row["question"]) for row in rows]
        )

        full_vectorizer = TfidfVectorizer(
            stop_words="english", ngram_range=(1, 2), sublinear_tf=True
        )
        full_matrix = full_vectorizer.fit_transform(
            [
                normalize_question(row["category"] + " " + row["question"] + " " + row["answer"])
                for row in rows
            ]
        )

        index.update({
            "question_vectorizer": question_vectorizer,
            "question_matrix": question_matrix,
            "full_vectorizer": full_vectorizer,
            "full_matrix": full_matrix,
        })

    _INDEX_CACHE[key] = index
    return index


# --------------------------------------------------
# 5. RETRIEVE RELEVANT ANSWERS
# --------------------------------------------------

def retrieve_answer(question, csv_path, top_k=3, threshold=0.35):
    """
    Retrieve the most relevant Q&A entries using TF-IDF
    and cosine similarity.

    Each result has "question", "answer", "category" and "score".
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

    index = _build_index(csv_path)
    rows = index["rows"]

    if not rows:
        return []

    normalized_user_question = normalize_question(question)

    question_vector = index["question_vectorizer"].transform([normalized_user_question])
    full_vector = index["full_vectorizer"].transform([normalized_user_question])

    # Check whether there are common words
    if question_vector.nnz == 0 and full_vector.nnz == 0:
        return []

    question_scores = cosine_similarity(question_vector, index["question_matrix"])[0]
    full_scores = cosine_similarity(full_vector, index["full_matrix"])[0]

    similarities = (
        QUESTION_WEIGHT * question_scores
        + (1 - QUESTION_WEIGHT) * full_scores
    )

    # Rank questions by similarity score
    ranked_indices = similarities.argsort()[::-1]

    results = []

    for position in ranked_indices:

        score = float(similarities[position])

        # Stop when similarity is below threshold
        if score < threshold:
            break

        results.append({
            "question": rows[position]["question"],
            "answer": rows[position]["answer"],
            "category": rows[position]["category"],
            "score": score,
        })

        # Stop after retrieving top_k results
        if len(results) >= top_k:
            break

    return results