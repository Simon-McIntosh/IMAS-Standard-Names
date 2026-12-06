"""Reference-point loci stay limited to reusable geometric positions."""

import pytest

from imas_standard_names import compose, get_grammar_context, parse
from imas_standard_names.grammar.vocab_loaders import load_locus_registry


def test_oblique_reference_point_is_a_governed_locus() -> None:
    registry = load_locus_registry()
    assert "oblique_reference_point" in registry.loci

    grammar = get_grammar_context()["grammar"]
    assert "oblique_reference_point" in grammar["vocabularies"]["locus_registry"]

    aliases = grammar["advisory_aliases"].get("position", {})
    assert aliases.get("oblique_reference_point") is None


def test_oblique_reference_point_is_a_valid_locus() -> None:
    name = "radial_coordinate_at_oblique_reference_point"
    assert compose(parse(name, strict=True).ir) == name


@pytest.mark.parametrize(
    "name",
    [
        "radial_coordinate_at_rectangle_center",
        "radial_coordinate_at_annulus_center",
        "radial_coordinate_of_ferritic_element",
    ],
)
def test_reusable_reference_and_entity_loci_remain_valid(name: str) -> None:
    assert compose(parse(name, strict=True).ir) == name
