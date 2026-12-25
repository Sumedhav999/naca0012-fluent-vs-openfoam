# Debugging log: geometry and medium mesh

Ansys Workbench / Meshing 2026 R1 (Student), on a Shadow cloud PC. Covers everything from
the Reynolds number check to a signed-off medium mesh (19 to 20 December 2026). Each entry
gives the symptom, the cause, the evidence and the fix.

---

## 1. Reynolds number of the OpenFOAM reference

**Symptom.** The OpenFOAM write-up said Re = 3×10⁶, but `constant/physicalProperties`
holds ν = 1.5×10⁻⁵ m²/s.

**Cause.** With U = 30 m/s and c = 1 m, ν = 1.5×10⁻⁵ gives Re = 2×10⁶. The file had never
been changed: `stat` showed Birth, Modify and Change all at the same timestamp, before
every run.

**Fix.** The OpenFOAM sweep was rerun at Re = 3×10⁶ (ν = 1×10⁻⁵) and the OpenFOAM README
corrected. Fluent target: ρ = 1 kg/m³, μ = 1×10⁻⁵ Pa·s, U = 30 m/s, c = 1 m.

---

## 2. Geometry: from the OpenFOAM STL to a 2D Fluent domain

**Why a new geometry was needed.** snappyHexMesh cuts the aerofoil out of a background
block during meshing (`locationInMesh`), so the OpenFOAM case only needed the aerofoil STL.
Ansys Meshing meshes the geometry it is given, and Fluent 2D needs a planar face in the XY
plane. The domain therefore has to exist as a rectangle with an aerofoil-shaped hole
before meshing.

**Symptom.** Many hours spent trying to turn the faceted STL into a cut-out in SpaceClaim.

**Fix.** Redrew the aerofoil in Fusion 360 from coordinates instead:
one sketch on the XY plane containing the 100 m × 100 m rectangle centred on the origin,
the aerofoil spline (chord 1000 mm, LE at the origin) and a straight 2.52 mm trailing-edge
line; Surface → Patch on the region between them; exported as STEP.

### 2a. Spline overshoot

**Symptom.** The spline looped out to x ≈ −270 mm.

**Cause.** The coordinate file was in Lednicer order (upper surface LE→TE, then lower
surface LE→TE, LE point repeated), so the spline doubled back on itself.

**Fix.** Reordered to Selig order: 131 points, upper TE (1, 0.00126) → LE (0, 0) → lower
TE (1, −0.00126). Maximum deviation from the analytic NACA 0012 (blunt TE) 6.47×10⁻⁸ c.

### 2b. Patch filled the whole rectangle

**Symptom.** The patch selected the full rectangle, area 1.000E+10 mm².

**Cause.** The rectangle and the aerofoil were in different sketches, so Fusion did not
treat them as one closed region with a hole.

**Fix.** Redrew the rectangle in the aerofoil's sketch. The area still read 1.000E+10 mm²,
but only because Fusion displays 4 significant figures (true value ≈ 9,999,917,790 mm²).
Confirmed instead by the aerofoil interior being unshaded and by the aerofoil's own
enclosed area, 82,209.58 mm², matching the analytic 0.08221 m².

### 2c. Import checks

STEP imported into Workbench with Analysis Type set to 2D before opening SpaceClaim. One
surface body, no stray curves. Corners measured at (±50, ±50) m.

### 2d. Trailing-edge base is flat in both codes

The OpenFOAM STL (`NACA0012_v2_z100sym.stl`) closes the trailing edge with 2 triangles at
x = 1.0 with normal (1, 0, 0), and the only trailing-edge points are (1, ±0.00126). The
Fusion geometry uses a straight line between the same two points; Meshing reports a
minimum edge length of 2.52×10⁻³ m, the straight-line distance. Same base in both codes.

---

## 3. Named selections

Created in Meshing (not SpaceClaim), following the OpenFOAM `blockMeshDict` patches:

| Name | Geometry | OpenFOAM equivalent |
|---|---|---|
| `inlet` | rectangle left + top edges | `inlet`: faces at x = −50 and y = +50 |
| `outlet` | rectangle right + bottom edges | `outlet`: faces at x = +50 and y = −50 |
| `airfoil` | upper/lower spline + 2.52 mm base (2 edges, 2.0418 m) | `airfoil` (one patch, base included) |
| `fluid` | the face | the fluid region |

The base was put in `airfoil`, not a separate `te_base`, so the wall zone matches the
OpenFOAM `airfoil` patch one to one. Expected perimeter: 2 × 1.01958 m (straight segments
through the 131 points) + 0.00252 m = 2.0417 m; the true spline is slightly longer, so
2.0418 m is a match.

---

## 4. Display faceting is not geometry

**Symptom.** The aerofoil looked kinked, with the thickest point too far forward.

**Cause.** Meshing draws curves with coarse display facets. The mesh is placed on the true
spline. Confirmed later by the leading-edge mesh tracing a smooth nose.

---

## 5. Inflation does nothing in 2D unless it is a local control

**Symptom.** First layer height, layer count and growth rate entered in the Mesh details
Inflation group; no layers appeared.

**Cause.** Automatic inflation (Program Controlled or All Faces in Chosen Named Selection)
is not supported for 2D models; 2D inflation needs a local Inflation control.

**Fix.** Mesh → Insert → Inflation, Geometry = `fluid`, Boundary = `airfoil`,
First Layer Thickness 2×10⁻⁵ m, 22 layers, growth 1.2.

---

## 6. Trailing-edge base missing from `airfoil`

**Symptom.** Layers on the upper and lower surfaces stopped at the trailing-edge corners;
none grew off the base.

**Cause.** The base was a separate edge that had never been added to `airfoil`. At 100 m
domain scale the 2.52 mm edge is smaller than a pixel and had been missed when selecting.
Clue: Minimum Edge Length = 2.52×10⁻³ m, which meant the base was its own edge.

**Fix.** Zoomed in far enough to pick the base and added it to `airfoil` (now 2 edges).

---

## 7. Mesh controls lost their scoping after the named selection was edited

**Symptom.** Edge Sizing showed "?" instead of a green tick; later, the Inflation
Boundary field read None.

**Cause.** Editing `airfoil` broke the link from controls already scoped to it. A control
with "?" is ignored when the mesh is generated.

**Fix.** Re-picked `airfoil` in each control and confirmed green ticks before generating.
Once the Inflation Boundary was `airfoil` again, layers grew off the base and wrapped
both corners.

**Why it matters.** The OpenFOAM debugging log records 22 layers at 100% coverage, with
`featureAngle 180` used to force layers round the sharp trailing edge. Without layers on
the base, base drag would not have been comparable.

---

## 8. Defeaturing

**Symptom.** Warning: "The specified defeaturing tolerance was found to be larger than a
specified size. The elements on one or more edges may be defeatured out."

**Cause.** The default Defeature Size is 3.5355×10⁻² m (0.005 × the default 7.0711 m
element size, itself set by the 141.42 m domain diagonal). That is larger than both the
2.52 mm base and the 0.625 mm edge sizing.

**Fix.** Mesh Defeaturing = No. The geometry is clean (spline and straight lines), so
there is nothing to defeature.

---

## 9. Lost work after an unsaved session

**Symptom.** Next day, generation sat at 5% for over 10 minutes with the meshing process
using one core.

**Cause.** Some changes from the previous session had not been saved. The Inflation
control had reverted to Smooth Transition, and a Transition Ratio of 2×10⁻⁵ had been
typed in by mistake, asking for absurdly thin layers.

**Fix.** Inflation Option back to First Layer Thickness. Global inflation fields set to
the same values so a re-inserted control inherits them. Save after every change.

---

## 10. Near-field target was wrong in MESHING.md

**Symptom.** MESHING.md said "≤ 5 mm out to ~40 mm from the wall".

**Cause.** That line was a simplification, not taken from the OpenFOAM dictionaries.

**Evidence.** `system/snappyHexMeshDict`: `refinementRegions` distance mode
`((0.03 2) (0.10 1))`, `nCellsBetweenLevels 3`. `system/blockMeshDict`: 296 × 296 cells,
100 uniform cells (10 mm) over the central 1 m in x (0 to 1) and y (−0.5 to 0.5), 98 graded
cells each side growing about 6% per cell. So: ≤ 2.5 mm within 0.03 m, ≤ 5 mm within
0.10 m, 10 mm in the 1 m box. No separate wake refinement.

**Fix.** MESHING.md corrected.

---

## 11. Sphere of Influence forced 10 mm right up to the wall

**Attempt.** Global growth rate 1.05 for the near field, plus a Sphere of Influence
(0.01 m, centre (0.5, 0), radius 0.8 m) intended as a 10 mm cap over the OpenFOAM box.

**Symptom.** 45,993 elements, fewer than before; minimum orthogonal quality fell to 0.118;
triangles appeared. Close-ups showed uniform ~10 mm cells directly outside the layer stack.

**Cause.** A Sphere of Influence sets a fixed size; it is not a maximum. Ansys documents it
as behaving like a Hard control, so it overrode the slow growth from the wall.

**Fix.** Deleted the sphere and its coordinate system. Near field from the growth rate
alone (section 12).

Also noted: a centre at (0.5, 0.025) with radius 0.53 m would have missed the box corners
(0.725 m away); covering the box from (0.5, 0) needs r ≥ 0.707 m.

---

## 12. Final near-field approach: growth rate 1.05

Cell size away from the wall grows roughly as size(d) ≈ 1 mm + 0.05·d (1 mm ≈ top of the
layer stack). That gives about 2.5 mm at 0.03 m and about 6 mm at 0.1 m, matching the
OpenFOAM level 2 and level 1 zones. Further out it is coarser than OpenFOAM's 10 mm box
(about 26 mm at 0.5 m). Recorded as a known difference.

**Slow meshing.** The triangle-to-quad conversion took about 30 minutes on one core.
Meshing parallelises across parts only, and this model is one body. The meshing server
appears in Task Manager under the Mechanical entry; check there before deciding it has
hung.

---

## 13. Fluent import checks, and surface spacing coarser than the target

**Checks passed (iteration 5 mesh, read into Fluent 2D double precision, 4 processes).**
Extents ±50 m (metres, no scaling). Total volume 9,999.918 m² per metre depth, so the hole
is 0.0822 m², the analytic aerofoil area. Minimum face area 2.0×10⁻⁵ m² per metre depth,
i.e. the 2×10⁻⁵ m first layer. Minimum volume positive. Minimum orthogonal quality 0.308
at (0.143, −0.060), about 7 mm below the lower surface where the layer stack meets the
paved cells, not at the trailing edge. Maximum aspect ratio 52.8. Cells 126,987 and nodes
128,288, identical to Meshing. Face zones: `interior-fluid`, `inlet` (68 faces), `outlet`
(68), `airfoil` (2,674).

**Symptom.** 2,674 wall faces on a 2.0418 m perimeter is an average spacing of 0.764 mm.
At 0.625 mm there would be about 3,267 faces, as on the OpenFOAM level-4 surface.

**Cause.** The Edge Sizing (Type Element Size) has no Behavior field in 2026 R1 and acts as
Soft, so the mesher was free to coarsen the surface.

**Side effect.** This also explains why earlier element counts were lower than 22 layers ×
3,267 faces would imply: there were only 2,674 × 22 = 58,828 layer cells.

**Fix.** Two Edge Sizing controls, each scoped by Geometry Selection to one edge, Type
Number of Divisions, Behavior Hard, No Bias:

| Edge | Length | Divisions | Spacing |
|---|---|---|---|
| spline (upper + lower) | 2.0393 m | 3,263 | 0.625 mm |
| trailing-edge base | 2.52 mm | 4 | 0.63 mm |

The `airfoil` named selection is unchanged (inflation and Fluent still use it). Number of
Divisions applies per edge, so the two edges cannot share one control.

**Check after regenerating.** Fluent `Info → Zones` should show 3,267 wall faces.

---

## 14. Hard divisions ignored: Behavior field hidden by Capture Curvature

**Symptom.** After switching both edge sizings to Number of Divisions (3,263 / 4), Fluent
still showed 2,674 wall faces, and elements rose only from 126,987 to 127,115. A close-up
at mid-chord measured about 0.97 mm per surface cell (25 px at 257 px per 0.01 m).

**Ruled out.** Fluent reading a different mesh: the Workbench schematic has a single
Fluid Flow (Fluent) system, so Fluent reads this mesh.

**Cause.** The Details panel had no Behavior field, so the controls had never been set to
Hard. Ansys Meshing help (2024 R2) says Behavior is shown for a local sizing only when Use
Adaptive Sizing is Yes, or when the local sizing is uniform: Capture Curvature and Capture
Proximity both No. Both edge sizings had Capture Curvature = Yes, so Behavior was hidden
and the controls acted as Soft, which lets the mesher change the number of divisions.

**Fix.** On both edge sizings: Capture Curvature = No, Capture Proximity = No; Behavior
then appeared and was set to Hard. Renamed for clarity (spline 3263, TE base 4).

**Result.** 143,170 elements; Fluent shows 3,267 wall faces (3,263 + 4); min orthogonal
quality 0.376, max skewness 0.692, both better than iteration 5.

**Lesson.** Check that a setting actually exists in the panel before relying on it. A
control with a green tick can still be Soft.

---

## 15. α = 0 run 1 not converged: reversed flow through the bottom pressure outlet

**Symptom.** 2,000 iterations, SIMPLE, velocity-inlet on `inlet` (left + top) and
pressure-outlet on `outlet` (right + bottom). Cd, Cl and Cm oscillated without decay:
last-500 spreads 0.0068 (Cd), 0.032 (Cl), 0.014 (Cm), against allowed spreads of order
1e-5 to 1e-6. Mean Cd steady at 0.00913 over iterations 501-2000; Cl swung between -0.013
and +0.018 at α = 0. Final continuity residual 0.737. Force histories in
`results/fluent/medium/aoa00_run1/`, statistics in `data/fluent_runs.csv`.

**First hypothesis (wrong).** Vortex shedding from the 2.52 mm base. Velocity contours 8
iterations apart (half the ~16-iteration force cycle) showed an unchanged, symmetric wake.

**Cause.** The console reported "Reversed flow on 13-19 faces (18.7-27.5 % area) of
pressure-outlet", changing every iteration. The bottom edge is part of `outlet` and runs
parallel to the flow at α = 0, so the pressure outlet there has no defined outflow and
flow leaks in and out. The top edge is a fixed (30, 0) velocity inlet, so top and bottom
are treated differently, which is why Cl wandered. OpenFOAM's freestream conditions
switch between inflow and outflow face by face, so the same grouping was harmless there.

**Fix.** Pressure far-field on `inlet` and `outlet` (all four edges), which needs
ideal-gas density and the energy equation. Far-field state chosen to keep ρ∞ = 1 kg/m³:
T∞ = 288.15 K, p∞ = ρRT = 82,711 Pa (R = 287.04 J/kg·K), M∞ = 30/340.29 = 0.0882.
Viscosity stays constant at 1×10⁻⁵ kg/m·s, so Re = 3×10⁶.

**Known difference introduced.** Compressibility at M = 0.088: Prandtl-Glauert factor
1/√(1 - M²) = 1.0039, i.e. about +0.4 % on lift relative to incompressible OpenFOAM.

---

## 16. α = 0 run 2 (pressure far-field): worse oscillation, now non-physical

**Set-up.** As run 1, but both boundaries pressure far-field (M 0.08819, 288.15 K, gauge 0,
ν̃ 4.5×10⁻⁵ by Modified Turbulent Viscosity), ideal-gas density, energy on, operating
pressure 82,711 Pa, density and energy second-order upwind. Initial U∞ 30.00001 m/s.
SIMPLE, 2,000 iterations. Two set-up errors found and fixed before running: initial
temperature at the 300 K default ("Compute from" not set), and the far-field turbulence
input defaulting to Turbulent Viscosity Ratio, which gave ν̃ = 4.5×10⁻¹⁰.

**Result (iterations 1501-2000 vs run 1).**

| | Run 1 std | Run 2 std | Run 2 range |
|---|---|---|---|
| Cd | 0.00080 | 0.0111 | −0.033 to +0.047 |
| Cl | 0.0070 | 0.204 | −0.77 to +0.61 |
| Cm | 0.0026 | 0.097 | −0.37 to +0.31 |

Cd is negative in 56 % of iterations after 500, so the force history is non-physical: a
numerical instability, not an unsteady flow being averaged. The dominant period changed
from ~16 to ~31 iterations. Cl and Cm move together (correlation 0.995, ΔCm/ΔCl = 0.505),
so the fluctuating lift acts about 0.5c behind the quarter chord, i.e. over the aft part
of the aerofoil, not at the far field.

**What this rules in and out.**
- The run 1 reversed-flow problem is gone as a cause, but removing it did not converge the
  solution; changing the boundary type changed the oscillation, so the solver is close to
  instability and sensitive to set-up.
- OpenFOAM converged on the same geometry with SIMPLE, Gauss linear gradients and
  linearUpwind (no limiters), so the flow itself is not the obstacle.

**Next tests, one change at a time.**
1. Check the residual plot and the console for limiter warnings (turbulent viscosity or
   temperature limited) and for any remaining reversed-flow lines.
2. Pressure-velocity coupling: Coupled with pseudo-transient time stepping, far field kept.
3. Gradients: Least Squares Cell Based instead of Green-Gauss Cell Based (Fluent's default,
   better suited to the mixed quad/triangle cells around the trailing edge).
4. Cross-check: incompressible again with velocity inlet on left, top and bottom and a
   pressure outlet on the right only (no outlet on a parallel-flow edge at α = 0).

---

## 17. α = 0 run 3 (Coupled, pseudo-transient): far worse; far-field route dropped

**Set-up.** Run 2 with one change: Coupled pressure-velocity coupling with the pseudo time
method (automatic time step, conservative length scale, time scale factor 1). Pseudo-time
relaxation factors at defaults: pressure 0.5, density 1, momentum 0.5, body forces 1,
ν̃ 0.75, energy 0.75. Flux type default. The Fluent settings had been reset before this run
and were re-entered; the air density had reverted to constant and was set back to ideal-gas
after the solver refused to start.

**Result.** The first ~9 iterations behaved (Cl fell smoothly from 0.28 to 0.009), then the
solution went unstable at about iteration 10 and never recovered.

| Last 500 iterations | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| Cd mean | 0.0091 | −0.0010 | −1.08 |
| Cd std | 0.0008 | 0.0111 | 6.67 |
| Cl std | 0.0070 | 0.204 | 0.74 |
| Cm std | 0.0026 | 0.097 | 2.51 |

Cd ranged over 56 units in the last 500 iterations and was negative in 55 % of iterations
after 500. The std did not fall between iterations 1-500 and 1501-2000. "Turbulent
viscosity limited to viscosity ratio of 1e5" was still printed around iteration 1200.

**Decision.** Each step towards the compressible far-field set-up made the solution worse,
while run 1 (incompressible) was nearly there: Cd 0.00913 against OpenFOAM's 0.00942, with
its only identified fault being reversed flow on the bottom pressure outlet. OpenFOAM's
simpleFoam is also incompressible, so returning to constant density is closer to a 1-to-1
comparison, not further from it. The far-field route is dropped.

**Run 4 (one change from run 1).** Constant density, energy off, SIMPLE as run 1. Split the
outlet zone in Fluent (Separate Faces by angle) into its right and bottom edges, and make
the bottom edge a velocity inlet like the left and top. Only the right edge remains a
pressure outlet, so no outlet runs parallel to the flow at α = 0.

---

## 18. α = 0 run 4: converged (split outlet, incompressible)

**Why settings kept resetting.** Workbench had been opening the .wbpz archive, which unpacks
into `%LOCALAPPDATA%\Temp\...` and starts from the archived state (mesh only), so every
reopen lost the Fluent set-up. Fix: saved as a normal project `NACA0012_Fluent.wbpj` and only
that file is opened now. Two settings were also found reverted on the way: residual criteria
back at 0.001 (run stopped "converged" at iteration 30) and energy still on.

**Set-up.** Run 1 with one change: the `outlet` zone was split in Fluent (Separate Faces,
angle 45°) into `outlet` (right edge, 34 faces, pressure outlet) and `outlet.1` (bottom edge,
34 faces, velocity inlet). `inlet` (left + top, 67 faces) velocity inlet, magnitude 30 m/s,
direction (1, 0). Constant density 1, energy off, SIMPLE, Green-Gauss Cell Based, second
order. Fluent's "eval: unbound variable" scripting error appeared during the split; the
mesh check and zone list afterwards were correct.

**Coefficients were `inf` for iterations 1-2000.** A reference value (velocity, density or
area) was 0, so every coefficient divided by zero; the flow solution itself was unaffected.
Reference values were re-entered (area 1, density 1, depth 1, length 1, velocity 30) and the
run continued for 200 iterations without re-initialising.

**Result (iterations 2001-2200).** Residuals at the double-precision floor (continuity
~2e-12, ν̃ ~1e-16). Coefficients constant to 1e-12 relative or better.

| | Fluent run 4 | OpenFOAM | Difference |
|---|---|---|---|
| Cd | 0.0098085 | 0.00942 | +4.1 % |
| Cl | 0.000145 | −0.0012 | both ≈ 0 |
| Cm | 0.0000386 | −0.00018 | both ≈ 0 |

Note: in this run report-def-1 holds the drag-like value (0.00981) and report-def-0 the
lift-like value (1.45e-4), the reverse of runs 1-3. The report definitions were re-created
after the resets, so the order changed. Confirmed later from the definitions themselves:
report-def-0 is a lift definition with force vector (0, 1), report-def-1 a drag definition
with force vector (1, 0), both on `airfoil` (section 19).

---

## 19. AoA sweep 2-12°: force rotation and results

**Changing the angle.** Only the flow direction changes between angles: (cos α, sin α) on
both velocity inlets, `inlet` and `outlet.1`. The magnitude stays 30 m/s; the direction
vector sets the components. Each angle was re-initialised from the inlet and run for 2,000
iterations.

**Force rotation (my error, corrected).** I had said to rotate the report definitions'
force vectors with the angle. At 2° only the inlet direction had been rotated, and I then
read report-def-1 (0.0022) as the drag coefficient, which it is not: it is C_x in mesh
axes. Resolved by keeping the report definitions fixed in mesh axes for the whole sweep
(lift def (0, 1) = C_y, drag def (1, 0) = C_x) and rotating afterwards:
C_D = C_x cos α + C_y sin α, C_L = C_y cos α − C_x sin α. Checked at 12° against Fluent's
Force Report, whose totals match the rotated report-file values to the printed digits.

**Results.** Every angle converged to round-off: the spread of C_L, C_D and C_m over the
last 500 iterations is ≤ 1.1e-15 at 2-12°, and ≤ 1.1e-15 over iterations 2001-2200 at 0°
(run 4, where iterations 1-2000 are `inf`, section 18). Full table in the README and `data/comparison_fluent_vs_openfoam.csv`. Lift is
0.42-1.03 % above OpenFOAM; drag goes from +4.1 % at 0° to −8.6 % at 12°, and the drag
difference fits 0.00041 − 0.00135 C_L² (largest residual 0.00004). The fit made on 0-10°
predicted −0.00168 at 12°; the run gave −0.00175.

---

## 20. Workbench: stale lock, Setup vs Solution, idle shutdowns

**Symptom.** After the Shadow PC shut down from idling, reopening the `.wbpj` gave "Project
in use!" and Fluent opened with a blank set-up, although the file had been saved after
the 12° run (modified 23 Dec 22:07, after the 12° report files at 19:54-19:59).

**Cause.** Workbench locks a project while it is open and removes the lock on a normal
close. An idle shutdown leaves the lock behind.

**Fix.** Close Workbench and Fluent, end any Ansys processes in Task Manager, reopen the
`.wbpj` (the lock was gone). Geometry, Mesh and Setup had green ticks; Solution and
Results did not, and opening Solution asked to refresh from upstream. That was declined
(a Mesh update would discard the outlet split) and Fluent was opened from Setup: zones and
both inlet directions were correct. The 12° case was rerun for 1,000 iterations: C_y
1.234847639908271, identical to all 16 digits to the original run. After saving in
Workbench, Solution holds case and data; opening **Solution** (not Setup) brings back the
solution and post-processing objects. A second idle shutdown later the same day lost
nothing for this reason.

**Rule since.** Save in Workbench after every run; do not leave the Shadow PC idle with
Fluent open; open from Solution.

---

## 21. Pressure/viscous drag split at 12°

Fluent Force Report on `airfoil`, rotated with the same formulas as section 19:
pressure C_D 0.011745, viscous C_D 0.006748, total 0.018493 (matches the report files).

**Wrong OpenFOAM file first.** The first OpenFOAM `forces.dat` used was from the original
Re 2×10⁶ sweep: converted, it gives C_L 1.247746 and C_D 0.020920, matching
`openfoam_polar_50c_Re2e6.csv`, not the Re 3×10⁶ reference. My local copy of the OpenFOAM
repository was also out of date, so I wrongly said the public repository held only the
Re 2×10⁶ files. The Re 3×10⁶ file on GitHub (`main`, iteration 5000) converts to
C_L 1.253177, C_D 0.020241, matching the reference; normalisation q·A = 0.5 × 1 × 30² ×
0.01 = 4.5.

| 12° | Pressure C_D | Viscous C_D | Total |
|---|---|---|---|
| Fluent | 0.011745 | 0.006748 | 0.018493 |
| OpenFOAM | 0.013657 | 0.006584 | 0.020241 |
| Difference | −0.001912 | +0.000164 | −0.001748 |

The whole difference is pressure drag. The fit's constant (+0.00041) is larger than the
friction difference here, so the constant is not simply a friction offset; a 0° split
from both codes is the open check. Data: `data/drag_split_comparison.csv`; raw console
output: `results/fluent/medium/aoa12_run1/force_report_console.txt`.


---

## 22. Near-wall checks at 12°: y⁺ and trailing-edge separation

**y⁺ (XY plot on `airfoil`, written to file).** Over all 3,271 plotted points: min 0.070,
max 3.10 (upper leading edge, x/c = 0.00015), mean 0.80; upper surface mean 0.82, lower
0.79; 13.5 % of points above 1, 2.1 % above 2. The export has 3,271 points for the 3,267
wall faces because the plot writes node values. Two features match the flow: y⁺
drops to zero on the lower surface at the stagnation point, and on the upper surface it
falls towards 0.1 just ahead of the trailing edge, where the wall shear is small.

**Separation check.** y⁺ uses the magnitude of the wall shear, so it cannot tell attached
from reversed flow. The x-wall-shear-stress was written to file and split by surface
(file order, checked against continuity of x): upper surface positive at all 1,634 points,
minimum 0.0173 Pa at x/c = 0.989 (C_f = 3.8×10⁻⁵, 0.18 % of the 9.84 Pa peak), so attached
to the trailing edge. Lower surface negative from the leading edge to x/c = 0.033 (the
stagnation point; flow ahead of it runs forward round the nose), positive after.
The upper-surface slope near the trailing edge is small, so the sign of the x-component
is the sign of the tangential shear there.
---

## Medium mesh, iteration 5 (superseded by iteration 7)

| Item | Value |
|---|---|
| Edge Sizing on `airfoil` | 6.25×10⁻⁴ m, Soft (gave 2,674 surface faces; replaced in section 13) |
| Inflation on `airfoil` | First Layer Thickness, 2×10⁻⁵ m, 22 layers, growth 1.2 (5.42 mm) |
| Global growth rate | 1.05 |
| Mesh Defeaturing | No |
| Sheet Body Method | Quad Dominant |
| Nodes / elements | 128,288 / 126,987 (OpenFOAM: 186,059 cells) |
| Min orthogonal quality | 0.328 (target > 0.1) |
| Max skewness | 0.729 (target < 0.9); worst cells at the trailing-edge corners |
| Average orthogonal quality | 0.951 |

### Mesh history

Full figures for every iteration, with settings, are in
[`data/mesh_iterations.csv`](../data/mesh_iterations.csv).

| Stage | Elements | Note |
|---|---|---|
| Edge Sizing only | 11,743 | out of date; no inflation control yet |
| Base added to `airfoil`, scoping broken | 58,641 | Edge Sizing "?"; no layers on the base |
| Inflation Boundary fixed, defeaturing off | 59,021 | layers wrap the base; min ortho 0.373, max skew 0.744 |
| + growth 1.05 + Sphere of Influence | 45,993 | 10 mm forced to the wall; rejected |
| + growth 1.05, sphere removed | 126,987 | accepted, then found 22% coarse on the surface (section 13) |
| + surface by divisions, curvature on (Soft) | 127,115 | still 2,674 wall faces; rejected (section 14) |
| + curvature/proximity off, Behavior Hard | 143,170 | 3,267 wall faces; accepted |

Figures not recorded at the time (the first mesh with inflation but without the base in
`airfoil`) are left out rather than estimated.

---

## Final medium mesh (iteration 7)

| Item | Value |
|---|---|
| Spline edge sizing | Number of Divisions 3,263, Hard, No Bias, curvature/proximity off (0.625 mm) |
| TE base edge sizing | Number of Divisions 4, Hard, No Bias, curvature/proximity off (0.63 mm) |
| Inflation on `airfoil` | First Layer Thickness, 2×10⁻⁵ m, 22 layers, growth 1.2 (5.42 mm) |
| Global growth rate | 1.05 |
| Mesh Defeaturing | No |
| Sheet Body Method | Quad Dominant |
| Nodes / elements | 144,746 / 143,170 (OpenFOAM: 186,059 cells) |
| `airfoil` wall faces (Fluent) | 3,267 |
| Min orthogonal quality | 0.376 (target > 0.1) |
| Max skewness | 0.692 (target < 0.9) |

---

## Known differences from the OpenFOAM mesh

- Geometry from a Fusion spline through 131 points vs STL facets (max facet chordal error
  52 µm ≈ 0.04% of thickness).
- Near field graded by a single growth rate instead of distance-based refinement levels;
  coarser than OpenFOAM beyond about 0.1 m from the wall.
- Quad-dominant paving (some triangles) vs snappyHexMesh hex/polyhedral cells.

## Open items

- Coarse and fine meshes for the GCI study (r ≈ 1.5).
- 0° pressure/viscous drag split from both codes (section 21).
- Optional: domain-size test of the C_L² drag term.
