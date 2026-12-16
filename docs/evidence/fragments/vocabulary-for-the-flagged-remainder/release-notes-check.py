"""Check a release body names every vocabulary token it introduces.

usage: release-notes-check.py <body-file> [record.json]

Reads a release body from ``body-file`` and, for every ``add`` row of the
decision record, asserts the body carries the token, its definition and the
number of standard names that needed it. Prints one line per token and exits
non-zero when any is absent, so a passing run is evidence the check ran rather
than merely that nothing complained.

The decision record defaults to the one beside this directory. Passing a body
that omits a token — or a record with a token the body does not carry — turns
the run into a negative control that must fail.

The body to check is the one the release actually carries, which can be read
from a published release with:

    gh release view <tag> --repo <owner>/IMAS-Standard-Names \
        --json body --jq .body > /tmp/release-body.md
"""

import json
import sys
from pathlib import Path

DEFAULT_RECORD = (
    Path(__file__).resolve().parents[2]
    / "vocabulary-for-the-flagged-remainder"
    / "decisions.json"
)


def _needed(count: int) -> str:
    plural = "" if count == 1 else "s"
    return f"Needed by {count} standard name{plural}."


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: release-notes-check.py <body-file> [record.json]")
        return 2
    body_path = Path(sys.argv[1])
    record_path = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_RECORD
    record = json.loads(record_path.read_text())
    adds = [row for row in record["decisions"] if row["outcome"] == "add"]

    body = body_path.read_text()
    print(f"release_body: {body_path}")
    print(f"release_body_length: {len(body)}")
    print(f"tokens_expected: {len(adds)}")

    missing = []
    names_total = 0
    segments = set()
    for row in adds:
        token = row["token"]
        definition = row["definition"]
        count = len(row["names"])
        names_total += count
        segments.add(row["segment"])
        needed = _needed(count)
        absent = [
            name
            for name, value in (
                ("token", token),
                ("definition", definition),
                ("name_count", needed),
            )
            if value not in body
        ]
        if absent:
            missing.append((token, absent))
        state = "present" if not absent else "ABSENT " + ",".join(absent)
        print(f"token_{token}: {state}")

    segments_line = ", ".join(sorted(segments))
    total_line = (
        f"Total: {len(adds)} added tokens across {len(segments)} segments, "
        f"needed by {names_total} standard names."
    )
    if total_line not in body:
        missing.append(("<totals>", ["summary_line"]))
    print(f"segments: {segments_line}")
    print(f"summary_line: {'present' if total_line in body else 'ABSENT'}")

    print(f"release_notes_check: {'FAIL' if missing else 'PASS'}")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
