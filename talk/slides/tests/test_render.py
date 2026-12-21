import tempfile
import unittest
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt

from talk.slides.model import Code, Quiz, Slide, quiz
from talk.slides.render import CODE_PT, RenderError, render
from talk.slides.snippets import load_code

ANDOR = "talk/slides/snippets/andor.rego"
SALARY = "talk/slides/snippets/salary.rego"
SALARY_FILES = (SALARY, "talk/slides/snippets/salary_data.json")
ALICE = {"method": "GET", "path": ["salary", "bob"], "user": "alice"}


def all_text(slide) -> str:
    return "\n".join(s.text_frame.text for s in slide.shapes if s.has_text_frame)


class RenderTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.out = Path(self._tmp.name) / "deck.pptx"

    def tearDown(self):
        self._tmp.cleanup()

    def build(self, slides, **kw):
        render(slides, self.out, **kw)
        return Presentation(self.out)

    def test_hidden_at_60(self):
        slides = [Slide("bullets", "Core", bullets=("a",)), Slide("bullets", "Extra", tier="extension", bullets=("b",))]
        deck = list(self.build(slides, length=60).slides)
        self.assertIsNone(deck[0]._element.get("show"))
        self.assertEqual(deck[1]._element.get("show"), "0")
        deck = list(self.build(slides, length=90).slides)
        self.assertTrue(all(s._element.get("show") is None for s in deck))

    def test_extension_marker(self):
        deck = list(self.build([Slide("bullets", "Extra", tier="extension", bullets=("b",))]).slides)
        self.assertIn("Extra", all_text(deck[0]))

    def test_code_text_matches_source(self):
        deck = list(self.build([Slide("code", "AND / OR", code=(Code(ANDOR),))]).slides)
        code_shapes = [s for s in deck[0].shapes if s.name == "code"]
        self.assertEqual(code_shapes[0].text_frame.text, load_code(ANDOR))
        sizes = {r.font.size for p in code_shapes[0].text_frame.paragraphs for r in p.runs}
        self.assertEqual(sizes, {Pt(CODE_PT)})
        self.assertGreaterEqual(CODE_PT, 18)

    def test_quiz_answer_from_opa(self):
        q = Quiz("Can alice read bob's salary?", Code(SALARY + "#salary-managers"), "data.slides.salary.allow", SALARY_FILES, ALICE)
        deck = list(self.build(list(quiz(q, "Quiz"))).slides)
        self.assertEqual(len(deck), 1)
        self.assertNotIn("true", all_text(deck[0]).split())
        self.assertIn("Answer: OPA says true", deck[0].notes_slide.notes_text_frame.text)

    def test_undefined_answer(self):
        q = Quiz("?", Code(ANDOR), "data.slides.salary.nope", (SALARY,))
        deck = list(self.build(list(quiz(q, "Quiz"))).slides)
        self.assertIn("Answer: OPA says undefined", deck[0].notes_slide.notes_text_frame.text)

    def test_demo_notes(self):
        deck = list(self.build([Slide("bullets", "Two IdPs", bullets=("x",), demo=3)]).slides)
        notes = deck[0].notes_slide.notes_text_frame.text
        self.assertIn("Demo 3", notes)
        self.assertIn("Same person, two very different tokens", notes)

    def test_long_line_rejected(self):
        long = Path(self._tmp.name) / "long.rego"
        long.write_text("x := " + '"' + "a" * 70 + '"\n')
        with self.assertRaises(RenderError) as ctx:
            self.build([Slide("code", "Too wide", code=(Code(str(long)),))])
        self.assertIn("Too wide", str(ctx.exception))

    def test_too_many_lines_rejected(self):
        tall = Path(self._tmp.name) / "tall.rego"
        tall.write_text("\n".join(f"x{i} := {i}" for i in range(16)) + "\n")
        with self.assertRaises(RenderError) as ctx:
            self.build([Slide("code", "Too tall", code=(Code(str(tall)),))])
        self.assertIn("15", str(ctx.exception))

    def test_snippet_error_names_slide(self):
        with self.assertRaises(RenderError) as ctx:
            self.build([Slide("code", "Broken ref", code=(Code(ANDOR + "#nope"),))])
        self.assertIn("Broken ref", str(ctx.exception))

    def test_template_missing_layout(self):
        prs = Presentation()
        layouts = prs.slide_layouts
        section = next(l for l in layouts if l.name == "Section Header")
        layouts.remove(section)
        template = Path(self._tmp.name) / "template.pptx"
        prs.save(template)
        with self.assertRaises(RenderError) as ctx:
            self.build([Slide("section", "Part 1")], template=template)
        self.assertIn("Title Slide", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()


class DiagramTest(unittest.TestCase):
    EXPECTED = {
        "pep_pdp": ["PEP", "PDP", "Rego"],
        "idp_opa": ["Okta", "NetIQ", "OPA"],
        "agent_delegation": ["AI agent", "Gateway (PEP)", "agent ∩ user", "if allowed", "agent ID", "approval"],
        "three_pains": ["Copied in every app", "Nobody can audit it", "Change needs a release"],
        "xacml_roles": ["Role", "PEP", "PDP", "PAP", "PIP", "Git", "JWT"],
        "deployments": ["Sidecar", "Central service", "Go library", "In process"],
        "bundles_logs": ["Bundle service", "OPA", "Decision logs", "Policy and data"],
        "use_cases": ["Gatekeeper", "Envoy", "Conftest", "Terraform"],
        "authz_landscape": ["Policy as code", "Policy as data", "Open Policy Agent", "Cerbos", "OpenFGA",
                            "XACML", "AuthZEN", "Zanzibar"],
        "idp_decoupled": ["Okta", "token", "OPA"],
        "fail_closed": ['{"result": true}', '{"result": false}', "503", "403"],
        "trust_inputs": ["Identity provider", "token + action", "checks the token", "data.org", "or check it in the gateway"],
        "ownership": ["Policy owner", "Operations", "fresh"],
    }

    def test_diagrams(self):
        from pptx.enum.shapes import MSO_SHAPE_TYPE

        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "d.pptx"
            render([Slide("diagram", n, diagram=n) for n in self.EXPECTED], out)
            deck = list(Presentation(out).slides)
        for slide, (name, words) in zip(deck, self.EXPECTED.items()):
            text = all_text(slide)
            for w in words:
                self.assertIn(w, text, name)
            self.assertTrue(any(s.shape_type == MSO_SHAPE_TYPE.PICTURE for s in slide.shapes), name)

    def test_icons_have_credits(self):
        from talk.slides.render import ICONS

        self.assertTrue((ICONS / "LICENSE.md").is_file())
        self.assertIn("Lucide", (ICONS / "LICENSE.md").read_text())

    def test_unknown_icon(self):
        from talk.slides.render import _icon

        prs = Presentation()
        s = prs.slides.add_slide(prs.slide_layouts[6])
        with self.assertRaises(RenderError):
            _icon(s, "no-such-icon", 0, 0)

    def test_unknown_diagram(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(RenderError):
                render([Slide("diagram", "x", diagram="x")], Path(d) / "d.pptx")


class GeometryTest(unittest.TestCase):
    def test_title_spans_widescreen_slide(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "g.pptx"
            render([Slide("code", "Code", code=(Code(ANDOR),)), Slide("bullets", "B", bullets=("x",))], out)
            prs = Presentation(out)
        for slide in prs.slides:
            title = slide.shapes.title
            self.assertLessEqual(title.left, Inches(0.7))
            self.assertGreaterEqual(title.left + title.width, prs.slide_width - Inches(0.7))


class TwoCodeTest(unittest.TestCase):
    def test_two_code_shows_captions_and_bullets(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "t.pptx"
            render([Slide("two_code", "Old vs new", bullets=("if is required",),
                          code=(Code("talk/slides/snippets/old_syntax.rego.txt#old-managers", "Before 1.0"),
                                Code(SALARY + "#salary-managers", "OPA 1.x")))], out)
            text = all_text(list(Presentation(out).slides)[0])
        for word in ("Before 1.0", "OPA 1.x", "if is required", "managers[employee_id][_]"):
            self.assertIn(word, text)


class LayoutFixTest(unittest.TestCase):
    def render_one(self, slide):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "x.pptx"
            render([slide], out)
            return list(Presentation(out).slides)[0]

    def test_title_and_subtitle_do_not_overlap(self):
        for kind in ("title", "section"):
            s = self.render_one(Slide(kind, "A title", bullets=("A subtitle",)))
            title = s.shapes.title
            sub = [ph for ph in s.placeholders if ph.placeholder_format.idx == 1][0]
            self.assertGreaterEqual(sub.top, title.top + title.height, kind)
            self.assertGreater(title.top, Inches(1.5), kind)

    def test_quiz_code_uses_full_width_and_input_is_one_line(self):
        q = Quiz("?", Code(ANDOR), "data.slides.andor.allow", (ANDOR,), {"role": "admin", "mfa": False})
        s = self.render_one(quiz(q, "Q")[0])
        code = [x for x in s.shapes if x.name == "code-bg"][0]
        self.assertGreater(code.width, Inches(11))
        inp = [x for x in s.shapes if x.name == "input"][0]
        self.assertEqual(inp.text_frame.text, 'input = {"role": "admin", "mfa": false}')
        self.assertGreaterEqual(inp.top, code.top + code.height)

    def test_two_line_quiz_question_pushes_the_code_down(self):
        q = Quiz("First line of the question.\nSecond line?", Code(ANDOR), "data.slides.andor.allow", (ANDOR,),
                 {"role": "admin", "mfa": False})
        s = self.render_one(quiz(q, "Q")[0])
        question = [x for x in s.shapes if x.name == "question"][0]
        code = [x for x in s.shapes if x.name == "code-bg"][0]
        self.assertGreaterEqual(code.top, question.top + question.height)

    def test_quiz_question_line_too_long_is_rejected(self):
        q = Quiz("x" * 70, Code(ANDOR), "data.slides.andor.allow", (ANDOR,), {"role": "admin", "mfa": False})
        with self.assertRaises(RenderError):
            self.render_one(quiz(q, "Q")[0])

    def test_two_code_stacks_vertically(self):
        s = self.render_one(Slide("two_code", "Old vs new", bullets=("a", "b"),
                                  code=(Code("talk/slides/snippets/old_syntax.rego.txt#old-managers", "Old"),
                                        Code(SALARY + "#salary-managers", "New"))))
        first = [x for x in s.shapes if x.name == "code-bg"][0]
        second = [x for x in s.shapes if x.name == "code2-bg"][0]
        self.assertGreaterEqual(second.top, first.top + first.height)
        self.assertLessEqual(second.top + second.height, Inches(7.5))

    def test_long_title_rejected(self):
        with self.assertRaises(RenderError):
            self.render_one(Slide("bullets", "x" * 49, bullets=("a",)))


class QuizExpectTest(unittest.TestCase):
    def test_wrong_expected_answer_fails_build(self):
        q = Quiz("?", Code(ANDOR), "data.slides.andor.allow", (ANDOR,), {"role": "admin", "mfa": False},
                 expect=True)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(RenderError) as ctx:
                render(list(quiz(q, "Quiz X")), Path(d) / "q.pptx")
        self.assertIn("Quiz X", str(ctx.exception))


class TableTest(unittest.TestCase):
    def test_table_splits_rows_into_code_and_meaning(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "t.pptx"
            render([Slide("table", "Cheat sheet", bullets=("You write | It means",
                                                            "default allow := false | the answer if no rule matches"))], out)
            s = list(Presentation(out).slides)[0]
        code = [x.text_frame.text for x in s.shapes if x.name == "table-code"]
        meaning = [x.text_frame.text for x in s.shapes if x.name == "table-meaning"]
        self.assertEqual(code, ["default allow := false"])
        self.assertEqual(meaning, ["the answer if no rule matches"])
        self.assertIn("You write", all_text(s))

    def test_table_row_without_separator_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(RenderError):
                render([Slide("table", "T", bullets=("a | b", "no separator"))], Path(d) / "t.pptx")
