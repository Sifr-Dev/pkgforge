#!/usr/bin/env python3
"""Fail when verify/results.json is missing, stale or the wrong shape.

This is the update gate for the verification evidence. It does not run the
distribution tools; it checks the artifact they produced:

* the file exists and parses;
* `_meta.input_sha256` still matches `examples/greeter` and its manifest, so a
  source or manifest change forces a fresh verification run;
* exactly the ten targets are present, with exactly the checks listed in
  verify/results_schema.py (26 checks in total);
* every check passes except the two known non-passes documented in
  docs/verification.md, which are printed on every run.

Run it with no arguments from any directory.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import results_schema as schema  # noqa: E402


def load(path: Path) -> dict:
    try:
        data = json.loads(path.read_text())
    except FileNotFoundError:
        raise SystemExit(f"FAIL: {path} is missing; run verify/run_verification.py")
    except json.JSONDecodeError as exc:
        raise SystemExit(f"FAIL: {path} is not valid JSON: {exc}")
    if not isinstance(data, dict):
        raise SystemExit(f"FAIL: {path} must contain a JSON object")
    return data


def check(
    data: dict,
    results_path: Path,
    root: Path,
    example: str,
) -> list[str]:
    errors: list[str] = []
    meta = data.get("_meta")
    if not isinstance(meta, dict):
        errors.append(
            "results.json has no _meta block; regenerate it with "
            "verify/run_verification.py"
        )
        meta = {}

    if meta:
        if meta.get("schema") != schema.SCHEMA_VERSION:
            errors.append(
                f"_meta.schema is {meta.get('schema')!r}, expected "
                f"{schema.SCHEMA_VERSION}"
            )
        if meta.get("example") != example:
            errors.append(
                f"_meta.example is {meta.get('example')!r}, expected {example!r}"
            )
        if meta.get("generator") != schema.GENERATOR:
            errors.append(
                f"_meta.generator is {meta.get('generator')!r}, expected "
                f"{schema.GENERATOR!r}"
            )
        try:
            current = schema.example_fingerprint(root, example)
        except FileNotFoundError as exc:
            errors.append(str(exc))
        else:
            if meta.get("input_sha256") != current:
                errors.append(
                    "results.json is stale: _meta.input_sha256 does not match "
                    f"{example}; re-run verify/run_verification.py"
                )

    targets = {k: v for k, v in data.items() if not k.startswith("_")}
    expected = set(schema.EXPECTED_CHECKS)
    missing = sorted(expected - set(targets))
    extra = sorted(set(targets) - expected)
    if missing:
        errors.append(f"missing targets: {', '.join(missing)}")
    if extra:
        errors.append(f"unexpected targets: {', '.join(extra)}")
    if len(targets) != len(schema.EXPECTED_CHECKS):
        errors.append(
            f"found {len(targets)} targets, expected {len(schema.EXPECTED_CHECKS)}"
        )

    total = 0
    non_passes: list[tuple[str, str]] = []
    for target in schema.EXPECTED_CHECKS:
        entry = targets.get(target)
        if not isinstance(entry, dict):
            continue
        checks = entry.get("checks")
        if not isinstance(checks, list):
            errors.append(f"{target}: checks is not a list")
            continue
        names = [c.get("name") if isinstance(c, dict) else None for c in checks]
        promised = list(schema.EXPECTED_CHECKS[target])
        if names != promised:
            errors.append(
                f"{target}: unexpected checks; found {names!r}, expected {promised!r}"
            )
        for item in checks:
            if not isinstance(item, dict) or not isinstance(item.get("ok"), bool):
                errors.append(f"{target}: check without a boolean 'ok' field")
                continue
            total += 1
            if not item["ok"]:
                non_passes.append((target, str(item.get("name"))))

    if total != schema.TOTAL_CHECKS:
        errors.append(f"found {total} checks, expected {schema.TOTAL_CHECKS}")
    if meta:
        if meta.get("target_count") != len(targets):
            errors.append(
                f"_meta.target_count is {meta.get('target_count')!r}, "
                f"but the file has {len(targets)} targets"
            )
        if meta.get("check_count") != total:
            errors.append(
                f"_meta.check_count is {meta.get('check_count')!r}, "
                f"but the file has {total} checks"
            )

    known = []
    for target, name in non_passes:
        reason = schema.KNOWN_NON_PASSES.get((target, name))
        if reason is None:
            errors.append(f"unexpected non-pass: {target}: {name}")
        else:
            known.append((target, name, reason))

    passing = total - len(non_passes)
    print(
        f"{results_path}: {len(targets)} targets, {total} checks, "
        f"{passing} passing, {len(non_passes)} known non-pass"
    )
    for target, name, reason in known:
        print(f"  {target}: {name}")
        print(f"    {reason}")
    for target, name in non_passes:
        if (target, name) in schema.KNOWN_NON_PASSES:
            continue
        print(f"  FAIL {target}: {name}")
    for key in schema.KNOWN_NON_PASSES:
        if key in [(t, n) for t, n in non_passes]:
            continue
        if key[0] in targets:
            print(f"  note: expected non-pass is now passing: {key[0]}: {key[1]}")
    return errors


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--results",
        type=Path,
        default=HERE / "results.json",
        help="results file to check (default: verify/results.json)",
    )
    parser.add_argument(
        "--example",
        default=schema.DEFAULT_EXAMPLE,
        help="example directory relative to --root",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=ROOT,
        help="repository root used for the source fingerprint",
    )
    args = parser.parse_args(argv[1:])

    data = load(args.results)
    errors = check(data, args.results, args.root, args.example)
    if errors:
        print("\nFAIL: verification evidence is out of date")
        for error in errors:
            print(f"  - {error}")
        return 1
    print("OK: verification evidence matches the manifest, example source and schema")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
