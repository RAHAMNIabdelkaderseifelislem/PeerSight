"""Unit tests for evaluation/run_eval.py. No network and no API calls.

A fake 'peersight' package stands in for the real one. Run with:
    python -m unittest discover -s evaluation -p "test_*.py" -v
"""

import csv
import importlib.util
import json
import logging
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


FAKE_MODULES = (
    "peersight",
    "peersight.config",
    "peersight.core",
    "peersight.providers",
)


def load_runner():
    """Installs a fake peersight package and loads run_eval.py against it.

    The caller must restore sys.modules afterwards (see RunnerTests.tearDown),
    so the fakes do not leak into other test files in the same pytest run.
    """
    cfg = types.SimpleNamespace(
        OPENAI_BASE_URL="", API_KEY="", PEERSIGHT_MAX_TOKENS=0, PEERSIGHT_TPM_LIMIT=0
    )
    prov = types.SimpleNamespace(USAGE_TOTALS={"total": 0})
    core = types.ModuleType("peersight.core")
    state = {"groq_429": True, "all_429": False, "calls": []}

    def generate_review(paper_path, **kw):
        state["calls"].append((cfg.OPENAI_BASE_URL, cfg.API_KEY, kw["model_override"]))
        rate_limited = state["all_429"] or (
            "groq" in cfg.OPENAI_BASE_URL and state["groq_429"]
        )
        if rate_limited:
            logging.getLogger("peersight.providers").warning(
                "Rate limited (HTTP 429); waiting 1s before retry."
            )
            return False, None
        prov.USAGE_TOTALS["total"] += 1000
        return True, {"recommendation": "Accept", "summary": "x"}

    core.generate_review = generate_review
    ps = types.ModuleType("peersight")
    ps.config, ps.providers, ps.core = cfg, prov, core
    sys.modules.update(
        {
            "peersight": ps,
            "peersight.config": cfg,
            "peersight.core": core,
            "peersight.providers": prov,
        }
    )
    spec = importlib.util.spec_from_file_location("run_eval", HERE / "run_eval.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, cfg, state


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "raw").mkdir()
        self.saved_modules = {k: sys.modules.get(k) for k in FAKE_MODULES}
        self.runner, self.cfg, self.state = load_runner()
        self.runner.RAW = self.tmp / "raw"
        self.runner.USAGE_FILE = self.tmp / "usage.json"
        self.saved_env = dict(os.environ)
        os.environ["GROQ_API_KEY"] = "test-groq"
        os.environ["OPENROUTER_API_KEY"] = "test-openrouter"
        for k in ("NVIDIA_API_KEY", "COHERE_API_KEY", "GEMINI_API_KEY"):
            os.environ.pop(k, None)
        self.manifest = self.tmp / "m.csv"
        with open(self.manifest, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["paper_id", "split", "decision", "pdf"])
            w.writerow(["p1", "train", "accept", "x.pdf"])
            w.writerow(["p2", "train", "reject", "y.pdf"])
        self.config = self.tmp / "config.json"
        self.open_gate = False

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.saved_env)
        for name, module in self.saved_modules.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module

    def write_config(self, gate_open: bool):
        cfg = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
        cfg["data_license"]["third_party_llm_permitted"] = gate_open
        if gate_open:
            cfg["data_license"]["permission_evidence"] = "unit test only"
        self.config.write_text(json.dumps(cfg), encoding="utf-8")

    def run_main(self, extra=()):
        self.write_config(gate_open=True)
        sys.argv = [
            "run_eval.py",
            "--manifest",
            str(self.manifest),
            "--config",
            str(self.config),
            "--peerread",
            str(self.tmp),
            *extra,
        ]
        self.runner.main()

    def test_gate_blocks_before_any_call(self):
        self.write_config(gate_open=False)
        sys.argv = [
            "run_eval.py",
            "--manifest",
            str(self.manifest),
            "--config",
            str(self.config),
            "--peerread",
            str(self.tmp),
        ]
        with self.assertRaises(SystemExit) as ctx:
            self.runner.main()
        self.assertIn("Blocked", str(ctx.exception))
        self.assertEqual(
            self.state["calls"],
            [],
            "no provider may be called while the gate is closed",
        )

    def test_gate_check_exit_codes(self):
        self.write_config(gate_open=False)
        self.assertNotEqual(
            self.runner.license_block(json.loads(self.config.read_text())), ""
        )
        cfg = json.loads(self.config.read_text())
        cfg["data_license"]["third_party_llm_permitted"] = True
        cfg["data_license"]["permission_evidence"] = ""
        self.assertIn("permission_evidence", self.runner.license_block(cfg))
        cfg["data_license"]["permission_evidence"] = "written permission, 2026-12-26"
        self.assertEqual(self.runner.license_block(cfg), "")

    def test_primary_429_falls_back_to_next_provider(self):
        self.run_main(["--max-papers", "1"])
        r1 = json.loads((self.tmp / "raw" / "p1.json").read_text())
        self.assertEqual(r1["provider"], "openrouter")
        self.assertEqual(r1["attempts"], ["groq (429)", "openrouter"])
        usage = json.loads((self.tmp / "usage.json").read_text())
        day = next(iter(usage))
        self.assertEqual(
            usage[day]["providers"]["groq"]["papers"],
            0,
            "a failed attempt is not a paper",
        )
        self.assertEqual(usage[day]["providers"]["openrouter"]["papers"], 1)
        self.assertTrue(self.state["calls"][0][0].startswith("https://api.groq.com"))
        self.assertTrue(self.state["calls"][1][0].startswith("https://openrouter.ai"))
        self.assertEqual(self.state["calls"][1][1], "test-openrouter")

    def test_all_providers_429_leaves_paper_pending(self):
        self.state["all_429"] = True
        self.run_main()
        self.assertFalse((self.tmp / "raw" / "p1.json").exists())
        self.assertFalse((self.tmp / "raw" / "p2.json").exists())

    def test_primary_used_when_it_recovers(self):
        self.state["groq_429"] = False
        self.run_main()
        r = json.loads((self.tmp / "raw" / "p1.json").read_text())
        self.assertEqual(r["provider"], "groq")
        self.assertEqual(r["attempts"], ["groq"])


class ScoreTests(unittest.TestCase):
    def test_recommendation_from_last_heading(self):
        sys.path.insert(0, str(HERE))
        import score

        review = "## Summary\nx\n## Recommendation\nAccept\n"
        self.assertEqual(score.recommendation_from_text(review), "Accept")
        self.assertEqual(
            score.recommendation_from_text("## Recommendation\n**Major Revision**\n"),
            "Major Revision",
        )
        self.assertIsNone(score.recommendation_from_text("## Recommendation\nMaybe?"))
        self.assertIsNone(score.recommendation_from_text("no heading here"))


if __name__ == "__main__":
    unittest.main()
