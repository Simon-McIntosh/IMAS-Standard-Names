"""Checks committed vocabulary decision records against their own inputs.

Two records decide one outcome per missing vocabulary concept: the
``vocabulary-for-current-gaps`` record and the
``vocabulary-for-the-flagged-remainder`` record. Each is pinned by the digest
of the inputs it was built from, and each stands only while those digests still
describe the files and rows the record cites. These checks recompute each pin,
re-parse every reuse spelling, confirm the shape of every decision row, and
confirm that every input row maps to exactly one decision.

The five outcomes are the vocabulary of both records. ``not a vocabulary gap``
exists because an input row may be blocked by something other than a missing
word; such a row is handed back rather than given a token.
"""

import hashlib
import json
from pathlib import Path

import pytest

from imas_standard_names import parse

REPO_ROOT = Path(__file__).resolve().parents[2]
RECORD_PATHS = [
    REPO_ROOT / "docs" / "evidence" / "vocabulary-for-current-gaps" / "decisions.json",
    REPO_ROOT
    / "docs"
    / "evidence"
    / "vocabulary-for-the-flagged-remainder"
    / "decisions.json",
]
OUTCOMES = {
    "reuse",
    "add",
    "reject",
    "needs a grammar slot",
    "not a vocabulary gap",
}
REJECT_REASONS = {
    "not a physical quantity",
    "would duplicate an existing spelling",
}


@pytest.fixture(
    scope="module",
    params=RECORD_PATHS,
    ids=[path.parent.name for path in RECORD_PATHS],
)
def record(request) -> dict:
    return json.loads(request.param.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def by_outcome(record: dict, outcome: str) -> list[dict]:
    return [entry for entry in record["decisions"] if entry["outcome"] == outcome]


def test_outcome_vocabulary_is_exactly_the_five(record):
    assert OUTCOMES == {
        "reuse",
        "add",
        "reject",
        "needs a grammar slot",
        "not a vocabulary gap",
    }
    assert {entry["outcome"] for entry in record["decisions"]} <= OUTCOMES


def test_schema_and_counts_match_the_decisions(record):
    assert record["schema"] == "vocabulary-decisions/1"
    decisions = record["decisions"]
    assert len(decisions) == record["counts"]["decisions_total"]
    for outcome in OUTCOMES:
        assert record["counts"]["by_outcome"].get(outcome, 0) == len(
            by_outcome(record, outcome)
        ), outcome


def test_every_source_is_cited_exactly_once(record):
    if not any("sources" in entry for entry in record["decisions"]):
        pytest.skip("record cites rows through decision names, not source rows")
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
    if "vocabgap_genuine" not in pinned:
        pytest.skip("record does not cite a vocab-gap worklist digest")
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
        for entry in json.loads(RECORD_PATHS[0].read_text(encoding="utf-8"))["inputs"]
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


def test_every_reuse_corrected_spelling_parses_strictly(record):
    if not any("names" in entry for entry in record["decisions"]):
        pytest.skip("record does not carry per-name corrected spellings")
    spellings = [
        item["spelling"]
        for entry in by_outcome(record, "reuse")
        for item in entry.get("names", [])
        if item.get("spelling")
    ]
    assert spellings
    for spelling in spellings:
        parse(spelling, strict=True)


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


def test_every_reject_carries_a_permitted_reason_and_spellings(record):
    rejections = by_outcome(record, "reject")
    assert rejections
    for entry in rejections:
        assert entry["reason"] in REJECT_REASONS
        assert "spellings" in entry


def test_every_grammar_slot_row_states_the_gap(record):
    slots = by_outcome(record, "needs a grammar slot")
    assert slots
    for entry in slots:
        assert entry["detail"]


def test_every_not_a_vocabulary_gap_row_is_handed_back(record):
    handed_back = by_outcome(record, "not a vocabulary gap")
    if not handed_back:
        pytest.skip("record files no non-vocabulary rows")
    for entry in handed_back:
        assert entry["reason"]
        assert entry["handed_to"]


def test_every_named_concept_carries_a_stored_definition(record):
    entries = [entry for entry in record["decisions"] if "names" in entry]
    if not entries:
        pytest.skip("record does not carry per-name rows")
    for entry in entries:
        assert entry["names"]
        for item in entry["names"]:
            assert item["name"]
            if entry["outcome"] == "not a vocabulary gap":
                continue
            assert item["definition"], (entry["id"], item["name"])


def test_every_input_row_maps_to_exactly_one_decision(record):
    entries = [entry for entry in record["decisions"] if "names" in entry]
    if not entries:
        pytest.skip("record does not carry per-name rows")
    assigned = [
        item["name"]
        for entry in entries
        if not entry.get("negative_control")
        for item in entry["names"]
    ]
    assert len(assigned) == len(set(assigned)), "a row maps to two decisions"
    assert record["coverage"]["gap_rows"] == len(assigned)
    assert record["coverage"]["names_assigned"] == len(assigned)
    assert record["coverage"]["names_assigned_once"] == len(set(assigned))


def test_pinned_input_rows_equal_the_assigned_rows(record):
    if "coverage" not in record:
        pytest.skip("record does not carry coverage facts")
    pinned = [entry for entry in record["inputs"] if entry.get("sha256")]
    assert len(pinned) == 1, "the gap-row input must be pinned by one digest"
    path = Path(pinned[0]["path"]).expanduser()
    if not path.is_file():
        pytest.skip(f"external input is not present on this host: {path}")
    assert sha256(path) == pinned[0]["sha256"]
    input_names = [row["name"] for row in json.loads(path.read_text())["gaps_filed"]]
    assigned = sorted(
        item["name"]
        for entry in record["decisions"]
        if not entry.get("negative_control")
        for item in entry["names"]
    )
    assert assigned == sorted(input_names)


def test_quantity_reject_audit_accounts_for_quantity_ground_rejections(record):
    audit = record.get("quantity_reject_audit")
    if audit is None:
        pytest.skip("record carries no quantity-reject audit")
    corrected = audit["corrected"]
    assert corrected
    concepts = {entry["concept"]: entry for entry in record["decisions"]}
    for entry in corrected:
        decision = concepts[entry["concept"]]
        assert decision["outcome"] in {"reuse", "add", "needs a grammar slot"}
        assert decision["outcome"] != "reject"
        assert entry["because"]


def test_pellet_angle_row_states_the_missing_slot(record):
    if not any("origin" in entry for entry in record["decisions"]):
        pytest.skip("record does not cite origin rows")
    pellet = [e for e in record["decisions"] if e["origin"] == "blocked_repair"]
    if not pellet:
        pytest.skip("record has no blocked-repair row")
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
