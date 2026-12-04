"""Check a GitHub release's body names the repaired spellings.

usage: release-notes-check.py <repo> <tag> [spelling ...]

Prints the release body verbatim, one line per required spelling saying whether
it is present, and exits non-zero when any is absent or the release cannot be
read — so a passing run is evidence the check ran, not merely that nothing
complained. Spellings given after the tag replace the default list, which lets
a control run require a spelling the notes do not carry.
"""

import json
import subprocess
import sys

SPELLINGS = [
    "ratio_of_ion_to_electron_density",
    "deuterium_tritium_ion_density",
    "lithium_6_ion_density",
]


def main() -> int:
    if len(sys.argv) < 3:
        print("usage: release-notes-check.py <repo> <tag> [spelling ...]")
        return 2
    repo, tag = sys.argv[1], sys.argv[2]
    spellings = sys.argv[3:] or SPELLINGS
    result = subprocess.run(
        [
            "gh",
            "release",
            "view",
            tag,
            "--repo",
            repo,
            "--json",
            "tagName,isPrerelease,isDraft,name,body",
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"release_not_readable: {result.stderr.strip()}")
        return 1
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        print(f"release_not_json: {exc}")
        return 1

    body = data.get("body") or ""
    print(f"release_source: gh release view {tag} --repo {repo}")
    print(f"release_name: {data.get('name')}")
    print(f"is_prerelease: {str(data.get('isPrerelease')).lower()}")
    print(f"is_draft: {str(data.get('isDraft')).lower()}")
    print(f"release_body_length: {len(body)}")
    print("release_body_begin")
    print(body)
    print("release_body_end")

    missing = []
    for spelling in spellings:
        present = spelling in body
        print(f"spelling_{spelling}: {'present' if present else 'ABSENT'}")
        if not present:
            missing.append(spelling)

    passed = not missing
    print(f"release_notes_check: {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
