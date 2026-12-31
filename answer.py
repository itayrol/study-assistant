"""Answer a question from note chunks with Claude. Used by both the app and the eval."""

import anthropic

from search import Chunk, format_chunks

# Haiku is cheap and enough for short answers. For stronger answers, try "claude-sonnet-5-6",
# but that model rejects the forced tool_choice in quiz.py with a 400 error.
MODEL = "claude-haiku-5-5"
DONT_KNOW = "I don't know from my notes"
SYSTEM_PROMPT = f"""You answer questions using the user's study notes.
- Answer only from the notes provided. Do not use outside knowledge.
- Name the source note (its file name) for each point.
- If the answer isn't in the notes, say exactly: "{DONT_KNOW}"."""


def answer_question(question: str, chunks: list[Chunk]) -> str:
    """Return Claude's answer, or the "I don't know" line when the search found nothing."""
    if not chunks:
        return DONT_KNOW
    return ask_claude(question, chunks)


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
