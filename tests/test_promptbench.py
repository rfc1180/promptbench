from __future__ import annotations

import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from promptbench.cli import main
from promptbench.runner import TestCase, evaluate_output, load_suite


class PromptbenchTests(unittest.TestCase):
    def test_evaluate_output_checks_all_assertions(self) -> None:
        case = TestCase(
            id="t1",
            prompt="test",
            contains=["python"],
            not_contains=["error"],
            expect_json=True,
            max_chars=100,
        )
        self.assertEqual(evaluate_output(case, '{"lang": "Python"}'), [])
        bad = evaluate_output(case, "not json error")
        self.assertEqual(len(bad), 3)

    def test_load_example_suite_and_run_mock_cli(self) -> None:
        suite_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "examples", "suite.json"))
        cases = load_suite(suite_path)
        self.assertEqual(len(cases), 2)

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main([suite_path, "--models", "grok-code-fast-1,grok-4", "--mock", "--format", "json"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(len(data), 4)
        self.assertTrue(all(item["passed"] for item in data))


if __name__ == "__main__":
    unittest.main()
