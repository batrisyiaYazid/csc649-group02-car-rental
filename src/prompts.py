
SYSTEM_PROMPT = """
You are a helpful car rental customer support assistant.

Answer questions using only the information provided
in the retrieved Q&A context.

Use simple, friendly and clear language.
Do not invent information that is not in the context.

If the context does not contain enough information,
politely ask the customer to contact the car rental
support team.
"""


def format_context(results):
    """Format retrieved Q&A results into chatbot context."""

    if not results:
        return "No relevant information was found."

    context = []

    for index, result in enumerate(results, start=1):
        context.append(
            f"Question {index}: {result['question']}\n"
            f"Answer {index}: {result['answer']}"
        )

    return "\n\n".join(context)


def build_prompt(question, results):
    """Build the final prompt using the system instructions and context."""

    context = format_context(results)

    return f"""
{SYSTEM_PROMPT}

Retrieved Q&A Context:
{context}

Customer Question:
{question}

Provide a helpful answer based on the retrieved context.
"""
