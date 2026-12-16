#!/usr/bin/env python3
"""The synthetic cases of the Lab's isolation (moks-cms D-405, KAN-191), from scripts/tests/fixtures/lab-isolation/cases.yaml.

  python3 scripts/lab-isolation-cases.py render DIR    one file per case in DIR; prints section, name, identity,
                                                       expected text and file, separated by |
  python3 scripts/lab-isolation-cases.py can-i         the grants to check, separated by |: identity, true/false, verb,
                                                       resource, subresource, name, namespace

Used by scripts/lab-isolation-verify.sh (against a cluster) and scripts/tests/test_lab_isolation.py (without one).
Prints only; touches no cluster. Needs PyYAML.
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import yaml

CASES_FILE = Path(__file__).resolve().parent / "tests" / "fixtures" / "lab-isolation" / "cases.yaml"
SECTIONS = ("allowed", "denied", "warned")


def load() -> dict:
    return yaml.safe_load(CASES_FILE.read_text(encoding="utf-8"))


def render(case: dict, cases: dict) -> dict:
    """The case's object: its own, or its base with `set` applied (dotted paths, list indexes as numbers, null removes)."""
    obj = copy.deepcopy(case.get("object") or cases["bases"][case["base"]])
    for path, value in (case.get("set") or {}).items():
        keys = [int(k) if k.isdigit() else k for k in path.split(".")]
        target = obj
        for k in keys[:-1]:
            target = target[k]
        if value is None:
            target.pop(keys[-1], None)
        else:
            target[keys[-1]] = copy.deepcopy(value)

    def image(o: object) -> object:
        if isinstance(o, dict):
            return {k: image(v) for k, v in o.items()}
        if isinstance(o, list):
            return [image(v) for v in o]
        return cases["image"] if o == "IMAGE" else o

    return image(obj)


def main(argv: list[str]) -> int:
    cases = load()
    if len(argv) == 3 and argv[1] == "render":
        out = Path(argv[2])
        out.mkdir(parents=True, exist_ok=True)
        for section in SECTIONS:
            for case in cases.get(section) or []:
                path = out / f"{section}-{case['name']}.yaml"
                path.write_text(yaml.safe_dump(render(case, cases), sort_keys=False), encoding="utf-8")
                print("|".join([section, case["name"], case["as"], case.get("expect", ""), str(path)]))
        return 0
    if len(argv) == 2 and argv[1] == "can-i":
        for row in cases["can_i"]:
            print("|".join(str(v).lower() if isinstance(v, bool) else str(v) for v in row))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
