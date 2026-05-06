import json
import sys
from pathlib import Path

import anthropic
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "scripts"))

from APIs.call_APIs import call_apis

SOURCE_LABELS = {
    "gbif": "GBIF",
    "genbank": "GenBank",
    "mushroomobs": "Mushroom Observer",
}


@st.cache_data(ttl=3600)
def fetch(query: str) -> dict:
    return json.loads(call_apis(query))


def build_system_prompt(query: str, results: dict) -> str:
    return f"""You are a taxonomic assistant helping museum curators interpret species search results.

The following data was retrieved from taxonomic databases for the query "{query}":

{json.dumps(results, indent=2)}

Answer questions based ONLY on this data. You may use general taxonomy knowledge to explain terms and concepts, but do not invent synonyms, sources, or classifications not present in the results. If the data does not contain the answer to a question, say so clearly."""


def stream_chat(messages: list, system_prompt: str):
    client = anthropic.Anthropic()
    with client.messages.stream(
        model="claude-opus-4-7",
        max_tokens=1024,
        system=[
            {
                "type": "text",
                "text": system_prompt,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=messages,
    ) as stream:
        for text in stream.text_stream:
            yield text


st.set_page_config(page_title="Species Synonym Search", layout="wide")
st.title("Species Synonym Search")

# ── Sidebar: debug mode ───────────────────────────────────────────────────────
with st.sidebar:
    debug = st.checkbox("Debug mode")

query = st.text_input("Species name", placeholder="e.g. Amanita muscaria")

if not query.strip():
    st.stop()

# Reset chat history when a new species is searched
if st.session_state.get("last_query") != query.strip():
    st.session_state.last_query = query.strip()
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "Hi! I am a helpful museum curator assistant! Ask me anything about the results. "
                "For example: Which synonyms appear most frequently across multiple databases?"
            ),
        }
    ]

with st.spinner("Querying databases…"):
    results = fetch(query.strip())

system_prompt = build_system_prompt(query.strip(), results)

# ── Debug panel ───────────────────────────────────────────────────────────────
if debug:
    with st.expander("Debug — query, results & prompt", expanded=True):
        st.subheader("query")
        st.code(query.strip())
        st.subheader("results")
        st.json(results)
        st.subheader("system prompt")
        st.text_area("", system_prompt, height=300, disabled=True)

st.divider()

col_chat, col_results = st.columns(2)

# ── Left: chat ────────────────────────────────────────────────────────────────
with col_chat:
    st.subheader("Ask about these results")

    # Fixed-height scrollable window for chat history
    chat_window = st.container(height=500)

    with chat_window:
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    if user_input := st.chat_input("Ask a question about the results…"):
        st.session_state.messages.append({"role": "user", "content": user_input})

        with chat_window:
            with st.chat_message("user"):
                st.markdown(user_input)

            api_messages = [
                {"role": m["role"], "content": m["content"]}
                for m in st.session_state.messages
            ]

            with st.chat_message("assistant"):
                response_text = st.write_stream(stream_chat(api_messages, system_prompt))

        st.session_state.messages.append({"role": "assistant", "content": response_text})

# ── Right: JSON results ───────────────────────────────────────────────────────
with col_results:
    st.subheader("Database Results")

    for source, label in SOURCE_LABELS.items():
        data = results.get(source)
        if isinstance(data, dict):
            count = len(data)
            header = f"{label} — {count} name{'s' if count != 1 else ''} found"
        else:
            header = f"{label} — error"

        with st.expander(header):
            if isinstance(data, dict):
                st.json(data)
            else:
                st.error(data or "No data returned.")
