"""study-assistant: ask questions about your course notes and get sourced answers."""

import os
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

import anthropic
import streamlit as st
from dotenv import load_dotenv

from quiz import (
    MAX_QUESTIONS,
    MIN_QUESTIONS,
    OPTION_COUNT,
    Question,
    QuizError,
    create_quiz,
    score,
)
from search import Chunk, NoteIndex, format_chunks, load_notes

BASE_DIR = Path(__file__).parent
NOTES_DIR = BASE_DIR / "notes"

# Haiku is cheap and enough for short answers. For stronger answers, try "claude-sonnet-5-6",
# but that model rejects the forced tool_choice in quiz.py with a 400 error.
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
    response = anthropic.Anthropic().messages.create(
        model=MODEL,
        max_tokens=16000,  # An upper limit that includes Claude's thinking.
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"{format_chunks(chunks)}\n\nQuestion: {question}"}],
    )
    if response.stop_reason == "refusal":
        return "Claude declined to answer this question."
    # The response can also hold thinking blocks, so keep only the text.
    answer = "".join(block.text for block in response.content if block.type == "text")
    if response.stop_reason == "max_tokens":
        answer += "\n\n*(The answer was cut off because it was too long.)*"
    return answer


@contextmanager
def show_api_errors() -> Iterator[None]:
    """Show a clear message if the Claude call inside the with block fails."""
    try:
        yield
    except anthropic.AuthenticationError:
        st.error("Claude rejected the API key. Check ANTHROPIC_API_KEY in your .env file.")
    except anthropic.RateLimitError:
        st.error("Too many requests. Wait a minute and try again.")
    except anthropic.APIStatusError as error:
        st.error(f"Claude returned an error: {error.message}")
    except anthropic.APIConnectionError:
        st.error("Could not reach Claude. Check your internet connection.")


def show_answer(question: str, chunks: list[Chunk]) -> None:
    """Show Claude's answer, or a clear message when there can't be one."""
    st.subheader("Answer")
    if not chunks:
        st.markdown(DONT_KNOW)
        return
    if not os.getenv("ANTHROPIC_API_KEY"):
        st.warning("Add ANTHROPIC_API_KEY to your .env file to get an answer.")
        return
    with show_api_errors():
        with st.spinner("Asking Claude..."):
            answer = ask_claude(question, chunks)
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


def make_quiz(file: str, count: int, chunks: list[Chunk]) -> None:
    """Create a quiz and save it, because Streamlit forgets variables on every click."""
    st.session_state.pop("quiz", None)
    if not chunks:
        st.info("This note has no text to make a quiz from.")
        return
    if not os.getenv("ANTHROPIC_API_KEY"):
        st.warning("Add ANTHROPIC_API_KEY to your .env file to create a quiz.")
        return
    with show_api_errors():
        try:
            with st.spinner("Creating your quiz..."):
                questions = create_quiz(anthropic.Anthropic(), MODEL, chunks, count)
        except QuizError as error:
            st.error(str(error))
            return
        # A new id gives each quiz its own radio buttons, so old answers don't carry over.
        st.session_state["quiz"] = {"id": uuid4().hex, "file": file, "questions": questions}


def show_quiz(quiz: dict) -> None:
    """Show the questions, and the score once the answers are checked."""
    questions = quiz["questions"]
    st.markdown(f"Quiz from **`{quiz['file']}`**")
    with st.form(f"quiz_form_{quiz['id']}"):
        answers = [
            st.radio(
                f"{number}. {question.question}",
                range(OPTION_COUNT),
                format_func=question.options.__getitem__,
                index=None,  # Nothing is selected at first.
                key=f"quiz_{quiz['id']}_{number}",
            )
            for number, question in enumerate(questions, start=1)
        ]
        checked = st.form_submit_button("Check answers")
    if checked:
        show_results(questions, answers)


def show_results(questions: list[Question], answers: list[int | None]) -> None:
    """Show the score and explain each wrong or unanswered question."""
    st.markdown(f"**Score: {score(questions, answers)} / {len(questions)}**")
    for number, (question, answer) in enumerate(zip(questions, answers), start=1):
        if answer == question.correct_index:
            continue
        result = "Not answered" if answer is None else "Wrong"
        st.error(
            f"Question {number}: {result}. "
            f"The correct answer is: {question.options[question.correct_index]}\n\n"
            f"{question.explanation}"
        )


def show_quiz_section(notes: dict[str, str], index: NoteIndex) -> None:
    st.subheader("Quiz me")
    with st.form("quiz_setup_form"):
        file = st.selectbox("Note", list(notes))
        count = st.slider("Number of questions", MIN_QUESTIONS, MAX_QUESTIONS)
        create = st.form_submit_button("Create quiz")
    if create:
        # Use every chunk of the note, not a search, so the quiz can cover all of it.
        make_quiz(file, count, [chunk for chunk in index.chunks if chunk.file == file])
    if "quiz" in st.session_state:
        show_quiz(st.session_state["quiz"])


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

    show_quiz_section(notes, index)
    show_chunk_counts(notes, index)


if __name__ == "__main__":
    main()
