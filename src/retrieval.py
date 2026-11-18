
import csv

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def load_qa_data(csv_path):
    questions = []
    answers = []

    with open(csv_path, "r", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        for row in reader:
            question = row["question"].strip()
            answer = row["answer"].strip()

            if question and answer:
                questions.append(question)
                answers.append(answer)

    return questions, answers


def retrieve_answer(question, csv_path, threshold=0.20):

    questions, answers = load_qa_data(csv_path)

    if not questions:
        return None

    vectorizer = TfidfVectorizer()

    question_vectors = vectorizer.fit_transform(questions)
    user_vector = vectorizer.transform([question])

    similarities = cosine_similarity(
        user_vector, question_vectors
    )[0]

    best_match = similarities.argmax()
    best_score = similarities[best_match]

    if best_score < threshold:
        return None

    return answers[best_match]
