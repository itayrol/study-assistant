# study-assistant

A study app that answers questions from my own course notes and names the note each answer came from. It can also turn any note into a multiple-choice quiz.

Answers come only from the notes. If the notes don't cover a question, the app is told to say "I don't know from my notes" instead of guessing.

Built with Python, Streamlit and the Claude API.

![The app answering a question about workflows and agents, with the source note named after each point](docs/screenshot.png)

**Live demo:** https://study-assistant-9v4upz5bf8pa5qxl4pmkwy.streamlit.app/#study-assistant (password on request)

## How it works

**1. Search.** The app splits each note into chunks by heading. BM25, a keyword search that gives rare words more weight, picks up to three chunks that best match the question. Common words like "what" and "the" are ignored.

**2. Answers that name their source.** Only those chunks go to Claude, each labelled with its file name and heading. Claude is told to use nothing else and to name the source note for each point. The app shows the chunks under the answer, so you can check it. If the search finds nothing, the app says it doesn't know without calling Claude.

**3. Quiz with tool use.** You pick a note and three to five questions. Claude must call a `create_quiz` tool, whose schema defines the question, four options, the correct answer and an explanation. This returns structured data instead of free text. The code checks that data, then scores your answers and explains the ones you missed.

**4. Evaluation.** Ten test questions run through the same search and answer code as the app:

| Questions | What counts as a pass | Result |
| --- | --- | --- |
| 8 answered in the notes | Names the right note and contains the expected key words | 8/8 |
| 2 not in the notes | Says "I don't know from my notes" | 2/2 |

**Score: 10/10** with `claude-haiku-5-5` ([full results](evals/results.md)). This is a small test graded by key words, so it catches clear mistakes but doesn't measure how well an answer is written.

### Project files

| File | What it does |
| --- | --- |
| `app.py` | The Streamlit app |
| `search.py` | Splits the notes into chunks and searches them with BM25 |
| `answer.py` | Asks Claude for an answer from the chunks |
| `quiz.py` | Defines the quiz tool, checks Claude's quiz and scores it |
| `access.py` | Asks for the password and limits Claude calls per session |
| `evals/` | The test questions, the grading code and the latest results |
| `notes/` | My course notes. Add your own `.md` or `.txt` files here |

## Run it

You need Python 3.11 or newer, Git and an API key from the [Claude Platform](https://platform.claude.com). Claude calls are billed to that key.

### Windows (PowerShell)

```powershell
git clone https://github.com/itayrol/study-assistant.git
cd study-assistant
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Replace `your-key-here` with your key and save the file. Then start the app:

```powershell
.venv\Scripts\python -m streamlit run app.py
```

### Mac (Terminal)

```bash
git clone https://github.com/itayrol/study-assistant.git
cd study-assistant
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
open -e .env
```

Replace `your-key-here` with your key and save the file. Then start the app:

```bash
.venv/bin/python -m streamlit run app.py
```

The app opens at http://localhost:8501. Git ignores `.env`, so your key stays on your computer.

## Deploy to Streamlit Community Cloud

Create the app from this repository with `app.py` as the main file. Before you click Deploy, open **Advanced settings** and add both secrets:

```toml
ANTHROPIC_API_KEY = "your-key-here"
APP_PASSWORD = "a-long-password"
```

- **Password:** visitors must enter `APP_PASSWORD` before they see the app. If it isn't set, as on your own computer, the app opens without one. Keep it above any `[section]` line, or the app won't find it.
- **Limits:** each session can send 20 questions and create 3 quizzes. Refreshing the page starts a new session, so also set a monthly spend limit in the Claude Platform.

## Run the tests and the evaluation

The tests cover the search, the quiz, the password, the limits and the eval's grading. They need no API key.

| | Windows | Mac |
| --- | --- | --- |
| Tests | `.venv\Scripts\python -m pytest` | `.venv/bin/python -m pytest` |
| Evaluation | `.venv\Scripts\python evals/run_eval.py` | `.venv/bin/python evals/run_eval.py` |

The evaluation needs your API key. It makes up to 10 Claude calls and saves the score to `evals/results.md`.

## What I learned

- **Good answers start with good search.** Claude can only use the chunks it gets. Common words were hiding the right section for some questions, so I made the search ignore them.
- **Structured output still needs checking.** Forcing a tool call gives me data instead of free text, but the schema can't enforce everything, such as exactly four options. My code checks the rest.
- **An evaluation beats a feeling.** With fixed questions and a score, I can see whether a change helped or broke something.
- **"I don't know" has to be designed and tested.** Two of the ten questions are there only to check that the app doesn't make up an answer.
