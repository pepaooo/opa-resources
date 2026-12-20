import os
import tempfile
import unittest
from unittest import mock

from talk.slides.snippets import SnippetError, load_code, opa_eval

SALARY = "talk/slides/snippets/salary.rego"
SALARY_DATA = "talk/slides/snippets/salary_data.json"


class LoadCodeTest(unittest.TestCase):
    def test_whole_file(self):
        self.assertTrue(load_code("talk/slides/snippets/andor.rego").startswith("default allow := false"))

    def test_region(self):
        code = load_code("labs/02-rbac/policy.rego#rbac-allow")
        self.assertIn("allow if input.action in", code)
        self.assertNotIn("# region", code)

    def test_nested_region_drops_markers(self):
        code = load_code(SALARY + "#salary-full")
        self.assertTrue(code.startswith("default allow := false"))
        self.assertNotIn("region", code)
        self.assertEqual(code.count("allow if {"), 2)

    def test_region_trims_blank_edges(self):
        code = load_code(SALARY + "#salary-own")
        self.assertEqual(code, code.strip("\n"))
        self.assertTrue(code.endswith("}"))

    def test_missing_region(self):
        with self.assertRaises(SnippetError) as ctx:
            load_code("labs/02-rbac/policy.rego#nope")
        self.assertIn("nope", str(ctx.exception))

    def test_missing_file(self):
        with self.assertRaises(SnippetError):
            load_code("labs/does-not-exist.rego")


class OpaEvalTest(unittest.TestCase):
    def test_eval_true(self):
        result = opa_eval(
            "data.slides.salary.allow",
            [SALARY, SALARY_DATA],
            {"method": "GET", "path": ["salary", "bob"], "user": "alice"},
        )
        self.assertIs(result, True)

    def test_eval_undefined(self):
        self.assertEqual(opa_eval("data.slides.salary.nope", [SALARY]), "undefined")

    def test_eval_error(self):
        with self.assertRaises(SnippetError):
            opa_eval("data.x[", [])

    def test_opa_missing(self):
        with tempfile.TemporaryDirectory() as empty, mock.patch.dict(os.environ, {"PATH": empty}):
            with self.assertRaises(SnippetError) as ctx:
                opa_eval("true", [])
        self.assertIn("opa not found", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
