"""Check a GitHub release body names every vocabulary token it introduces.

usage: release-notes-check.py <repo> <tag> [record.json]

Reads the release body for ``tag``, then for every ``add`` row of the decision
record asserts the body carries the token, its definition and the number of
source paths that needed it. Prints one line per token and exits non-zero when
any is absent, so a passing run is evidence the check ran rather than merely
that nothing complained.

The decision record defaults to the one beside this directory; passing a record
with a token the body does not carry turns the run into a negative control that
must fail.
"""

import json
import subprocess
import sys
from pathlib import Path

DEFAULT_RECORD = (
    Path(__file__).resolve().parents[2]
    / "vocabulary-for-current-gaps"
    / "decisions.json"
)


def _release_body(repo: str, tag: str) -> str:
    result = subprocess.run(
        ["gh", "release", "view", tag, "--repo", repo, "--json", "body"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit(f"release_not_readable: {result.stderr.strip()}")
    return json.loads(result.stdout).get("body") or ""


def main() -> int:
    if len(sys.argv) < 3:
        print("usage: release-notes-check.py <repo> <tag> [record.json]")
        return 2
    repo, tag = sys.argv[1], sys.argv[2]
    record_path = Path(sys.argv[3]) if len(sys.argv) > 3 else DEFAULT_RECORD
    record = json.loads(record_path.read_text())
    adds = [row for row in record["decisions"] if row["outcome"] == "add"]

    body = _release_body(repo, tag)
    print(f"release_source: gh release view {tag} --repo {repo}")
    print(f"release_body_length: {len(body)}")
    print(f"tokens_expected: {len(adds)}")

    missing = []
    for row in adds:
        token = row["token"]
        definition = row["definition"]
        count = len(row["sources"])
        plural = "" if count == 1 else "s"
        needed = f"Needed by {count} source path{plural}."
        present = token in body and definition in body and needed in body
        if not present:
            absent = [
                name
                for name, value in (
                    ("token", token),
                    ("definition", definition),
                    ("source_count", needed),
                )
                if value not in body
            ]
            missing.append((token, absent))
        print(
            f"token_{token}: {'present' if present else 'ABSENT ' + ','.join(absent)}"
        )

    print(f"release_notes_check: {'FAIL' if missing else 'PASS'}")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
