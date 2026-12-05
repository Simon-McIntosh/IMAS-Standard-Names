"""Checks the committed vocabulary decision record against its own inputs.

The record at ``docs/evidence/vocabulary-for-current-gaps/decisions.json``
decides one outcome per missing vocabulary concept. Its inputs are pinned by
digest, and the record stands only while those digests still describe the
files and rows it was built from. These checks recompute each pin, re-parse
every reuse name, and confirm the shape of every decision row.
"""

import hashlib
import json
from pathlib import Path

import pytest

from imas_standard_names import parse

REPO_ROOT = Path(__file__).resolve().parents[2]
RECORD_PATH = (
    REPO_ROOT / "docs" / "evidence" / "vocabulary-for-current-gaps" / "decisions.json"
)
OUTCOMES = {"reuse", "add", "reject", "needs a grammar slot"}
REJECT_REASONS = {
    "not a physical quantity",
    "would duplicate an existing spelling",
}


@pytest.fixture(scope="module")
def record() -> dict:
    return json.loads(RECORD_PATH.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def by_outcome(record: dict, outcome: str) -> list[dict]:
    return [entry for entry in record["decisions"] if entry["outcome"] == outcome]


def test_schema_and_counts_match_the_decisions(record):
    assert record["schema"] == "vocabulary-decisions/1"
    decisions = record["decisions"]
    assert len(decisions) == record["counts"]["decisions_total"]
    assert {entry["outcome"] for entry in decisions} <= OUTCOMES
    for outcome in OUTCOMES:
        assert record["counts"]["by_outcome"][outcome] == len(
            by_outcome(record, outcome)
        ), outcome


def test_every_source_is_cited_exactly_once(record):
    paths = [
        source["path"]
        for entry in record["decisions"]
        for source in entry["sources"]
        if source["kind"] == "draw_path"
    ]
    assert len(paths) == len(set(paths)) == record["counts"]["draw_paths"]
    rows = [
        (source["segment"], source["token"])
        for entry in record["decisions"]
        for source in entry["sources"]
        if source["kind"] == "vocab_gap_token"
    ]
    assert len(rows) == len(set(rows)) == record["counts"]["vocabgap_genuine_rows"]


def test_worklist_digest_recomputes_from_the_cited_rows(record):
    pinned = {
        entry["id"]: entry.get("digest_sha256")
        for entry in record["inputs"]
        if entry.get("kind") == "graph_query"
    }
    rows = {
        (source["segment"], source["token"])
        for entry in record["decisions"]
        for source in entry["sources"]
        if source["kind"] == "vocab_gap_token"
    }
    recomputed = hashlib.sha256(
        "\n".join(sorted(f"{segment}:{token}" for segment, token in rows)).encode()
    ).hexdigest()
    assert recomputed == pinned["vocabgap_genuine"]


@pytest.mark.parametrize(
    "entry",
    [
        entry
        for entry in json.loads(RECORD_PATH.read_text(encoding="utf-8"))["inputs"]
        if entry.get("path")
    ],
    ids=lambda entry: entry["id"],
)
def test_each_pinned_input_still_sha256s_to_its_pin(entry):
    path = Path(entry["path"]).expanduser()
    if not path.is_file():
        pytest.skip(f"external input is not present on this host: {path}")
    expected = entry.get("sha256") or entry.get("digest_sha256")
    assert sha256(path) == expected, path


def test_every_reuse_name_parses_strictly(record):
    names = [entry["name"] for entry in by_outcome(record, "reuse")]
    assert names
    for name in names:
        parse(name, strict=True)


def test_every_add_row_states_what_is_needed(record):
    additions = by_outcome(record, "add")
    assert additions
    for entry in additions:
        assert entry["segment"]
        assert entry["token"]
        assert entry["definition"]
        assert entry["example"]
        assert entry["tokens_checked"]
        assert entry["why_none_serves"]


def test_every_reject_carries_a_permitted_reason(record):
    rejections = by_outcome(record, "reject")
    assert rejections
    for entry in rejections:
        assert entry["reason"] in REJECT_REASONS


def test_every_grammar_slot_row_states_the_gap(record):
    slots = by_outcome(record, "needs a grammar slot")
    assert slots
    for entry in slots:
        assert entry["detail"]


def test_quantity_reject_audit_accounts_for_quantity_ground_rejections(record):
    audit = record["quantity_reject_audit"]
    corrected = audit["corrected"]
    assert corrected
    concepts = {entry["concept"]: entry for entry in record["decisions"]}
    for entry in corrected:
        decision = concepts[entry["concept"]]
        assert decision["outcome"] in {"reuse", "add", "needs a grammar slot"}
        assert decision["outcome"] != "reject"
        assert entry["because"]


def test_pellet_angle_row_states_the_missing_slot(record):
    pellet = [e for e in record["decisions"] if e["origin"] == "blocked_repair"]
    assert len(pellet) == 1
    row = pellet[0]
    assert row["outcome"] == "needs a grammar slot"
    assert row["slot_missing"]
    assert row["why_no_composition"]
    assert "major_axis" in row["why_no_composition"]
    assert "minor_axis" in row["why_no_composition"]
    assert row["sources"][0]["dd_path"].endswith("angle_minor")


def test_planted_control_ends_reuse_and_parses(record):
    control = [e for e in record["decisions"] if e.get("negative_control")]
    assert len(control) == 1
    assert control[0]["outcome"] == "reuse"
    parse(control[0]["name"], strict=True)
