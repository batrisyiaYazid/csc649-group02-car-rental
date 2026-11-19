# app/ - Frontend (Streamlit)

Chat interface for **RentGPT**, the car rental chatbot. Built by the Frontend Developer.

## What it does

- Chat screen with message history
- Sidebar with suggested questions and a "Clear conversation" button
- Toggle to show which dataset entry an answer is based on (if the backend provides it)
- Demo mode if the backend is not connected, so the UI can still be tested
- Friendly error message if the backend fails, instead of crashing

## How to run

From the repository root:

```bash
pip install -r requirements.txt
python -m streamlit run app/app.py
```

The app opens at http://localhost:8501. Copy `.env.example` to `.env` and fill in
the settings the backend needs (see the main README). Never commit `.env`.

## Files

| File | Purpose |
|------|---------|
| `app.py` | Streamlit UI: header, chat history, suggested questions, sidebar, error handling |
| `backend_client.py` | Adapter between the UI and the backend. Calls `get_answer()` from `src/chatbot.py`, validates the reply, and falls back to demo mode if the backend is missing |

## Backend contract

The backend (`src/chatbot.py`) provides:

```python
def get_answer(question: str, history: list[dict]) -> str | dict:
    # return "answer text"
    # or {"answer": "answer text", "source": "matched dataset question"}
```

`backend_client.py` checks the reply. It accepts a non-empty string, or a dict with a
non-empty string `"answer"`. Anything else (None, wrong type, empty answer) is turned
into a safe error message, so the UI never crashes on unexpected backend output.

## Customising

Edit the constants at the top of `app.py`: `BOT_NAME`, `TAGLINE`, `WELCOME` and
`SUGGESTIONS`. Make the suggested questions match real entries in the dataset.
