## Vocabulary for quantities that had no word

This candidate adds the vocabulary the current DD gap worklist needs. Forty-six tokens enter seven grammar segments; each is listed below with its definition and the number of source paths that needed it. The adjacent decision record also settles 27 concepts by reuse of existing tokens, rejects 42 spellings, and defers 15 concepts that need a new grammar slot.

Total: 46 added tokens across 7 segments, needed by 103 source paths.

### Physical bases (11)

- `readout_time` — Duration required to read out the charge accumulated on a detector array after an exposure. Example: `readout_time`. Needed by 1 source path.
- `volume_element` — Elementary volume of one cell of a computational grid, used for volume-weighted integration. Example: `volume_element`. Needed by 6 source paths.
- `greens_function` — Unit-impulse transfer kernel of a detector response to a specified event type. Example: `greens_function_of_neutron_detector`. Needed by 1 source path.
- `latency` — Delay between a command and the start of the actuator response. Example: `latency`. Needed by 1 source path.
- `threshold_fraction` — Fraction of a pre-disruptive reference value at which a decay time is evaluated. Example: `threshold_fraction`. Needed by 2 source paths.
- `time_step` — Interval between successive stored simulation steps. Example: `time_step`. Needed by 1 source path.
- `metric_coefficient` — Component of the metric tensor of a coordinate system. Example: `ratio_of_metric_coefficient_to_square_of_magnetic_field_magnitude`. Needed by 3 source paths.
- `sublimation_energy` — Energy required to sublimate one particle of a species. Example: `sublimation_energy`. Needed by 1 source path.
- `flux_expansion` — Ratio of magnetic flux density between two nearby points on a divertor target. Example: `flux_expansion`. Needed by 1 source path.
- `ripple_amplitude` — Amplitude of the non-axisymmetric magnetic-field ripple. Example: `ripple_amplitude`. Needed by 1 source path.
- `humidity` — Mass concentration of water vapour in air. Example: `humidity`. Needed by 2 source paths.

### Qualifiers (14)

- `electric` — Attribution to power carried as electrical energy. Example: `electric_power`. Needed by 1 source path.
- `grad_shafranov` — Attribution to the Grad-Shafranov equilibrium equation. Example: `grad_shafranov_residual`. Needed by 1 source path.
- `zonal` — Attribution to the zonal-flow (ky = 0) spectral component. Example: `zonal_electrostatic_potential`. Needed by 1 source path.
- `geometric` — Attribution to a geometric factor of the owning object. Example: `geometric_factor_of_flux_loop`. Needed by 3 source paths.
- `fluid` — Attribution to a model fluid species group. Example: `fluid_count`. Needed by 1 source path.
- `numerator` — Attribution to the numerator polynomial of a transfer function. Example: `numerator_coefficient_of_filter`. Needed by 1 source path.
- `sweep` — Attribution to a single frequency sweep of a wave diagnostic. Example: `sweep_duration`. Needed by 1 source path.
- `quadrature` — Attribution to the quadrature (Q) component of an in-phase/quadrature signal pair. Example: `quadrature_voltage`. Needed by 1 source path.
- `other_isotope` — Attribution to the other isotope of a two-isotope mixture. Example: `ratio_of_neutral_density_to_other_isotope_neutral_density`. Needed by 1 source path.
- `maxwell` — Attribution to the Maxwell electromagnetic stress. Example: `maxwell_stress`. Needed by 2 source paths.
- `spatial_resolution` — Attribution to the spatial resolution of an instrument. Example: `spatial_resolution_width`. Needed by 1 source path.
- `loss` — Attribution to power lost from a system. Example: `loss_power`. Needed by 1 source path.
- `energy_multiplication` — Attribution to the ratio of fusion energy to input energy. Example: `energy_multiplication_factor`. Needed by 1 source path.
- `divergence` — Angular spread of a beam about its central direction, measured as the e-folding half-angle of the beam density. Example: `divergence_angle_of_beamlet_group`. Needed by 1 source path.

### Geometry carriers (3)

- `first_grid_coordinate` — Coordinate values along the first ordinal axis of a computational grid. Example: `first_grid_coordinate`. Needed by 3 source paths.
- `second_grid_coordinate` — Coordinate values along the second ordinal axis of a computational grid. Example: `second_grid_coordinate`. Needed by 8 source paths.
- `normalized_volume_coordinate` — Radial coordinate equal to the square root of the enclosed volume normalised to the boundary-enclosed volume. Example: `normalized_volume_coordinate`. Needed by 1 source path.

### Loci (12)

- `thick_line_endpoint` — One of the two end points of a thick-line representation of a conductor cross-section. Example: `radial_coordinate_of_thick_line_endpoint`. Needed by 4 source paths.
- `marker_particle` — A Monte Carlo marker particle whose phase-space position is stored by a distribution source. Example: `position_of_marker_particle`. Needed by 1 source path.
- `sphere_center` — Centre of the sphere that defines a mirror surface. Example: `vertical_coordinate_of_sphere_center`. Needed by 1 source path.
- `flux_limiter` — Tabulation grid on which a transport-model flux-limiter coefficient is defined. Example: `radial_coordinate_of_flux_limiter`. Needed by 11 source paths.
- `levelset` — A level-set contour of a scalar field. Example: `vertical_coordinate_of_levelset`. Needed by 1 source path.
- `contour_node` — Node of a contour tree built from level sets of a scalar field. Example: `vertical_coordinate_of_contour_node`. Needed by 4 source paths.
- `arc_of_circle_start` — Start point of one arc in an arc-of-circle geometry representation. Example: `radial_coordinate_of_arc_of_circle_start`. Needed by 5 source paths.
- `field_line_start` — Starting point of a traced magnetic field line. Example: `radial_coordinate_of_field_line_start`. Needed by 1 source path.
- `orbit` — Path traced by a particle marker through phase space. Example: `time_along_orbit`. Needed by 1 source path.
- `fibre_image` — Image of an optical fibre formed on a spectrometer focal plane. Example: `radius_of_fibre_image`. Needed by 5 source paths.
- `annulus_centreline` — Centreline of an annular shell, the locus midway between its inner and outer surfaces. Example: `radial_coordinate_of_annulus_centreline`. Needed by 2 source paths.
- `oblique_reference_point` — Reference point of an oblique geometry representation. Example: `position_of_oblique_reference_point`. Needed by 3 source paths.

### Processes (3)

- `perturbed_electrostatic_potential` — Contribution of the perturbed electrostatic potential to a transport flux. Example: `momentum_flux_due_to_perturbed_electrostatic_potential`. Needed by 6 source paths.
- `plasma_current` — Attribution of a pressure contribution to the plasma current. Example: `plasma_pressure_due_to_plasma_current`. Needed by 1 source path.
- `scattering` — Attribution of a transport or loss term to scattering. Example: `heat_flux_due_to_scattering`. Needed by 1 source path.

### Subjects (2)

- `atom` — An atom of a chemical element. Example: `atom_count`. Needed by 3 source paths.
- `photon` — A photon of the measured radiation field. Example: `photon_count`. Needed by 1 source path.

### Devices (1)

- `beamlet` — Elementary beam component of an NBI beamlet group. Example: `radius_of_beamlet`. Needed by 3 source paths.

Also in this candidate: the review record now commits an answer on a committed review record.
