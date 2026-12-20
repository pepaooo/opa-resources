import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pptx import Presentation

from talk.slides import build
from talk.slides.check import check
from talk.slides.snippets import REPO


class CheckTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls._tmp.name)
        for length in (60, 90):
            assert build.main(["--length", str(length), "--out", str(cls.dir / f"{length}.pptx")]) == 0

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_fresh_build_passes(self):
        for length in (60, 90):
            self.assertEqual(check(self.dir / f"{length}.pptx", length), [])

    def test_tampered_code_is_caught(self):
        prs = Presentation(self.dir / "60.pptx")
        for slide in prs.slides:
            code = [s for s in slide.shapes if s.name == "code"]
            if code:
                code[0].text_frame.paragraphs[0].runs[0].text = "allow = true {"
                title = slide.shapes.title.text
                break
        bad = self.dir / "bad.pptx"
        prs.save(bad)
        errors = check(bad, 60)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn(title, errors[0])

    def test_missing_notes_on_demo_slide_is_caught(self):
        from talk.slides.content import SLIDES

        prs = Presentation(self.dir / "60.pptx")
        i = next(i for i, s in enumerate(SLIDES) if s.demo)
        list(prs.slides)[i].notes_slide.notes_text_frame.text = ""
        bad = self.dir / "nonotes.pptx"
        prs.save(bad)
        self.assertTrue(any("notes" in e for e in check(bad, 60)))

    def test_other_cwd(self):
        out = self.dir / "cwd.pptx"
        subprocess.run([sys.executable, str(REPO / "talk/slides/build.py"), "--out", str(out)],
                       cwd=REPO / "talk", check=True, capture_output=True)
        self.assertEqual(check(out, 60), [])


if __name__ == "__main__":
    unittest.main()
