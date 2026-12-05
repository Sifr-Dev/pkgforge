import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

HAVE_DPKG = shutil.which("dpkg-deb") is not None and shutil.which("dpkg") is not None
needs_dpkg = unittest.skipUnless(HAVE_DPKG, "dpkg is not installed")

BASE_CONTROL = (
    "Package: demo\nVersion: 1.2.3-1\nArchitecture: all\n"
    "Maintainer: Test User <test@example.com>\n"
    "Description: A demo package\n Long text here.\n"
)


def make_tree(files=None, control=BASE_CONTROL, scripts=None, modes=None):
    """Create a package tree in a temp dir and return its Path."""
    d = Path(tempfile.mkdtemp(prefix="pkgforge-test-"))
    (d / "DEBIAN").mkdir()
    (d / "DEBIAN" / "control").write_text(control)
    for name, body in (scripts or {}).items():
        (d / "DEBIAN" / name).write_text(body)
    defaults = {"usr/share/doc/demo/copyright": "MIT\n"}
    for rel, body in {**defaults, **(files or {})}.items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body if isinstance(body, bytes) else body.encode())
    for rel, mode in (modes or {}).items():
        os.chmod(d / rel, mode)
    return d


def cleanup(path):
    shutil.rmtree(path, ignore_errors=True)
