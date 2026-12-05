import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from helpers import ROOT, cleanup, make_tree
from pkgforge.deb import debcli as cli


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def setUp(self):
        self.out = tempfile.mkdtemp()
        self.addCleanup(cleanup, self.out)
        code, so, _ = run("build", str(ROOT / "examples" / "hello-svc"), "-o", self.out)
        self.assertEqual(code, 0)
        self.deb = so.strip()

    def test_inspect_text_and_json(self):
        code, so, _ = run("inspect", self.deb)
        self.assertEqual(code, 0)
        self.assertIn("Package: hello-svc", so)
        code, so, _ = run("inspect", self.deb, "--format", "json")
        doc = json.loads(so)
        self.assertEqual(doc["control"]["Package"], "hello-svc")
        self.assertIn("usr/bin/hello-svc", [f["path"] for f in doc["files"]])

    def test_lint_exit_codes(self):
        code, so, _ = run("lint", self.deb)
        self.assertEqual(code, 0)
        bad = make_tree(control="Package: Bad_Name\nVersion: 1\nArchitecture: all\nMaintainer: x\nDescription: d\n")
        self.addCleanup(cleanup, bad)
        _, so, _ = run("build", str(bad), "-o", self.out)
        code, so, _ = run("lint", so.strip())
        self.assertEqual(code, 1)
        self.assertIn("E002", so)

    def test_strict_fails_on_warnings(self):
        warn = make_tree(control="Package: demo\nVersion: 1\nArchitecture: all\nMaintainer: nobody\nDescription: d\n x\n")
        self.addCleanup(cleanup, warn)
        _, so, _ = run("build", str(warn), "-o", self.out)
        path = so.strip()
        self.assertEqual(run("lint", path)[0], 0)
        self.assertEqual(run("lint", path, "--strict")[0], 1)

    def test_lint_json(self):
        code, so, _ = run("lint", self.deb, "--format", "json")
        self.assertEqual(code, 0)
        self.assertIn(self.deb, json.loads(so))

    def test_not_a_deb(self):
        junk = self.out + "/junk.deb"
        open(junk, "wb").write(b"hello")
        code, _, err = run("inspect", junk)
        self.assertEqual(code, 2)
        self.assertIn("not an ar archive", err)

    def test_vercmp(self):
        self.assertEqual(run("vercmp", "1.0~rc1", "1.0")[1].strip(), "<")
        self.assertEqual(run("vercmp", "bad version", "1")[0], 2)

    def test_build_failure(self):
        code, _, err = run("build", self.out)
        self.assertEqual(code, 2)
        self.assertIn("control", err)

    def test_verify_agrees(self):
        code, so, _ = run("verify", self.deb)
        self.assertIn(code, (0, 3))


if __name__ == "__main__":
    unittest.main()
