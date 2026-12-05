#!/usr/bin/env python3
"""Run each target's real distribution tooling against pkgforge's output.

Needs unprivileged user namespaces, bubblewrap, and distro root filesystems.
See docs/verification.md for how the environment is set up. Every result is
written to verify/results.json (override with PKGFORGE_RESULTS) together with
the tool name and version that produced it and a `_meta` fingerprint of the
example source. A target with no entry for a check was not verified for that
check.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))

from pkgforge import generate, manifest, source  # noqa: E402

import results_schema  # noqa: E402

ROOTFS = Path(os.environ.get("PKGFORGE_ROOTFS", "/downloads/rootfs"))
BWRAP = os.environ.get("BWRAP", "/tmp/nixp/.nix-portable/bin/bwrap")
# Targets whose own tools are installed on the host itself, so no rootfs is needed.
# Comma-separated, e.g. PKGFORGE_HOST_NATIVE=arch. Only use this when the host is
# the distribution in question (or when its tools are installed and recorded).
HOST_NATIVE = {d for d in os.environ.get("PKGFORGE_HOST_NATIVE", "").split(",") if d}
CONDA = Path(os.environ.get("PKGFORGE_CONDA", "/tmp/mamba/envs/tools"))
WORK = Path(os.environ.get("PKGFORGE_WORK", "/tmp/v2"))
RPMLINT = os.environ.get("PKGFORGE_RPMLINT", "/tmp/rpmlint-run")
NIXP = os.environ.get("PKGFORGE_NIXP", "/tmp/probe/nix-portable")
RESULTS_PATH = Path(os.environ.get("PKGFORGE_RESULTS", HERE / "results.json"))

results: dict[str, dict] = {}


def sh(cmd: list[str] | str, env: dict | None = None, cwd: Path | None = None, timeout: int = 600) -> tuple[int, str]:
    e = {**os.environ, **(env or {})}
    r = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True, env=e, cwd=cwd, timeout=timeout)
    return r.returncode, (r.stdout + r.stderr)


def inroot(distro: str, script: str, uid: int = 0, timeout: int = 900) -> tuple[int, str]:
    if distro in HOST_NATIVE:
        os.makedirs("/tmp/home", exist_ok=True)
        return sh(["sh", "-c", script], env={"HOME": "/tmp/home"}, timeout=timeout)
    cmd = [
        BWRAP, "--bind", str(ROOTFS / distro), "/", "--proc", "/proc", "--dev", "/dev", "--bind", "/tmp", "/tmp",
        "--unshare-user", "--uid", str(uid), "--gid", str(uid), "--setenv", "HOME", "/tmp/home",
        "--setenv", "PATH", "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
        "/bin/sh", "-c", script,
    ]
    return sh(cmd, timeout=timeout)


def record(target: str, tool: str, version: str, name: str, ok: bool, detail: str = "") -> None:
    t = results.setdefault(target, {"tool": tool, "version": version, "checks": []})
    t["tool"], t["version"] = tool, version
    t["checks"].append({"name": name, "ok": ok, "detail": detail.strip()[-600:]})
    print(f"[{'PASS' if ok else 'FAIL'}] {target}: {name}", flush=True)


def first_line(text: str) -> str:
    return next((ln.strip() for ln in text.splitlines() if ln.strip()), "")


def setup(example: Path) -> tuple[manifest.Manifest, source.SourceInfo]:
    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir(parents=True)
    m = manifest.load(example / "pkgforge.json")
    src = source.make_tarball(example, m.name, m.version, WORK / "src")
    return m, src


def gen(m, src, target: str, **over):
    from dataclasses import replace

    mm = replace(m, **over) if over else m
    out = WORK / "gen"
    generate.generate(mm, [target], out, src)
    return out / target


def v_arch(m, src):
    d = WORK / "arch"
    shutil.copytree(gen(m, src, "arch"), d, dirs_exist_ok=True)
    shutil.copy(src.path, d)
    os.makedirs("/tmp/home", exist_ok=True)
    rc, out = inroot("arch", "pacman --version | sed -n 2p | tr -s ' '", 1000)
    pacman = first_line(out).replace(".--.", "").strip()
    rc, out = inroot("arch", f"cd {d} && makepkg -f --noconfirm --nodeps 2>&1 | tail -3", 1000)
    built = bool(list(d.glob("*.pkg.tar.zst")))
    record("arch", "makepkg + namcap", pacman, "makepkg builds the package", built, out)
    rc, out = inroot("arch", f"cd {d} && makepkg --printsrcinfo", 1000)
    record("arch", "makepkg + namcap", pacman, ".SRCINFO equals 'makepkg --printsrcinfo'", out.strip() == (d / ".SRCINFO").read_text().strip(), "")
    rc, out = inroot("arch", f"cd {d} && namcap PKGBUILD; namcap *.pkg.tar.zst", 1000)
    errs = [ln for ln in out.splitlines() if re.search(r" E: ", ln)]
    ver = inroot("arch", "namcap -v")[1].strip().splitlines()[-1]
    record("arch", "makepkg + namcap", f"{pacman}; namcap {ver}", "namcap reports no errors or warnings", not out.strip(), out or "clean")
    record("arch", "makepkg + namcap", f"{pacman}; namcap {ver}", "namcap reports no errors", not errs, "\n".join(errs))


def v_alpine(m, src):
    d = WORK / "alpine"
    shutil.copytree(gen(m, src, "alpine"), d, dirs_exist_ok=True)
    shutil.copy(src.path, d)
    os.makedirs("/tmp/home/.abuild", exist_ok=True)
    inroot("alpine", "abuild-keygen -a -n -q", 1000)
    for pub in Path("/tmp/home/.abuild").glob("*.rsa.pub"):
        shutil.copy(pub, ROOTFS / "alpine" / "etc" / "apk" / "keys" / pub.name)
    ver = first_line(inroot("alpine", "apk --version")[1])
    tool = "abuild + apkbuild-lint"
    rc, out = inroot("alpine", f"cd {d} && apkbuild-lint APKBUILD", 1000)
    record("alpine", tool, ver, "apkbuild-lint reports nothing", rc == 0 and not out.strip(), out or "clean")
    before = (d / "APKBUILD").read_text()
    rc, out = inroot("alpine", f"cd {d} && abuild checksum", 1000)
    record("alpine", tool, ver, "abuild checksum leaves our sha512sums unchanged", (d / "APKBUILD").read_text() == before, out)
    rc, out = inroot("alpine", f"cd {d} && abuild -d -F 2>&1 | tail -4; ls /tmp/home/packages/*/*/ 2>/dev/null", 1000)
    # abuild's REPODEST moved between releases ($HOME/packages vs $HOME/.local/share/abuild).
    apks = [p for base in (Path("/tmp/home/packages"), Path("/tmp/home/.local/share/abuild"))
            for p in base.rglob("greeter-*.apk")]
    record("alpine", tool, ver, "abuild builds and signs the .apk", bool(apks), out)
    if apks:
        rc, out = inroot("alpine", f"apk verify {apks[0]}", 1000)
        record("alpine", tool, ver, "apk verify accepts the signed package", rc == 0, out)
        rc, out = inroot("alpine", f"apk manifest {apks[0]} 2>&1; apk adbdump {apks[0]} 2>&1 | grep -E 'usr/bin|name:' | head", 1000)
        record("alpine", tool, ver, "the apk ships usr/bin/greet", "greet" in out, out)


def _rpm_env() -> dict:
    return {"PATH": f"{CONDA}/bin:" + os.environ["PATH"], "LD_LIBRARY_PATH": f"{CONDA}/lib"}


def v_rpm(m, src, target: str):
    r = WORK / f"rpm-{target}"
    (r / "SOURCES").mkdir(parents=True)
    (r / "SPECS").mkdir()
    shutil.copy(src.path, r / "SOURCES")
    spec = gen(m, src, target) / f"{m.name}.spec"
    shutil.copy(spec, r / "SPECS")
    env = _rpm_env()
    rpmv = first_line(sh("rpmbuild --version", env)[1])
    defs = ["--define", f"_topdir {r}"] + (["--define", "dist .fc45"] if target == "fedora" else [])
    # conda's rpm relocates its macros under the conda prefix; pin the real FHS paths.
    for k, v in {"_prefix": "/usr", "_exec_prefix": "/usr", "_bindir": "/usr/bin", "_sbindir": "/usr/sbin",
                 "_libdir": "/usr/lib64", "_libexecdir": "/usr/libexec", "_datadir": "/usr/share",
                 "_datarootdir": "/usr/share", "_sysconfdir": "/etc", "_localstatedir": "/var",
                 "_mandir": "/usr/share/man", "_defaultdocdir": "/usr/share/doc",
                 "_defaultlicensedir": "/usr/share/licenses", "_docdir": "/usr/share/doc",
                 "_includedir": "/usr/include", "_infodir": "/usr/share/info"}.items():
        defs += ["--define", f"{k} {v}"]
    rc, out = sh(["rpmbuild", "-ba", "--nodeps", *defs, str(r / "SPECS" / spec.name)], env)
    rpms = list((r / "RPMS").rglob("*.rpm"))
    srpms = list((r / "SRPMS").rglob("*.rpm"))
    tool = "rpmbuild + rpmlint"
    record(target, tool, rpmv, "rpmbuild -ba builds the binary and source rpm", rc == 0 and bool(rpms) and bool(srpms), out[-300:])
    rc, out = sh([RPMLINT, "-r", str(HERE / f"rpmlintrc-{target}"), str(r / "SPECS" / spec.name), *map(str, rpms), *map(str, srpms)], env)
    lv = first_line(sh([RPMLINT, "--version"], env)[1])
    errs = [ln for ln in out.splitlines() if ": E:" in ln]
    record(target, tool, f"{rpmv}; rpmlint {lv}", "rpmlint reports no errors", not errs, "\n".join(errs) or out)
    warns = [ln for ln in out.splitlines() if ": W:" in ln]
    record(target, tool, f"{rpmv}; rpmlint {lv}", "rpmlint reports no warnings", not warns, "\n".join(warns) or "clean")


def v_deb(m, src, target: str):
    d = WORK / f"deb-{target}"
    work = d / "build"
    work.mkdir(parents=True)
    from pkgforge.targets import debsrc

    base = debsrc.deb_version(m, target).rsplit("-", 1)[0]
    orig = d / f"{m.name}_{base}.orig.tar.gz"
    shutil.copy(src.path, orig)
    rc, out = sh(["tar", "xzf", str(orig), "-C", str(work)])
    tree = work / f"{m.name}-{m.version}"
    gen(m, src, target)
    shutil.copytree(WORK / "gen" / target / "debian", tree / "debian")
    ver = first_line(inroot("ubuntu", "dpkg-buildpackage --version")[1])
    tool = "dpkg-buildpackage + lintian"
    rc, out = inroot("ubuntu", f"cd {tree} && DEB_BUILD_OPTIONS=nocheck dpkg-buildpackage -us -uc -b 2>&1 | tail -5", 0)
    debs = list(work.glob("*.deb"))
    record(target, tool, ver, "dpkg-buildpackage builds the .deb from the generated debian/ directory", bool(debs), out)
    lv = first_line(inroot("ubuntu", "lintian --version")[1])
    if debs:
        rc, out = inroot("ubuntu", f"cd {work} && lintian --pedantic -I --suppress-tags bad-distribution-in-changes-file,initial-upload-closes-no-bugs *.changes 2>&1", 0)
        errs = [ln for ln in out.splitlines() if ln.startswith("E:")]
        record(target, tool, f"{ver}; {lv}", "lintian reports no errors", not errs, "\n".join(errs) or out or "clean")
        record(target, tool, f"{ver}; {lv}", "lintian reports no warnings", not [ln for ln in out.splitlines() if ln.startswith("W:")], out or "clean")
        rc, out = sh(["python3", "-m", "pkgforge.deb.debcli", "verify", str(debs[0])], {"PYTHONPATH": str(ROOT / "src")})


def v_nix(m, src):
    d = WORK / "nix"
    d.mkdir()
    shutil.copy(src.path, d)
    from dataclasses import replace

    mm = replace(m, source_url=f"file://{d / src.path.name}", source_filename=src.path.name)
    gen(mm, src, "nix")
    nixfile = WORK / "gen" / "nix" / "default.nix"
    env = {"NP_LOCATION": "/tmp/nixp"}
    rc, out = sh([NIXP, "nix-instantiate", "--parse", str(nixfile)], env)
    nv = first_line(sh([NIXP, "nix", "--version"], env)[1])
    record("nix", "nix-instantiate + nix-build", nv, "nix-instantiate --parse accepts default.nix", rc == 0, out[-300:])
    expr = f"with import <nixpkgs> {{}}; callPackage {nixfile} {{}}"
    rc, out = sh([NIXP, "nix-build", "--no-out-link", "-E", expr], env, timeout=900)
    record("nix", "nix-instantiate + nix-build", nv, "nix-build builds the derivation against nixpkgs", rc == 0, out[-400:])


def v_gentoo(m, src):
    repo = WORK / "gentoo-repo"
    (repo / "profiles").mkdir(parents=True)
    (repo / "metadata").mkdir()
    (repo / "profiles" / "repo_name").write_text("pkgforge-test\n"); (repo / "profiles" / "arch.list").write_text("amd64\narm64\nx86\n"); (repo / "profiles" / "categories").write_text("dev-util\n"); (repo / "profiles" / "license_groups").write_text(""); (repo / "licenses").mkdir(); (repo / "licenses" / "MIT").write_text("MIT licence text placeholder for the stub repo\n"); (repo / "profiles" / "profiles.desc").write_text("amd64 default/linux/amd64 stable\narm64 default/linux/arm64 stable\nx86 default/linux/x86 stable\n"); [ (repo / "profiles" / "default" / "linux" / a).mkdir(parents=True, exist_ok=True) or (repo / "profiles" / "default" / "linux" / a / "parent").write_text("") for a in ("amd64","arm64","x86")]
    (repo / "metadata" / "layout.conf").write_text("masters = \nthin-manifests = false\n")
    from dataclasses import replace

    mm = replace(m, source_url="https://example.org/" + src.path.name, source_filename=src.path.name)
    gen(mm, src, "gentoo")
    shutil.copytree(WORK / "gen" / "gentoo", repo, dirs_exist_ok=True)
    rc, out = sh(["pkgcheck", "--version"])
    pv = first_line(out)
    rc, out = sh(["pkgcheck", "scan", "--repo", str(repo), "--exit", "error", "--keywords=-NonsolvableDeps"], cwd=repo)
    record("gentoo", "pkgcheck", pv, "pkgcheck scan reports no errors", rc == 0, out)


def v_void(m, src):
    d = WORK / "void"
    shutil.copytree(gen(m, src, "void"), d, dirs_exist_ok=True)
    (d / "srcpkgs" / m.name).mkdir(parents=True, exist_ok=True)
    rc, out = inroot("void", f"cd {d} && xlint srcpkgs/{m.name}/template", 0)
    xv = first_line(inroot("void", "xbps-query --version")[1])
    record("void", "xlint (xtools)", xv, "xlint reports nothing", rc == 0 and not out.strip(), out or "clean")


def v_homebrew(m, src):
    d = WORK / "brew"
    shutil.copytree(gen(m, src, "homebrew"), d, dirs_exist_ok=True)
    env = {"PATH": f"{CONDA}/bin:" + os.environ["PATH"], "LD_LIBRARY_PATH": f"{CONDA}/lib"}
    rv = first_line(sh("ruby --version", env)[1])
    rc, out = sh(["ruby", "-c", str(d / f"{m.name}.rb")], env)
    record("homebrew", "ruby -c (syntax only)", rv, "formula parses as Ruby", rc == 0, out)


def main(argv: list[str]) -> int:
    example = Path(argv[1]) if len(argv) > 1 else ROOT / "examples" / "greeter"
    only = set(argv[2:])
    m, src = setup(example)
    steps = {
        "arch": lambda: v_arch(m, src), "alpine": lambda: v_alpine(m, src),
        "fedora": lambda: v_rpm(m, src, "fedora"), "opensuse": lambda: v_rpm(m, src, "opensuse"),
        "debian": lambda: v_deb(m, src, "debian"), "ubuntu": lambda: v_deb(m, src, "ubuntu"),
        "nix": lambda: v_nix(m, src), "gentoo": lambda: v_gentoo(m, src),
        "void": lambda: v_void(m, src), "homebrew": lambda: v_homebrew(m, src),
    }
    for name, fn in steps.items():
        if only and name not in only:
            continue
        try:
            fn()
        except Exception as exc:  # keep going: one broken target must not hide the rest
            record(name, "driver", "", "driver ran without an exception", False, repr(exc))
    try:
        example_label = example.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        example_label = str(example.resolve())
    meta = results_schema.build_meta(ROOT, example_label, results)
    payload = {"_meta": meta, **results}
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    print(f"\nwrote {RESULTS_PATH} against {example_label} ({meta['input_sha256'][:12]})")
    bad = [(t, c["name"]) for t, v in results.items() for c in v["checks"] if not c["ok"]]
    print(f"\n{sum(len(v['checks']) for v in results.values())} checks, {len(bad)} failing")
    for t, n in bad:
        print(f"  FAIL {t}: {n}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
