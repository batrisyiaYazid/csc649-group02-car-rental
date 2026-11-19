
import csv

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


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


def retrieve_answer(question, csv_path, top_k=3, threshold=0.20):
    """
    Retrieve the top-k most relevant answers using TF-IDF
    and cosine similarity.
    """

    if not question or not question.strip():
        return []

    if top_k < 1:
        return []

    if has_unsupported_vehicle(question):
        return []

    questions, answers = load_qa_data(csv_path)

    if not questions:
        return []

    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2)
    )

    question_vectors = vectorizer.fit_transform(questions)
    user_vector = vectorizer.transform([question.strip()])

    # No words in common with the dataset
    if user_vector.nnz == 0:
        return []

    similarities = cosine_similarity(
        user_vector, question_vectors
    )[0]

    ranked_indices = similarities.argsort()[::-1]

    results = []

    for index in ranked_indices:
        score = similarities[index]

        if score < threshold:
            break

        results.append({
            "question": questions[index],
            "answer": answers[index],
            "score": float(score)
        })

        if len(results) >= top_k:
            break

    return results
