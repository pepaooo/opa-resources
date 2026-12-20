import tempfile
import unittest
from pathlib import Path

from talk.slides.demos import load_demo
from talk.slides.snippets import SnippetError


class LoadDemoTest(unittest.TestCase):
    def test_title(self):
        self.assertEqual(load_demo(3).title, "Same policy, two providers (lab 05)")

    def test_say_quotes_stripped(self):
        self.assertTrue(load_demo(3).say.startswith("Same person, two very different tokens"))

    def test_demo_without_expect(self):
        demo = load_demo(7)
        self.assertIsNone(demo.expect)
        self.assertTrue(demo.say.startswith("The app has no idea"))

    def test_commands(self):
        commands = load_demo(2).commands
        self.assertEqual(len(commands), 1)
        self.assertIn("io.jwt.decode", commands[0])

    def test_expect(self):
        self.assertEqual(load_demo(2).expect, "the claims, then `true`.")

    def test_missing_demo(self):
        with self.assertRaises(SnippetError):
            load_demo(99)

    def test_missing_say(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "script.md"
            path.write_text("## Demo 1: X\n\n```bash\necho hi\n```\n\n**Expect:** hi\n")
            with self.assertRaises(SnippetError):
                load_demo(1, path)


if __name__ == "__main__":
    unittest.main()
