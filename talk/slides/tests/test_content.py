import tempfile
import unittest
from pathlib import Path

from talk.slides import build
from talk.slides.content import SLIDES
from talk.slides.snippets import load_code

SECTIONS = ["What OPA is", "Reading Rego", "IAM demos", "AI authorization",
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


ADDED = ["We already decoupled authentication",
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


class NineChangesTest(unittest.TestCase):
    def titles(self):
        return [s.title for s in SLIDES]

    def slide(self, title):
        return next(s for s in SLIDES if s.title == title)

    def test_problem_slide_shows_three_pains(self):
        s = SLIDES[2]
        self.assertEqual((s.layout, s.diagram), ("diagram", "three_pains"))
        self.assertIn("scattered", s.title)

    def test_gateway_slide_deleted_but_kept_in_notes(self):
        self.assertNotIn("Check at the gateway, or everywhere?", self.titles())
        self.assertIn("gateway", self.slide("Enforce here, decide there").notes)

    def test_pep_pdp_slide_is_a_roles_table(self):
        self.assertEqual(self.slide("Enforce here, decide there").diagram, "xacml_roles")

    def test_where_it_runs_split_in_two_diagrams(self):
        self.assertEqual(self.slide("Where it runs").diagram, "deployments")
        self.assertEqual(self.slide("Distribute policy and observe its use").diagram, "bundles_logs")

    def test_each_quiz_is_one_slide_with_answer_in_notes(self):
        quizzes = [s for s in SLIDES if s.quiz]
        self.assertEqual(len(quizzes), 3)
        self.assertFalse(any(t.endswith(": answer") for t in self.titles()))

    def test_agent_slide_shows_the_gateway_pattern(self):
        self.assertEqual(self.slide("AI agents act on behalf of people").diagram, "agent_delegation")

    def test_other_use_cases(self):
        s = self.slide("Same engine, other places")
        self.assertEqual(s.diagram, "use_cases")

    def test_tools_slide(self):
        text = "\n".join(self.slide("Tools for writing and distributing policy").bullets)
        for tool in ("Rego Playground", "Regal", "Conftest", "OPA Control Plane"):
            self.assertIn(tool, text)


class CheatSheetTableTest(unittest.TestCase):
    def test_cheat_sheet_is_a_table_of_what_was_taught(self):
        sheet = next(s for s in SLIDES if s.title == "Cheat sheet")
        self.assertEqual(sheet.layout, "table")
        code = "\n".join(b.split(" | ")[0] for b in sheet.bullets[1:])
        for taught in ("package", "default allow := false", "allow if", "input.", "data.", "some ", "undefined"):
            self.assertIn(taught, "\n".join(sheet.bullets), taught)
        self.assertNotIn("contains", code)


class XacmlExplainedTest(unittest.TestCase):
    def test_xacml_is_explained_where_it_appears(self):
        s = next(s for s in SLIDES if s.title == "Enforce here, decide there")
        self.assertIn("XACML, the older XML standard", "\n".join(s.bullets))


class AuthzenTest(unittest.TestCase):
    def slide(self, title):
        return next(s for s in SLIDES if s.title == title)

    def test_landscape_follows_authn_vs_authz(self):
        titles = [s.title for s in SLIDES]
        i = titles.index("Authentication vs authorization")
        self.assertEqual(titles[i + 1], "The authorization landscape")
        self.assertEqual(self.slide("The authorization landscape").diagram, "authz_landscape")

    def test_authzen_has_no_slide_but_is_in_the_notes(self):
        self.assertFalse(any("AuthZEN:" in s.title for s in SLIDES))
        notes = self.slide("A decision is one HTTP call").notes
        for fact in ("AuthZEN", "/access/v1/evaluation", "Cerbos", "OpenFGA", "January 2026"):
            self.assertIn(fact, notes)


class OrderTest(unittest.TestCase):
    def test_use_cases_sit_with_tools_near_the_end(self):
        titles = [s.title for s in SLIDES]
        i = titles.index("Same engine, other places")
        self.assertEqual(titles[i + 1], "Tools for writing and distributing policy")


class SalaryRuleTest(unittest.TestCase):
    def _code(self, title):
        from talk.slides.content import SLIDES
        s = next(s for s in SLIDES if s.title == title)
        return load_code(s.code[0].ref)

    def test_worked_example_assigns_the_name_from_the_path(self):
        code = self._code("Worked example: …and their reports")
        self.assertIn("employee := input.path[1]", code)
        self.assertNotIn("some employee", code)

    def test_some_in_slide_really_uses_some_in(self):
        code = self._code("some … in: search a collection")
        self.assertIn("some employee, managers in data.managers", code)


class RbacQuizQuestionTest(unittest.TestCase):
    def test_rbac_quiz_question_gives_daves_role(self):
        from talk.slides import content, content_es
        for slides, role in ((content.SLIDES, "dave is an engineer"), (content_es.SLIDES, "dave es ingeniero")):
            q = next(s for s in slides if s.title == "Quiz 1: RBAC").quiz
            self.assertIn(role, q.question)
            self.assertFalse(q.expect)
