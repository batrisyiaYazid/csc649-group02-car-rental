# Title : Car Rental System

# Domain : Rental

A chatbot that answer customer questions about car rental: booking steps, pricing, deposits, insurance, pick-upp and return, and rental rules. 

# Team table

| No. | Name | Student ID | GitHub Username | Role |
|-----|------|------------|-----------------|------|
| 1 | Nur Alya Batrisyia Che Yazid | 2024690488 | batrisyiaYazid | Project Leader |
| 2 | Nurin Fadhlina Muhammad Jufri | 2024234932 | fadhlinaJufri | Frontend Developer |
| 3 | Nur Zafirah Abdul Rahim | 2024283784 | haeZafirah | Backend Developer |
| 4 | Nur Iman Farisha Mohd Jaafar | 2024690814 | ImanFarisha114 | Domain Specialist |

# How to run

1. Clone the repository:
   git clone https://github.com/batrisyiaYazid/csc649-group02-car-rental.git
   cd csc649-group02-car-rental
  
2. Install the packages:
   pip install -r requirements.txt

3. Create your own .env file from the example and add your own Gemini API key:
   copy .env.example .env
   Then open .env and set:
   GEMINI_API_KEY=your_key_here

4. Start the app:
      streamlit run app/app.py

5. Open [http://localhost:8501].
      python tests/run_tests.py
      python -m unittest tests.test_dataset

# Architecture

- Four blocks: Dataset (CSV)
- Retrieval: TF-IDF and cosine similarity
- Model: Gemini via Google GenAI SDK
- User Interface: Streamlit

# System Flow

```mermaid
flowchart TD
    U["User"] --> UI["Frontend: app/app.py"]
    UI --> BC["Backend Client: app/backend_client.py"]
    BC --> CB["Chatbot Logic: src/chatbot.py"]
    CB --> R["Retrieval: src/retrieval.py"]
    D[("Dataset: data/car_rental_faq.csv")] --> R
    R -->|"Closest Q&A pairs"| P["Prompt Builder: src/prompts.py"]
    P -->|"Instructions + context + question"| M["LLM / API"]
    M --> CB
    CB -->|"Answer"| UI
    UI --> U
```
```
   
# Folder Structure

```text
csc649-group02-car-rental/
├── app/           # Frontend (UI) and backend client
├── data/          # Custom dataset and sources
├── src/           # Chatbot logic, retrieval and prompt builder
├── tests/         # Test questions and testing scripts
├── docs/          # Diagrams, slides, screenshots and meeting notes
├── .env.example   # Example environment variable names (no real keys)
├── requirements.txt
└── README.md
```

# Dataset description

- File: data/car_rental_faq.csv, with columns category, question and answer
- Number of Q&A pairs: 40
- Topics covered: Booking and eligibility (9), Insurance and emergencies (8), Price and payment (7), Pickup and return (7), Fuel, mileage and tolls (5), Rules during the rental (5), Cars and extras (4), Cancellation and changes (3)
- Source: Written by the team in our own words, describing general car rental practice in Malaysia (not the policy of any single company). A first draft was prepared with help from a GenAI tool (Claude). Facts such as the 24-hour police report rule, driving licence classes, IDP rules, child seat rules and cashless tolls were checked against public sources listed in data/SOURCES.md.
- Personal data: No personal data (names, IC numbers, phone numbers)
- Preprocessing: Rows with an empty question or answer are skipped. Questions are lowercased and punctuation is removed before TF-IDF matching (unigrams and bigrams, English stop words removed).

# Model Details

- Model/API: The chatbot uses Google Gemini 3.1 Flash Lite as the intended generative AI model, integrated through the Google GenAI Python SDK.

- Why chosen: 
   1. Free-tier availability: Provides an accessible option for student development and testing, subject to API usage limits.
   2. Fast response generation: Suitable for interactive chatbot conservations.
   3. Easy integration: Can be integrated into the existing Python application using the Google GenAI SDK.
   4. Natural language understanding: Support conversational responses and can help the chatbot understand user's questions.
  
- Parameters: 
   - Temperature: 0.2 (low, for consistent and factual answers)
   - Max output tokens: 65536
   - Thinking level: medium
   - Retrieval: top-k = 3 results, similarity threshold = 0.60

- Method: Retrieval of the closest questions (TF-IDF + cosine similarity) followed by context injection into the prompt. Fine-tuning: not used.
- What the bot does when it cannot answer: If no datasets entry has the similarity threshold, the chatbox will reply

- Validation : (11-question subset, Gemini 3.1 Flash-Lite)
- 11/11 PASS after manual marking, with no invented prices or facts. Compared with the dataset-only fallback (6 PASS, 3 PARTIAL, 2 FAIL), Gemini fixed the Malay question, the two-part insurance/CDW question, informal wording ("hire", "old") and typos. One setup message timed out and the system correctly used the dataset fallback.

# Limitation

- Only answers question in the datasets (Q&A pairs).
- May give wrong answers that outside the domain.
- The chatbot gives general information only. It cannot make, change or cancel bookings and is not legal or insurance advice.
- The chatbot uses the Gemini free tier (`gemini-3.1-flash-lite`), which limits requests per minute and per day (500 requests per day), so heavy testing or demos can hit the limit, and when a request fails or times out the chatbot falls back to the matching answer from the dataset.

# Demo Link
https://drive.google.com/file/d/160g6IzZHzImlX7ianteRja1YndQDYclf/view?usp=sharing

# GenAI use

- Tools used: Claude, ChatGPT, Gemini
- What for: Explaining the task and fixing the bug.
- What we did ourselves: Dataset
- FSKM GenAI declaration completes: yes
