"""Fluent vs OpenFOAM comparison for the NACA 0012 sweep (Re 3e6, SA).

Reads the converged Fluent runs from data/fluent_runs.csv and the OpenFOAM
reference polar, writes a comparison table and two figures.
Run from the repo root:  python scripts/compare_polars.py
"""
import csv
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DATA, FIG = ROOT / "data", ROOT / "figures"
FIG.mkdir(exist_ok=True)


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


# Fluent: one converged run per angle
fl = {}
for r in read_csv(DATA / "fluent_runs.csv"):
    if r["converged"] == "yes":
        fl[int(r["aoa_deg"])] = (float(r["cl_mean_last500"]),
                                 float(r["cd_mean_last500"]),
                                 float(r["cm_mean_last500"]))
of = {int(r["alpha_deg"]): (float(r["CL"]), float(r["CD"]), float(r["Cm_c4"]))
      for r in read_csv(DATA / "openfoam_polar_50c_Re3e6.csv")}

a = np.array(sorted(set(fl) & set(of)))
F = np.array([fl[k] for k in a])
O = np.array([of[k] for k in a])

# Gregory & O'Reilly lift (Re 2.88e6), context only
greg = np.array([[float(x) for x in ln.split()[:2]]
                 for ln in open(DATA / "CL_Gregory_expdata.dat")
                 if ln.strip() and ln.strip()[0] in "-0123456789."])

# Comparison table
rows = []
for i, k in enumerate(a):
    dcl = F[i, 0] - O[i, 0]
    rows.append({
        "aoa_deg": int(k),
        "cl_fluent": f"{F[i,0]:.6f}", "cl_openfoam": f"{O[i,0]:.4f}",
        "dcl": f"{dcl:+.5f}",
        "dcl_pct": "" if k == 0 else f"{100*dcl/O[i,0]:+.2f}",
        "cd_fluent": f"{F[i,1]:.6f}", "cd_openfoam": f"{O[i,1]:.5f}",
        "dcd": f"{F[i,1]-O[i,1]:+.6f}",
        "dcd_pct": f"{100*(F[i,1]-O[i,1])/O[i,1]:+.2f}",
        "cm_fluent": f"{F[i,2]:.6f}", "cm_openfoam": f"{O[i,2]:.5f}",
        "dcm": f"{F[i,2]-O[i,2]:+.5f}",
    })
with open(DATA / "comparison_fluent_vs_openfoam.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)

# Lift slope over 0-8 deg (linear range)
lin = a <= 8
slope_f = np.polyfit(np.radians(a[lin]), F[lin, 0], 1)[0]
slope_o = np.polyfit(np.radians(a[lin]), O[lin, 0], 1)[0]

# Drag gap fit: dCd = c0 + c2 * Cl^2 (Cl from Fluent)
dcd = F[:, 1] - O[:, 1]
A = np.vstack([np.ones_like(a, float), F[:, 0] ** 2]).T
(c0, c2), *_ = np.linalg.lstsq(A, dcd, rcond=None)
resid = dcd - A @ [c0, c2]

# Figure 1: polars
cF, cO, cG = "#1f6feb", "#d1495b", "#555555"
fig, ax = plt.subplots(2, 2, figsize=(11, 8.5))
ax[0, 0].plot(a, O[:, 0], "o-", c=cO, label="OpenFOAM 11")
ax[0, 0].plot(a, F[:, 0], "s--", c=cF, mfc="none", label="Ansys Fluent")
ax[0, 0].plot(greg[:, 0], greg[:, 1], "^", c=cG, ms=5,
              label="Gregory & O'Reilly (Re 2.88e6)")
ax[0, 0].set(xlabel="α [deg]", ylabel="$C_L$", title="Lift")
ax[0, 1].plot(a, O[:, 1], "o-", c=cO, label="OpenFOAM 11")
ax[0, 1].plot(a, F[:, 1], "s--", c=cF, mfc="none", label="Ansys Fluent")
ax[0, 1].set(xlabel="α [deg]", ylabel="$C_D$", title="Drag")
ax[1, 0].plot(O[:, 1], O[:, 0], "o-", c=cO, label="OpenFOAM 11")
ax[1, 0].plot(F[:, 1], F[:, 0], "s--", c=cF, mfc="none", label="Ansys Fluent")
ax[1, 0].set(xlabel="$C_D$", ylabel="$C_L$", title="Drag polar")
ax[1, 1].plot(a, O[:, 2], "o-", c=cO, label="OpenFOAM 11")
ax[1, 1].plot(a, F[:, 2], "s--", c=cF, mfc="none", label="Ansys Fluent")
ax[1, 1].set(xlabel="α [deg]", ylabel="$C_{m,c/4}$", title="Pitching moment (c/4)")
for x in ax.flat:
    x.grid(alpha=0.3)
    x.legend(fontsize=8)
fig.suptitle("NACA 0012, Re 3×10⁶, Spalart-Allmaras: Fluent vs OpenFOAM, same mesh targets", fontsize=11)
fig.tight_layout()
fig.savefig(FIG / "polars_fluent_vs_openfoam.png", dpi=160)

# Figures 1a-1d: the same four panels as separate files
singles = [
    ("cl_alpha.png", a, 0, a, 0, "α [deg]", "$C_L$", "Lift", True),
    ("cd_alpha.png", a, 1, a, 1, "α [deg]", "$C_D$", "Drag", False),
    ("drag_polar.png", None, 1, None, 1, "$C_D$", "$C_L$", "Drag polar", False),
    ("cm_alpha.png", a, 2, a, 2, "α [deg]", "$C_{m,c/4}$", "Pitching moment (c/4)", False),
]
for name, xo, io, xf, jf, xl, yl, title, show_greg in singles:
    fig, x1 = plt.subplots(figsize=(6.5, 4.8))
    if xo is None:  # drag polar: Cl against Cd
        x1.plot(O[:, 1], O[:, 0], "o-", c=cO, label="OpenFOAM 11")
        x1.plot(F[:, 1], F[:, 0], "s--", c=cF, mfc="none", label="Ansys Fluent")
    else:
        x1.plot(xo, O[:, io], "o-", c=cO, label="OpenFOAM 11")
        x1.plot(xf, F[:, jf], "s--", c=cF, mfc="none", label="Ansys Fluent")
    if show_greg:
        x1.plot(greg[:, 0], greg[:, 1], "^", c=cG, ms=5,
                label="Gregory & O'Reilly (Re 2.88e6)")
    x1.set(xlabel=xl, ylabel=yl,
           title=f"{title}: NACA 0012, Re 3×10⁶, SA")
    x1.grid(alpha=0.3)
    x1.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / name, dpi=160)
    plt.close(fig)

# Figure 2: drag gap vs Cl^2
x = np.linspace(0, F[:, 0].max() ** 2 * 1.05, 50)
fig, ax2 = plt.subplots(figsize=(6.5, 4.5))
ax2.axhline(0, c="k", lw=0.8)
ax2.plot(F[:, 0] ** 2, dcd * 1e4, "s", c=cF, label="Fluent − OpenFOAM")
ax2.plot(x, (c0 + c2 * x) * 1e4, "-", c=cG,
         label=f"fit: $\\Delta C_D$ = {c0:+.5f} {c2:+.5f}$\\,C_L^2$")
for k, xx, yy in zip(a, F[:, 0] ** 2, dcd * 1e4):
    ax2.annotate(f"{k}°", (xx, yy), textcoords="offset points", xytext=(5, 4), fontsize=8)
ax2.set(xlabel="$C_L^2$", ylabel="$\\Delta C_D$  [drag counts, 1e-4]",
        title="Drag difference grows with lift squared")
ax2.grid(alpha=0.3)
ax2.legend(fontsize=8)
fig.tight_layout()
fig.savefig(FIG / "drag_gap_vs_cl2.png", dpi=160)

print(f"angles: {list(map(int, a))}")
print(f"lift slope 0-8 deg [1/rad]: Fluent {slope_f:.4f}, OpenFOAM {slope_o:.4f}, "
      f"diff {100*(slope_f-slope_o)/slope_o:+.2f}%")
print(f"drag gap fit: dCd = {c0:+.6f} {c2:+.6f}*Cl^2, max residual {abs(resid).max():.6f}")
for r in rows:
    print(r["aoa_deg"], r["dcl"], r["dcl_pct"], r["dcd"], r["dcd_pct"], r["dcm"])
