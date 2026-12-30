"""study-assistant: load course notes, split them into chunks, show the counts."""

import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
NOTES_DIR = BASE_DIR / "notes"
NOTE_SUFFIXES = {".md", ".txt"}
CHUNK_WORDS = 300
MIN_CHUNK_WORDS = 50


def load_notes(folder: Path) -> dict[str, str]:
    """Return {filename: text} for every .md and .txt file in folder."""
    if not folder.is_dir():
        return {}
    return {
        path.name: path.read_text(encoding="utf-8")
        for path in sorted(folder.iterdir())
        if path.is_file() and path.suffix.lower() in NOTE_SUFFIXES
    }


def chunk_text(text: str) -> list[str]:
    """Split text into chunks of about CHUNK_WORDS words."""
    words = text.split()
    chunks = [words[i : i + CHUNK_WORDS] for i in range(0, len(words), CHUNK_WORDS)]
    # A tiny leftover has too little context to be useful, so join it to the previous chunk.
    if len(chunks) > 1 and len(chunks[-1]) < MIN_CHUNK_WORDS:
        leftover = chunks.pop()
        chunks[-1].extend(leftover)
    return [" ".join(chunk) for chunk in chunks]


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

    # A Markdown table avoids st.dataframe, which needs pandas and numpy.
    table = ["| File | Words | Chunks |", "| --- | ---: | ---: |"]
    total_chunks = 0
    for name, text in notes.items():
        chunk_count = len(chunk_text(text))
        total_chunks += chunk_count
        table.append(f"| `{name}` | {len(text.split())} | {chunk_count} |")

    st.subheader("Chunks per file")
    st.markdown("\n".join(table))
    st.markdown(f"**Total chunks: {total_chunks}**")


if __name__ == "__main__":
    main()
