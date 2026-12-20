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


ADDED = ["We already decoupled authentication", "Check at the gateway, or everywhere?",
         "A decision is one HTTP call", "Anything but true is a deny",
         "Trust begins before the OPA call", "Who owns each piece?"]
CUT = ["Policies are just files", "Functions", "contains: a rule that builds a set", "Quiz 3: AND / OR"]


class ReferenceAdditionsTest(unittest.TestCase):
    def test_added_slides_present_once(self):
        titles = [s.title for s in SLIDES]
        for t in ADDED:
            self.assertEqual(titles.count(t), 1, t)

    def test_cut_slides_gone(self):
        titles = [s.title for s in SLIDES]
        for t in CUT:
            self.assertNotIn(t, titles)

    def test_cheat_sheet_only_covers_what_was_taught(self):
        sheet = next(s for s in SLIDES if s.title == "Cheat sheet")
        text = "\n".join(sheet.bullets)
        self.assertNotIn("contains", text)
        self.assertNotIn("f(x)", text)

    def test_http_snippet_is_what_opa_answers(self):
        import json

        from talk.slides.snippets import opa_eval

        text = load_code("talk/slides/snippets/decision_http.txt")
        request, _, response = text.partition("\n\n")
        first, _, body = request.partition("\n")
        method, path = first.split()
        self.assertEqual(method, "POST")
        self.assertTrue(path.startswith("/v1/data/"))
        query = "data." + ".".join(path.removeprefix("/v1/data/").split("/"))
        answer = json.loads(response.splitlines()[-1])
        got = opa_eval(query, ("talk/slides/snippets/salary.rego", "talk/slides/snippets/salary_data.json"),
                       json.loads(body)["input"])
        self.assertEqual(got, answer["result"])
