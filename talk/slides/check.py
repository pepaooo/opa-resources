"""Check a built deck against content.py: slide counts, code, old syntax, notes.

    talk/slides/.venv/bin/python -m talk.slides.check talk/slides/out/opa-talk-60.pptx --length 60
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from pptx import Presentation

from . import content, content_es
from .snippets import load_code

OLD_SYNTAX = (re.compile(r"= true \{"), re.compile(r"^\s*[a-z_]\w*\s*\{\s*$", re.M))


def check(path: Path, length: int, lang: str = "en") -> list[str]:
    """Return one message per problem; an empty list means the deck is OK."""
    SLIDES = content_es.SLIDES if lang == "es" else content.SLIDES
    slides = list(Presentation(str(path)).slides)
    errors = []
    if len(slides) != len(SLIDES):
        return [f"deck has {len(slides)} slides, content.py has {len(SLIDES)}"]

    visible = sum(1 for s in slides if s._element.get("show") != "0")
    expected = len(SLIDES) if length == 90 else sum(1 for s in SLIDES if s.tier == "core")
    if visible != expected:
        errors.append(f"{visible} visible slides at --length {length}, expected {expected}")

    for n, (slide, sd) in enumerate(zip(slides, SLIDES), start=1):
        problems = []
        refs = [c.ref for c in sd.code] + ([sd.quiz.code.ref] if sd.quiz else [])
        shapes = {s.name: s.text_frame.text for s in slide.shapes if s.has_text_frame}
        for name, ref in zip(("code", "code2"), refs):
            if shapes.get(name) != load_code(ref):
                problems.append(f"code differs from {ref}")
        if not sd.old_syntax:
            code_text = "\n".join(shapes.get(k, "") for k in ("code", "code2"))
            if any(p.search(code_text) for p in OLD_SYNTAX):
                problems.append("shows pre-1.0 Rego syntax")
        if sd.demo is not None and not slide.notes_slide.notes_text_frame.text.strip():
            problems.append(f"demo {sd.demo} slide has no speaker notes")
        if problems:
            errors.append(f"slide {n} {sd.title!r}: " + "; ".join(problems))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", type=Path)
    parser.add_argument("--length", type=int, choices=(60, 90), default=60)
    parser.add_argument("--lang", choices=("en", "es"), default="en")
    args = parser.parse_args(argv)
    errors = check(args.path, args.length, args.lang)
    for e in errors:
        print(e, file=sys.stderr)
    print(f"{args.path}: {'OK' if not errors else f'{len(errors)} problem(s)'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
