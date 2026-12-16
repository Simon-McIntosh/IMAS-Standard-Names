"""The vocabulary a release candidate adds, named one token at a time.

This module fixes a literal manifest of the tokens the vocabulary-gap worklist
adds, each with the segment it is registered in and an example standard name
that needs it. It asserts against the *installed* ``imas_standard_names``
package, so the same file run against an earlier release candidate fails on
every added token rather than passing because it enumerated whatever that
release happened to carry.

A token whose example name no longer parses, or which has left its declared
segment, fails here. The manifest is deliberately not derived from the
vocabulary: a list computed from the package cannot show that the package is
missing something.
"""

import importlib.util
from pathlib import Path

import pytest

from imas_standard_names import ParseError, compose, parse
from imas_standard_names.grammar.constants import SEGMENT_TOKEN_MAP


def _segment_map_keys() -> dict[str, tuple[str, ...]]:
    """Return the role-to-segment map the vocabulary tests apply.

    The vocabulary test module is loaded from its file path because ``tests``
    has no ``__init__.py``: a package import resolves to whichever ``tests``
    package comes first on ``sys.path``, which need not be this repository.
    """
    path = Path(__file__).with_name("test_dd_gap_vocabulary.py")
    spec = importlib.util.spec_from_file_location("_dd_gap_vocabulary", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module._SEGMENT_MAP_KEYS


_SEGMENT_MAP_KEYS = _segment_map_keys()

# The declared segment is the worklist's name for the role; a locus registers
# under the segment-map keys that carry positions, paths, regions and objects,
# and a geometry carrier registers as a geometric base. The role-to-key mapping
# is the one the vocabulary tests already apply.
ADDED_TOKENS: tuple[tuple[str, str, str], ...] = (
    ("electric", "qualifier", "electric_power"),
    ("first_grid_coordinate", "geometry_carrier", "first_grid_coordinate"),
    ("second_grid_coordinate", "geometry_carrier", "second_grid_coordinate"),
    ("readout_time", "physical_base", "readout_time"),
    ("thick_line_endpoint", "locus", "radial_coordinate_of_thick_line_endpoint"),
    ("volume_element", "physical_base", "volume_element"),
    ("marker_particle", "locus", "position_of_marker_particle"),
    ("sphere_center", "locus", "vertical_coordinate_of_sphere_center"),
    ("flux_limiter", "locus", "radial_coordinate_of_flux_limiter"),
    ("levelset", "locus", "vertical_coordinate_of_levelset"),
    ("contour_node", "locus", "vertical_coordinate_of_contour_node"),
    ("grad_shafranov", "qualifier", "grad_shafranov_residual"),
    (
        "normalized_volume_coordinate",
        "geometry_carrier",
        "normalized_volume_coordinate",
    ),
    ("arc_of_circle_start", "locus", "radial_coordinate_of_arc_of_circle_start"),
    (
        "perturbed_electrostatic_potential",
        "process",
        "momentum_flux_due_to_perturbed_electrostatic_potential",
    ),
    ("zonal", "qualifier", "zonal_electrostatic_potential"),
    ("geometric", "qualifier", "geometric_factor_of_flux_loop"),
    ("fluid", "qualifier", "fluid_count"),
    ("greens_function", "physical_base", "greens_function_of_neutron_detector"),
    ("numerator", "qualifier", "numerator_coefficient_of_filter"),
    ("field_line_start", "locus", "radial_coordinate_of_field_line_start"),
    ("sweep", "qualifier", "sweep_duration"),
    ("quadrature", "qualifier", "quadrature_voltage"),
    ("orbit", "locus", "time_along_orbit"),
    ("fibre_image", "locus", "radius_of_fibre_image"),
    ("latency", "physical_base", "latency"),
    ("threshold_fraction", "physical_base", "threshold_fraction"),
    ("time_step", "physical_base", "time_step"),
    ("annulus_centreline", "locus", "radial_coordinate_of_annulus_centreline"),
    ("oblique_reference_point", "locus", "position_of_oblique_reference_point"),
    (
        "other_isotope",
        "qualifier",
        "ratio_of_neutral_density_to_other_isotope_neutral_density",
    ),
    (
        "metric_coefficient",
        "physical_base",
        "ratio_of_metric_coefficient_to_square_of_magnetic_field_magnitude",
    ),
    ("beamlet", "device", "radius_of_beamlet"),
    ("sublimation_energy", "physical_base", "sublimation_energy"),
    ("flux_expansion", "physical_base", "flux_expansion"),
    ("ripple_amplitude", "physical_base", "ripple_amplitude"),
    ("maxwell", "qualifier", "maxwell_stress"),
    ("atom", "subject", "atom_count"),
    ("photon", "subject", "photon_count"),
    ("spatial_resolution", "qualifier", "spatial_resolution_width"),
    ("loss", "qualifier", "loss_power"),
    ("humidity", "physical_base", "humidity"),
    ("energy_multiplication", "qualifier", "energy_multiplication_factor"),
    ("divergence", "qualifier", "divergence_angle_of_beamlet_group"),
    ("plasma_current", "process", "plasma_pressure_due_to_plasma_current"),
    ("scattering", "process", "heat_flux_due_to_scattering"),
    ("poloidal_field_coil_element", "locus", "width_of_poloidal_field_coil_element"),
    (
        "toroidal_field_coil_element",
        "locus",
        "resistance_of_toroidal_field_coil_element",
    ),
    (
        "correction_coil_element",
        "locus",
        "binormal_coordinate_of_correction_coil_element",
    ),
    ("cryostat_element", "locus", "resistance_of_cryostat_element"),
    ("photoelectron", "subject", "photoelectron_rate"),
    ("apparent", "qualifier", "apparent_surface_temperature"),
    ("thermodynamic", "qualifier", "thermodynamic_temperature_at_wall"),
    ("mechanical", "qualifier", "mechanical_power_of_plant_component_port"),
    ("open", "qualifier", "open_field_line_fraction"),
)


def _segments_for(declared: str) -> tuple[str, ...]:
    return _SEGMENT_MAP_KEYS.get(declared, (declared,))


def _ids() -> list[str]:
    return [f"{token}:{segment}" for token, segment, _ in ADDED_TOKENS]


def test_manifest_is_unique_and_complete() -> None:
    tokens = [token for token, _, _ in ADDED_TOKENS]
    assert len(tokens) == 55
    assert len(set(tokens)) == len(tokens)


@pytest.mark.parametrize(("token", "segment", "example"), ADDED_TOKENS, ids=_ids())
def test_added_token_is_registered_with_a_working_example(
    token: str, segment: str, example: str
) -> None:
    registered = _segments_for(segment)
    assert any(token in SEGMENT_TOKEN_MAP[key] for key in registered), (
        f"{token!r} is not registered under any of {registered!r}"
    )

    try:
        result = parse(example, strict=True)
    except ParseError as exc:  # pragma: no cover - exercised by the control arm
        raise AssertionError(
            f"{example!r} does not parse without the added token {token!r}: {exc}"
        ) from exc
    assert compose(result.ir) == example
    assert parse(compose(result.ir), strict=True).ir == result.ir
