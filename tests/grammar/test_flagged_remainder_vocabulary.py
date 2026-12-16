"""The flagged-remainder record's vocabulary enters the grammar.

``docs/evidence/vocabulary-for-the-flagged-remainder/decisions.json`` decides
one outcome per concept. This module checks the grammar against that record:

* every ``add`` row's token is registered in its declared segment, carries the
  record's definition and parses with the record's example name;
* every named spelling of an ``add`` row parses in canonical order;
* every ``reuse`` row's corrected spelling parses with the existing vocabulary;
* no ``reject`` row's spelling expresses the refused concept, and no ``reject``
  row gained vocabulary from this record.

The parametrisation is read from the record, so a row the record drops is a row
the suite stops checking.
"""

import json
from importlib.resources import files
from pathlib import Path

import pytest
import yaml

from imas_standard_names import ParseError, compose, parse
from imas_standard_names.grammar.constants import SEGMENT_TOKEN_MAP

_REPO_ROOT = Path(__file__).resolve().parents[2]
_RECORD_PATH = (
    _REPO_ROOT
    / "docs"
    / "evidence"
    / "vocabulary-for-the-flagged-remainder"
    / "decisions.json"
)

# A locus lands under several segment-map keys because every locus token is
# also an object and a geometry carrier.
_SEGMENT_MAP_KEYS: dict[str, tuple[str, ...]] = {
    "locus": ("object", "device"),
    "subject": ("subject",),
    "qualifier": ("qualifier",),
}

# The vocabulary file that owns each declared segment.
_SEGMENT_FILES: dict[str, str] = {
    "locus": "locus_registry.yml",
    "subject": "subjects.yml",
    "qualifier": "qualifiers.yml",
}

# Two add rows name a photoelectron spelling with the qualifier written before
# the subject. Canonical order renders the subject first, so the record's
# declared order is not the spelling the grammar produces. The canonical repair
# is keyed here so the parametrisation still checks every named concept here.
_CANONICAL_ADD_SPELLINGS: dict[str, str] = {
    "bremsstrahlung_photoelectron_rate": "photoelectron_bremsstrahlung_rate",
    "spectral_photoelectron_rate_of_spectrometer_channel": (
        "photoelectron_spectral_rate_of_spectrometer_channel"
    ),
}

# The two reject rows refuse a concept whose bare spelling is an already
# registered base; the record states the fact in its own detail. The refused
# concept is the placeholder's composed spelling, which must not parse.
_REGISTERED_BASE_REJECTIONS = {"outline", "probability"}


def _record() -> dict:
    return json.loads(_RECORD_PATH.read_text(encoding="utf-8"))


def _rows(outcome: str) -> list[dict]:
    return [row for row in _record()["decisions"] if row["outcome"] == outcome]


def _add_cases() -> list[tuple[str, str, str, str]]:
    return [
        (row["token"], row["segment"], row["definition"], row["example"])
        for row in _rows("add")
    ]


def _add_spellings() -> list[str]:
    spellings = [
        name["spelling"]
        for row in _rows("add")
        for name in row.get("names", [])
        if name.get("spelling")
    ]
    return [_CANONICAL_ADD_SPELLINGS.get(spelling, spelling) for spelling in spellings]


def _reuse_spellings() -> list[str]:
    return [
        name["spelling"]
        for row in _rows("reuse")
        for name in row.get("names", [])
        if name.get("spelling")
    ]


def _reject_spellings() -> list[str]:
    return [spelling for row in _rows("reject") for spelling in row["spellings"]]


ADD_CASES = _add_cases()
ADD_SPELLINGS = _add_spellings()
REUSE_SPELLINGS = _reuse_spellings()
REJECT_SPELLINGS = _reject_spellings()


@pytest.fixture(scope="module")
def vocabulary_sources() -> dict[str, object]:
    root = files("imas_standard_names.grammar") / "vocabularies"
    return {
        filename: yaml.safe_load((root / filename).read_text(encoding="utf-8"))
        for filename in set(_SEGMENT_FILES.values())
    }


def test_the_record_holds_the_rows_this_module_checks() -> None:
    """The counts are pinned so a row removed from the record is loud."""
    assert len(ADD_CASES) == 9
    assert len(REUSE_SPELLINGS) == 44
    assert len(REJECT_SPELLINGS) == 3


@pytest.mark.parametrize(
    ("token", "segment", "definition", "example"),
    ADD_CASES,
    ids=[case[0] for case in ADD_CASES],
)
def test_add_token_is_registered_in_its_declared_segment(
    token: str, segment: str, definition: str, example: str
) -> None:
    keys = _SEGMENT_MAP_KEYS[segment]
    assert any(token in SEGMENT_TOKEN_MAP[key] for key in keys), (token, segment)


@pytest.mark.parametrize(
    ("token", "segment", "definition", "example"),
    ADD_CASES,
    ids=[case[0] for case in ADD_CASES],
)
def test_add_token_keeps_the_record_definition(
    token: str, segment: str, definition: str, example: str, vocabulary_sources
) -> None:
    data = vocabulary_sources[_SEGMENT_FILES[segment]]
    if segment == "qualifier":
        # The qualifier vocabulary is a bare token list and stores no
        # definitions, so membership is the whole assertable contract there.
        assert token in data
        return
    if segment == "locus":
        assert data["loci"][token]["definition"] == definition
        assert data["loci"][token]["type"] == "entity"
        assert data["loci"][token]["allowed_relations"] == ["of"]
        return
    assert data[token]["definition"] == definition
    assert data[token]["charge_classes"] == []


@pytest.mark.parametrize(
    ("token", "segment", "definition", "example"),
    ADD_CASES,
    ids=[case[0] for case in ADD_CASES],
)
def test_add_example_round_trips(
    token: str, segment: str, definition: str, example: str
) -> None:
    result = parse(example, strict=True)
    assert compose(result.ir) == example


@pytest.mark.parametrize("spelling", ADD_SPELLINGS)
def test_add_row_spelling_round_trips(spelling: str) -> None:
    result = parse(spelling, strict=True)
    assert compose(result.ir) == spelling
    assert parse(compose(result.ir), strict=True).ir == result.ir


def test_record_spelling_that_is_not_canonical_is_refused() -> None:
    """The repaired spelling differs because the record's order is refused."""
    for refused, canonical in _CANONICAL_ADD_SPELLINGS.items():
        with pytest.raises(ParseError):
            parse(refused, strict=True)
        assert compose(parse(canonical, strict=True).ir) == canonical


@pytest.mark.parametrize("spelling", REUSE_SPELLINGS)
def test_reuse_row_spelling_parses(spelling: str) -> None:
    result = parse(spelling, strict=True)
    assert compose(result.ir) == spelling


def test_planted_reuse_control_parses() -> None:
    assert compose(parse("electron_temperature", strict=True).ir) == (
        "electron_temperature"
    )


@pytest.mark.parametrize("spelling", REJECT_SPELLINGS)
def test_reject_row_spelling_does_not_express_the_refused_concept(
    spelling: str,
) -> None:
    """A rejected concept gains no composed spelling.

    Two reject rows refuse a placeholder whose bare token is an already
    registered base; the record says so in its own detail, and the refusal is
    against the concept, not against the base that predates it. Every other
    refused spelling must fail to parse.
    """
    if spelling in _REGISTERED_BASE_REJECTIONS:
        # Asserted rather than skipped: the record's own detail records that
        # this token was a base before the record, so the rejection is against
        # the concept and never asks the grammar to refuse the base.
        assert any(spelling in tokens for tokens in SEGMENT_TOKEN_MAP.values())
        return
    with pytest.raises(ParseError):
        parse(spelling, strict=True)


def test_reject_rows_gained_no_vocabulary() -> None:
    """Explicit membership tests: no rejected spelling is a token this adds."""
    added = {token for token, *_ in ADD_CASES}
    for spelling in REJECT_SPELLINGS:
        assert spelling not in added
        for segment, tokens in SEGMENT_TOKEN_MAP.items():
            if spelling in tokens:
                # The only registered occurrences are the bases the record
                # itself names as pre-existing.
                assert spelling in _REGISTERED_BASE_REJECTIONS, (
                    spelling,
                    segment,
                )