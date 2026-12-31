"""Turn one note into a multiple-choice quiz, using a tool that Claude must call."""

from dataclasses import dataclass

import anthropic
from anthropic.types import Message

from search import Chunk, format_chunks

MIN_QUESTIONS = 3
MAX_QUESTIONS = 5
OPTION_COUNT = 4

# This tool is never run. Its schema makes Claude return the quiz as structured data.
CREATE_QUIZ_TOOL = {
    "name": "create_quiz",
    "description": "Create a multiple-choice quiz from the user's study note.",
    "strict": True,  # The API makes Claude's input match the schema below.
    "input_schema": {
        "type": "object",
        "properties": {
            "questions": {
                "type": "array",
                "description": "The quiz questions, as many as the user asked for.",
                "items": {
                    "type": "object",
                    "properties": {
                        "question": {"type": "string"},
                        "options": {
                            "type": "array",
                            # Strict mode can't enforce a length, so parse_quiz checks it.
                            "description": "Exactly four different answers, only one correct.",
                            "items": {"type": "string"},
                        },
                        "correct_index": {
                            "type": "integer",
                            "enum": list(range(OPTION_COUNT)),
                            "description": "Position of the correct option, starting at 0.",
                        },
                        "explanation": {
                            "type": "string",
                            "description": "One or two sentences on why the answer is correct.",
                        },
                    },
                    "required": ["question", "options", "correct_index", "explanation"],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["questions"],
        "additionalProperties": False,
    },
}

SYSTEM_PROMPT = """You write multiple-choice quizzes from the user's study note.
- Base every question, answer and explanation only on the note provided. Do not use outside knowledge.
- Make the wrong options believable, but clearly wrong according to the note.
- Vary the position of the correct option.
- In explanations, never refer to an option by its letter or number."""


class QuizError(Exception):
    """Claude's response could not be used as a quiz. The message is safe to show."""


@dataclass(frozen=True)
class Question:
    question: str
    options: tuple[str, ...]
    correct_index: int
    explanation: str


def is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def parse_question(data: dict) -> Question:
    """Check one question from the tool input and convert it to a Question."""
    try:
        question = data["question"]
        options = data["options"]
        correct_index = data["correct_index"]
        explanation = data["explanation"]
    except (KeyError, TypeError) as error:
        raise QuizError("Claude returned an incomplete question. Try again.") from error

    if not is_text(question) or not is_text(explanation):
        raise QuizError("Claude returned a question with missing text. Try again.")
    if (
        not isinstance(options, list)
        or len(options) != OPTION_COUNT
        or not all(is_text(option) for option in options)
        or len(set(options)) != OPTION_COUNT
    ):
        raise QuizError(f"Claude didn't return {OPTION_COUNT} different options. Try again.")
    # type() rather than isinstance(), because True counts as an int in Python.
    if type(correct_index) is not int or not 0 <= correct_index < OPTION_COUNT:
        raise QuizError("Claude returned an invalid correct answer. Try again.")
    return Question(question, tuple(options), correct_index, explanation)


def parse_quiz(response: Message, count: int) -> list[Question]:
    """Find the create_quiz call in Claude's response and return its questions."""
    if response.stop_reason == "refusal":
        raise QuizError("Claude declined to create a quiz from this note.")
    if response.stop_reason == "max_tokens":
        raise QuizError("The quiz was cut off because it was too long. Try fewer questions.")

    for block in response.content:
        if block.type == "tool_use" and block.name == CREATE_QUIZ_TOOL["name"]:
            questions = block.input.get("questions")
            break
    else:
        raise QuizError("Claude didn't return a quiz. Try again.")

    if not isinstance(questions, list) or len(questions) != count:
        raise QuizError(f"Claude didn't return exactly {count} questions. Try again.")
    return [parse_question(data) for data in questions]


def create_quiz(
    client: anthropic.Anthropic, model: str, chunks: list[Chunk], count: int
) -> list[Question]:
    """Ask Claude for a quiz about these chunks. The only function here that calls the API."""
    response = client.messages.create(
        model=model,
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        tools=[CREATE_QUIZ_TOOL],
        # Claude must call this tool, and only once.
        tool_choice={
            "type": "tool",
            "name": CREATE_QUIZ_TOOL["name"],
            "disable_parallel_tool_use": True,
        },
        messages=[
            {
                "role": "user",
                "content": f"{format_chunks(chunks)}\n\nCreate a quiz with exactly {count} questions.",
            }
        ],
    )
    return parse_quiz(response, count)


def score(questions: list[Question], answers: list[int | None]) -> int:
    """Count correct answers. None means the question was not answered."""
    return sum(
        answer == question.correct_index
        for question, answer in zip(questions, answers, strict=True)
    )
