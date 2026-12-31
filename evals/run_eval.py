"""Ask the test questions, grade the answers in code and save the score.

Run it from the project folder: python evals/run_eval.py
"""

import json
import os
import sys
from pathlib import Path

import anthropic
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
# Python only looks in evals/ when it runs this file, so add the project folder too.
sys.path.insert(0, str(BASE_DIR))

from answer import MODEL, answer_question  # noqa: E402
from search import NoteIndex, load_notes  # noqa: E402

QUESTIONS_FILE = BASE_DIR / "evals" / "questions.json"
RESULTS_FILE = BASE_DIR / "evals" / "results.md"


def normalize(text: str) -> str:
    """Ignore differences in capitals, spacing and apostrophe style."""
    return " ".join(text.lower().replace("’", "'").split())


def grade(case: dict, answer: str) -> tuple[bool, str]:
    """Return (passed, reason). The answer must contain every expected piece of text."""
    if "source" in case:
        expected = [case["source"], *case["keywords"]]
    else:
        expected = [case["expected_answer"]]
    missing = [text for text in expected if normalize(text) not in normalize(answer)]
    if missing:
        return False, f"missing: {', '.join(missing)}"
    return True, "ok"


def format_results(results: list[tuple[dict, bool, str]]) -> str:
    """Return the results table and the score as Markdown."""
    lines = [
        "# Evaluation results",
        "",
        f"Model: `{MODEL}`",
        "",
        "| # | Question | Expected source | Result | Reason |",
        "| ---: | --- | --- | --- | --- |",
    ]
    for number, (case, passed, reason) in enumerate(results, start=1):
        source = case.get("source", "none")
        result = "PASS" if passed else "FAIL"
        lines.append(f"| {number} | {case['question']} | {source} | {result} | {reason} |")
    score = sum(passed for _, passed, _ in results)
    lines += ["", f"**Score: {score}/{len(results)}**"]
    return "\n".join(lines)


def main() -> None:
    load_dotenv(BASE_DIR / ".env")
    if not os.getenv("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY is missing. Add it to your .env file.")

    cases = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    index = NoteIndex(load_notes(BASE_DIR / "notes"))
    results = []
    for number, case in enumerate(cases, start=1):
        print(f"Asking question {number} of {len(cases)}...")
        question = case["question"]
        try:
            answer = answer_question(question, index.search(question))
        except anthropic.AnthropicError as error:
            # An API problem is not a wrong answer, so stop instead of saving a false score.
            sys.exit(f"The Claude call failed, so no results were saved: {error}")
        results.append((case, *grade(case, answer)))

    report = format_results(results)
    print(f"\n{report}")
    RESULTS_FILE.write_text(report + "\n", encoding="utf-8")
    print(f"\nSaved to {RESULTS_FILE.relative_to(BASE_DIR)}")


if __name__ == "__main__":
    main()
