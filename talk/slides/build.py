"""Build the talk deck.

    talk/slides/.venv/bin/python talk/slides/build.py [--length 60|90] [--template T.pptx] [--out D.pptx]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):  # run as a script: make `talk.slides` importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "talk.slides"

from talk.slides.content import SLIDES  # noqa: E402
from talk.slides.render import RenderError, render  # noqa: E402
from talk.slides.snippets import REPO  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the OPA talk deck.")
    parser.add_argument("--length", type=int, choices=(60, 90), default=60,
                        help="60 hides extension slides; 90 shows them")
    parser.add_argument("--template", type=Path, help="company .pptx template to build on")
    parser.add_argument("--out", type=Path, help="output path")
    args = parser.parse_args(argv)
    out = args.out or REPO / "talk" / "slides" / "out" / f"opa-talk-{args.length}.pptx"
    try:
        render(SLIDES, out, length=args.length, template=args.template)
    except RenderError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    visible = sum(1 for s in SLIDES if s.tier == "core" or args.length == 90)
    print(f"{out} ({visible} visible slides of {len(SLIDES)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
