"""Read a GitHub release for the release-notes checkers beside this module.

The checkers in the per-topic directories ask different questions of a release
body, but they all read it the same way. This module owns that one step, so a
checker declares only what it requires the body to carry.
"""

import json
import subprocess

FIELDS = "tagName,isPrerelease,isDraft,name,body"


def read_release(repo: str, tag: str) -> dict:
    """Return the release metadata ``gh`` reports for ``tag``.

    Exits non-zero when the release cannot be read or its output is not JSON,
    which a checker must report as a failed run rather than as an absent
    spelling or token.
    """
    result = subprocess.run(
        ["gh", "release", "view", tag, "--repo", repo, "--json", FIELDS],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit(f"release_not_readable: {result.stderr.strip()}")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"release_not_json: {exc}") from exc
