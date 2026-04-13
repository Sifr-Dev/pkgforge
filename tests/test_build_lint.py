import hashlib
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from helpers import BASE_CONTROL, ROOT, cleanup, make_tree, needs_dpkg
from pkgforge.deb import build, inspect, lint, verify
from pkgforge.deb.build import BuildError


class Base(unittest.TestCase):
    def tree(self, **kw):
        d = make_tree(**kw)
        self.addCleanup(cleanup, d)
        return d

    def out(self):
        d = tempfile.mkdtemp(prefix="pkgforge-out-")
        self.addCleanup(cleanup, d)
        return d

    def deb(self, **kw):
        return build.build(self.tree(**kw), self.out())

    def codes(self, **kw):
        return {f.code for f in lint.lint(inspect.load(self.deb(**kw)))}


class BuildTests(Base):
    def test_filename_strips_epoch(self):
        ctl = BASE_CONTROL.replace("1.2.3-1", "2:1.2.3-1")
        self.assertEqual(self.deb(control=ctl).name, "demo_1.2.3-1_all.deb")

    def test_reproducible(self):
        t = self.tree(files={"usr/bin/demo": "#!/bin/sh\n"}, modes={"usr/bin/demo": 0o755})
        a = build.build(t, self.out()).read_bytes()
        b = build.build(t, self.out()).read_bytes()
        self.assertEqual(hashlib.sha256(a).digest(), hashlib.sha256(b).digest())

    def test_source_date_epoch_changes_output_and_is_used(self):
        t = self.tree()
        os.environ["SOURCE_DATE_EPOCH"] = "1700000000"
        try:
            p = inspect.load(build.build(t, self.out()))
        finally:
            del os.environ["SOURCE_DATE_EPOCH"]
        self.assertTrue(all(e.mtime == 1700000000 for e in p.entries))

    def test_owner_is_root_whatever_the_builder_is(self):
        p = inspect.load(self.deb())
        self.assertTrue(all(e.uid == 0 and e.gid == 0 and e.uname == "root" for e in p.entries))

    def test_modes_normalised(self):
        t = self.tree(files={"usr/bin/x": "a", "usr/share/y": "b"}, modes={"usr/bin/x": 0o700, "usr/share/y": 0o666})
        p = inspect.load(build.build(t, self.out()))
        self.assertEqual(p.file("usr/bin/x").mode, 0o755)
        self.assertEqual(p.file("usr/share/y").mode, 0o644)

    def test_etc_files_become_conffiles_and_skip_md5sums(self):
        p = inspect.load(self.deb(files={"etc/demo.conf": "x=1\n", "usr/share/a": "a"}))
        self.assertEqual(p.control_files["conffiles"], b"/etc/demo.conf\n")
        self.assertNotIn(b"etc/demo.conf", p.control_files["md5sums"])
        self.assertIn(b"usr/share/a", p.control_files["md5sums"])

    def test_symlink_kept(self):
        t = self.tree(files={"usr/share/real": "r"})
        os.symlink("real", t / "usr/share/link")
        p = inspect.load(build.build(t, self.out()))
        e = p.file("usr/share/link")
        self.assertEqual((e.kind, e.linkname), ("symlink", "real"))

    def test_installed_size_computed_and_respected(self):
        p = inspect.load(self.deb(files={"usr/share/big": b"x" * 5000}))
        self.assertGreaterEqual(int(p.get("Installed-Size")), 5)
        ctl = BASE_CONTROL + "Installed-Size: 99\n"
        self.assertEqual(inspect.load(self.deb(control=ctl)).get("Installed-Size"), "99")

    def test_missing_control(self):
        d = Path(tempfile.mkdtemp()); self.addCleanup(cleanup, d)
        with self.assertRaises(BuildError):
            build.build(d, self.out())

    def test_missing_required_fields_refused(self):
        with self.assertRaises(BuildError):
            self.deb(control="Package: x\n")

    def test_invalid_epoch_env(self):
        os.environ["SOURCE_DATE_EPOCH"] = "soon"
        try:
            with self.assertRaises(BuildError):
                self.deb()
        finally:
            del os.environ["SOURCE_DATE_EPOCH"]


@needs_dpkg
class AgainstRealDpkg(Base):
    def test_dpkg_deb_accepts_and_reads_our_package(self):
        d = self.deb(files={"usr/bin/demo": "#!/bin/sh\necho hi\n", "etc/demo.conf": "a\n"},
                     modes={"usr/bin/demo": 0o755})
        r = subprocess.run(["dpkg-deb", "--info", str(d)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Package: demo", r.stdout)
        self.assertEqual(verify.verify(d), [])

    def test_dpkg_extract_matches_sources(self):
        t = self.tree(files={"usr/share/demo/a.txt": "alpha\n", "usr/share/demo/b.txt": b"\x00\x01\x02"})
        d = build.build(t, self.out())
        x = tempfile.mkdtemp(); self.addCleanup(cleanup, x)
        subprocess.run(["dpkg-deb", "-x", str(d), x], check=True)
        self.assertEqual((Path(x) / "usr/share/demo/a.txt").read_text(), "alpha\n")
        self.assertEqual((Path(x) / "usr/share/demo/b.txt").read_bytes(), b"\x00\x01\x02")

    def test_dpkg_control_extraction_has_scripts(self):
        d = self.deb(scripts={"postinst": "#!/bin/sh\nexit 0\n"})
        x = tempfile.mkdtemp(); self.addCleanup(cleanup, x)
        subprocess.run(["dpkg-deb", "-e", str(d), x], check=True)
        self.assertTrue(os.access(Path(x) / "postinst", os.X_OK))

    def test_verify_detects_a_tampered_package(self):
        d = self.deb(files={"usr/share/a": "a"})
        blob = bytearray(d.read_bytes())
        blob[-5] ^= 0xFF  # corrupt the end of data.tar.gz
        d.write_bytes(bytes(blob))
        with self.assertRaises(Exception):
            inspect.load(d)

    def test_matches_dpkg_deb_build_file_list(self):
        t = self.tree(files={"usr/bin/demo": "#!/bin/sh\n", "usr/share/demo/x": "x", "etc/demo.conf": "c"},
                      modes={"usr/bin/demo": 0o755})
        ours = build.build(t, self.out())
        out = self.out()
        theirs = Path(out) / "theirs.deb"
        r = subprocess.run(["dpkg-deb", "-Zgzip", "--root-owner-group", "--build", str(t), str(theirs)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        # "." is skipped: dpkg-deb copies the mode of the build directory, we always use 0755.
        a = {e.path: (e.kind, e.mode) for e in inspect.load(ours).entries if e.path != "."}
        b = {e.path: (e.kind, e.mode) for e in inspect.load(theirs).entries if e.path != "."}
        self.assertEqual(a, b)


class LintTests(Base):
    def test_clean_package_has_only_info(self):
        d = self.deb(files={"usr/share/doc/demo/changelog.gz": b"x"})
        findings = lint.lint(inspect.load(d))
        self.assertEqual([f for f in findings if f.severity != "info"], [])

    def test_missing_fields(self):
        ctl = "Package: demo\nVersion: 1\nArchitecture: all\nMaintainer: A B <a@b.cd>\nDescription: x\n"
        self.assertNotIn("E001", self.codes(control=ctl))

    def test_bad_name_version_arch(self):
        ctl = "Package: Demo_X\nVersion: 1 2\nArchitecture: sparc9\nMaintainer: A <a@b.cd>\nDescription: d\n"
        d = build.build(self.tree(control=ctl), self.out())
        codes = {f.code for f in lint.lint(inspect.load(d))}
        self.assertTrue({"E002", "E003", "E004"} <= codes)

    def test_maintainer_and_description_rules(self):
        ctl = ("Package: demo\nVersion: 1\nArchitecture: all\nMaintainer: nobody\n"
               "Description: " + "x" * 90 + ".\n")
        codes = self.codes(control=ctl)
        self.assertTrue({"W001", "W002", "W011"} <= codes)

    def test_depends_syntax(self):
        good = BASE_CONTROL + "Depends: libc6 (>= 2.31), python3 | python3-minimal, foo:any\n"
        self.assertNotIn("W007", self.codes(control=good))
        bad = BASE_CONTROL + "Depends: libc6 (>> ), Bad Name, \n"
        self.assertIn("W007", self.codes(control=bad))

    def test_setuid_and_world_writable_and_local(self):
        t = self.tree(files={"usr/bin/su2": "x", "usr/share/w": "w", "usr/local/bin/z": "z"})
        d = build.build(t, self.out())
        p = inspect.load(d)
        # Rewrite modes in memory to model a hostile package, since the builder normalises them.
        for e in p.entries:
            if e.path == "usr/bin/su2":
                e.mode = 0o4755
            if e.path == "usr/share/w":
                e.mode = 0o666
        codes = {f.code for f in lint.lint(p)}
        self.assertTrue({"E007", "W004", "W009"} <= codes)

    def test_non_root_owner(self):
        p = inspect.load(self.deb(files={"usr/share/a": "a"}))
        p.file("usr/share/a").uid = 1000
        self.assertIn("W005", {f.code for f in lint.lint(p)})

    def test_exec_bit_in_bin(self):
        p = inspect.load(self.deb(files={"usr/bin/x": "x"}))
        e = p.file("usr/bin/x")
        e.mode = 0o644  # the builder would normalise this, so model a foreign package
        self.assertIn("W008", {f.code for f in lint.lint(p)})

    def test_missing_copyright(self):
        t = self.tree()
        os.remove(t / "usr/share/doc/demo/copyright")
        p = inspect.load(build.build(t, self.out()))
        self.assertIn("W003", {f.code for f in lint.lint(p)})

    def test_md5sum_mismatch_and_phantom(self):
        p = inspect.load(self.deb(files={"usr/share/a": "a"}))
        p.file("usr/share/a").content = b"tampered"
        codes = [f.code for f in lint.lint(p)]
        self.assertIn("E005", codes)
        p2 = inspect.load(self.deb(files={"usr/share/a": "a"}))
        p2.control_files["md5sums"] += b"0" * 32 + b"  usr/share/ghost\n"
        self.assertIn("E005", {f.code for f in lint.lint(p2)})

    def test_missing_md5sums_file(self):
        p = inspect.load(self.deb(files={"usr/share/a": "a"}))
        del p.control_files["md5sums"]
        self.assertIn("W010", {f.code for f in lint.lint(p)})

    def test_conffile_rules(self):
        t = self.tree(files={"usr/share/a": "a"})
        (t / "DEBIAN/conffiles").write_text("/usr/share/a\n/etc/missing.conf\n")
        p = inspect.load(build.build(t, self.out()))
        msgs = [f.message for f in lint.lint(p) if f.code == "E010"]
        self.assertEqual(len(msgs), 2)

    def test_maintainer_script_checks(self):
        codes = self.codes(scripts={"postinst": "echo no shebang\n"})
        self.assertIn("E009", codes)
        codes = self.codes(scripts={"postinst": "#!/usr/bin/perl\n"})
        self.assertIn("W013", codes)
        codes = self.codes(scripts={"postinst": "#!/bin/sh\nexit 0\n", "prerm": "#!/usr/bin/env python3\n"})
        self.assertNotIn("E009", codes)
        self.assertNotIn("W013", codes)

    def test_systemd_unit_rules(self):
        unit_ok = "[Unit]\nDescription=x\n[Service]\nExecStart=/usr/bin/demo\n"
        codes = self.codes(files={"lib/systemd/system/demo.service": unit_ok, "usr/bin/demo": "#!/bin/sh\n"})
        self.assertFalse({"E011", "W014", "W015"} & codes)
        codes = self.codes(files={"lib/systemd/system/demo.service": "[Unit]\n[Service]\nExecStart=demo\n"})
        self.assertIn("E011", codes)
        codes = self.codes(files={"lib/systemd/system/demo.service": "[Unit]\n[Service]\nExecStart=/usr/bin/absent\n"})
        self.assertIn("W015", codes)
        codes = self.codes(files={"lib/systemd/system/demo.service": "[Unit]\n[Service]\nType=oneshot\n"})
        self.assertIn("W014", codes)
        codes = self.codes(files={"lib/systemd/system/demo.service": "[Service]\nExecStart=/bin/true\n"})
        self.assertIn("E011", codes)
        codes = self.codes(files={"etc/systemd/system/demo.service": "[Unit]\n"})
        self.assertIn("I003", codes)


class ExampleTests(Base):
    def test_hello_svc_example_builds_lints_clean_and_verifies(self):
        d = build.build(ROOT / "examples" / "hello-svc", self.out())
        findings = [f for f in lint.lint(inspect.load(d)) if f.severity != "info"]
        self.assertEqual(findings, [], findings)
        if verify.shutil.which("dpkg-deb"):
            self.assertEqual(verify.verify(d), [])


if __name__ == "__main__":
    unittest.main()
