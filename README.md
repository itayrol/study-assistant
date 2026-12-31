# study-assistant

## Evaluation

The evaluation asks 10 test questions using the same search and answer code as the app, then grades the answers in code:

- 8 questions are answered in the notes. The answer must name the right source note and contain the expected key words.
- 2 questions are not in the notes. The answer must say "I don't know from my notes".

To run it, install the requirements, add `ANTHROPIC_API_KEY` to your `.env` file, and run this from the project folder:

```bash
python evals/run_eval.py
```

It makes up to 10 Claude calls, prints a results table and a score, and saves them to `evals/results.md`. The questions are in `evals/questions.json`.

The grading has its own tests, which need no API key:

```bash
pytest test_run_eval.py
```
