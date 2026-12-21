import tempfile
import unittest
from pathlib import Path

from pptx import Presentation

from talk.slides import build, content, content_es
from talk.slides.check import check
from talk.slides.render import render
from talk.slides.snippets import REPO

TEMPLATE = REPO / "reference" / "20260312 TemplateoptimaLatam.pptx"


class SameDeckTest(unittest.TestCase):
    """The Spanish deck changes words only: same slides, code, diagrams, quizzes and demos."""

    def pairs(self):
        self.assertEqual(len(content_es.SLIDES), len(content.SLIDES))
        return zip(content.SLIDES, content_es.SLIDES)

    def test_structure_is_identical(self):
        for en, es in self.pairs():
            with self.subTest(en.title):
                self.assertEqual((es.layout, es.tier, es.diagram, es.demo, es.old_syntax),
                                 (en.layout, en.tier, en.diagram, en.demo, en.old_syntax))
                self.assertEqual([c.ref for c in es.code], [c.ref for c in en.code])
                self.assertEqual(len(es.bullets), len(en.bullets))

    def test_quizzes_ask_the_same_question_of_opa(self):
        for en, es in self.pairs():
            if en.quiz:
                q, r = en.quiz, es.quiz
                self.assertEqual((r.code.ref, r.query, r.files, r.input, r.expect),
                                 (q.code.ref, q.query, q.files, q.input, q.expect), en.title)

    def test_table_code_column_unchanged(self):
        for en, es in self.pairs():
            if en.layout == "table":
                self.assertEqual([b.split(" | ")[0] for b in es.bullets[1:]],
                                 [b.split(" | ")[0] for b in en.bullets[1:]])

    def test_every_demo_has_spanish_notes(self):
        self.assertEqual(set(content_es.DEMOS), {s.demo for s in content_es.SLIDES if s.demo})

    def test_titles_are_translated(self):
        same = [en.title for en, es in self.pairs() if en.title == es.title]
        self.assertLessEqual(set(same), {"Agenda", "Quiz 1: RBAC", "Quiz 2: ABAC", "input vs data"})


class SpanishRenderTest(unittest.TestCase):
    def test_every_diagram_label_is_translated(self):
        from talk.slides import render as r

        with tempfile.TemporaryDirectory() as d:
            diagrams = [s for s in content_es.SLIDES if s.layout == "diagram"]
            render(diagrams, Path(d) / "d.pptx", lang="es", demos=content_es.DEMOS)
        self.assertEqual(r.MISSING_LABELS, set())

    def test_spanish_notes(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "es.pptx"
            self.assertEqual(build.main(["--lang", "es", "--no-template", "--out", str(out)]), 0)
            slides = list(Presentation(out).slides)
        notes = {s.title: slides[i].notes_slide.notes_text_frame.text
                 for i, s in enumerate(content_es.SLIDES) if s.quiz or s.demo}
        self.assertIn("Respuesta: OPA dice true", notes["Ejemplo: te toca a ti"])
        self.assertIn("Di: La misma persona", notes["La misma política, dos IdPs"])
        self.assertIn("opa eval", notes["La misma política, dos IdPs"])


@unittest.skipUnless(TEMPLATE.is_file(), "company template not present")
class TemplateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls._tmp.name) / "es.pptx"
        assert build.main(["--lang", "es", "--out", str(cls.out)]) == 0
        cls.prs = Presentation(cls.out)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_minimal_template_layouts(self):
        names = [s.slide_layout.name for s in self.prs.slides]
        want = {"title": "TituloPresentacion03", "section": "EntradaCapitulo02"}
        for sd, name in zip(content_es.SLIDES, names):
            self.assertEqual(name, want.get(sd.layout, "1_SinContenido02"), sd.title)

    def test_every_slide_shows_its_title(self):
        for sd, slide in zip(content_es.SLIDES, self.prs.slides):
            text = "\n".join(s.text_frame.text for s in slide.shapes if s.has_text_frame)
            self.assertIn(sd.title, text)

    def test_text_stays_clear_of_the_logo(self):
        """Captions and table rows (text that starts in the bottom band) end left of the logo."""
        from pptx.util import Inches

        for sd, slide in zip(content_es.SLIDES, self.prs.slides):
            if sd.layout in ("title", "section"):
                continue
            for sh in slide.shapes:
                if sh.has_text_frame and sh.text_frame.text.strip() and sh.top + sh.height > Inches(6.4):
                    if sh.top >= Inches(5.4):
                        self.assertLessEqual(sh.left + sh.width, Inches(11.0),
                                             f"{sd.title}: {sh.text_frame.text[:40]!r} overlaps the logo")

    def test_unused_layouts_and_sample_slides_dropped(self):
        used = {s.slide_layout.name for s in self.prs.slides}
        self.assertEqual({l.name for l in self.prs.slide_layouts}, used)
        self.assertLess(self.out.stat().st_size, 15_000_000)

    def test_check_passes(self):
        self.assertEqual(check(self.out, 60, lang="es"), [])


if __name__ == "__main__":
    unittest.main()
