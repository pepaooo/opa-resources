"""The slide data model. content.py builds a tuple of these."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

Layout = Literal["title", "section", "bullets", "code", "two_code", "diagram", "quiz_q", "quiz_a"]
Tier = Literal["core", "extension"]


@dataclass(frozen=True)
class Code:
    """Code shown on a slide: ``path`` or ``path#region`` (see snippets.load_code)."""

    ref: str
    caption: str = ""


@dataclass(frozen=True)
class Quiz:
    """A "what does this return?" item. The answer is computed by OPA at build time."""

    question: str
    code: Code
    query: str
    files: tuple[str, ...]
    input: dict | None = None
    expect: Any = None  # the answer the notes explain; the build fails if OPA disagrees


@dataclass(frozen=True)
class Slide:
    layout: Layout
    title: str
    tier: Tier = "core"
    bullets: tuple[str, ...] = ()
    code: tuple[Code, ...] = ()
    diagram: str | None = None
    quiz: Quiz | None = None
    demo: int | None = None
    notes: str = ""
    old_syntax: bool = False


def quiz(q: Quiz, title: str, tier: Tier = "core", notes: str = "") -> tuple[Slide, Slide]:
    """A question slide followed by its answer slide."""
    return (
        Slide("quiz_q", title, tier=tier, quiz=q, notes=notes),
        Slide("quiz_a", title + ": answer", tier=tier, quiz=q, notes=notes),
    )
