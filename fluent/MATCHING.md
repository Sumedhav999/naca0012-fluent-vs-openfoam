# Matching specification: OpenFOAM case → Fluent

What must be held equal between the OpenFOAM study
([naca0012-CFD-Study](https://github.com/Sumedhav999/naca0012-CFD-Study)) and the Fluent
runs for this to be a controlled comparison. The Fluent column gives the setting used in
the final runs (α = 0 run 4 onward); earlier choices that were dropped are recorded in
[`DEBUGGING_LOG.md`](DEBUGGING_LOG.md).

> **Reynolds number: 3×10⁶** (U = 30 m/s, c = 1 m, ν = 1×10⁻⁵ m²/s), matching the
> corrected OpenFOAM rerun and close to Gregory & O'Reilly (2.88×10⁶). The original
> OpenFOAM sweep ran at ν = 1.5×10⁻⁵ (Re = 2×10⁶) and is kept only as a labelled
> reference (`data/openfoam_polar_50c_Re2e6.csv`).

| Item | OpenFOAM 11 | Closest Fluent equivalent | Match |
|---|---|---|---|
| Density | `rho 1` (kinematic pressure) | constant 1 kg/m³ | exact |
| Viscosity | ν = 1×10⁻⁵ m²/s | constant μ = ρν = 1×10⁻⁵ kg/m·s | exact |
| Freestream | 30 m/s, direction rotated by AoA | 30 m/s, direction rotated by AoA | exact |
| AoA sweep | 0, 2, 4, 6, 8, 10, 12° | same | exact |
| Turbulence model | Spalart-Allmaras, fully turbulent | Spalart-Allmaras, vorticity-based production, no curvature correction | close (see below) |
| Freestream ν̃ | 4.5×10⁻⁵ m²/s (4.5ν) | modified turbulent viscosity 4.5×10⁻⁵ m²/s | exact |
| Wall treatment | `nutUSpaldingWallFunction`, y⁺ ≈ 1 | Fluent's SA wall treatment, y⁺ ≈ 1 | close |
| Gradients | `Gauss linear` | Green-Gauss Cell Based (Fluent's default is Least Squares) | close |
| Convection | `linearUpwind` for U and ν̃ | Second Order Upwind for momentum and ν̃ | close |
| Steady algorithm | SIMPLE | any; the converged answer should not depend on it | n/a |
| Far field | `freestreamVelocity` / `freestreamPressure`, which switch between inflow and outflow locally | velocity inlet on left, top and bottom edges (30 m/s, direction (cos α, sin α), ν̃ 4.5×10⁻⁵); pressure outlet on the right edge (0 Pa gauge, backflow ν̃ 4.5×10⁻⁵) | different (see below) |
| Reference values | Aref = 0.01 m² (span 0.01), lRef 1 m, magUInf 30, rhoInf 1 | area 1 m² (unit depth), length 1 m, velocity 30, density 1 | exact (coefficients) |
| Moment | CofR (0.25, 0, 0), pitchAxis (0 0 1) | moment centre (0.25, 0), axis (0, 0, 1) | exact |
| Force reporting | wind axes via `liftDir`/`dragDir` | report definitions fixed in mesh axes (lift def (0, 1), drag def (1, 0)); rotated afterwards: C_D = C_x cos α + C_y sin α, C_L = C_y cos α − C_x sin α | exact |
| Convergence test | spread over last 500 iterations < 0.1 % of mean (floor 1e-6) on CL, CD, Cm | apply the same test to Fluent's force history | exact |

## Known differences

- **Far field.** The largest known difference. Fluent's pressure far-field needs
  ideal-gas density (compressibility the incompressible OpenFOAM case does not have),
  and in practice it gave a non-physical, oscillating solution (DEBUGGING_LOG
  sections 16-17). The final set-up fixes the velocity on three edges and the pressure on
  one, where OpenFOAM switches between inflow and outflow face by face. The drag
  difference between the codes grows with C_L² and sits in pressure drag (README), which
  is consistent with this boundary difference but not proven to come from it.
- **SA implementation.** OpenFOAM limits S̃ with `Cs = 0.3`; Fluent's documentation does
  not state how it limits S̃ or whether the ft2 term is included. Small differences
  from this are part of what the comparison measures.
- **Mesh.** The Fluent mesh is not the snappyHexMesh grid; see [`MESHING.md`](MESHING.md)
  for the targets that keep near-wall resolution the same.
