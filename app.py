"""study-assistant: ask questions about your course notes and get sourced answers."""

import os
from collections import Counter
from pathlib import Path

import anthropic
import streamlit as st
from dotenv import load_dotenv

from search import Chunk, NoteIndex, load_notes

BASE_DIR = Path(__file__).parent
NOTES_DIR = BASE_DIR / "notes"

# Haiku is cheap and enough for short answers. For stronger answers, try "claude-sonnet-5-6".
MODEL = "claude-haiku-5-5"
DONT_KNOW = "I don't know from my notes"
SYSTEM_PROMPT = f"""You answer questions using the user's study notes.
- Answer only from the notes provided. Do not use outside knowledge.
- Name the source note (its file name) for each point.
- If the answer isn't in the notes, say exactly: "{DONT_KNOW}"."""


# Rebuilds only when the notes change, because Streamlit reruns this file on every click.
@st.cache_resource(max_entries=1)
def build_index(notes: dict[str, str]) -> NoteIndex:
    return NoteIndex(notes)


def ask_claude(question: str, chunks: list[Chunk]) -> str:
    """Send the question and the chunks to Claude and return its answer."""
    notes = "\n\n".join(
        f'<note file="{chunk.file}" heading="{chunk.heading}">\n{chunk.text}\n</note>'
        for chunk in chunks
    )
    response = anthropic.Anthropic().messages.create(
        model=MODEL,
        max_tokens=16000,  # An upper limit that includes Claude's thinking.
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"{notes}\n\nQuestion: {question}"}],
    )
    if response.stop_reason == "refusal":
        return "Claude declined to answer this question."
    # The response can also hold thinking blocks, so keep only the text.
    answer = "".join(block.text for block in response.content if block.type == "text")
    if response.stop_reason == "max_tokens":
        answer += "\n\n*(The answer was cut off because it was too long.)*"
    return answer


def show_answer(question: str, chunks: list[Chunk]) -> None:
    """Show Claude's answer, or a clear message when there can't be one."""
    st.subheader("Answer")
    if not chunks:
        st.markdown(DONT_KNOW)
        return
    if not os.getenv("ANTHROPIC_API_KEY"):
        st.warning("Add ANTHROPIC_API_KEY to your .env file to get an answer.")
        return
    try:
        with st.spinner("Asking Claude..."):
            answer = ask_claude(question, chunks)
    except anthropic.AuthenticationError:
        st.error("Claude rejected the API key. Check ANTHROPIC_API_KEY in your .env file.")
    except anthropic.RateLimitError:
        st.error("Too many requests. Wait a minute and try again.")
    except anthropic.APIStatusError as error:
        st.error(f"Claude returned an error: {error.message}")
    except anthropic.APIConnectionError:
        st.error("Could not reach Claude. Check your internet connection.")
    else:
        st.markdown(answer)


def show_chunks(chunks: list[Chunk]) -> None:
    """Show the chunks the search found, with their file name and heading."""
    st.subheader("Chunks found in your notes")
    if not chunks:
        st.info("No chunk shares a word with this question.")
    for chunk in chunks:
        with st.container(border=True):
            st.markdown(f"**`{chunk.file}`** · {chunk.heading}")
            st.markdown(chunk.text)


def show_chunk_counts(notes: dict[str, str], index: NoteIndex) -> None:
    chunk_counts = Counter(chunk.file for chunk in index.chunks)
    # A Markdown table avoids st.dataframe, which needs pandas.
    table = ["| File | Words | Chunks |", "| --- | ---: | ---: |"]
    for name, text in notes.items():
        table.append(f"| `{name}` | {len(text.split())} | {chunk_counts[name]} |")

    st.subheader("Chunks per file")
    st.markdown("\n".join(table))
    st.markdown(f"**Total chunks: {len(index.chunks)}**")


def main() -> None:
    load_dotenv(BASE_DIR / ".env")

    st.set_page_config(page_title="study-assistant")
    st.title("study-assistant")

    # Only check that the key exists. Never display it.
    if os.getenv("ANTHROPIC_API_KEY"):
        st.success("ANTHROPIC_API_KEY is loaded.")
    else:
        st.warning("ANTHROPIC_API_KEY is missing. Add it to your .env file.")

    notes = load_notes(NOTES_DIR)
    if not notes:
        st.info("No .md or .txt files found in the notes folder.")
        return
    index = build_index(notes)

    # A form waits for the Ask button, so Claude is only called when you ask.
    with st.form("question_form"):
        question = st.text_input("Ask a question about your notes")
        asked = st.form_submit_button("Ask")
    if asked and question.strip():
        chunks = index.search(question)
        show_answer(question, chunks)
        show_chunks(chunks)

    show_chunk_counts(notes, index)


if __name__ == "__main__":
    main()
