"""Assert a clean install reads the charged-species names as the arm expects.

Run by ``clean-install-run.sh`` against a virtual environment built from a
tagged wheel.  It reports each name's strict-parse, round-trip and parts as
JSON, then states one claim per expected outcome and exits non-zero when any
claim fails.  The expectations differ by arm: the candidate must accept every
name with the repaired parts, while the control must reproduce the older
reading.  A probe that exited zero regardless of the result could not tell a
repaired install from a broken one.

The arm is inferred from the installed version unless ``--expect-arm`` names
one, which lets a caller point a control's expectations at a candidate wheel to
watch the gate refuse.
"""

import json
import sys
from pathlib import Path

import imas_standard_names as pkg
from imas_standard_names import parse
from imas_standard_names.grammar.model import compose_standard_name, parse_standard_name

# The version whose reading the control arm pins. A candidate is any other
# version, so a new release candidate needs its own row only when its expected
# reading changes.
CONTROL_VERSION = "0.12.0rc2"

EXPECTATIONS = {
    "candidate": {
        "ratio_of_ion_to_electron_density": {"strict": True, "roundtrip": True},
        "lithium_6_ion_density": {
            "strict": True,
            "roundtrip": True,
            "subject": "lithium_6",
            "charge_class": "ion",
        },
        "deuterium_tritium_ion_density": {
            "strict": True,
            "roundtrip": True,
            "subject": "deuterium_tritium",
            "charge_class": "ion",
        },
        "beryllium_ion_density": {
            "strict": True,
            "roundtrip": True,
            "subject": "beryllium",
            "charge_class": "ion",
        },
    },
    "control": {
        "ratio_of_ion_to_electron_density": {"strict": False},
        "lithium_6_ion_density": {"strict": False},
        "deuterium_tritium_ion_density": {
            "strict": True,
            "roundtrip": True,
            "subject": "ion",
            "charge_class": None,
        },
        "beryllium_ion_density": {
            "strict": True,
            "roundtrip": True,
            "subject": "beryllium",
            "charge_class": "ion",
        },
    },
}


def expected_arm(argv: list[str], version: str | None) -> tuple[str, str]:
    """Return the arm whose expectations apply, and where that choice came from."""
    if "--expect-arm" in argv:
        index = argv.index("--expect-arm")
        if index + 1 < len(argv) and argv[index + 1] in EXPECTATIONS:
            return argv[index + 1], "--expect-arm"
        raise SystemExit("--expect-arm needs one of: " + ", ".join(EXPECTATIONS))
    return (
        "control" if version == CONTROL_VERSION else "candidate"
    ), "installed version"


def import_path_outside_a_checkout(module_file: str) -> bool:
    """True when no ancestor of the module is a repository root."""
    path = Path(module_file).resolve()
    return not any((parent / ".git").exists() for parent in path.parents)


def shown(value: object) -> str:
    """Render a reading for a claim line, so a token reads as itself not as an enum repr."""
    return str(value) if isinstance(value, str) else repr(value)


def reading(name: str) -> dict:
    rec = {
        "name": name,
        "strict": None,
        "roundtrip": None,
        "subject": None,
        "charge_class": None,
        "error": None,
    }
    try:
        parse(name, strict=True)
        rec["strict"] = True
    except Exception as exc:  # a refusal is the result the claim then judges
        rec["strict"] = False
        rec["error"] = f"{type(exc).__name__}: {exc}"
    if rec["strict"]:
        try:
            parts = parse_standard_name(name)
            rec["subject"] = getattr(parts, "subject", None)
            rec["charge_class"] = getattr(parts, "charge_class", None)
            rec["roundtrip"] = compose_standard_name(parts) == name
        except Exception as exc:  # strict-parseable, but projection refused
            rec["roundtrip"] = False
            rec["error"] = f"{type(exc).__name__}: {exc}"
    return rec


def main(argv: list[str]) -> int:
    version = getattr(pkg, "__version__", None)
    arm, arm_source = expected_arm(argv, version)
    module_file = pkg.__file__

    readings = {name: reading(name) for name in EXPECTATIONS[arm]}
    print(
        json.dumps(
            {
                "version": version,
                "file": module_file,
                "arm": arm,
                "arm_source": arm_source,
                "names": list(readings.values()),
            },
            indent=2,
        )
    )

    failed: list[str] = []

    def claim(label: str, passed: bool, detail: str) -> None:
        if passed:
            print(f"# check {label}: ok")
        else:
            print(f"# check {label}: FAILED -> {detail}")
            failed.append(f"{label} -> {detail}")

    claim(
        "import path outside any checkout",
        import_path_outside_a_checkout(module_file),
        module_file,
    )
    for name, expected in EXPECTATIONS[arm].items():
        got = readings[name]
        for field, want in expected.items():
            got_value = got.get(field)
            claim(
                f"{name} {field} == {want!r}",
                got_value == want,
                f"got {shown(got_value)}",
            )

    if failed:
        print(
            f"# refusal: {len(failed)} claim(s) failed under {arm} expectations "
            f"(arm from {arm_source}, installed version {version})"
        )
        for line in failed:
            print(f"# refused {line}")
    print(f"# result: {arm} arm, {len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
