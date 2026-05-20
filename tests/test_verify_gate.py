"""Tests for the verification update gate (verify/check_results.py)."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "verify" / "check_results.py"
RESULTS = ROOT / "verify" / "results.json"


class VerifyGateTests(unittest.TestCase):
    def run_gate(self, results=None):
        cmd = [sys.executable, str(GATE)]
        if results is not None:
            cmd += ["--results", str(results)]
        return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)

    def test_current_results_pass_and_show_known_non_passes(self):
        proc = self.run_gate()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("10 targets, 26 checks", proc.stdout)
        self.assertIn("known warning", proc.stdout)
        self.assertIn("blocked", proc.stdout)

    def test_missing_file_fails(self):
        with tempfile.TemporaryDirectory() as td:
            proc = self.run_gate(Path(td) / "absent.json")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("missing", proc.stdout + proc.stderr)

    def test_stale_source_fingerprint_fails(self):
        data = json.loads(RESULTS.read_text())
        data["_meta"]["input_sha256"] = "0" * 64
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "results.json"
            path.write_text(json.dumps(data))
            proc = self.run_gate(path)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("stale", proc.stdout + proc.stderr)

    def test_unexpected_check_count_fails(self):
        data = json.loads(RESULTS.read_text())
        data["arch"]["checks"].pop()
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "results.json"
            path.write_text(json.dumps(data))
            proc = self.run_gate(path)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("unexpected checks", proc.stdout + proc.stderr)
        self.assertIn("25 checks", proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
