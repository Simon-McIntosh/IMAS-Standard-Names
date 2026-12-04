#!/usr/bin/env bash
# Build a wheel from a tag, install it into a clean virtual environment, and
# report the resolved version, the import path, and each verification name's
# strict-parse, round-trip and parts.
#
# usage: clean-install-run.sh <tag> <label>
#
# Writes one section to stdout. The caller appends it to clean-install.log.
set -u

REPO=/home/ITER/mcintos/Code/imas-standard-names
HERE=$(cd "$(dirname "$0")" && pwd)
TAG=$1
LABEL=$2
export TMPDIR=${TMPDIR:-/tmp}
export UV_CACHE_DIR="$TMPDIR/uvcache"

T=$(mktemp -d "$TMPDIR/cleaninstall-XXXX")
trap 'rm -rf "$T"' EXIT

status=0

echo "===== ${LABEL}: ${TAG} ====="
git clone --quiet --no-hardlinks "$REPO" "$T/src" || status=$?
if [ "$status" -ne 0 ]; then echo "EXIT=${status}"; exit "$status"; fi
git -C "$T/src" checkout --quiet "$TAG" || status=$?
if [ "$status" -ne 0 ]; then echo "tag_not_found"; echo "EXIT=${status}"; exit "$status"; fi

echo "tag_object_type: $(git -C "$T/src" cat-file -t "$TAG")"
echo "tag_target_commit: $(git -C "$T/src" rev-parse "$TAG^{commit}")"
echo "tag_target_subject: $(git -C "$T/src" log -1 --format=%s "$TAG^{commit}")"
echo "tag_annotation_begin"
git -C "$T/src" tag -l --format='%(contents)' "$TAG"
echo "tag_annotation_end"

( cd "$T/src" && uv build --wheel --out-dir "$T/dist" ) || status=$?
if [ "$status" -ne 0 ]; then echo "build_failed"; echo "EXIT=${status}"; exit "$status"; fi

uv venv "$T/venv" || status=$?
if [ "$status" -ne 0 ]; then echo "venv_failed"; echo "EXIT=${status}"; exit "$status"; fi
uv pip install --python "$T/venv/bin/python" "$T/dist/"*.whl || status=$?
if [ "$status" -ne 0 ]; then echo "install_failed"; echo "EXIT=${status}"; exit "$status"; fi

mkdir -p "$T/run"
cp "$HERE/clean-install.py" "$T/run/probe.py"

echo "resolved_version_and_import_path:"
( cd "$T/run" && "$T/venv/bin/python" -I probe.py ) || status=$?
echo "EXIT=${status}"
exit "$status"