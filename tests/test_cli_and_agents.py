"""CLI subcommands, output handling, and agent behaviour, without network calls."""

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from peersight import agent, main, revision

PARSED = {
    "summary": "A short summary.",
    "strengths": "- Clear problem statement.",
    "weaknesses": "- Missing baseline.\n- Unclear notation.",
    "recommendation": "Major Revision",
}


def run_cli(argv):
    """Runs main.run() with argv and returns (exit_code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    code = None
    with (
        mock.patch.object(sys, "argv", ["peersight"] + argv),
        redirect_stdout(out),
        redirect_stderr(err),
    ):
        try:
            main.run()
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


class ConfigCommandTests(unittest.TestCase):
    def test_config_shows_key_state_not_value(self):
        with mock.patch("peersight.config.API_KEY", "sk-SECRET-123"):
            code, out, _ = run_cli(["config"])
        self.assertEqual(code, 0)
        self.assertIn("OpenAI-compatible API key: set", out)
        self.assertNotIn("sk-SECRET-123", out)

    def test_show_config_reports_not_set_when_missing(self):
        with mock.patch("peersight.config.ANTHROPIC_API_KEY", None):
            self.assertIn("Anthropic API key: not set", main.show_config())


class HandleOutputTests(unittest.TestCase):
    def test_text_output_from_dict_goes_to_stdout(self):
        out = io.StringIO()
        with redirect_stdout(out):
            ok = main.handle_output(PARSED, None, is_json_output=False)
        self.assertTrue(ok)
        self.assertIn("Major Revision", out.getvalue())

    def test_text_output_from_raw_string(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertTrue(main.handle_output("raw text", None, False))
        self.assertIn("raw text", out.getvalue())

    def test_json_output_from_dict(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertTrue(main.handle_output(PARSED, None, True))
        self.assertEqual(json.loads(out.getvalue())["recommendation"], "Major Revision")

    def test_json_requested_for_string_fails(self):
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertFalse(main.handle_output("raw", None, True))

    def test_text_requested_for_unknown_type_fails(self):
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertFalse(main.handle_output(None, None, False))

    def test_write_to_file_success_and_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "review.md")
            err = io.StringIO()
            with redirect_stderr(err):
                self.assertTrue(main.handle_output(PARSED, target, False))
            self.assertTrue(os.path.exists(target))
            with mock.patch("peersight.utils.write_text_file", return_value=False):
                with redirect_stderr(io.StringIO()):
                    self.assertFalse(main.handle_output(PARSED, target, False))


class BatchCommandTests(unittest.TestCase):
    def _batch(self, rows, extra=()):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch("peersight.batch.run_batch", return_value=rows):
                return run_cli(["batch", tmp, "--out-dir", tmp, *extra])

    def test_all_ok_exits_zero(self):
        code, out, _ = self._batch([{"status": "ok"}, {"status": "ok"}])
        self.assertEqual(code, 0)
        self.assertIn("2 ok, 0 failed", out)

    def test_partial_failure_exits_one(self):
        code, _, _ = self._batch([{"status": "ok"}, {"status": "error"}])
        self.assertEqual(code, 1)

    def test_empty_folder_exits_one(self):
        code, _, err = self._batch([])
        self.assertEqual(code, 1)
        self.assertIn("No supported papers", err)

    def test_bad_folder_value_error_exits_one(self):
        with mock.patch("peersight.batch.run_batch", side_effect=ValueError("bad")):
            with tempfile.TemporaryDirectory() as tmp:
                code, _, err = run_cli(["batch", tmp, "--out-dir", tmp])
        self.assertEqual(code, 1)
        self.assertIn("bad", err)


class LetterAndWebCommandTests(unittest.TestCase):
    def test_letter_is_written_to_file(self):
        plan = revision.build_plan(PARSED)
        with tempfile.TemporaryDirectory() as tmp:
            plan_path = os.path.join(tmp, "plan.json")
            out_path = os.path.join(tmp, "letter.md")
            revision.save_plan(plan, plan_path)
            code, _, err = run_cli(
                ["letter", plan_path, "-o", out_path, "--title", "My paper"]
            )
            self.assertEqual(code, 0)
            with open(out_path, encoding="utf-8") as fh:
                self.assertIn("My paper", fh.read())

    def test_letter_missing_plan_exits_one(self):
        code, _, err = run_cli(["letter", "/nonexistent/plan.json"])
        self.assertEqual(code, 1)
        self.assertIn("could not load plan", err)

    def test_web_command_calls_server(self):
        with mock.patch("peersight.web.serve") as serve:
            code, _, _ = run_cli(["web", "--port", "9999"])
        self.assertEqual(code, 0)
        serve.assert_called_once_with("127.0.0.1", 9999)


class ReviewCommandTests(unittest.TestCase):
    def test_success_writes_plan_and_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan_path = os.path.join(tmp, "plan.json")
            result = dict(PARSED, revision_plan=revision.build_plan(PARSED))
            with mock.patch(
                "peersight.core.generate_review", return_value=(True, result)
            ):
                code, out, err = run_cli(
                    ["paper.txt", "--json", "--plan-out", plan_path]
                )
            self.assertEqual(code, 0)
            self.assertTrue(os.path.exists(plan_path))
            self.assertIn("Revision plan saved", err)

    def test_generation_failure_exits_one(self):
        with mock.patch("peersight.core.generate_review", return_value=(False, None)):
            code, _, err = run_cli(["paper.txt"])
        self.assertEqual(code, 1)
        self.assertIn("generation failed", err)

    def test_unexpected_error_exits_two(self):
        with mock.patch(
            "peersight.core.generate_review", side_effect=RuntimeError("boom")
        ):
            code, _, err = run_cli(["paper.txt"])
        self.assertEqual(code, 2)
        self.assertIn("unexpected error", err)

    def test_missing_previous_plan_exits_one(self):
        code, _, err = run_cli(["paper.txt", "--previous-plan", "/nonexistent.json"])
        self.assertEqual(code, 1)
        self.assertIn("could not load previous plan", err)


class EditorAgentTests(unittest.TestCase):
    def test_returns_cleaned_specialty(self):
        with mock.patch(
            "peersight.providers.generate", return_value='"Specialty: computer vision"'
        ):
            result = agent.EditorAgent().determine_paper_specialty(
                "An abstract about images."
            )
        self.assertEqual(result, "Computer Vision")

    def test_no_abstract_returns_none(self):
        self.assertIsNone(agent.EditorAgent().determine_paper_specialty(""))

    def test_provider_failure_returns_none(self):
        with mock.patch("peersight.providers.generate", return_value=None):
            self.assertIsNone(
                agent.EditorAgent().determine_paper_specialty("Abstract.")
            )

    def test_empty_answer_falls_back(self):
        with mock.patch(
            "peersight.providers.generate", return_value="<think>x</think>"
        ):
            self.assertEqual(
                agent.EditorAgent().determine_paper_specialty("Abstract."),
                "General Academic",
            )


class ReviewerAgentTests(unittest.TestCase):
    def test_generate_review_returns_raw_output(self):
        with mock.patch(
            "peersight.providers.generate", return_value="## Summary\nOK"
        ) as gen:
            out = agent.ReviewerAgent(temperature=0.2).generate_review(
                "Paper text.", "NLP"
            )
        self.assertEqual(out, "## Summary\nOK")
        self.assertEqual(gen.call_args.kwargs["temperature"], 0.2)

    def test_generate_review_refuses_empty_paper(self):
        self.assertIsNone(agent.ReviewerAgent().generate_review("", "NLP"))

    def test_generate_review_provider_failure(self):
        with mock.patch("peersight.providers.generate", return_value=None):
            self.assertIsNone(agent.ReviewerAgent().generate_review("Paper.", "NLP"))

    def test_summarize_section_strips_notes(self):
        with mock.patch("peersight.providers.generate", return_value="  Notes here.  "):
            self.assertEqual(
                agent.ReviewerAgent().summarize_section("Text", 1, 3), "Notes here."
            )

    def test_summarize_section_none_on_failure(self):
        with mock.patch("peersight.providers.generate", return_value=None):
            self.assertIsNone(agent.ReviewerAgent().summarize_section("Text", 1, 3))


if __name__ == "__main__":
    unittest.main()
