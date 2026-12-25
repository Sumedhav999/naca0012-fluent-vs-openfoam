# Mesh targets

Targets derived from the OpenFOAM mesh (`~/naca0012-domain`, 186,059 cells) so that
near-wall resolution matches between the two codes. How you reach them in Ansys
Meshing is up to you; record what you did and the resulting statistics in the README.

## Medium mesh (matched to OpenFOAM)

| Item | OpenFOAM (snappyHexMesh) | Fluent medium mesh target |
|---|---|---|
| Aerofoil | NACA 0012, chord 1 m, blunt TE 2.52 mm | same geometry |
| Domain | box, x and y from −50 to +50 m, LE at origin | 50 chords |
| Surface spacing | 0.625 mm (level 4) | ≈ 0.625 mm |
| Cells across the 2.52 mm base | 4 | ≥ 4 |
| First layer height | 2×10⁻⁵ m | 2×10⁻⁵ m |
| Growth rate | 1.2 | 1.2 |
| Layers | 22 (total 5.42 mm, last layer 0.92 mm) | 22 |
| Near field, within 0.03 m of the wall | ≤ 2.5 mm (level 2), plus 3 buffer cells per level change | ≤ 2.5 mm |
| Near field, within 0.10 m of the wall | ≤ 5 mm (level 1) | ≤ 5 mm |
| Background box x 0 to 1 m, y −0.5 to 0.5 m | 10 mm (100 × 100 cells, level 0) | ≤ 10 mm |
| Outside the box | grows about 6% per cell to the boundary | similar gradual growth |

The OpenFOAM values come from `system/snappyHexMeshDict` (`refinementRegions`, distance
mode, `((0.03 2) (0.10 1))`, `nCellsBetweenLevels 3`) and `system/blockMeshDict`
(296 × 296 cells, 100 uniform cells over the central 1 m, 98 graded cells on each side
with an expansion ratio of about 280). There is no separate wake refinement in the
OpenFOAM mesh: the wake is resolved only by these three zones.

y⁺ changes with Reynolds number: confirm y⁺ ≈ 1 on the Re 3×10⁶ runs rather than
assuming it from the Re 2×10⁶ sweep.

## Zone names

Use the same names throughout (mesh, Fluent set-up, post-processing):
`inlet` (left and top edges), `outlet` (right and bottom edges), `airfoil` (upper and
lower surfaces and the 2.52 mm trailing-edge base, as one zone, matching the OpenFOAM
`airfoil` patch), `fluid`.

## Quality

- Minimum orthogonal quality above 0.1 (Fluent's absolute minimum is 0.01; 0.1 is
  Ansys support's best-practice threshold).
- Maximum skewness below 0.9.

## Mesh family for grid convergence

Three meshes with every size scaled by the same ratio, r ≈ 1.5 (Celik et al. 2008
recommend r > 1.3), keeping growth 1.2 and the inflation thickness at about 5.4 mm:

| Mesh | First layer | Layers | Inflation thickness |
|---|---|---|---|
| coarse | 3.0×10⁻⁵ m | 20 | 5.60 mm |
| medium | 2.0×10⁻⁵ m | 22 | 5.42 mm |
| fine | 1.33×10⁻⁵ m | 24 | 5.23 mm |

The fine mesh must stay under 1,000,000 cells (Ansys Student limit). Record each
mesh's cell count: with unequal refinement, the grid-convergence calculation needs
the actual ratios, r = √(N_finer / N_coarser) in 2D.
