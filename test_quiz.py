"""Check the quiz tool schema, parsing and scoring. No API key or internet needed."""

import copy

import pytest
from anthropic.types import Message

from quiz import CREATE_QUIZ_TOOL, Question, QuizError, create_quiz, parse_quiz, score
from search import Chunk

SAMPLE_QUESTIONS = [
    {
        "question": "What does BM25 rank?",
        "options": ["Images", "Text chunks", "Users", "API keys"],
        "correct_index": 1,
        "explanation": "BM25 scores text by the keywords it shares with the question.",
    },
    {
        "question": "What does tool_choice control?",
        "options": ["Price", "Speed", "Language", "Whether Claude must call a tool"],
        "correct_index": 3,
        "explanation": "It can force Claude to call a specific tool.",
    },
    {
        "question": "What is a chunk?",
        "options": ["A piece of a note", "A model", "A prompt", "A key"],
        "correct_index": 0,
        "explanation": "Notes are split into chunks by heading.",
    },
]


def make_response(questions, stop_reason="tool_use") -> Message:
    """Build the same Message object the SDK returns, without calling the API."""
    return Message.model_validate(
        {
            "id": "msg_test",
            "type": "message",
            "role": "assistant",
            "model": "test-model",
            "content": [
                {
                    "type": "tool_use",
                    "id": "toolu_test",
                    "name": "create_quiz",
                    "input": {"questions": questions},
                }
            ],
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1},
        }
    )


class FakeClient:
    """Stands in for anthropic.Anthropic() and records the request."""

    def __init__(self, response):
        self.messages = self
        self.response = response
        self.request = None

    def create(self, **request):
        self.request = request
        return self.response


# --- Tool schema ---


def test_schema_describes_a_list_of_questions():
    schema = CREATE_QUIZ_TOOL["input_schema"]
    question = schema["properties"]["questions"]["items"]

    assert CREATE_QUIZ_TOOL["name"] == "create_quiz"
    assert schema["required"] == ["questions"]
    assert schema["properties"]["questions"]["type"] == "array"
    assert set(question["properties"]) == {
        "question",
        "options",
        "correct_index",
        "explanation",
    }
    assert question["properties"]["options"]["items"] == {"type": "string"}
    assert question["properties"]["correct_index"]["enum"] == [0, 1, 2, 3]


def test_schema_follows_the_strict_mode_rules():
    schema = CREATE_QUIZ_TOOL["input_schema"]
    question = schema["properties"]["questions"]["items"]

    assert CREATE_QUIZ_TOOL["strict"] is True
    # Strict mode needs both of these on every object.
    for part in (schema, question):
        assert part["additionalProperties"] is False
        assert set(part["required"]) == set(part["properties"])


# --- Tool response -> questions ---


def test_sample_response_becomes_questions():
    questions = parse_quiz(make_response(SAMPLE_QUESTIONS), count=3)

    assert len(questions) == 3
    assert questions[0] == Question(
        question="What does BM25 rank?",
        options=("Images", "Text chunks", "Users", "API keys"),
        correct_index=1,
        explanation="BM25 scores text by the keywords it shares with the question.",
    )


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("options", ["only", "three", "options"]),
        ("options", ["same", "same", "c", "d"]),
        ("options", "abcd"),
        ("correct_index", 4),
        ("correct_index", -1),
        ("correct_index", "1"),
        ("correct_index", True),
        ("question", "  "),
        ("explanation", None),
    ],
)
def test_bad_question_is_rejected(field, bad_value):
    questions = copy.deepcopy(SAMPLE_QUESTIONS)
    questions[0][field] = bad_value

    with pytest.raises(QuizError):
        parse_quiz(make_response(questions), count=3)


def test_missing_field_is_rejected():
    questions = copy.deepcopy(SAMPLE_QUESTIONS)
    del questions[0]["explanation"]

    with pytest.raises(QuizError):
        parse_quiz(make_response(questions), count=3)


def test_wrong_number_of_questions_is_rejected():
    with pytest.raises(QuizError):
        parse_quiz(make_response(SAMPLE_QUESTIONS), count=5)


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_unfinished_response_is_rejected(stop_reason):
    with pytest.raises(QuizError):
        parse_quiz(make_response(SAMPLE_QUESTIONS, stop_reason), count=3)


def test_response_without_a_tool_call_is_rejected():
    response = make_response(SAMPLE_QUESTIONS)
    response.content = []

    with pytest.raises(QuizError):
        parse_quiz(response, count=3)


# --- Request ---


def test_request_forces_the_tool_and_sends_every_chunk():
    client = FakeClient(make_response(SAMPLE_QUESTIONS))
    chunks = [Chunk("a.md", "One", "first text"), Chunk("a.md", "Two", "second text")]

    questions = create_quiz(client, "test-model", chunks, count=3)

    assert len(questions) == 3
    assert client.request["model"] == "test-model"
    assert client.request["tools"] == [CREATE_QUIZ_TOOL]
    assert client.request["tool_choice"]["type"] == "tool"
    assert client.request["tool_choice"]["name"] == "create_quiz"
    prompt = client.request["messages"][0]["content"]
    assert "first text" in prompt
    assert "second text" in prompt
    assert "3" in prompt


# --- Score ---


@pytest.mark.parametrize(
    ("answers", "expected"),
    [([1, 3, 0], 3), ([1, 0, 0], 2), ([None, None, None], 0), ([None, None, 0], 1)],
)
def test_score_counts_correct_answers(answers, expected):
    questions = parse_quiz(make_response(SAMPLE_QUESTIONS), count=3)

    assert score(questions, answers) == expected
