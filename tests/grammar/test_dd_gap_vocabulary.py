"""DD-backed vocabulary registrations and canonical quantity identities."""

import json
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path

import pytest
import yaml

from imas_standard_names import ParseError, compose, parse
from imas_standard_names.grammar.constants import SEGMENT_TOKEN_MAP
from imas_standard_names.grammar.ir import StandardNameIR


@dataclass(frozen=True)
class VocabularyCase:
    """A governed token, its definition and a quantity from its DD source."""

    token: str
    segment: str
    filename: str
    definition: str
    name: str
    source_path: str
    expected_spelling: str
    expected_ir: dict[str, object] | None = None
    allowed_relations: tuple[str, ...] | None = None
    kind: str | None = None
    inherently_dimensional: bool | None = None
    registered_type: str | None = None


# The decision record names a locus as ``locus`` and a geometry carrier as
# ``geometry_carrier``; the segment map files a locus token under each role it
# can carry a position or a coordinate for.
_SEGMENT_MAP_KEYS: dict[str, tuple[str, ...]] = {
    "locus": ("position", "geometry", "path", "object", "device"),
    "geometry_carrier": ("geometric_base",),
}


CASES = [
    VocabularyCase(
        "horizontal",
        "component",
        "components.yml",
        "Selects the horizontal transverse direction of a beam cross-section, perpendicular to its vertical transverse direction and beam propagation axis.",
        "horizontal_width",
        "nbi/unit/beamlets_group/width_horizontal",
        expected_spelling="horizontal_width",
        expected_ir={
            "base": {"token": "width", "kind": "quantity"},
            "projection": {"axis": "horizontal", "shape": "component"},
        },
    ),
    VocabularyCase(
        "pipe",
        "object",
        "locus_registry.yml",
        "A bounded tubular conduit transporting a fluid between inlet and outlet.",
        "length_of_pipe",
        "gas_injection/pipe/length",
        expected_spelling="length_of_pipe",
        expected_ir={
            "base": {"token": "length", "kind": "quantity"},
            "locus": {"relation": "of", "token": "pipe", "type": "entity"},
        },
    ),
    VocabularyCase(
        "image_surface",
        "position",
        "locus_registry.yml",
        "The optical surface on which an optical system forms a focused image.",
        "radius_of_image_surface",
        "spectrometer_uv/channel/grating/image_field/curvature_radius",
        expected_spelling="radius_of_image_surface",
        expected_ir={
            "base": {"token": "radius", "kind": "quantity"},
            "locus": {"relation": "of", "token": "image_surface", "type": "position"},
        },
    ),
    VocabularyCase(
        "ion_source",
        "object",
        "locus_registry.yml",
        "The emitting source that creates and extracts ions to form an injected particle beam.",
        "area_of_ion_source",
        "nbi/unit/source/surface",
        expected_spelling="area_of_ion_source",
        expected_ir={
            "base": {"token": "area", "kind": "quantity"},
            "locus": {"relation": "of", "token": "ion_source", "type": "entity"},
        },
    ),
    VocabularyCase(
        "optical_fibre",
        "object",
        "locus_registry.yml",
        "An individual dielectric optical waveguide fibre that transports light, distinct from a bundle of fibres.",
        "radius_of_optical_fibre",
        "camera_visible/channel/fibre_bundle/fibre_radius",
        expected_spelling="radius_of_optical_fibre",
        expected_ir={
            "base": {"token": "radius", "kind": "quantity"},
            "locus": {"relation": "of", "token": "optical_fibre", "type": "entity"},
        },
    ),
    VocabularyCase(
        "power_convertor",
        "object",
        "locus_registry.yml",
        "Electrical equipment that converts and regulates power delivered to a load.",
        "voltage_of_power_convertor",
        "pf_active/supply/voltage",
        expected_spelling="voltage_of_power_convertor",
        expected_ir={
            "base": {"token": "voltage", "kind": "quantity"},
            "locus": {"relation": "of", "token": "power_convertor", "type": "entity"},
        },
    ),
    VocabularyCase(
        "slit",
        "object",
        "locus_registry.yml",
        "A narrow optical aperture that limits the admitted light in one transverse direction.",
        "width_of_slit",
        "spectrometer_visible/channel/grating_spectrometer/slit_width",
        expected_spelling="width_of_slit",
        expected_ir={
            "base": {"token": "width", "kind": "quantity"},
            "locus": {"relation": "of", "token": "slit", "type": "entity"},
        },
    ),
    VocabularyCase(
        "arc_of_circle",
        "geometry_representation",
        "geometry_representations.yml",
        "A contour represented by circular arc segments, each specified by an endpoint and a curvature radius.",
        "radial_arc_of_circle_vertex_of_antenna_strap",
        "ic_antennas/antenna/module/strap/geometry/arcs_of_circle/r",
        expected_spelling="radial_arc_of_circle_vertex_of_antenna_strap",
        expected_ir={
            "base": {"token": "vertex", "kind": "geometry"},
            "qualifiers": [{"token": "arc_of_circle"}],
            "locus": {"relation": "of", "token": "antenna_strap", "type": "entity"},
            "projection": {"axis": "radial", "shape": "coordinate"},
        },
    ),
    VocabularyCase(
        "image",
        "geometric_base",
        "geometry_carriers.yml",
        "The spatial image of an object formed by an optical system.",
        "vertical_image_of_optical_fibre",
        "spectrometer_visible/channel/fibre_image/outline/z",
        expected_spelling="vertical_image_of_optical_fibre",
        expected_ir={
            "base": {"token": "image", "kind": "geometry"},
            "locus": {"relation": "of", "token": "optical_fibre", "type": "entity"},
            "projection": {"axis": "vertical", "shape": "coordinate"},
        },
    ),
    VocabularyCase(
        "thermal_shield",
        "object",
        "locus_registry.yml",
        "A shielding structure that intercepts thermal radiation and reduces heat transfer to colder equipment.",
        "radial_outline_of_thermal_shield",
        "cryostat/description_2d/thermal_shield/unit/annular/outline_outer/r",
        expected_spelling="radial_outline_of_thermal_shield",
        expected_ir={
            "base": {"token": "outline", "kind": "geometry"},
            "locus": {"relation": "of", "token": "thermal_shield", "type": "entity"},
            "projection": {"axis": "radial", "shape": "coordinate"},
        },
    ),
    VocabularyCase(
        "oblique",
        "geometry_representation",
        "geometry_representations.yml",
        "A planar cross-section represented by inclined edges and reference coordinates rather than an axis-aligned rectangle.",
        "vertical_oblique_position_of_iron_core_segment",
        "iron_core/segment/geometry/oblique/z",
        expected_spelling="vertical_oblique_position_of_iron_core_segment",
        expected_ir={
            "base": {"token": "position", "kind": "geometry"},
            "qualifiers": [{"token": "oblique"}],
            "locus": {"relation": "of", "token": "iron_core_segment", "type": "entity"},
            "projection": {"axis": "vertical", "shape": "coordinate"},
        },
    ),
    VocabularyCase(
        "thick_line",
        "geometry_representation",
        "geometry_representations.yml",
        "A cross-section represented by a central line segment together with its finite transverse thickness.",
        "radial_thick_line_vertex_of_plasma_filament",
        "pf_plasma/element/geometry/thick_line/first_point/r",
        expected_spelling="radial_thick_line_vertex_of_plasma_filament",
        expected_ir={
            "base": {"token": "vertex", "kind": "geometry"},
            "qualifiers": [{"token": "thick_line"}],
            "locus": {"relation": "of", "token": "plasma_filament", "type": "entity"},
            "projection": {"axis": "radial", "shape": "coordinate"},
        },
    ),
    VocabularyCase(
        "ballooning_parameter",
        "physical_base",
        "physical_bases.yml",
        "The normalized pressure-gradient parameter that measures ballooning-mode drive in the adopted equilibrium convention.",
        "ratio_of_critical_ballooning_parameter_to_ballooning_parameter",
        "summary/pedestal_fits/mtanh/stability/bootstrap_current_hager/alpha_ratio/value",
        expected_spelling="ratio_of_critical_ballooning_parameter_to_ballooning_parameter",
        expected_ir={
            "base": {"token": "placeholder", "kind": "quantity"},
            "operators": [
                {
                    "kind": "binary",
                    "op": "ratio",
                    "separator": "to",
                    "args": [
                        {
                            "base": {
                                "token": "ballooning_parameter",
                                "kind": "quantity",
                            },
                            "qualifiers": [{"token": "critical", "category": "state"}],
                        },
                        {"base": {"token": "ballooning_parameter", "kind": "quantity"}},
                    ],
                }
            ],
        },
    ),
    VocabularyCase(
        "delta_prime",
        "physical_base",
        "physical_bases.yml",
        "The tearing-stability contribution with inverse-length units entering the modified Rutherford equation for magnetic-island width evolution.",
        "delta_prime_of_neoclassical_tearing_mode",
        "ntms/time_slice/mode/deltaw/value",
        expected_spelling="delta_prime_of_neoclassical_tearing_mode",
        expected_ir={
            "base": {"token": "delta_prime", "kind": "quantity"},
            "locus": {
                "relation": "of",
                "token": "neoclassical_tearing_mode",
                "type": "entity",
            },
        },
    ),
    VocabularyCase(
        "helical",
        "qualifier",
        "qualifiers.yml",
        "Selects a variation following a helical path around a toroidal confinement system.",
        "effective_helical_ripple_magnetic_field_amplitude",
        "summary/local/r_eff_norm_2_3/effective_helical_ripple/value",
        expected_spelling="effective_helical_ripple_magnetic_field_amplitude",
        expected_ir={
            "base": {"token": "magnetic_field", "kind": "quantity"},
            "qualifiers": [
                {"token": "effective", "category": "state"},
                {"token": "helical", "category": "geometry"},
                {"token": "ripple", "category": "geometry"},
            ],
            "operators": [{"kind": "unary_postfix", "op": "amplitude"}],
        },
    ),
    VocabularyCase(
        "ripple",
        "qualifier",
        "qualifiers.yml",
        "Selects the modulation of magnetic-field magnitude, with the particular ripple measure defined by its physical convention.",
        "effective_helical_ripple_magnetic_field_amplitude",
        "summary/local/r_eff_norm_2_3/effective_helical_ripple/value",
        expected_spelling="effective_helical_ripple_magnetic_field_amplitude",
        expected_ir={
            "base": {"token": "magnetic_field", "kind": "quantity"},
            "qualifiers": [
                {"token": "effective", "category": "state"},
                {"token": "helical", "category": "geometry"},
                {"token": "ripple", "category": "geometry"},
            ],
            "operators": [{"kind": "unary_postfix", "op": "amplitude"}],
        },
    ),
    VocabularyCase(
        "sine",
        "qualifier",
        "qualifiers.yml",
        "Selects the sine basis functions in a Fourier expansion of a periodic quantity.",
        "sine_coefficient_radial_derivative_of_flux_surface",
        "gyrokinetics_local/flux_surface/ds_dr_minor_norm",
        expected_spelling="sine_coefficient_radial_derivative_of_flux_surface",
        expected_ir={
            "base": {"token": "coefficient", "kind": "quantity"},
            "qualifiers": [{"token": "sine", "category": "diagnostic"}],
            "locus": {"relation": "of", "token": "flux_surface", "type": "position"},
            "operators": [{"kind": "unary_prefix", "op": "radial_derivative"}],
        },
    ),
    VocabularyCase(
        "stress",
        "physical_base",
        "physical_bases.yml",
        "A rank-two tensor whose contraction with a surface normal gives force per unit area transmitted across that surface.",
        "stress",
        "mhd_linear/time_slice/toroidal_mode/plasma/ntv/imaginary",
        expected_spelling="stress",
        expected_ir={"base": {"token": "stress", "kind": "quantity"}},
    ),
    VocabularyCase(
        "magnetic_field_line",
        "position",
        "locus_registry.yml",
        "A curve whose tangent is everywhere parallel to the magnetic-field vector.",
        "vertical_position_of_magnetic_field_line",
        "plasma_initiation/b_field_lines/starting_positions/z",
        expected_spelling="vertical_position_of_magnetic_field_line",
        expected_ir={
            "base": {"token": "position", "kind": "geometry"},
            "locus": {
                "relation": "of",
                "token": "magnetic_field_line",
                "type": "position",
            },
            "projection": {"axis": "vertical", "shape": "coordinate"},
        },
    ),
    VocabularyCase(
        "grid",
        "geometric_base",
        "geometry_carriers.yml",
        "A set of spatial sampling points on which a physical field or distribution is represented, with coordinates and connectivity specified independently.",
        "vertical_grid",
        "b_field_non_axisymmetric/time_slice/field_map/grid/z",
        expected_spelling="vertical_grid",
        expected_ir={
            "base": {"token": "grid", "kind": "geometry"},
            "projection": {"axis": "vertical", "shape": "coordinate"},
        },
    ),
    VocabularyCase(
        "pre_sawtooth_crash",
        "position",
        "locus_registry.yml",
        "The evaluation state immediately before a sawtooth crash.",
        "psi_star_at_pre_sawtooth_crash",
        "sawteeth/profiles_1d/psi_star_pre_crash",
        expected_spelling="psi_star_at_pre_sawtooth_crash",
        expected_ir={
            "base": {"token": "psi_star", "kind": "quantity"},
            "locus": {
                "relation": "at",
                "token": "pre_sawtooth_crash",
                "type": "position",
            },
        },
    ),
    VocabularyCase(
        "chemical",
        "qualifier",
        "qualifiers.yml",
        "Selects material removal mediated by chemical reaction and volatile-product formation.",
        "effective_chemical_coefficient_due_to_sputtering",
        "wall/global_quantities/neutral/incident_species/sputtering_chemical",
        expected_spelling="effective_chemical_coefficient_due_to_sputtering",
        expected_ir={
            "base": {"token": "coefficient", "kind": "quantity"},
            "qualifiers": [
                {"token": "effective", "category": "state"},
                {"token": "chemical", "category": "source"},
            ],
            "mechanism": {"token": "sputtering"},
        },
    ),
    VocabularyCase(
        "tritium_decay",
        "process",
        "processes.yml",
        "Radioactive beta decay of tritium whose emitted electrons supply a runaway-electron seed population.",
        "runaway_electron_source_rate_due_to_tritium_decay",
        "runaway_electrons/ggd_fluid/ddensity_dt_tritium/values",
        expected_spelling="runaway_electron_source_rate_due_to_tritium_decay",
        expected_ir={
            "base": {"token": "source_rate", "kind": "quantity"},
            "qualifiers": [{"token": "runaway_electron"}],
            "mechanism": {"token": "tritium_decay"},
        },
    ),
    VocabularyCase(
        "bounce",
        "qualifier",
        "qualifiers.yml",
        "Selects the periodic bounce or transit motion along a particle orbit used as the angular variable of an orbit Fourier expansion.",
        "bounce_mode_number",
        "distributions/distribution/markers/orbit_integrals/bounce_harmonics",
        expected_spelling="bounce_mode_number",
        expected_ir={
            "base": {"token": "mode_number", "kind": "quantity"},
            "qualifiers": [{"token": "bounce", "category": "transport"}],
        },
    ),
    VocabularyCase(
        "compressive",
        "qualifier",
        "qualifiers.yml",
        "Selects a structural force component defined as positive when it compresses the loaded component.",
        "radial_compressive_force_of_poloidal_field_coil",
        "pf_active/coil/force_radial_crushing",
        expected_spelling="radial_compressive_force_of_poloidal_field_coil",
        expected_ir={
            "base": {"token": "force", "kind": "quantity"},
            "qualifiers": [{"token": "compressive", "category": "engineering"}],
            "locus": {
                "relation": "of",
                "token": "poloidal_field_coil",
                "type": "entity",
            },
            "projection": {"axis": "radial", "shape": "component"},
        },
    ),
    VocabularyCase(
        "cosine",
        "qualifier",
        "qualifiers.yml",
        "Selects the cosine basis functions in a Fourier expansion of a periodic quantity.",
        "cosine_coefficient_radial_derivative_of_flux_surface",
        "gyrokinetics_local/flux_surface/dc_dr_minor_norm",
        expected_spelling="cosine_coefficient_radial_derivative_of_flux_surface",
        expected_ir={
            "base": {"token": "coefficient", "kind": "quantity"},
            "qualifiers": [{"token": "cosine", "category": "diagnostic"}],
            "locus": {"relation": "of", "token": "flux_surface", "type": "position"},
            "operators": [{"kind": "unary_prefix", "op": "radial_derivative"}],
        },
    ),
    VocabularyCase(
        "fragmentation",
        "process",
        "processes.yml",
        "Breakup of a solid pellet into smaller fragments, including the gas released during that breakup.",
        "gas_flow_of_pellet_injector_due_to_fragmentation",
        "spi/injector/fragmentation_gas/flow_rate",
        expected_spelling="gas_flow_of_pellet_injector_due_to_fragmentation",
        expected_ir={
            "base": {"token": "flow", "kind": "quantity"},
            "qualifiers": [{"token": "gas", "category": "source"}],
            "locus": {"relation": "of", "token": "pellet_injector", "type": "entity"},
            "mechanism": {"token": "fragmentation"},
        },
    ),
    VocabularyCase(
        "threshold_crossing",
        "position",
        "locus_registry.yml",
        "The event at which a specified observable first crosses a prescribed threshold in a specified direction.",
        "time_at_threshold_crossing",
        "summary/disruption/time_half_ip/value",
        expected_spelling="time_at_threshold_crossing",
        expected_ir={
            "base": {"token": "time", "kind": "quantity"},
            "locus": {
                "relation": "at",
                "token": "threshold_crossing",
                "type": "position",
            },
        },
    ),
    VocabularyCase(
        "lithium_6",
        "subject",
        "subjects.yml",
        "The lithium isotope with mass number six, whose abundance is measured relative to total lithium in the blanket.",
        "lithium_6_fraction_of_breeder_blanket",
        "breeding_blanket/li6_fraction",
        expected_spelling="lithium_6_fraction_of_breeder_blanket",
        expected_ir={
            "base": {"token": "fraction", "kind": "quantity"},
            "qualifiers": [{"token": "lithium_6"}],
            "locus": {"relation": "of", "token": "breeder_blanket", "type": "entity"},
        },
    ),
    VocabularyCase(
        "second_inclination",
        "qualifier",
        "qualifiers.yml",
        "Selects the second edge-orientation angle in a two-angle oblique cross-section parameterization.",
        "second_inclination_oblique_angle_of_iron_core_segment",
        "iron_core/segment/geometry/oblique/beta",
        expected_spelling="second_inclination_oblique_angle_of_iron_core_segment",
        expected_ir={
            "base": {"token": "angle", "kind": "quantity"},
            "qualifiers": [
                {"token": "second_inclination", "category": "geometry"},
                {"token": "oblique"},
            ],
            "locus": {"relation": "of", "token": "iron_core_segment", "type": "entity"},
        },
    ),
    VocabularyCase(
        "rotational",
        "qualifier",
        "qualifiers.yml",
        "Selects the pressure contribution R0² ρ ω²/2 associated with toroidal bulk plasma rotation.",
        "rotational_pressure",
        "equilibrium/time_slice/constraints/pressure_rotational/measured",
        expected_spelling="rotational_pressure",
        expected_ir={
            "base": {"token": "pressure", "kind": "quantity"},
            "qualifiers": [{"token": "rotational", "category": "energy"}],
        },
    ),
    VocabularyCase(
        "side",
        "zone",
        "zones.yml",
        "Selects a lateral face of a component, excluding its upper and lower end faces.",
        "side_thickness_of_breeder_blanket_module",
        "breeding_blanket/module/side_wall_thickness",
        expected_spelling="side_thickness_of_breeder_blanket_module",
        expected_ir={
            "base": {"token": "thickness", "kind": "quantity"},
            "qualifiers": [{"token": "side"}],
            "locus": {
                "relation": "of",
                "token": "breeder_blanket_module",
                "type": "entity",
            },
        },
    ),
    VocabularyCase(
        "sublimation",
        "process",
        "processes.yml",
        "The direct phase transition of a solid into a gas, whose energy here is given per atom.",
        "energy_of_pellet_due_to_sublimation",
        "pellets/time_slice/pellet/species/sublimation_energy",
        expected_spelling="energy_of_pellet_due_to_sublimation",
        expected_ir={
            "base": {"token": "energy", "kind": "quantity"},
            "locus": {"relation": "of", "token": "pellet", "type": "entity"},
            "mechanism": {"token": "sublimation"},
        },
    ),
    VocabularyCase(
        "tangency",
        "qualifier",
        "qualifiers.yml",
        "Selects the closest-approach geometry where a beam centreline is tangent to a toroidal circle.",
        "tangency_radius",
        "nbi/unit/beamlets_group/beamlets/tangency_radii",
        expected_spelling="tangency_radius",
        expected_ir={
            "base": {"token": "radius", "kind": "quantity"},
            "qualifiers": [{"token": "tangency", "category": "geometry"}],
        },
    ),
    VocabularyCase(
        "pellet_species",
        "subject",
        "subjects.yml",
        "A chemically or isotopically identified constituent population in the material composition of an intact injected pellet, resolved by the pellet species coordinate; distinct from a shattered-pellet constituent.",
        "pellet_species_number_density_of_pellet",
        "pellets/time_slice/pellet/species/density",
        expected_spelling="pellet_species_number_density_of_pellet",
        expected_ir={
            "base": {"token": "number_density", "kind": "quantity"},
            "qualifiers": [{"token": "pellet_species"}],
            "locus": {"relation": "of", "token": "pellet", "type": "entity"},
        },
    ),
    VocabularyCase(
        "breakdown_candidate",
        "position",
        "locus_registry.yml",
        "The magnetic-field-line set selected as plasma-breakdown candidates because each selected line encounters the Townsend breakdown condition or is a closed magnetic field line. The grid representation contains original tracing-grid points containing at least one selected line; the position representation contains samples along the selected lines.",
        "vertical_grid_of_breakdown_candidate",
        "plasma_initiation/b_field_lines/townsend_or_closed_grid_positions/z",
        expected_spelling="vertical_grid_of_breakdown_candidate",
        expected_ir={
            "base": {"token": "grid", "kind": "geometry"},
            "locus": {
                "relation": "of",
                "token": "breakdown_candidate",
                "type": "position",
            },
            "projection": {"axis": "vertical", "shape": "coordinate"},
        },
        allowed_relations=("at", "of", "along"),
    ),
    VocabularyCase(
        "breakdown_candidate",
        "position",
        "locus_registry.yml",
        "The magnetic-field-line set selected as plasma-breakdown candidates because each selected line encounters the Townsend breakdown condition or is a closed magnetic field line. The grid representation contains original tracing-grid points containing at least one selected line; the position representation contains samples along the selected lines.",
        "vertical_position_of_breakdown_candidate",
        "plasma_initiation/b_field_lines/townsend_or_closed_positions/z",
        expected_spelling="vertical_position_of_breakdown_candidate",
        expected_ir={
            "base": {"token": "position", "kind": "geometry"},
            "locus": {
                "relation": "of",
                "token": "breakdown_candidate",
                "type": "position",
            },
            "projection": {"axis": "vertical", "shape": "coordinate"},
        },
        allowed_relations=("at", "of", "along"),
    ),
    VocabularyCase(
        "current_profile_alignment",
        "physical_base",
        "physical_bases.yml",
        "A global, current-valued figure of merit measuring spatial agreement among the current-density profiles supplying the plasma current, evaluated with the source-profile comparison and weighting prescribed by the DD-cited Wade et al. convention; it is not an angle, a current-density vector component, or an assumed dimensionless factor.",
        "current_profile_alignment",
        "summary/global_quantities/current_alignment/value",
        expected_spelling="current_profile_alignment",
        expected_ir={
            "base": {"token": "current_profile_alignment", "kind": "quantity"}
        },
        kind="scalar",
        inherently_dimensional=True,
    ),
    VocabularyCase(
        "plateau_factor",
        "physical_base",
        "physical_bases.yml",
        "The dimensionless magnetic-configuration factor for plateau-regime neoclassical transport, sensitive to toroidal and helical magnetic-field harmonics and designated by the DD as the plateau factor of Stroth et al., equation (25); it characterizes magnetic geometry, not flattening of a density or temperature profile.",
        "plateau_factor",
        "summary/local/r_eff_norm_2_3/plateau_factor/value",
        expected_spelling="plateau_factor",
        expected_ir={"base": {"token": "plateau_factor", "kind": "quantity"}},
        kind="scalar",
        inherently_dimensional=False,
    ),
    VocabularyCase(
        "sourced",
        "qualifier",
        "qualifiers.yml",
        "Selects the additive contribution supplied by a source term to the named physical quantity, rather than the total quantity. It does not assert a particular mechanism or external origin, and it preserves the dimensions of the named quantity rather than introducing a temporal derivative.",
        "sourced_current_density",
        "edge_sources/source/ggd/current/values",
        expected_spelling="sourced_current_density",
        expected_ir={
            "base": {"token": "current_density", "kind": "quantity"},
            "qualifiers": [{"token": "sourced", "category": "source"}],
        },
    ),
    VocabularyCase(
        "beamlet",
        "device",
        "locus_registry.yml",
        "Elementary beam component of an NBI beamlet group.",
        "radius_of_beamlet",
        "beamlet of a neutral-beam unit",
        expected_spelling="radius_of_beamlet",
        registered_type="entity",
        allowed_relations=("of",),
    ),
    VocabularyCase(
        "first_grid_coordinate",
        "geometry_carrier",
        "geometry_carriers.yml",
        "Coordinate values along the first ordinal axis of a computational grid.",
        "first_grid_coordinate",
        "bolometer/grid/dim1",
        expected_spelling="first_grid_coordinate",
    ),
    VocabularyCase(
        "normalized_volume_coordinate",
        "geometry_carrier",
        "geometry_carriers.yml",
        "Radial coordinate equal to the square root of the enclosed volume normalised to the boundary-enclosed volume.",
        "normalized_volume_coordinate",
        "equilibrium/time_slice/profiles_1d/rho_volume_norm",
        expected_spelling="normalized_volume_coordinate",
    ),
    VocabularyCase(
        "second_grid_coordinate",
        "geometry_carrier",
        "geometry_carriers.yml",
        "Coordinate values along the second ordinal axis of a computational grid.",
        "second_grid_coordinate",
        "bolometer/grid/dim2",
        expected_spelling="second_grid_coordinate",
    ),
    VocabularyCase(
        "annulus_centreline",
        "locus",
        "locus_registry.yml",
        "Centreline of an annular shell, the locus midway between its inner and outer surfaces.",
        "radial_coordinate_of_annulus_centreline",
        "centreline of an annular thermal shield",
        expected_spelling="radial_coordinate_of_annulus_centreline",
        registered_type="geometry",
        allowed_relations=(
            "at",
            "of",
            "over",
        ),
    ),
    VocabularyCase(
        "arc_of_circle_start",
        "locus",
        "locus_registry.yml",
        "Start point of one arc in an arc-of-circle geometry representation.",
        "radial_coordinate_of_arc_of_circle_start",
        "ferritic/object/axisymmetric/arcs_of_circle/r",
        expected_spelling="radial_coordinate_of_arc_of_circle_start",
        registered_type="position",
        allowed_relations=(
            "at",
            "of",
            "along",
        ),
    ),
    VocabularyCase(
        "contour_node",
        "locus",
        "locus_registry.yml",
        "Node of a contour tree built from level sets of a scalar field.",
        "vertical_coordinate_of_contour_node",
        "equilibrium/time_slice/contour_tree/node/z",
        expected_spelling="vertical_coordinate_of_contour_node",
        registered_type="position",
        allowed_relations=(
            "at",
            "of",
            "along",
        ),
    ),
    VocabularyCase(
        "fibre_image",
        "locus",
        "locus_registry.yml",
        "Image of an optical fibre formed on a spectrometer focal plane.",
        "radius_of_fibre_image",
        "spectrometer_visible/channel/fibre_image/circular/radius",
        expected_spelling="radius_of_fibre_image",
        registered_type="geometry",
        allowed_relations=(
            "at",
            "of",
            "over",
        ),
    ),
    VocabularyCase(
        "field_line_start",
        "locus",
        "locus_registry.yml",
        "Starting point of a traced magnetic field line.",
        "radial_coordinate_of_field_line_start",
        "plasma_initiation/b_field_lines/starting_positions/r",
        expected_spelling="radial_coordinate_of_field_line_start",
        registered_type="position",
        allowed_relations=(
            "at",
            "of",
            "along",
        ),
    ),
    VocabularyCase(
        "flux_limiter",
        "locus",
        "locus_registry.yml",
        "Tabulation grid on which a transport-model flux-limiter coefficient is defined.",
        "radial_coordinate_of_flux_limiter",
        "edge_transport/model/ggd/neutral/state/momentum/flux_limiter/phi",
        expected_spelling="radial_coordinate_of_flux_limiter",
        registered_type="entity",
        allowed_relations=("of",),
    ),
    VocabularyCase(
        "levelset",
        "locus",
        "locus_registry.yml",
        "A level-set contour of a scalar field.",
        "vertical_coordinate_of_levelset",
        "equilibrium/time_slice/contour_tree/node/levelset/z",
        expected_spelling="vertical_coordinate_of_levelset",
        registered_type="geometry",
        allowed_relations=(
            "at",
            "of",
            "over",
        ),
    ),
    VocabularyCase(
        "marker_particle",
        "locus",
        "locus_registry.yml",
        "A Monte Carlo marker particle whose phase-space position is stored by a distribution source.",
        "position_of_marker_particle",
        "distribution_sources/source/markers/positions",
        expected_spelling="position_of_marker_particle",
        registered_type="entity",
        allowed_relations=("of",),
    ),
    VocabularyCase(
        "oblique_reference_point",
        "locus",
        "locus_registry.yml",
        "Reference point of an oblique geometry representation.",
        "position_of_oblique_reference_point",
        "oblique geometry reference point",
        expected_spelling="position_of_oblique_reference_point",
        registered_type="position",
        allowed_relations=(
            "at",
            "of",
            "along",
        ),
    ),
    VocabularyCase(
        "orbit",
        "locus",
        "locus_registry.yml",
        "Path traced by a particle marker through phase space.",
        "time_along_orbit",
        "runaway_electrons/distribution/markers/orbit_integrals_instant/time_orbit",
        expected_spelling="time_along_orbit",
        registered_type="position",
        allowed_relations=(
            "at",
            "of",
            "along",
        ),
    ),
    VocabularyCase(
        "sphere_center",
        "locus",
        "locus_registry.yml",
        "Centre of the sphere that defines a mirror surface.",
        "vertical_coordinate_of_sphere_center",
        "ec_launchers/mirror/geometry/sphere_centre/z",
        expected_spelling="vertical_coordinate_of_sphere_center",
        registered_type="position",
        allowed_relations=(
            "at",
            "of",
            "along",
        ),
    ),
    VocabularyCase(
        "thick_line_endpoint",
        "locus",
        "locus_registry.yml",
        "One of the two end points of a thick-line representation of a conductor cross-section.",
        "radial_coordinate_of_thick_line_endpoint",
        "coils_non_axisymmetric/coil/conductor/elements/end_points/r",
        expected_spelling="radial_coordinate_of_thick_line_endpoint",
        registered_type="position",
        allowed_relations=(
            "at",
            "of",
            "along",
        ),
    ),
    VocabularyCase(
        "flux_expansion",
        "physical_base",
        "physical_bases.yml",
        "Ratio of magnetic flux density between two nearby points on a divertor target.",
        "flux_expansion",
        "flux expansion at a divertor target",
        expected_spelling="flux_expansion",
    ),
    VocabularyCase(
        "greens_function",
        "physical_base",
        "physical_bases.yml",
        "Unit-impulse transfer kernel of a detector response to a specified event type.",
        "greens_function_of_neutron_detector",
        "neutron_diagnostic/detector/green_functions/event_in_detector_response_function/values",
        expected_spelling="greens_function_of_neutron_detector",
    ),
    VocabularyCase(
        "humidity",
        "physical_base",
        "physical_bases.yml",
        "Mass concentration of water vapour in air.",
        "humidity",
        "air humidity of the plant environment",
        expected_spelling="humidity",
    ),
    VocabularyCase(
        "latency",
        "physical_base",
        "physical_bases.yml",
        "Delay between a command and the start of the actuator response.",
        "latency",
        "spi/latency",
        expected_spelling="latency",
    ),
    VocabularyCase(
        "metric_coefficient",
        "physical_base",
        "physical_bases.yml",
        "Component of the metric tensor of a coordinate system.",
        "ratio_of_metric_coefficient_to_square_of_magnetic_field_magnitude",
        "metric coefficient",
        expected_spelling="ratio_of_metric_coefficient_to_square_of_magnetic_field_magnitude",
    ),
    VocabularyCase(
        "readout_time",
        "physical_base",
        "physical_bases.yml",
        "Duration required to read out the charge accumulated on a detector array after an exposure.",
        "readout_time",
        "camera_x_rays/readout_time",
        expected_spelling="readout_time",
    ),
    VocabularyCase(
        "ripple_amplitude",
        "physical_base",
        "physical_bases.yml",
        "Amplitude of the non-axisymmetric magnetic-field ripple.",
        "ripple_amplitude",
        "amplitude of the non-axisymmetric magnetic ripple",
        expected_spelling="ripple_amplitude",
    ),
    VocabularyCase(
        "sublimation_energy",
        "physical_base",
        "physical_bases.yml",
        "Energy required to sublimate one particle of a species.",
        "sublimation_energy",
        "sublimation energy of a pellet species",
        expected_spelling="sublimation_energy",
    ),
    VocabularyCase(
        "threshold_fraction",
        "physical_base",
        "physical_bases.yml",
        "Fraction of a pre-disruptive reference value at which a decay time is evaluated.",
        "threshold_fraction",
        "summary/disruption/decay_times/current_runaways/linear_custom/x2",
        expected_spelling="threshold_fraction",
    ),
    VocabularyCase(
        "time_step",
        "physical_base",
        "physical_bases.yml",
        "Interval between successive stored simulation steps.",
        "time_step",
        "summary/simulation/time_step",
        expected_spelling="time_step",
    ),
    VocabularyCase(
        "volume_element",
        "physical_base",
        "physical_bases.yml",
        "Elementary volume of one cell of a computational grid, used for volume-weighted integration.",
        "volume_element",
        "core_profiles/profiles_2d/grid/volume_element",
        expected_spelling="volume_element",
    ),
    VocabularyCase(
        "perturbed_electrostatic_potential",
        "process",
        "processes.yml",
        "Contribution of the perturbed electrostatic potential to a transport flux.",
        "momentum_flux_due_to_perturbed_electrostatic_potential",
        "gyrokinetics_local/linear/wavevector/eigenmode/linear_weights_rotating_frame/momentum_phi_perpendicular_phi_potential",
        expected_spelling="momentum_flux_due_to_perturbed_electrostatic_potential",
    ),
    VocabularyCase(
        "plasma_current",
        "process",
        "processes.yml",
        "Attribution of a pressure contribution to the plasma current.",
        "plasma_pressure_due_to_plasma_current",
        "pressure contribution due to the plasma current",
        expected_spelling="plasma_pressure_due_to_plasma_current",
    ),
    VocabularyCase(
        "scattering",
        "process",
        "processes.yml",
        "Attribution of a transport or loss term to scattering.",
        "heat_flux_due_to_scattering",
        "scattering process",
        expected_spelling="heat_flux_due_to_scattering",
    ),
    VocabularyCase(
        "divergence",
        "qualifier",
        "qualifiers.yml",
        "Angular spread of a beam about its central direction, measured as the e-folding half-angle of the beam density.",
        "divergence_angle_of_beamlet_group",
        "beamlet divergence",
        expected_spelling="divergence_angle_of_beamlet_group",
    ),
    VocabularyCase(
        "electric",
        "qualifier",
        "qualifiers.yml",
        "Attribution to power carried as electrical energy.",
        "electric_power",
        "balance_of_plant/power_plant/power_electric_generated",
        expected_spelling="electric_power",
    ),
    VocabularyCase(
        "energy_multiplication",
        "qualifier",
        "qualifiers.yml",
        "Attribution to the ratio of fusion energy to input energy.",
        "energy_multiplication_factor",
        "fusion energy multiplication factor",
        expected_spelling="energy_multiplication_factor",
    ),
    VocabularyCase(
        "fluid",
        "qualifier",
        "qualifiers.yml",
        "Attribution to a model fluid species group.",
        "fluid_count",
        "mhd_linear/fluids_n",
        expected_spelling="fluid_count",
    ),
    VocabularyCase(
        "geometric",
        "qualifier",
        "qualifiers.yml",
        "Attribution to a geometric factor of the owning object.",
        "geometric_factor_of_flux_loop",
        "magnetics/flux_loop/gm9",
        expected_spelling="geometric_factor_of_flux_loop",
    ),
    VocabularyCase(
        "grad_shafranov",
        "qualifier",
        "qualifiers.yml",
        "Attribution to the Grad-Shafranov equilibrium equation.",
        "grad_shafranov_residual",
        "equilibrium/time_slice/convergence/grad_shafranov_deviation_value",
        expected_spelling="grad_shafranov_residual",
    ),
    VocabularyCase(
        "loss",
        "qualifier",
        "qualifiers.yml",
        "Attribution to power lost from a system.",
        "loss_power",
        "power loss",
        expected_spelling="loss_power",
    ),
    VocabularyCase(
        "maxwell",
        "qualifier",
        "qualifiers.yml",
        "Attribution to the Maxwell electromagnetic stress.",
        "maxwell_stress",
        "Maxwell stress tensor",
        expected_spelling="maxwell_stress",
    ),
    VocabularyCase(
        "numerator",
        "qualifier",
        "qualifiers.yml",
        "Attribution to the numerator polynomial of a transfer function.",
        "numerator_coefficient_of_filter",
        "pf_active/supply/filter_numerator",
        expected_spelling="numerator_coefficient_of_filter",
    ),
    VocabularyCase(
        "other_isotope",
        "qualifier",
        "qualifiers.yml",
        "Attribution to the other isotope of a two-isotope mixture.",
        "ratio_of_neutral_density_to_other_isotope_neutral_density",
        "ratio of a neutral density to the other isotope's neutral density",
        expected_spelling="ratio_of_neutral_density_to_other_isotope_neutral_density",
    ),
    VocabularyCase(
        "quadrature",
        "qualifier",
        "qualifiers.yml",
        "Attribution to the quadrature (Q) component of an in-phase/quadrature signal pair.",
        "quadrature_voltage",
        "refractometer/channel/bandwidth/q_component",
        expected_spelling="quadrature_voltage",
    ),
    VocabularyCase(
        "spatial_resolution",
        "qualifier",
        "qualifiers.yml",
        "Attribution to the spatial resolution of an instrument.",
        "spatial_resolution_width",
        "spatial resolution width",
        expected_spelling="spatial_resolution_width",
    ),
    VocabularyCase(
        "sweep",
        "qualifier",
        "qualifiers.yml",
        "Attribution to a single frequency sweep of a wave diagnostic.",
        "sweep_duration",
        "reflectometer_profile/channel/sweep_time",
        expected_spelling="sweep_duration",
    ),
    VocabularyCase(
        "zonal",
        "qualifier",
        "qualifiers.yml",
        "Attribution to the zonal-flow (ky = 0) spectral component.",
        "zonal_electrostatic_potential",
        "gyrokinetics_local/non_linear/fields_zonal_2d/phi_potential_perturbed_norm",
        expected_spelling="zonal_electrostatic_potential",
    ),
    VocabularyCase(
        "atom",
        "subject",
        "subjects.yml",
        "An atom of a chemical element.",
        "atom_count",
        "atom count of a chemical element",
        expected_spelling="atom_count",
    ),
    VocabularyCase(
        "photon",
        "subject",
        "subjects.yml",
        "A photon of the measured radiation field.",
        "photon_count",
        "photon count or radiance",
        expected_spelling="photon_count",
    ),
]


# --- Worklist record -----------------------------------

"""Tables derived from the committed vocabulary-gap decision record.

The record at ``docs/evidence/vocabulary-for-current-gaps/decisions.json`` is
the single source for the worklist. Every ``add`` row is one ``CASES`` entry
above, carrying its definition and the example name the grammar must
round-trip. Every ``reuse`` row names a spelling the existing vocabulary
already expresses and lists the tokens it decomposes into. Every ``reject``
row lists the candidate spellings it checked and refused. The parametrisation
below is built from the record, so a spelling the record drops is a spelling
the suite stops checking.
"""

_RECORD_PATH = (
    Path(__file__).resolve().parents[2]
    / "docs"
    / "evidence"
    / "vocabulary-for-current-gaps"
    / "decisions.json"
)

# Number of reject spellings the record declares. A spelling removed from a
# reject row asks for a smaller parametrisation, so the count is pinned to
# make that loss loud.
_REJECT_SPELLING_COUNT = 49


def _decisions(outcome: str) -> list[dict[str, object]]:
    record = json.loads(_RECORD_PATH.read_text())
    return [row for row in record["decisions"] if row["outcome"] == outcome]


def _param_id(value: object) -> str:
    if isinstance(value, frozenset):
        return "+".join(sorted(value))
    if isinstance(value, tuple):
        return "+".join(_param_id(item) for item in value) or "-"
    return str(value)


def _segment_set(token: str) -> set[str]:
    return {segment for segment, tokens in SEGMENT_TOKEN_MAP.items() if token in tokens}


# The exact segments each token named by a reuse row is registered in. A token
# that gains or loses a registration has changed the grammar's vocabulary, and
# a parse of one name cannot see that.
_PINNED_SEGMENTS: dict[str, frozenset[str]] = {
    "annulus_center": frozenset({"geometry", "path", "position"}),
    "beamlet_group": frozenset({"device", "object"}),
    "confinement_enhancement_factor": frozenset({"physical_base"}),
    "coordinate": frozenset({"geometric_base"}),
    "count": frozenset({"physical_base"}),
    "current": frozenset({"physical_base"}),
    "detector": frozenset({"device", "object"}),
    "detector_pixel": frozenset({"geometry", "path", "position"}),
    "distribution": frozenset({"physical_base"}),
    "electron": frozenset({"subject"}),
    "emissivity_peak": frozenset({"geometry", "path", "position"}),
    "energy": frozenset({"channel", "physical_base"}),
    "fibre_bundle": frozenset({"device", "object"}),
    "flux": frozenset({"physical_base"}),
    "half_width": frozenset({"physical_base"}),
    "heat": frozenset({"channel"}),
    "horizontal": frozenset({"component"}),
    "inner": frozenset({"locus_qualifier", "zone"}),
    "intensity": frozenset({"physical_base"}),
    "ion": frozenset({"charge_class", "subject"}),
    "magnetic_vector_potential": frozenset({"physical_base"}),
    "normalized_poloidal_magnetic_flux": frozenset({"geometry", "path", "position"}),
    "radius": frozenset({"physical_base"}),
    "rectangle_center": frozenset({"geometry", "path", "position"}),
    "spectral": frozenset({"qualifier"}),
    "strain": frozenset({"physical_base"}),
    "temperature": frozenset({"physical_base"}),
    "tilt_angle": frozenset({"physical_base"}),
    "toroidal": frozenset({"component", "coordinate"}),
    "toroidal_angle": frozenset({"geometric_base"}),
    "total": frozenset({"aggregation"}),
}

REUSE_REGISTRATIONS: list[tuple[object, tuple[tuple[str, frozenset[str]], ...]]] = [
    (
        decision["name"],
        tuple(
            (token, _PINNED_SEGMENTS[token])
            for entry in decision.get("existing", [])
            for token in [entry.partition(" ")[2]]
            if token in _PINNED_SEGMENTS
        ),
    )
    for decision in _decisions("reuse")
]

REJECT_SPELLINGS: list[tuple[str, str]] = [
    (spelling["segment"], spelling["token"])
    for decision in _decisions("reject")
    for spelling in decision["spellings"]
]

# A later decision record may revisit a token this one refused. The
# flagged-remainder record adds two qualifiers this record rejected, each with
# a definition and an example the grammar now composes: a mechanical power
# form, and open field lines as a fraction's numerator. A refusal a later
# record has reversed no longer describes the vocabulary, so the membership
# case is dropped for exactly those tokens. The intersection is pinned, so a
# further reversal makes this file fail rather than quietly widening the skip.
_LATER_RECORD_PATH = (
    Path(__file__).resolve().parents[2]
    / "docs"
    / "evidence"
    / "vocabulary-for-the-flagged-remainder"
    / "decisions.json"
)


def _later_added_tokens() -> set[tuple[str, str]]:
    record = json.loads(_LATER_RECORD_PATH.read_text())
    return {
        (row["segment"], row["token"])
        for row in record["decisions"]
        if row["outcome"] == "add"
    }


_SUPERSEDED_REJECTIONS: set[tuple[str, str]] = {
    ("qualifier", "mechanical"),
    ("qualifier", "open"),
}


# Earlier worklist tokens whose example names must keep round-tripping.
ROUND_TRIP = [
    "photon_energy",
    "lower_bound_photon_energy",
    "upper_bound_photon_energy",
    "vacuum_wavelength_of_polarimeter_beam",
    "current_density_due_to_avalanche",
    "particle_flux_due_to_first_orbit_loss",
    "power_due_to_line_radiation",
    "power_due_to_synchrotron_radiation",
    "faraday_angle",
    "ordinary_mode_temperature",
    "extraordinary_mode_temperature",
    "motional_stark_angle",
    "straight_field_line_angle",
    "reynolds_pressure",
    "implicit_source",
    "explicit_source",
    "back_surface_temperature",
    "front_surface_temperature",
    "radiance",
    "brightness",
    "instrument_function",
    "rotational_transform",
    "psi_star",
    "ionisation_potential",
    "current_of_conductor",
    "current_of_coil_conductor",
    "position_of_coil_conductor_element",
    "area_of_conductor_cross_section",
    "radius_of_aperture",
    "curvature_of_filter_window",
    "width_of_fibre_bundle",
]


@pytest.fixture(scope="module")
def vocabulary_sources() -> dict[str, str]:
    root = files("imas_standard_names.grammar") / "vocabularies"
    return {case.filename: (root / case.filename).read_text() for case in CASES}


@pytest.mark.parametrize(
    "case", CASES, ids=lambda case: f"{case.token}:{case.expected_spelling}"
)
def test_source_quantity_round_trips(case: VocabularyCase) -> None:
    result = parse(case.name, strict=True)
    rendered = compose(result.ir)
    assert rendered == case.expected_spelling, case.source_path
    assert parse(rendered, strict=True).ir == result.ir, case.source_path
    if case.expected_ir is not None:
        expected_ir = StandardNameIR.model_validate(case.expected_ir)
        assert result.ir == expected_ir, case.source_path
    # A worklist row names the record's segment; a locus lands under several
    # segment-map keys because every locus token is also a geometry carrier.
    segment_keys = _SEGMENT_MAP_KEYS.get(case.segment, (case.segment,))
    assert any(case.token in SEGMENT_TOKEN_MAP[key] for key in segment_keys), (
        case.token,
        case.segment,
    )


@pytest.mark.parametrize(
    "case", CASES, ids=lambda case: f"{case.token}:{case.expected_spelling}"
)
def test_token_keeps_its_source_definition(
    case: VocabularyCase, vocabulary_sources: dict[str, str]
) -> None:
    text = vocabulary_sources[case.filename]
    data = yaml.safe_load(text)
    if isinstance(data, list):
        assert case.token in data
        assert f"- {case.token}  # {case.definition}" in text
    elif "loci" in data:
        entry = data["loci"][case.token]
        assert entry["definition"] == case.definition
        expected_type = (
            case.registered_type
            if case.registered_type is not None
            else "entity"
            if case.segment == "object"
            else "position"
        )
        assert entry["type"] == expected_type
        assert entry["allowed_relations"] == (
            list(case.allowed_relations)
            if case.allowed_relations is not None
            else ["of"]
            if expected_type == "entity"
            else ["at", "of", "along"]
            if case.token == "magnetic_field_line"
            else ["at", "of"]
        )
    elif "bases" in data or "carriers" in data:
        root = "bases" if "bases" in data else "carriers"
        entry = data[root][case.token]
        assert entry["definition"] == case.definition
        if case.kind is not None:
            assert entry["kind"] == case.kind
        if case.inherently_dimensional is not None:
            assert (
                entry.get("inherently_dimensional", False)
                == case.inherently_dimensional
            )
    elif case.filename == "subjects.yml":
        # A subject entry keeps its definition on the entry itself.
        assert data[case.token]["definition"] == case.definition
    else:
        assert data[case.token][case.token] == case.definition


@pytest.mark.parametrize(
    ("segment", "token"),
    [
        ("qualifier", "fit_offset"),
        ("qualifier", "s0"),
        ("qualifier", "s1"),
        ("qualifier", "s2"),
        ("qualifier", "s3"),
        ("region", "outside_last_closed_flux_surface"),
        ("object", "poloidal_field_circuit"),
        ("object", "poloidal_field_power_supply"),
        ("component", "toroidal_placeholder"),
        ("physical_base", "coordinate_placeholder"),
    ]
    + [
        spelling
        for spelling in REJECT_SPELLINGS
        if spelling not in _SUPERSEDED_REJECTIONS
    ],
    ids=_param_id,
)
def test_rejected_spelling_is_not_registered(segment: str, token: str) -> None:
    assert token not in SEGMENT_TOKEN_MAP[segment]


def test_only_the_pinned_rejections_are_superseded() -> None:
    """A later record that reverses a refusal must be named here, not skipped."""
    assert _later_added_tokens() & set(REJECT_SPELLINGS) == _SUPERSEDED_REJECTIONS


def test_every_rejected_concept_declares_its_spellings() -> None:
    """The reject parametrisation is the record's, so the record must hold it.

    A reject row that declares no spelling would contribute no case, and a
    shortened list would leave the suite green while checking less.
    """
    for decision in _decisions("reject"):
        assert "spellings" in decision, decision["concept"]
        for spelling in decision["spellings"]:
            assert spelling["segment"] in SEGMENT_TOKEN_MAP, spelling
            assert spelling["token"], decision["concept"]
    assert len(REJECT_SPELLINGS) == _REJECT_SPELLING_COUNT


def test_every_reused_token_is_pinned() -> None:
    """A reuse row's registered tokens must be covered by the pinned sets.

    Pinning is what turns "this spelling reuses existing vocabulary" into a
    check. A token the record names but the table omits would leave its
    registrations unasserted, so a row the table cannot cover is a failure
    here rather than a silently smaller parametrisation.
    """
    for decision in _decisions("reuse"):
        for entry in decision.get("existing", []):
            token = entry.partition(" ")[2]
            if _segment_set(token):
                assert token in _PINNED_SEGMENTS, (decision["name"], entry)


@pytest.mark.parametrize(
    ("name", "registrations"),
    [
        (None, (("spun", frozenset({"qualifier"})),)),
        (None, (("toroidal", frozenset({"component", "coordinate"})),)),
        (None, (("coordinate", frozenset({"geometric_base"})),)),
    ]
    + REUSE_REGISTRATIONS,
    ids=_param_id,
)
def test_reused_token_keeps_exact_registrations(
    name: str | None, registrations: tuple[tuple[str, frozenset[str]], ...]
) -> None:
    # A reuse row is a spelling the existing vocabulary already expresses. It
    # must round-trip, and every token it decomposes into must keep exactly the
    # registrations the grammar gives it. A row with no name states a shared
    # token on its own.
    if name is not None:
        assert compose(parse(name, strict=True).ir) == name
    for token, segments in registrations:
        assert _segment_set(token) == segments, token


def test_pellet_injector_settled_spelling_round_trips() -> None:
    """The worklist settles the expressible pellet-injector spellings.

    The required ``half_opening_angle_along_minor_axis_of_pellet_injector``
    states an axis-plane-qualified opening angle, which the worklist records as
    a missing grammar slot and adds no token for; the spellings it settles as
    expressible with the existing vocabulary must parse and round-trip.
    """
    required = "half_opening_angle_along_minor_axis_of_pellet_injector"
    with pytest.raises(ParseError):
        parse(required, strict=True)
    for name in ("angle_of_pellet_injector", "minor_angle_of_pellet_injector"):
        result = parse(name, strict=True)
        assert compose(result.ir) == name


@pytest.mark.parametrize("name", ROUND_TRIP)
def test_worklist_vocabulary_round_trips(name: str) -> None:
    """Round-trip coverage for tokens registered before this worklist."""
    assert compose(parse(name, strict=True).ir) == name


def test_lower_bound_renders_as_leading_qualifier() -> None:
    """``lower_bound`` is a prefix qualifier like ``upper_bound``.

    The trailing ``<base>_lower_bound`` form is not canonical and must not
    round-trip.
    """
    with pytest.raises(ParseError):
        parse("photon_energy_lower_bound", strict=True)
