from pathlib import Path

import streamlit as st

from backend_client import BACKEND_AVAILABLE, ask


# --------------------------------------------------
# 1. CHATBOT CONFIGURATION
# --------------------------------------------------

BOT_NAME = "RentGPT"
TAGLINE = "Your car rental assistant"

WELCOME = (
    "Hi! I'm **RentGPT**. Ask me about renting a car: "
    "booking, available cars, payments, cancellations and more."
)

# Suggestions now match data/sample_qa.csv
SUGGESTIONS = [
    "What cars are available?",
    "How can I book a car?",
    "What payment methods are accepted?",
    "Can I cancel my booking?",
    "Do you offer daily rental?",
    "Where can I collect the car?",
]

ASSETS = Path(__file__).parent / "assets"
BOT_AVATAR = str(ASSETS / "bot_avatar.png")

WHEEL_SVG = (
    '<svg width="30" height="30" viewBox="0 0 32 32" fill="none" stroke="#fff" '
    'stroke-width="2.2" stroke-linecap="round">'
    '<circle cx="16" cy="16" r="10.5"/>'
    '<circle cx="16" cy="16" r="2.6" fill="#fff" stroke="none"/>'
    '<path d="M5.8 14.2c3.2.4 6.2 1 8 1.8M26.2 14.2c-3.2.4-6.2 1-8 1.8M16 18.6V26.2"/>'
    '</svg>'
)


# --------------------------------------------------
# 2. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title=f"{BOT_NAME} | Car Rental Chatbot",
    page_icon=BOT_AVATAR,
    layout="centered",
)


# --------------------------------------------------
# 3. CUSTOM CSS (dark teal gradient, Inter font)
# --------------------------------------------------
# Note: the CSS lines start at the left edge on purpose. Indented HTML inside
# st.markdown can be shown as a code block instead of being applied.

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

.stApp, .stApp p, .stApp h1, .stApp h2, .stApp h3, .stApp label, .stApp textarea {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background:
      radial-gradient(900px 500px at 8% -5%, rgba(20,184,166,.40), transparent 60%),
      radial-gradient(800px 500px at 100% 105%, rgba(6,182,212,.28), transparent 60%),
      #070909;
}

.block-container { padding-top: 2rem; max-width: 820px; }

.hero {
    display: flex; align-items: center; gap: 14px;
    padding: 1.2rem 1.4rem; border-radius: 18px; color: #fff; margin-bottom: 1.2rem;
    background: linear-gradient(120deg, #2dd4bf 0%, #0d9488 40%, #0e7490 70%, #0b1f24 100%);
    border: 1px solid rgba(94,234,212,.5);
    box-shadow: 0 0 26px rgba(20,184,166,.30);
}
.hero h2 { margin: 0; font-size: 1.6rem; font-weight: 700; color: #fff; }
.hero p  { margin: .15rem 0 0; opacity: .9; }
.logo {
    width: 48px; height: 48px; border-radius: 14px; flex: none;
    display: flex; align-items: center; justify-content: center;
    background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.35);
}

[data-testid="stChatMessage"] {
    background: #121616; border: 1px solid #1b3a37;
    border-radius: 16px; padding: .8rem 1rem; margin-bottom: .6rem;
}
[data-testid="stSidebar"] { background: #0d1111; border-right: 1px solid #134e4a; }

.stButton > button {
    background: #141818; color: #99f6e4; border: 1px solid #14b8a6;
    border-radius: 12px; transition: all .15s ease;
}
.stButton > button:hover { background: #14b8a6; color: #041f1d; }

.source-tag { font-size: .78rem; opacity: .7; margin-top: .3rem; }
footer { visibility: hidden; }
"""

st.markdown("<style>" + CSS + "</style>", unsafe_allow_html=True)


# --------------------------------------------------
# 4. INITIALIZE CHAT HISTORY
# --------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": WELCOME,
            "source": None,
        }
    ]

if "pending" not in st.session_state:
    st.session_state.pending = None


# --------------------------------------------------
# 5. SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.header(BOT_NAME)

    st.caption("CSC649 Group Project - Car Rental Chatbot")

    show_sources = st.toggle(
        "Show matched dataset entry",
        value=True,
        help="Displays which Q&A entry the answer was based on, if the backend provides it.",
    )

    st.divider()

    st.subheader("Try asking")

    for i, text in enumerate(SUGGESTIONS):

        if st.button(
            text,
            key=f"sugg_{i}",
            use_container_width=True,
        ):
            st.session_state.pending = text

    st.divider()

    if st.button(
        "Clear conversation",
        icon=":material/delete:",
        use_container_width=True,
    ):

        st.session_state.messages = [
            {
                "role": "assistant",
                "content": WELCOME,
                "source": None,
            }
        ]

        st.session_state.pending = None

        st.rerun()

    st.caption(
        "Information only. For binding prices and terms, "
        "please confirm with the rental company."
    )


# --------------------------------------------------
# 6. CHATBOT HEADER
# --------------------------------------------------

st.markdown(
    f'<div class="hero"><div class="logo">{WHEEL_SVG}</div>'
    f'<div><h2>{BOT_NAME}</h2><p>{TAGLINE}</p></div></div>',
    unsafe_allow_html=True,
)


# --------------------------------------------------
# 7. CHECK BACKEND CONNECTION
# --------------------------------------------------

if not BACKEND_AVAILABLE:

    st.info(
        "Demo mode: backend (src/chatbot.py) not connected yet.",
        icon=":material/info:",
    )


# --------------------------------------------------
# 8. DISPLAY CHAT HISTORY
# --------------------------------------------------

for msg in st.session_state.messages:

    with st.chat_message(
        msg["role"],
        avatar=BOT_AVATAR if msg["role"] == "assistant" else "user",
    ):

        st.markdown(msg["content"])

        if show_sources and msg.get("source"):

            st.markdown(
                f'<div class="source-tag">Based on: {msg["source"]}</div>',
                unsafe_allow_html=True,
            )


# --------------------------------------------------
# 9. QUICK QUESTIONS (only before the first question)
# --------------------------------------------------

if len(st.session_state.messages) == 1:

    st.markdown("**Quick questions**")

    cols = st.columns(2)

    for i, text in enumerate(SUGGESTIONS):

        if cols[i % 2].button(
            text,
            key=f"quick_{i}",
            use_container_width=True,
        ):
            st.session_state.pending = text


# --------------------------------------------------
# 10. USER INPUT
# --------------------------------------------------

typed = st.chat_input("Ask about car rental...")

prompt = typed or st.session_state.pending

st.session_state.pending = None


# --------------------------------------------------
# 11. PROCESS USER QUESTION
# --------------------------------------------------

if prompt:

    # Prepare conversation history
    history = [
        {
            "role": m["role"],
            "content": m["content"],
        }
        for m in st.session_state.messages
    ]

    # Display user message
    st.session_state.messages.append(
        {
            "role": "user",
            "content": prompt,
            "source": None,
        }
    )

    with st.chat_message("user", avatar="user"):
        st.markdown(prompt)

    # Get chatbot response
    with st.chat_message("assistant", avatar=BOT_AVATAR):

        with st.spinner("Checking rental information..."):

            result = ask(prompt, history)

        if result.get("error"):

            st.error(result["answer"])

            with st.expander("Technical details (for developers)"):
                st.code(result.get("detail", "No details available"))

        else:

            st.markdown(result["answer"])

            if show_sources and result.get("source"):

                st.markdown(
                    f'<div class="source-tag">Based on: {result["source"]}</div>',
                    unsafe_allow_html=True,
                )

    # Save assistant response
    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": result["answer"],
            "source": result.get("source"),
        }
    )