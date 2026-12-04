"""Report strict-parse, round-trip and parts for a release verification install.

Run by ``clean-install-run.sh`` against a clean virtual environment built from
a tagged wheel.  Prints one JSON object so the log carries the version and the
import path the install resolved, beside each name's result.
"""

import json
import sys

import imas_standard_names as pkg
from imas_standard_names import parse
from imas_standard_names.grammar.model import compose_standard_name, parse_standard_name

NAMES = [
    "ratio_of_ion_to_electron_density",
    "lithium_6_ion_density",
    "deuterium_tritium_ion_density",
    "beryllium_ion_density",
]

out = {
    "version": getattr(pkg, "__version__", None),
    "file": pkg.__file__,
    "names": [],
}
for name in NAMES:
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
    except Exception as exc:  # the probe records any refusal as the result
        rec["strict"] = False
        rec["error"] = f"{type(exc).__name__}: {exc}"
    if rec["strict"]:
        try:
            parts = parse_standard_name(name)
            rec["subject"] = getattr(parts, "subject", None)
            rec["charge_class"] = getattr(parts, "charge_class", None)
            rec["roundtrip"] = compose_standard_name(parts) == name
        except Exception as exc:  # a strict-parseable name may still fail projection
            rec["roundtrip"] = False
            rec["error"] = f"{type(exc).__name__}: {exc}"
    out["names"].append(rec)

print(json.dumps(out, indent=2))
sys.exit(0)
