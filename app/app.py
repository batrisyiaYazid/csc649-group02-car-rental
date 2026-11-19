import streamlit as st

from backend_client import BACKEND_AVAILABLE, ask

BOT_NAME = "RentGPT"
TAGLINE = "Your car rental assistant"
WELCOME = (
    "Hi! I'm **RentGPT*. Ask me about renting a car: booking, prices, "
    "deposits, insurance, fuel, mileage, returns and more."
)
SUGGESTIONS = [
    "What documents do I need to rent a car?",
    "How much is the security deposit?",
    "Is insurance included in the rental price?",
    "What happens if I return the car late?",
    "Can I cancel or change my booking?",
    "What is the fuel policy?",
]

st.set_page_config(page_title=f"{BOT_NAME} | Car Rental Chatbot", page_icon="🚗", layout="centered")

st.markdown(
    """
    <style>
      .block-container {padding-top: 2rem; max-width: 820px;}
      .hero {
        background: linear-gradient(135deg, #0f766e 0%, #134e4a 100%);
        color: white; padding: 1.2rem 1.5rem; border-radius: 14px; margin-bottom: 1rem;
      }
      .hero h1 {margin: 0; font-size: 1.7rem; color: white;}
      .hero p {margin: .2rem 0 0 0; opacity: .9;}
      .source-tag {font-size: .78rem; opacity: .7; margin-top: .3rem;}
      footer {visibility: hidden;}
    </style>
    """,
    unsafe_allow_html=True,
)

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": WELCOME, "source": None}]
if "pending" not in st.session_state:
    st.session_state.pending = None

with st.sidebar:
    st.header("🚗 " + BOT_NAME)
    st.caption("CSC649 Group Project - Car Rental Chatbot")
    show_sources = st.toggle("Show matched dataset entry", value=True,
                             help="Displays which Q&A entry the answer was based on, if the backend provides it.")
    st.divider()
    st.subheader("Try asking")
    for i, text in enumerate(SUGGESTIONS):
        if st.button(text, key=f"sugg_{i}", use_container_width=True):
            st.session_state.pending = text
    st.divider()
    if st.button("🗑️ Clear conversation", use_container_width=True):
        st.session_state.messages = [{"role": "assistant", "content": WELCOME, "source": None}]
        st.session_state.pending = None
        st.rerun()
    st.caption(
        "Information only. For binding prices and terms, please confirm with the rental company."
    )

st.markdown(
    f'<div class="hero"><h1>🚗 {BOT_NAME}</h1><p>{TAGLINE}</p></div>',
    unsafe_allow_html=True,
)
if not BACKEND_AVAILABLE:
    st.info("Demo mode: backend (src/chatbot.py) not connected yet.", icon="ℹ️")


for msg in st.session_state.messages:
    with st.chat_message(msg["role"], avatar="🧑" if msg["role"] == "user" else "🚗"):
        st.markdown(msg["content"])
        if show_sources and msg.get("source"):
            st.markdown(f'<div class="source-tag">Based on: {msg["source"]}</div>', unsafe_allow_html=True)

typed = st.chat_input("Ask about car rental...")
prompt = typed or st.session_state.pending
st.session_state.pending = None

if prompt:
    history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages]
    st.session_state.messages.append({"role": "user", "content": prompt, "source": None})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar="🚗"):
        with st.spinner("Checking rental information..."):
            result = ask(prompt, history)
        if result.get("error"):
            st.error(result["answer"])
        else:
            st.markdown(result["answer"])
            if show_sources and result.get("source"):
                st.markdown(f'<div class="source-tag">Based on: {result["source"]}</div>', unsafe_allow_html=True)

    st.session_state.messages.append(
        {"role": "assistant", "content": result["answer"], "source": result.get("source")}
    )
