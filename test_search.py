"""Check that the search finds the right note. No API key or internet needed."""

from pathlib import Path

from search import NoteIndex, load_notes

NOTES_DIR = Path(__file__).parent / "notes"


def test_bm25_question_finds_the_claude_api_note():
    index = NoteIndex(load_notes(NOTES_DIR))

    results = index.search("What is BM25?")

    assert "building-with-the-claude-api.md" in [chunk.file for chunk in results]


def test_common_words_do_not_hide_the_right_section():
    index = NoteIndex(load_notes(NOTES_DIR))

    results = index.search("What do the IF and Switch nodes do in n8n?")

    assert ("n8n-automation.md", "Logic") in [(chunk.file, chunk.heading) for chunk in results]


def test_question_sharing_only_common_words_finds_nothing():
    index = NoteIndex(load_notes(NOTES_DIR))

    assert index.search("What is the capital of Australia?") == []
