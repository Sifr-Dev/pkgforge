# CI steps reproduced locally

The workflow in `.github/workflows/ci.yml` has not run on GitHub Actions. These are the same steps, run by hand in clean distribution root filesystems under bubblewrap on 2025-04-16.

## test job

Environment: Ubuntu 24.04 root filesystem, Python 3.12.3, no third-party packages.

```
cd tests && PYTHONPATH=../src python3 -m unittest discover
```

```
Ran 67 tests in 0.315s
OK
```

The matrix also lists Python 3.10. That half was not reproduced in a container.

## debian job

Environment: Ubuntu 24.04, dpkg-buildpackage, Lintian 2.117.0ubuntu1.6.

```
PYTHONPATH=src python3 -m pkgforge generate -m examples/greeter/pkgforge.json -t ubuntu -o /tmp/out
cp -r examples/greeter /tmp/greeter-1.0.0
cp -r /tmp/out/ubuntu/debian /tmp/greeter-1.0.0/
cd /tmp/greeter-1.0.0 && dpkg-buildpackage -us -uc -b
lintian --pedantic -I --suppress-tags bad-distribution-in-changes-file,initial-upload-closes-no-bugs /tmp/*.changes
```

Output: `dpkg-buildpackage: info: binary-only upload (no source included)`, the package `/tmp/greeter_1.0.0-0ubuntu1_all.deb` exists, and lintian printed no tags and exited 0. Lintian notes that it is running as root; that is a warning about the runner, not a finding about the package.

## arch job

Environment: archlinux base-devel root filesystem, makepkg 7.1.0, Python 3.14.10, namcap 3.6.0. makepkg refuses to run as root, so the build directory was owned by a normal user inside the container.

```
PYTHONPATH=src python3 -m pkgforge generate -m examples/greeter/pkgforge.json -t arch --source-dir examples/greeter -o /tmp/out
cp -r /tmp/out/arch /home/builder/arch
cp /tmp/out/greeter-1.0.0.tar.gz /home/builder/arch/
cd ~/arch && makepkg --printsrcinfo | diff - .SRCINFO && makepkg -f --nodeps
```

Output: the generated `.SRCINFO` matched `makepkg --printsrcinfo` byte for byte, and makepkg finished with `greeter 1.0.0-1` producing `greeter-1.0.0-1-any.pkg.tar.zst`.
