"""Golden-file tests: every example project rendered for every target must match tests/golden."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from pkgforge import manifest, versions  # noqa: E402
from pkgforge.cli import main  # noqa: E402
from pkgforge.detect import detect  # noqa: E402
from pkgforge.generate import generate  # noqa: E402
from pkgforge.maps import TARGETS  # noqa: E402
from pkgforge.source import make_tarball  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = Path(__file__).resolve().parent / "golden"
EXAMPLES = ["greeter", "pyapp", "rustapp", "goapp", "cmakeapp", "nodeapp"]


def tree(base: Path) -> dict[str, str]:
    return {str(p.relative_to(base)): p.read_text(encoding="utf-8") for p in sorted(base.rglob("*")) if p.is_file()}


class Golden(unittest.TestCase):
    def test_examples_match_golden(self):
        update = os.environ.get("PKGFORGE_UPDATE_GOLDEN") == "1"
        for ex in EXAMPLES:
            m = manifest.load(ROOT / "examples" / ex / "pkgforge.json")
            with tempfile.TemporaryDirectory() as d:
                generate(m, list(TARGETS), d)
                got = tree(Path(d))
            gdir = GOLDEN / ex
            if update:
                for rel, text in got.items():
                    (gdir / rel).parent.mkdir(parents=True, exist_ok=True)
                    (gdir / rel).write_text(text, encoding="utf-8")
                continue
            want = tree(gdir)
            self.assertEqual(sorted(got), sorted(want), f"{ex}: file set differs")
            for rel in got:
                self.assertEqual(got[rel], want[rel], f"{ex}/{rel} differs from golden")

    def test_every_target_produces_files(self):
        m = manifest.load(ROOT / "examples" / "greeter" / "pkgforge.json")
        with tempfile.TemporaryDirectory() as d:
            res = generate(m, list(TARGETS), d)
        self.assertEqual(set(res), set(TARGETS))
        for t, r in res.items():
            self.assertTrue(r.files, t)

    def test_generation_is_deterministic(self):
        m = manifest.load(ROOT / "examples" / "pyapp" / "pkgforge.json")
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            generate(m, list(TARGETS), a)
            generate(m, list(TARGETS), b)
            self.assertEqual(tree(Path(a)), tree(Path(b)))


class Versions(unittest.TestCase):
    def test_final_release_unchanged(self):
        for f in (versions.deb, versions.arch, versions.gentoo, versions.alpine):
            self.assertEqual(f("1.2.3"), "1.2.3")

    def test_prerelease_syntax(self):
        self.assertEqual(versions.deb("1.2.0-rc1"), "1.2.0~rc1")
        self.assertEqual(versions.gentoo("1.2.0-rc1"), "1.2.0_rc1")
        self.assertEqual(versions.alpine("1.2.0-beta2"), "1.2.0_beta2")
        self.assertEqual(versions.rpm("1.2.0-rc1", 1), ("1.2.0", "0.1.rc1"))
        self.assertEqual(versions.arch("1.2.0-rc1"), "1.2.0rc1")

    def test_rejects_unknown(self):
        with self.assertRaises(versions.VersionTranslateError):
            versions.deb("1.2.0-final-4")


class Manifests(unittest.TestCase):
    def base(self):
        return json.loads((ROOT / "examples" / "greeter" / "pkgforge.json").read_text())

    def test_unknown_key_rejected(self):
        d = self.base()
        d["bogus"] = 1
        with self.assertRaises(manifest.ManifestError):
            manifest.from_dict(d)

    def test_bad_maintainer(self):
        d = self.base()
        d["maintainer"] = "nobody"
        with self.assertRaises(manifest.ManifestError):
            manifest.from_dict(d)

    def test_trailing_period_in_summary(self):
        d = self.base()
        d["summary"] = "Ends with a period."
        with self.assertRaises(manifest.ManifestError):
            manifest.from_dict(d)


class SourceAndDetect(unittest.TestCase):
    def test_tarball_is_reproducible(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            i1 = make_tarball(ROOT / "examples" / "greeter", "greeter", "1.0.0", a)
            i2 = make_tarball(ROOT / "examples" / "greeter", "greeter", "1.0.0", b)
            self.assertEqual(i1.sha256, i2.sha256)
            self.assertEqual(i1.blake2b, i2.blake2b)

    def test_detect(self):
        self.assertEqual(detect(ROOT / "examples" / "rustapp")["build_system"], "rust")
        self.assertEqual(detect(ROOT / "examples" / "goapp")["build_system"], "go")
        self.assertEqual(detect(ROOT / "examples" / "nodeapp")["binaries"], ["nodeapp"])
        self.assertEqual(detect(ROOT / "examples" / "pyapp")["binaries"], ["pyapp"])
        self.assertEqual(detect(ROOT / "examples" / "cmakeapp")["version"], "3.0.1")


class Cli(unittest.TestCase):
    def test_generate_and_check(self):
        m = str(ROOT / "examples" / "greeter" / "pkgforge.json")
        self.assertEqual(main(["check", m]), 0)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(main(["generate", "-m", m, "-t", "arch", "nix", "-o", d]), 0)
            self.assertTrue((Path(d) / "arch" / "PKGBUILD").exists())

    def test_unknown_target(self):
        m = str(ROOT / "examples" / "greeter" / "pkgforge.json")
        self.assertEqual(main(["generate", "-m", m, "-t", "beos"]), 2)


if __name__ == "__main__":
    unittest.main()
