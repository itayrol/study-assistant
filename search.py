"""Find the note chunks that best match a question, using BM25 keyword search."""

import re
from dataclasses import dataclass
from pathlib import Path

from rank_bm25 import BM25Okapi

NOTE_SUFFIXES = {".md", ".txt"}
CHUNK_WORDS = 300
MIN_CHUNK_WORDS = 50
TOP_K = 3
# Common words match almost every chunk, so they hide the words that matter.
# "if" is left out on purpose, because IF is also the name of an n8n node.
STOP_WORDS = set(
    "a an and are as at be by can do does for from how i in is it me my of on or that the "
    "this to was what when where which who why with you your".split()
)


@dataclass(frozen=True)
class Chunk:
    file: str
    heading: str
    text: str


def load_notes(folder: Path) -> dict[str, str]:
    """Return {filename: text} for every .md and .txt file in folder."""
    if not folder.is_dir():
        return {}
    return {
        path.name: path.read_text(encoding="utf-8")
        for path in sorted(folder.iterdir())
        if path.is_file() and path.suffix.lower() in NOTE_SUFFIXES
    }


def split_by_size(text: str) -> list[str]:
    """Split text into pieces of about CHUNK_WORDS words."""
    words = text.split()
    if len(words) <= CHUNK_WORDS:
        return [text]  # Short enough: keep the original line breaks.
    pieces = [words[i : i + CHUNK_WORDS] for i in range(0, len(words), CHUNK_WORDS)]
    # A tiny leftover has too little context to be useful, so join it to the previous piece.
    if len(pieces[-1]) < MIN_CHUNK_WORDS:
        leftover = pieces.pop()
        pieces[-1].extend(leftover)
    return [" ".join(piece) for piece in pieces]


def split_by_heading(file: str, text: str) -> list[tuple[str, str]]:
    """Return (heading, text) for each section that has text under its heading."""
    # Text above the first heading, or a .txt file without headings, uses the file name.
    sections = [(file, [])]
    in_code_block = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_code_block = not in_code_block
        match = re.match(r"#{1,6}\s+(.+)", line)
        # Inside a code block, "# ..." is a comment, not a heading.
        if match and not in_code_block:
            sections.append((match.group(1).strip(), []))
        else:
            sections[-1][1].append(line)
    joined = [(heading, "\n".join(lines).strip()) for heading, lines in sections]
    return [(heading, body) for heading, body in joined if body]


def chunk_note(file: str, text: str) -> list[Chunk]:
    """Split one note into chunks that remember their file and nearest heading."""
    return [
        Chunk(file, heading, piece)
        for heading, body in split_by_heading(file, text)
        for piece in split_by_size(body)
    ]


def format_chunks(chunks: list[Chunk]) -> str:
    """Wrap each chunk in a tag that tells Claude its file and heading."""
    return "\n\n".join(
        f'<note file="{chunk.file}" heading="{chunk.heading}">\n{chunk.text}\n</note>'
        for chunk in chunks
    )


def tokenize(text: str) -> list[str]:
    """Lowercase words without punctuation or stop words, so "BM25?" matches "BM25"."""
    return [word for word in re.findall(r"\w+", text.lower()) if word not in STOP_WORDS]


class NoteIndex:
    """A BM25 index over every chunk of every note."""

    def __init__(self, notes: dict[str, str]) -> None:
        self.chunks = [
            chunk for file, text in notes.items() for chunk in chunk_note(file, text)
        ]
        # The heading often holds the key word, so index it together with the text.
        self.tokens = [tokenize(f"{chunk.heading} {chunk.text}") for chunk in self.chunks]
        # BM25Okapi cannot be built from zero chunks.
        self.bm25 = BM25Okapi(self.tokens) if self.chunks else None

    def search(self, question: str, k: int = TOP_K) -> list[Chunk]:
        """Return up to k chunks, best match first."""
        if self.bm25 is None:
            return []
        words = tokenize(question)
        scores = self.bm25.get_scores(words)
        # BM25 ranks every chunk, so leave out those that share no word with the question.
        matches = [i for i, tokens in enumerate(self.tokens) if set(words) & set(tokens)]
        best = sorted(matches, key=lambda i: scores[i], reverse=True)[:k]
        return [self.chunks[i] for i in best]
