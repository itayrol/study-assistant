"""Run the real app to check the password and the limits. No API key or internet needed."""

from pathlib import Path

import pytest
import streamlit as st
from streamlit import config
from streamlit.runtime.secrets import Secrets
from streamlit.testing.v1 import AppTest

import answer
import quiz

APP_FILE = str(Path(__file__).parent / "app.py")
PASSWORD_SECRET = 'APP_PASSWORD = "pässword"'
SAMPLE_QUIZ = [quiz.Question("What is a chunk?", ("A", "B", "C", "D"), 0, "Because.")] * 3


@pytest.fixture
def open_app(monkeypatch, tmp_path):
    """Return a function that opens the app with the given secrets.toml text (None: no file)."""
    secrets_file = tmp_path / "secrets.toml"
    monkeypatch.setattr(st, "secrets", Secrets())
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("APP_PASSWORD", "")  # Streamlit copies secrets here. Restored afterwards.
    saved_files = config.get_option("secrets.files")
    config.set_option("secrets.files", [str(secrets_file)])

    def open_with(secrets: str | None = None) -> AppTest:
        if secrets is not None:
            secrets_file.write_text(secrets, encoding="utf-8")
        return AppTest.from_file(APP_FILE, default_timeout=10).run()

    yield open_with
    config.set_option("secrets.files", saved_files)


@pytest.fixture
def claude_calls(monkeypatch):
    """Replace both Claude calls with fakes that record each call."""
    calls = {"question": 0, "quiz": 0}

    def fake_ask_claude(question, chunks):
        calls["question"] += 1
        return "Test answer"

    def fake_create_quiz(client, model, chunks, count):
        calls["quiz"] += 1
        return SAMPLE_QUIZ

    monkeypatch.setattr(answer, "ask_claude", fake_ask_claude)
    monkeypatch.setattr(quiz, "create_quiz", fake_create_quiz)
    return calls


def click(app: AppTest, label: str) -> None:
    next(button for button in app.button if button.label == label).click().run()


def ask(app: AppTest, question: str) -> None:
    app.text_input[0].input(question)
    click(app, "Ask")


def enter_password(app: AppTest, password: str) -> None:
    app.text_input[0].input(password)
    click(app, "Enter")


def button_labels(app: AppTest) -> list[str]:
    return [button.label for button in app.button]


def messages(app: AppTest) -> str:
    return " ".join(element.value for element in [*app.info, *app.warning, *app.error])


OPEN = ["Ask", "Create quiz"]
LOCKED = ["Enter"]


@pytest.mark.parametrize("secrets", [None, 'ANTHROPIC_API_KEY = "test-key"'])
def test_app_opens_without_a_password_when_none_is_set(open_app, secrets):
    assert button_labels(open_app(secrets)) == OPEN


def test_only_the_password_form_shows_before_login(open_app):
    app = open_app(PASSWORD_SECRET)
    assert button_labels(app) == LOCKED
    assert len(app.text_input) == 1
    assert not app.selectbox
    assert not messages(app)


def test_wrong_password_keeps_the_app_locked(open_app):
    app = open_app(PASSWORD_SECRET)
    enter_password(app, "wrong")
    assert button_labels(app) == LOCKED
    assert "Wrong password" in messages(app)


@pytest.mark.parametrize(
    ("secrets", "password"), [(PASSWORD_SECRET, "pässword"), ("APP_PASSWORD = 1234", "1234")]
)
def test_correct_password_opens_the_app_for_the_whole_session(open_app, secrets, password):
    app = open_app(secrets)
    enter_password(app, password)
    assert button_labels(app) == OPEN
    assert button_labels(app.run()) == OPEN


@pytest.mark.parametrize("secrets", ["APP_PASSWORD = oops", 'APP_PASSWORD = ""', 'APP_PASSWORD = " "'])
def test_broken_secrets_or_blank_password_lock_the_app(open_app, secrets):
    app = open_app(secrets)
    assert button_labels(app) == []
    assert "locked" in messages(app)


def test_question_21_does_not_reach_claude(open_app, claude_calls):
    app = open_app()
    for _ in range(20):
        ask(app, "What is a workflow?")
    assert claude_calls["question"] == 20
    assert not messages(app)

    ask(app, "What is a workflow?")
    assert claude_calls["question"] == 20
    assert "limit of 20 questions" in messages(app)


def test_questions_that_skip_claude_do_not_count(open_app, claude_calls):
    app = open_app()
    ask(app, " ")
    ask(app, "zzzz")
    ask(app, "What is a workflow?")
    assert claude_calls["question"] == 1
    assert app.session_state["question_count"] == 1


def test_failed_question_counts(open_app, monkeypatch):
    def fail(question, chunks):
        raise RuntimeError("Claude failed")

    monkeypatch.setattr(answer, "ask_claude", fail)
    app = open_app()
    ask(app, "What is a workflow?")
    assert app.session_state["question_count"] == 1


def test_quiz_4_does_not_reach_claude_and_keeps_quiz_3(open_app, claude_calls):
    app = open_app()
    for _ in range(3):
        click(app, "Create quiz")
    assert claude_calls["quiz"] == 3
    assert not messages(app)

    click(app, "Create quiz")
    assert claude_calls["quiz"] == 3
    assert "limit of 3 quizzes" in messages(app)
    assert "Check answers" in button_labels(app)


def test_each_session_has_its_own_limit(open_app, claude_calls):
    first = open_app()
    for _ in range(3):
        click(first, "Create quiz")
    click(open_app(), "Create quiz")
    assert claude_calls["quiz"] == 4
