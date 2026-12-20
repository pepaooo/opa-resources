import tempfile
import unittest
from pathlib import Path

from talk.slides import build
from talk.slides.content import SLIDES
from talk.slides.snippets import load_code

SECTIONS = ["The problem", "What OPA is", "Reading Rego", "IAM demos", "AI authorization",
            "Policy as code and audit", "Q&A"]


class ContentTest(unittest.TestCase):
    def test_core_order(self):
        self.assertEqual([s.title for s in SLIDES if s.layout == "section"], SECTIONS)

    def test_every_ref_loads(self):
        for s in SLIDES:
            for c in s.code + ((s.quiz.code,) if s.quiz else ()):
                load_code(c.ref)

    def test_one_old_syntax_slide(self):
        self.assertEqual(sum(s.old_syntax for s in SLIDES), 1)

    def test_demo_numbers(self):
        self.assertEqual({s.demo for s in SLIDES if s.demo and s.tier == "core"}, {2, 3, 5, 7, 8})

    def test_core_only_for_now(self):
        self.assertTrue(all(s.tier == "core" for s in SLIDES))

    def test_build_cli(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "d.pptx"
            self.assertEqual(build.main(["--out", str(out)]), 0)
            self.assertTrue(out.is_file())


if __name__ == "__main__":
    unittest.main()


class ContentClaimsTest(unittest.TestCase):
    def test_every_quiz_pins_its_answer(self):
        for s in SLIDES:
            if s.quiz:
                self.assertIsNotNone(s.quiz.expect, s.title)

    def test_old_syntax_slide_only_attributes_real_changes_to_1_0(self):
        slide = next(s for s in SLIDES if s.old_syntax)
        text = "\n".join(slide.bullets)
        head, _, style = text.partition("Modern style")
        self.assertIn("if", head)
        self.assertNotIn(":=", head)
        self.assertNotIn("list[_]", head)
        self.assertIn(":=", style)

    def test_no_absolute_no_network_claim(self):
        text = "\n".join(b for s in SLIDES for b in s.bullets)
        self.assertNotIn("no network call", text)
