import random
import subprocess
import unittest

from helpers import HAVE_DPKG, needs_dpkg  # noqa: F401
from pkgforge.deb import version


def dpkg_cmp(a, b):
    for op, res in (("lt", -1), ("eq", 0), ("gt", 1)):
        if subprocess.run(["dpkg", "--compare-versions", a, op, b]).returncode == 0:
            return res
    raise AssertionError("dpkg gave no answer")


CASES = [
    ("1.0", "1.0", 0), ("1.0", "1.1", -1), ("1.0~rc1", "1.0", -1), ("1.0", "1.0+b1", -1),
    ("1:0.1", "2.0", 1), ("1.0-1", "1.0-2", -1), ("1.0-10", "1.0-9", 1), ("1.0a", "1.0", 1),
    ("1.0~~", "1.0~", -1), ("2.0.0", "2.0", 1), ("1.01", "1.1", 0), ("1.0-0ubuntu1", "1.0-0ubuntu1~1", 1),
    ("0:1.0", "1.0", 0), ("1.0.", "1.0", 1), ("1.0-1.1", "1.0-1", 1),
]


class KnownCases(unittest.TestCase):
    def test_known(self):
        for a, b, want in CASES:
            with self.subTest(a=a, b=b):
                self.assertEqual(version.compare(a, b), want)
                self.assertEqual(version.compare(b, a), -want)

    def test_invalid(self):
        for bad in ["", "abc", "1.0 beta", "x:1.0", "1.0-", "-1", "1_0"]:
            with self.subTest(bad=bad):
                with self.assertRaises(version.VersionError):
                    version.split(bad)

    def test_split(self):
        self.assertEqual(version.split("2:1.4-3-5"), (2, "1.4-3", "5"))
        self.assertEqual(version.split("1.0"), (0, "1.0", ""))

    def test_total_order_sorting(self):
        vs = ["1.0", "1.0~rc1", "1:0.5", "1.0-2", "1.0-1", "0.9"]
        ordered = sorted(version.Version(v) for v in vs)
        self.assertEqual([v.text for v in ordered], ["0.9", "1.0~rc1", "1.0", "1.0-1", "1.0-2", "1:0.5"])


@needs_dpkg
class AgainstDpkg(unittest.TestCase):
    def test_known_against_dpkg(self):
        for a, b, _ in CASES:
            with self.subTest(a=a, b=b):
                self.assertEqual(version.compare(a, b), dpkg_cmp(a, b))

    def test_random_against_dpkg(self):
        rng = random.Random(20261204)
        alphabet = "0123456789" * 3 + "abcXYZ" + "~+."
        def rand_part(first_digit):
            n = rng.randint(1, 7)
            s = "".join(rng.choice(alphabet) for _ in range(n))
            return ("1" + s) if first_digit and not s[0].isdigit() else s
        def rand_version():
            v = rand_part(True)
            if rng.random() < 0.5:
                v += "-" + "".join(rng.choice("0123456789abc+.~") for _ in range(rng.randint(1, 4)))
            if rng.random() < 0.2:
                v = f"{rng.randint(0, 3)}:" + v
            return v
        checked = 0
        for _ in range(250):
            a, b = rand_version(), rand_version()
            try:
                version.split(a); version.split(b)
            except version.VersionError:
                continue
            checked += 1
            self.assertEqual(version.compare(a, b), dpkg_cmp(a, b), (a, b))
        self.assertGreater(checked, 150)


if __name__ == "__main__":
    unittest.main()
