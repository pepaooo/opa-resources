"""The presenter guides must follow their deck: same slides, same order, same demo commands.

talk/presenter-guide.md follows content.py; talk/presenter-guide-es.md follows content_es.py.
"""

import re
import unittest

from talk.slides import content, content_es
from talk.slides.demos import load_demo
from talk.slides.snippets import REPO

GUIDES = {  # guide file -> (slides, word before the quiz answer)
    "presenter-guide.md": (content.SLIDES, "Answer"),
    "presenter-guide-es.md": (content_es.SLIDES, "Respuesta"),
}
HEADING = re.compile(r"^### (\d+) · (.+?)\s*$")


def sections(guide: str) -> dict[int, tuple[str, str]]:
    """Slide number -> (title, section text up to the next heading)."""
    lines = (REPO / "talk" / guide).read_text().splitlines()
    found, current, body = {}, None, []
    for line in lines + ["## end"]:
        m = HEADING.match(line)
        if m or line.startswith("## "):
            if current:
                found[current[0]] = (current[1], "\n".join(body))
            current, body = ((int(m.group(1)), m.group(2)) if m else None), []
        elif current:
            body.append(line)
    return found


def squash(text: str) -> str:
    """Compare commands ignoring indentation (they sit inside numbered lists)."""
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


class PresenterGuideTest(unittest.TestCase):
    def test_one_section_per_slide_in_order(self):
        for guide, (slides, _) in GUIDES.items():
            got = sections(guide)
            self.assertEqual(sorted(got), list(range(1, len(slides) + 1)), guide)
            for n, slide in enumerate(slides, 1):
                self.assertEqual(got[n][0], slide.title, f"{guide}, slide {n}")

    def test_demo_slides_carry_the_demo_script_commands(self):
        for guide, (slides, _) in GUIDES.items():
            got = sections(guide)
            for n, slide in enumerate(slides, 1):
                if slide.demo:
                    body = set(squash(got[n][1]).splitlines())
                    for cmd in load_demo(slide.demo).commands:
                        for line in squash(cmd).splitlines():
                            self.assertIn(line, body, f"{guide}, slide {n}, demo {slide.demo}")

    def test_quiz_answers_match_the_deck(self):
        for guide, (slides, word) in GUIDES.items():
            got = sections(guide)
            for n, slide in enumerate(slides, 1):
                if slide.quiz:
                    want = {True: "true", False: "false"}.get(slide.quiz.expect, slide.quiz.expect)
                    self.assertIn(f"**{word}:** {want}", got[n][1], f"{guide}, slide {n}")


if __name__ == "__main__":
    unittest.main()
