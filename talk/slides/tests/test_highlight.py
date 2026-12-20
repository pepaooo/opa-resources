import unittest

from talk.slides.highlight import tokenize
from talk.slides.snippets import load_code


class TokenizeTest(unittest.TestCase):
    def test_kinds(self):
        line = tokenize('allow if input.x == "a" # hi')[0]
        for token in [("keyword", "if"), ("operator", "=="), ("string", '"a"'), ("comment", "# hi")]:
            self.assertIn(token, line)

    def test_hash_inside_string_is_not_comment(self):
        line = tokenize('x := "a#b"')[0]
        self.assertIn(("string", '"a#b"'), line)
        self.assertNotIn("comment", [kind for kind, _ in line])

    def test_keyword_not_matched_inside_identifier(self):
        line = tokenize("index := 1")[0]
        self.assertEqual(line[0], ("text", "index "))
        self.assertNotIn(("keyword", "in"), line)

    def test_round_trip(self):
        code = load_code("talk/slides/snippets/salary.rego#salary-full")
        lines = tokenize(code)
        self.assertEqual(["".join(text for _, text in line) for line in lines], code.split("\n"))


if __name__ == "__main__":
    unittest.main()
