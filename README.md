# NACA 0012: Ansys Fluent vs OpenFOAM

Controlled code-to-code comparison of steady RANS (Spalart-Allmaras) on the
blunt-trailing-edge NACA 0012 at Re = 3×10⁶, following the OpenFOAM validation study in
[naca0012-CFD-Study](https://github.com/Sumedhav999/naca0012-CFD-Study). Same geometry,
flow conditions, turbulence model, domain size (50 chords) and AoA sweep (0–12°), solved
in Ansys Fluent 2026 R1 (Student) on a hand-built mesh and compared against OpenFOAM 11
and tripped wind-tunnel data.

![Fluent vs OpenFOAM polars](figures/polars_fluent_vs_openfoam.png)

## Key results

| Quantity | Fluent vs OpenFOAM |
|---|---|
| Lift, 2–12° | Fluent higher by 0.42–1.03 %, the gap shrinking steadily with α |
| Lift-curve slope (0–8° fit) | 6.228 vs 6.197 per rad (0.1087 vs 0.1082 per deg), +0.50 % |
| Drag | +4.1 % at 0°, crossing zero between 4° and 6°, −8.6 % at 12° |
| Drag difference | ΔC_D = 0.00041 − 0.00135 C_L², all 7 angles within 0.00004 |
| Pitching moment (c/4) | within 0.0006 absolute at every angle |
| Convergence | every angle converged to round-off: spread of C_L, C_D, C_m ≤ 1.1e-15 over the last 500 iterations (last 200 at 0°, see the debugging log) |

Against Gregory & O'Reilly lift data (6–12°), Fluent is 0.8–1.6 % low and OpenFOAM
1.4–2.1 % low.

## Fluent set-up (as run)

Full mapping from the OpenFOAM case in [`fluent/MATCHING.md`](fluent/MATCHING.md).

| Item | Setting |
|---|---|
| Mesh | 143,170 cells, quad-dominant with 22 inflation layers, first layer 2×10⁻⁵ m, 3,267 aerofoil faces ([`MESHING.md`](fluent/MESHING.md)) |
| Domain | box ±50 chords, aerofoil at the centre |
| Fluid | constant density 1 kg/m³, μ = 1×10⁻⁵ kg/m·s, energy off (OpenFOAM's simpleFoam is incompressible) |
| Turbulence | Spalart-Allmaras, freestream ν̃ = 4.5×10⁻⁵ m²/s |
| Boundaries | velocity inlet on left, top and bottom edges (30 m/s, direction (cos α, sin α)); pressure outlet (0 Pa gauge) on the right edge |
| Solver | pressure-based, SIMPLE, Green-Gauss Cell Based gradients, second order for pressure, momentum and ν̃ |
| Runs | initialised from the inlet, 2,000 iterations per angle |
| Forces | report definitions fixed in mesh axes (x and y); rotated to lift and drag afterwards: C_D = C_x cos α + C_y sin α, C_L = C_y cos α − C_x sin α |

Getting to this set-up took four attempts at α = 0 (reversed flow through a bottom
pressure outlet, then a non-physical pressure far-field run, then a diverged coupled
run). Each is recorded with its cause in [`fluent/DEBUGGING_LOG.md`](fluent/DEBUGGING_LOG.md).

## Results

| α | C_L Fluent | C_L OpenFOAM | ΔC_L | C_D Fluent | C_D OpenFOAM | ΔC_D | C_m Fluent | C_m OpenFOAM |
|---|---|---|---|---|---|---|---|---|
| 0 | 0.000145 | −0.0012 | n/a | 0.009809 | 0.00942 | +4.13 % | 0.000039 | −0.00018 |
| 2 | 0.221961 | 0.2197 | +1.03 % | 0.009999 | 0.00964 | +3.72 % | −0.000149 | −0.00022 |
| 4 | 0.442039 | 0.4380 | +0.92 % | 0.010563 | 0.01042 | +1.37 % | −0.000531 | −0.00060 |
| 6 | 0.658555 | 0.6534 | +0.79 % | 0.011581 | 0.01176 | −1.52 % | −0.001298 | −0.00128 |
| 8 | 0.868908 | 0.8636 | +0.61 % | 0.013105 | 0.01371 | −4.41 % | −0.002689 | −0.00248 |
| 10 | 1.070610 | 1.0656 | +0.47 % | 0.015335 | 0.01643 | −6.66 % | −0.004859 | −0.00442 |
| 12 | 1.258504 | 1.2532 | +0.42 % | 0.018493 | 0.02024 | −8.63 % | −0.008117 | −0.00756 |

Same data as CSV: [`data/comparison_fluent_vs_openfoam.csv`](data/comparison_fluent_vs_openfoam.csv).
Individual plots: [lift](figures/cl_alpha.png), [drag](figures/cd_alpha.png),
[drag polar](figures/drag_polar.png), [moment](figures/cm_alpha.png).

### The drag difference scales with lift squared

![Drag difference vs lift squared](figures/drag_gap_vs_cl2.png)

The Fluent − OpenFOAM drag difference at all seven angles fits

ΔC_D = 0.00041 − 0.00135 C_L²

with a largest residual of 0.00004. The fit was first made on 0–10°; it predicted
−0.00168 at 12° before that run existed, and the run gave −0.00175.

Splitting the 12° drag into pressure and viscous parts (Fluent Force Report; OpenFOAM
`forces` function object, same rotation):

| 12° | Pressure C_D | Viscous C_D | Total |
|---|---|---|---|
| Fluent | 0.011745 | 0.006748 | 0.018493 |
| OpenFOAM | 0.013657 | 0.006584 | 0.020241 |
| Difference | −0.001912 (−14 %) | +0.000164 (+2.5 %) | −0.001748 |

Friction drag agrees to 2.5 %; the whole difference at 12° is pressure drag.

**Interpretation (hypothesis, not proven).** A drag error that grows with C_L² is the
signature of the outer boundary condition. Both domains are 50 chords, but the boundary
types differ: OpenFOAM's `freestream` conditions switch between inflow and outflow face
by face, while here the velocity is fixed on three edges. A boundary that holds the
velocity fixed does not respond to the circulation of a lifting aerofoil, which changes
the effective incidence slightly and shows up as a pressure-drag error proportional to
C_L². The OpenFOAM study met a related effect: its domain study, prompted by a drag error
that scaled with C_L², found that going from a 10-chord to a 50-chord domain cut C_D by
26 %. Two things are not settled:

- **The constant term.** At 12° the friction difference (+0.00016) is smaller than the
  fit's constant (+0.00041), so the constant is not simply a friction offset. A 0°
  pressure/viscous split from both codes would settle it.
- **Domain dependence.** If the explanation is right, the C_L² coefficient should shrink
  roughly in proportion to 1/(domain size). Not tested.

### Flow at 12°

![Pathlines at 12 degrees](figures/pathlines_aoa12.png)

![Animated pathlines at 12 degrees](figures/pathlines_aoa12.gif)

Animated version (Fluent pulse mode); full-resolution video:
[`figures/pathlines_aoa12.mp4`](figures/pathlines_aoa12.mp4).

Pathlines of the converged steady RANS solution (Fluent, SA, Re 3×10⁶, α = 12°),
coloured by velocity magnitude. Upwash ahead of the aerofoil, the stagnation streamline
meeting the lower surface just behind the leading edge, and downwash behind the trailing
edge are all visible. Peak speed is 85.5 m/s at the leading-edge suction peak, which is
C_p = 1 − (85.5/30)² ≈ −7.1. Gregory & O'Reilly's measured upper-surface minimum is
−5.24 at 10° and −10.18 at 15°; linear interpolation gives about −7.2 at 12°, a rough
check only (digitised data, and the peak does not vary linearly with α).

**The flow is attached at 12°.** The x-component of wall shear on the upper surface stays
positive at all 1,634 upper-surface points of the XY-plot export, from the leading edge to
the trailing edge
([`wallshear_x_aoa12.xy`](results/fluent/medium/aoa12_run1/wallshear_x_aoa12.xy)).
These are Fluent's plotted (node) values: 3,271 points for the 3,267 wall faces. It
falls from a peak of 9.84 Pa (C_f = 0.0219) just behind the leading edge to a minimum of
0.0173 Pa (C_f = 3.8×10⁻⁵) at x/c = 0.989, so the boundary layer is close to separating
at the trailing edge but does not. On the lower surface the wall shear changes sign at
x/c = 0.033: that is the stagnation point, ahead of which the flow runs forward round the
nose, the same location the pathlines show.

**y⁺ at 12° (the highest-shear case).** Over all 3,271 points: min 0.070, max 3.10, mean
0.80 (upper surface 0.82, lower 0.79); 13.5 % of points above 1 and 2.1 % above 2, the
highest at the leading-edge suction peak
([`yplus_aoa12.xy`](results/fluent/medium/aoa12_run1/yplus_aoa12.xy)). The first cell
is in the viscous sublayer as intended for SA without wall functions; the minima are the
stagnation point (x/c = 0.033, lower surface) and the low-shear region before the upper
trailing edge.

## Limitations and open checks

- **Single mesh.** No grid-convergence (GCI) band yet; coarse and fine meshes are planned.
- **Experimental lift data** is a hand digitisation of Gregory & O'Reilly (its own header
  says "only approximate"), so the lift comparison is good to about 1–2 %. Comparisons
  below 6° are left out because the digitisation offset (C_L = 0.026 at 0.09°) dominates.
- **0° drag split** not yet run (see above).
- The meshes differ (Ansys quad-dominant vs snappyHexMesh); see the mesh notes for how
  near-wall resolution was matched.

## Contents

| Path | What |
|---|---|
| [`fluent/MATCHING.md`](fluent/MATCHING.md) | What is held equal between the two codes, and what is not |
| [`fluent/MESHING.md`](fluent/MESHING.md) | Mesh targets derived from the OpenFOAM mesh, and the grid-convergence family |
| [`fluent/DEBUGGING_LOG.md`](fluent/DEBUGGING_LOG.md) | Every problem met (geometry, meshing, set-up, solver, Workbench), with cause and fix |
| [`scripts/compare_polars.py`](scripts/compare_polars.py) | Builds the comparison table and all figures from the CSVs |
| [`data/fluent_runs.csv`](data/fluent_runs.csv) | Every Fluent run, including failed ones: settings, last-500-iteration statistics, convergence verdict |
| [`data/comparison_fluent_vs_openfoam.csv`](data/comparison_fluent_vs_openfoam.csv) | Fluent vs OpenFOAM per angle |
| [`data/drag_split_comparison.csv`](data/drag_split_comparison.csv) | Pressure/viscous drag split, both codes |
| [`data/openfoam_polar_50c_Re3e6.csv`](data/openfoam_polar_50c_Re3e6.csv) | OpenFOAM reference polar at Re 3×10⁶ (the comparison target) |
| `data/openfoam_polar_50c_Re2e6.csv` | Original OpenFOAM sweep (ran at Re 2×10⁶; kept for reference only) |
| `data/CL_Gregory_expdata.dat`, `CP_Gregory_expdata.dat` | Gregory & O'Reilly (1970), tripped, Re 2.88×10⁶ |
| `data/CLCD_Ladson_expdata.dat` | Ladson (1988), tripped, Re 6×10⁶ |
| [`data/mesh_iterations.csv`](data/mesh_iterations.csv) | Every mesh iteration: settings, node/element counts, quality, status |
| `results/fluent/medium/` | Raw Fluent force histories (report files), one folder per run |
| `figures/` | All plots, the 12° pathlines and their animation |

Reproduce the table and plots with `python scripts/compare_polars.py` from the repo root.

## Reynolds number

Re = 3×10⁶ (U = 30 m/s, c = 1 m, ν = 1×10⁻⁵ m²/s). The original OpenFOAM sweep was
found to have run at ν = 1.5×10⁻⁵ (Re = 2×10⁶); it has been rerun at 3×10⁶ on the same
mesh, and that rerun is the reference for this comparison.

## Workflow

- GitHub is the single source of truth for set-up notes, scripts, results and figures.
- Fluent runs on a Shadow PC (Ansys Student, 4 cores); OpenFOAM and post-processing on
  the laptop.
- Meshes, Workbench projects and Fluent case/data files are not committed (`.gitignore`).
- AI assistance (Claude) was used for set-up review, debugging advice, the post-processing
  script and drafting this README. The geometry, meshing, Fluent set-up and all runs are
  my own.

## References

1. Gregory, N. & O'Reilly, C.L. (1970) Low-speed aerodynamic characteristics of NACA 0012
   aerofoil section, including the effects of upper-surface roughness simulating hoar
   frost. ARC R&M 3726.
2. Ladson, C.L. (1988) Effects of independent variation of Mach and Reynolds numbers on
   the low-speed aerodynamic characteristics of the NACA 0012 airfoil section. NASA TM 4074.
3. NASA Langley Turbulence Modeling Resource, 2D NACA 0012 Airfoil Validation Case.
   https://tmbwg.github.io/turbmodels/naca0012_val.html
4. Celik, I.B. et al. (2008) Procedure for estimation and reporting of uncertainty due to
   discretization in CFD applications. *J. Fluids Eng.* 130(7), 078001.
