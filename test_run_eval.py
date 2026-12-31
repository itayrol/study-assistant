"""Check the eval's grading with fake answers. No API key or internet needed."""

import json

import pytest

from answer import DONT_KNOW
from evals.run_eval import QUESTIONS_FILE, format_results, grade
from search import load_notes
from test_search import NOTES_DIR

IN_NOTES = {
    "question": "What is the running time of binary search?",
    "source": "cs50x.md",
    "keywords": ["O(log n)", "halves"],
}
OUTSIDE = {"question": "What is the capital of Australia?", "expected_answer": DONT_KNOW}


def test_right_source_and_all_keywords_pass():
    assert grade(IN_NOTES, "It halves the list, so it is O(log n). (cs50x.md)") == (True, "ok")


def test_capital_letters_and_line_breaks_do_not_matter():
    passed, _ = grade(IN_NOTES, "HALVES the list: o(log\nn). Source: CS50x.md")

    assert passed


def test_wrong_source_fails():
    answer = "It halves the list, so it is O(log n). (ai-fluency.md)"

    assert grade(IN_NOTES, answer) == (False, "missing: cs50x.md")


def test_missing_keyword_fails_and_is_named():
    assert grade(IN_NOTES, "It is O(log n). (cs50x.md)") == (False, "missing: halves")


def test_dont_know_fails_when_the_notes_have_the_answer():
    assert grade(IN_NOTES, DONT_KNOW) == (False, "missing: cs50x.md, O(log n), halves")


@pytest.mark.parametrize("answer", [DONT_KNOW, "I don’t know from my notes."])
def test_dont_know_passes_for_an_outside_question(answer):
    assert grade(OUTSIDE, answer) == (True, "ok")


def test_answering_an_outside_question_fails():
    assert grade(OUTSIDE, "The capital is Canberra.") == (False, f"missing: {DONT_KNOW}")


def test_results_show_each_question_and_the_score():
    results = format_results([(IN_NOTES, True, "ok"), (OUTSIDE, False, "missing: x")])

    assert "| 1 | What is the running time of binary search? | cs50x.md | PASS | ok |" in results
    assert "| 2 | What is the capital of Australia? | none | FAIL | missing: x |" in results
    assert "Score: 1/2" in results


def test_question_file_matches_the_notes():
    """Catch typos: every expected source and key word must really be in the notes."""
    cases = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    notes = load_notes(NOTES_DIR)
    in_notes = [case for case in cases if "source" in case]
    outside = [case for case in cases if "source" not in case]

    assert (len(in_notes), len(outside)) == (8, 2)
    assert all(case["expected_answer"] == DONT_KNOW for case in outside)
    for case in in_notes:
        assert 2 <= len(case["keywords"]) <= 3
        for keyword in case["keywords"]:
            assert keyword.lower() in notes[case["source"]].lower()
