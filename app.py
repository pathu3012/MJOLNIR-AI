

import streamlit as st
from groq import Groq
from dotenv import load_dotenv
from pathlib import Path
import os
import json
import uuid
import base64
import streamlit.components.v1 as components

# ---------------- CONFIGURATION ----------------

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "chats.json"

THOR_AVATAR = str(BASE_DIR / "images" / "thor_avatar.png")
MJOLNIR_AVATAR = str(BASE_DIR / "images" / "mjolnir_hammer_avatar.png")

load_dotenv(BASE_DIR / ".env")
api_key = os.getenv("GROQ_API_KEY")

st.set_page_config(
    page_title="MJOLNIR AI",
    page_icon="⚡",
    layout="wide"
)

client = Groq(api_key=api_key) if api_key else None


# ---------------- CHAT STORAGE ----------------

def load_chats():
    if DATA_FILE.exists():
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as file:
                data = json.load(file)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []
    return []


if "chats" not in st.session_state:
    st.session_state.chats = load_chats()

if "active_chat_id" not in st.session_state:
    st.session_state.active_chat_id = None

if "confirm_clear" not in st.session_state:
    st.session_state.confirm_clear = False


def save_chats():
    temp_file = DATA_FILE.with_suffix(".tmp")

    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(
            st.session_state.chats,
            file,
            indent=4,
            ensure_ascii=False
        )

    temp_file.replace(DATA_FILE)


def get_active_chat():
    for chat in st.session_state.chats:
        if chat["id"] == st.session_state.active_chat_id:
            return chat
    return None


# ---------------- COPY RESPONSE ----------------

def copy_button(content, key):
    encoded = base64.b64encode(
        content.encode("utf-8")
    ).decode("ascii")

    html = f"""
    <button id="copy_{key}"
        style="
            background:#286b3c;
            color:white;
            border:1px solid #438b55;
            border-radius:8px;
            padding:7px 14px;
            cursor:pointer;
            font-size:13px;
        ">
        📋 Copy response
    </button>

    <script>
    const button = document.getElementById("copy_{key}");

    button.addEventListener("click", async () => {{
        const encoded = "{encoded}";
        const bytes = Uint8Array.from(
            atob(encoded), c => c.charCodeAt(0)
        );
        const content = new TextDecoder().decode(bytes);

        try {{
            await navigator.clipboard.writeText(content);
            button.innerText = "✅ Copied!";
        }} catch (error) {{
            button.innerText = "Copy unavailable";
        }}
    }});
    </script>
    """

    components.html(html, height=45)


# ---------------- THEME ----------------

st.markdown("""
<style>

.stApp {
    background: linear-gradient(
        135deg,
        #020804,
        #092313,
        #102d19
    );
    color: #e5f5e8;
}

h1 {
    color: #dce8df !important;
    letter-spacing: 5px;
    font-weight: 700;
}

h2, h3 {
    color: #55b878 !important;
}

p, label {
    color: #d5e8d9;
}

[data-testid="stChatMessage"] {
    background: #102b1a;
    border: 1px solid #287a45;
    border-radius: 16px;
    padding: 16px;
    margin-bottom: 14px;
}

[data-testid="stChatInput"] {
    background: #102313;
    border: 1px solid #438b55;
    border-radius: 16px;
}

section[data-testid="stSidebar"] {
    background: #07180d;
    border-right: 1px solid #285c39;
}

.stButton button {
    background: #286b3c;
    color: white;
    border: 1px solid #438b55;
    border-radius: 12px;
    font-weight: bold;
}

.stButton button:hover {
    background: #3c8752;
    color: white;
}

</style>
""", unsafe_allow_html=True)


# ---------------- SIDEBAR ----------------

with st.sidebar:

    st.title("⚡ MJOLNIR")
    st.caption("YOUR PERSONAL AI ASSISTANT")

    if st.button("➕ New Chat", use_container_width=True):
        st.session_state.active_chat_id = None
        st.rerun()

    st.divider()

    # Clear all history
    st.subheader("🗑️ Manage History")

    if st.button("Clear All Chat History", use_container_width=True):
        st.session_state.confirm_clear = True
        st.rerun()

    if st.session_state.confirm_clear:

        st.warning("Are you sure? All saved conversations will be deleted.")

        col1, col2 = st.columns(2)

        with col1:
            if st.button("Yes, Clear", key="confirm_delete_all"):
                st.session_state.chats = []
                st.session_state.active_chat_id = None
                st.session_state.confirm_clear = False
                save_chats()
                st.rerun()

        with col2:
            if st.button("Cancel", key="cancel_delete_all"):
                st.session_state.confirm_clear = False
                st.rerun()

    st.divider()

    # Search chats
    st.subheader("🔍 Search Chats")

    search_query = st.text_input(
        "Find a conversation",
        placeholder="Search your chats..."
    ).strip().lower()

    st.divider()
    st.subheader("💬 Chat History")

    if st.session_state.chats:

        filtered_chats = []

        for chat in reversed(st.session_state.chats):

            title = chat.get("title", "New Chat")

            searchable_text = title + " " + " ".join(
                message.get("content", "")
                for message in chat.get("messages", [])
            )

            if search_query in searchable_text.lower():
                filtered_chats.append(chat)

        if filtered_chats:

            for chat in filtered_chats:

                chat_id = chat["id"]

                col1, col2 = st.columns([0.78, 0.22])

                with col1:

                    if st.button(
                        f"💬 {chat.get('title', 'New Chat')[:22]}",
                        key=f"open_{chat_id}",
                        use_container_width=True
                    ):
                        st.session_state.active_chat_id = chat_id
                        st.rerun()

                with col2:

                    if st.button(
                        "🗑️",
                        key=f"delete_{chat_id}",
                        help="Delete this chat"
                    ):

                        st.session_state.chats = [
                            c for c in st.session_state.chats
                            if c["id"] != chat_id
                        ]

                        if st.session_state.active_chat_id == chat_id:
                            st.session_state.active_chat_id = None

                        save_chats()
                        st.rerun()

                with st.expander("✏️ Rename chat"):

                    new_name = st.text_input(
                        "Chat name",
                        value=chat.get("title", "New Chat"),
                        key=f"rename_{chat_id}"
                    )

                    if st.button(
                        "Save Name",
                        key=f"save_{chat_id}"
                    ):

                        if new_name.strip():
                            chat["title"] = new_name.strip()
                            save_chats()
                            st.rerun()
                        else:
                            st.warning("Enter a chat name.")

        else:
            st.info("No matching conversations found.")

    else:
        st.caption("No previous chats yet.")

    st.divider()
    st.caption("Powered by Groq AI")


# ---------------- MAIN SCREEN ----------------

st.title("⚡ MJOLNIR")
st.caption("The Power of AI — Your Intelligent Assistant")

active_chat = get_active_chat()

if active_chat:
    messages = active_chat["messages"]
else:
    messages = []

if not messages:
    st.markdown("### 🔮 Ask anything. Explore everything.")


# ---------------- DISPLAY MESSAGES ----------------

for index, message in enumerate(messages):

    avatar = (
        THOR_AVATAR
        if message["role"] == "user"
        else MJOLNIR_AVATAR
    )

    with st.chat_message(message["role"], avatar=avatar):

        if message["role"] == "assistant":
            st.markdown(message["content"])

            copy_button(
                message["content"],
                f"{active_chat['id']}_{index}"
            )
        else:
            st.markdown(message["content"])


# ---------------- CHAT INPUT ----------------

prompt = st.chat_input("Ask MJOLNIR anything...")

if prompt:

    # Create a new conversation
    if active_chat is None:

        active_chat = {
            "id": str(uuid.uuid4()),
            "title": prompt[:35],
            "messages": []
        }

        st.session_state.chats.append(active_chat)
        st.session_state.active_chat_id = active_chat["id"]

    # Add user message
    active_chat["messages"].append({
        "role": "user",
        "content": prompt
    })

    save_chats()

    with st.chat_message("user", avatar=THOR_AVATAR):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar=MJOLNIR_AVATAR):

        if not client:

            st.error("Groq API key not found. Check your .env file.")

        else:

            try:

                with st.spinner("MJOLNIR is connecting..."):

                    response_stream = client.chat.completions.create(
                        model="openai/gpt-oss-120b",
                        messages=[
                            {
                                "role": "system",
                                "content": (
                                    "You are MJOLNIR, a friendly and intelligent "
                                    "AI assistant. Give clear, accurate and useful "
                                    "answers. Use Markdown formatting with headings, "
                                    "bullet points, numbered steps and code blocks "
                                    "when appropriate. Keep answers easy to understand."
                                )
                            },
                            *active_chat["messages"]
                        ],
                        temperature=0.7,
                        max_tokens=2048,
                        stream=True
                    )

                # Live typing animation
                def generate_response():

                    for chunk in response_stream:

                        content = chunk.choices[0].delta.content

                        if content:
                            yield content

                answer = st.write_stream(generate_response())

                # Save completed response
                active_chat["messages"].append({
                    "role": "assistant",
                    "content": answer
                })

                save_chats()

                # Copy button for new response
                copy_button(
                    answer,
                    f"new_{active_chat['id']}"
                )

            except Exception as error:

                st.error("MJOLNIR encountered an AI service error.")
                st.code(str(error))

