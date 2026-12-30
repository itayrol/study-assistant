"""Check that the search finds the right note. No API key or internet needed."""

from pathlib import Path

from search import NoteIndex, load_notes

NOTES_DIR = Path(__file__).parent / "notes"


def test_bm25_question_finds_the_claude_api_note():
    index = NoteIndex(load_notes(NOTES_DIR))

    results = index.search("What is BM25?")

    assert "building-with-the-claude-api.md" in [chunk.file for chunk in results]
