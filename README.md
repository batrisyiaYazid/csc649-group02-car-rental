# Title : Car Rental System

# Domain : Rental

A chatbot that answer customer questions about car rental: booking steps, pricing, deposits, insurance, pick-upp and return, and rental rules. 

# Team table

| No. | Name | Student ID | GitHub Username | Role |
|-----|------|------------|-----------------|------|
| 1 | Nur Alya Batrisyia Che Yazid | 2024690488 | batrisyiaYazid | Project Leader |
| 2 | Nurin Fadhlina Muhammad Jufri | 2024234932 | [fadhlinaJufri] | Frontend Developer |
| 3 | Nur Zafirah Abdul Rahim | 2024283784 | [haeZafirah] | Backend Developer |
| 4 | Nur Iman Farisha Mohd Jaafar | 2024690814 | [ImanFarisha114] | Domain Specialist |

# How to run

1. Clone the repository:
   git clone https://github.com/batrisyiaYazid/csc649-group02-car-rental.git
   cd csc649-group02-car-rental
2. Install the packages:
   pip install -r requirements.txt
3. Copy `.env.example` to `.env` and add your own API key:
   GEMINI_API_KEY=your_key_here
4. Start the app:
   [e.g. streamlit run app/app.py]
5. Open [http://localhost:8501].

# Architecture

The chatbox uses retrieval plus prompt injection 
The user's question is matched with our custom car rental FAQ datasets

```mermaid
flowchart TD
   U["User"] --> UI["Frontend: app/app.py"]
   UI --> BC["Backend client: app/backend_client.py"]
   BC --> CB["Chatbot logic: src/chatbot.py"]
   CB --> R["Retrieval: src/retrieval.py"]
   D[("Dataset: data/car_rental_faq.csv")] --> R
   R -->|"closest Q&A pairs"| P["Prompt builder: src/prompts.py"]
   P -->|"system prompt + context + question"| M["LLM / API"]
   M --> CB
   CB -->|"answer"| UI
   UI --> U
```

# System Flow

User question
   ↓
Frontend (app/app.py)
   ↓
Backend client (app/backend_client.py)
   ↓
Chatbot logic (src/chatbot.py)
   ↓
Retrieval (src/retrieval.py): find the closest questions in data/car_rental_faq.csv
   ↓
Prompt: instructions + retrieved Q&A as context + user question
   ↓
LLM: [Gemini 3.8 Flash]
   ↓
Answer shown in the chat interface

# Folders structure

csc649-group02-car-rental/
├── app/           # Frontend (UI)
├── data/          # Custom dataset and sources
├── src/           # Backend: retrieval, prompts model integration
├── tests/         # Test questions and test script
├── docs/          # Diagrams, slides, screenshots meeting notes
├── .env.example   # Names of required settings (no real keys)
├── requirements.txt
└── README.md

# Dataset description

- File: data/[filename].csv, with columns "Question" and "Answer"
- Number of Q&A pairs: [at least 30]
- Topics covered: [booking, pricing, deposit, insurance, return policy, ...]
- Source: written by the team / summarised from [cite websites]
- No personal data (names, IC numbers, phone numbers)
- Preprocessing: [lowercasing, removing duplicates, ...]

# Model Details
- Model/API: The chatbot uses Google Gemini 3.8 Flash as the intended generative AI model, integrated through the Google GenAI Python SDK.

- Why chosen: 1. Free-tier availability: Provides an accessible option for student development and testing, subject to API usage limits.
2. Fast response generation: Suitable for interactive chatbot conservations.
3. Easy integration: Can be integrated into the existing Python application using the Google GenAI SDK.
4. Natural language understanding: Support conversational responses and can help the chatbot understand user's questions.
  
- Parameters: [temperature, max tokens, top-k retrieved answers]
- Method: retrieval of the closest question + context injection into the prompt. [Fine-tuning: not used]
- What the bot does when it cannot answer: [says it doesn't know / refers the user to the rental company]

# Limitation
- Only answers question in the datasets (Q&A pairs).
- May give wrong answers that outside the domain.

# GenAI use

- Tools used: [Claude / ChatGPT / Gemini]
- What for: [Expalining the task, debugging Git errors, ..]
- What we did ourselves: [...]
- FSKM GenAI declaration completes: [yes/no]
