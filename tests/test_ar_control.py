import unittest

from helpers import ROOT  # noqa: F401
from pkgforge.deb import ar, control


class ArTests(unittest.TestCase):
    def test_roundtrip_odd_and_even_sizes(self):
        ms = [ar.Member("a", b"123"), ar.Member("bb", b"1234"), ar.Member("c", b"")]
        back = ar.read(ar.write(ms))
        self.assertEqual([(m.name, m.data) for m in back], [(m.name, m.data) for m in ms])

    def test_bad_magic(self):
        with self.assertRaises(ar.ArError):
            ar.read(b"nope")

    def test_truncated(self):
        blob = ar.write([ar.Member("a", b"hello world")])
        with self.assertRaises(ar.ArError):
            ar.read(blob[:-8])

    def test_name_too_long(self):
        with self.assertRaises(ar.ArError):
            ar.write([ar.Member("x" * 17, b"")])


class ControlTests(unittest.TestCase):
    def test_parse_multiline(self):
        f = control.parse("Package: x\nDescription: short\n long one\n .\n more\n")
        self.assertEqual(f["Description"], "short\nlong one\n\nmore")

    def test_case_insensitive_get(self):
        f = control.parse("package: x\n")
        self.assertEqual(control.get(f, "Package"), "x")

    def test_duplicate_field(self):
        with self.assertRaises(control.ControlError):
            control.parse("Package: a\nPACKAGE: b\n")

    def test_garbage(self):
        for bad in ["no colon here\n", " continuation first\n", "A: b\n\nC: d\n"]:
            with self.subTest(bad=bad):
                with self.assertRaises(control.ControlError):
                    control.parse(bad)

    def test_render_roundtrip(self):
        f = control.parse("Description: s\n l1\n .\n l2\nVersion: 1\nPackage: p\n")
        self.assertEqual(list(control.parse(control.render(f)).items()),
                         [("Package", "p"), ("Version", "1"), ("Description", "s\nl1\n\nl2")])


if __name__ == "__main__":
    unittest.main()
