"""
Turns the Fluent / Workbench outputs into the tables and plots used in the report.

Inputs (all in results/):
  design_points.csv        Workbench parameter table: aoa, mesh settings, cx, cy, element count
  cx_history_aoa18.out     cx and cy per iteration at 18 deg (the run that never settles)
  cy_history_aoa18.out
  cp_data_aoa4.xy          Cp along the aerofoil at 4 and 16 deg (Fluent XY plot export)
  cp_data_aoa16.xy
  yplus_data_aoa4.xy       wall y+ at 4 and 16 deg
  yplus_data_aoa16.xy
  reference_polar.csv      from reference_polar.py (NeuralFoil free and tripped)

Outputs:
  results/polar_cfd.csv, results/mesh_study.csv, results/postprocess_output.txt
  figures/*.png

Fluent gives force coefficients along fixed x and y. They are rotated into
lift and drag for each angle a:
  Cl = -cx sin(a) + cy cos(a)
  Cd =  cx cos(a) + cy sin(a)
"""
import csv
import re
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
GREY = "#8a8a8a"
plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.color": "#e3e3e3",
                     "grid.linewidth": 0.6, "axes.spines.top": False,
                     "axes.spines.right": False, "lines.linewidth": 2,
                     "legend.frameon": False, "savefig.dpi": 160})

log = []
def out(s=""):
    print(s)
    log.append(s)

def rotate(a_deg, cx, cy):
    a = np.radians(a_deg)
    return -cx * np.sin(a) + cy * np.cos(a), cx * np.cos(a) + cy * np.sin(a)

# ---------------- design points ----------------
rows = []
with open("results/design_points.csv", encoding="utf-8-sig") as f:
    lines = [l for l in f if not l.startswith("#")]
for r in csv.DictReader(lines):
    rows.append(dict(name=r["Name"], aoa=round(float(r["P1"]), 3), size=float(r["P4"]),
                     div=int(float(r["P6"])), layers=int(float(r["P7"])), growth=float(r["P8"]),
                     cx=float(r["P2"]), cy=float(r["P3"]),
                     cells=int(r["P5"]) if r["P5"].strip() else 34099))

medium = sorted([r for r in rows if r["div"] == 250], key=lambda r: r["aoa"])

# 18 deg: average the last 500 iterations instead of taking the last one
def hist(fn):
    return np.array([float(l.split()[1]) for l in open(fn) if l[:1].isdigit()])
cx18, cy18 = hist("results/cx_history_aoa18.out"), hist("results/cy_history_aoa18.out")
cl18, cd18 = rotate(18, cx18, cy18)
last = slice(-500, None)

out("CFD polar, medium mesh (34,099 cells)")
out(f"{'aoa':>5} {'Cl':>8} {'Cd':>8} {'L/D':>6}")
polar = []
for r in medium:
    cl, cd = rotate(r["aoa"], r["cx"], r["cy"])
    note = ""
    if r["aoa"] == 18:
        cl, cd = cl18[last].mean(), cd18[last].mean()
        note = f"  mean of last 500 iterations, Cl range {cl18[last].min():.3f} to {cl18[last].max():.3f}"
    polar.append((r["aoa"], cl, cd))
    out(f"{r['aoa']:5.0f} {cl:8.4f} {cd:8.5f} {cl / cd:6.1f}{note}")
polar = np.array(polar)
np.savetxt("results/polar_cfd.csv", polar, delimiter=",", fmt=["%.0f", "%.4f", "%.5f"],
           header="aoa_deg,cl,cd", comments="")

a, cl, cd = polar.T
fit = np.polyfit(a[(a >= -4) & (a <= 4)], cl[(a >= -4) & (a <= 4)], 1)
out()
out(f"Lift slope (-4 to 4 deg): {fit[0]:.4f} per deg")
out(f"Zero-lift angle: {-fit[1] / fit[0]:.2f} deg")
i = np.argmax(cl)
out(f"Cl max: {cl[i]:.3f} at {a[i]:.0f} deg")
j = np.argmax(cl / cd)
out(f"Best L/D: {(cl / cd)[j]:.1f} at {a[j]:.0f} deg")

# ---------------- mesh study ----------------
out()
out("Mesh study (difference from fine mesh)")
ms = []
for aoa in (4, 14):
    group = sorted([r for r in rows if r["aoa"] == aoa], key=lambda r: r["cells"])
    fine = rotate(aoa, group[-1]["cx"], group[-1]["cy"])
    for r, label in zip(group, ["coarse", "medium", "fine"]):
        c_l, c_d = rotate(aoa, r["cx"], r["cy"])
        ms.append((aoa, label, r["cells"], r["size"], r["div"], r["layers"], r["growth"], c_l, c_d,
                   100 * (c_l - fine[0]) / fine[0], 100 * (c_d - fine[1]) / fine[1]))
        out(f"{aoa:3d} {label:7s} {r['cells']:6d}  Cl {c_l:.4f} ({ms[-1][9]:+.2f} %)  "
            f"Cd {c_d:.5f} ({ms[-1][10]:+.2f} %)")
with open("results/mesh_study.csv", "w") as f:
    f.write("aoa_deg,mesh,cells,element_size_m,divisions,layers,growth,cl,cd,cl_diff_pct,cd_diff_pct\n")
    for m in ms:
        f.write("{},{},{},{},{},{},{},{:.4f},{:.5f},{:.2f},{:.2f}\n".format(*m))

# ---------------- reference data ----------------
ref = {"free": [], "tripped": []}
for r in csv.DictReader(open("results/reference_polar.csv")):
    ref[r["case"]].append((float(r["alpha_deg"]), float(r["cl"]), float(r["cd"])))
ref = {k: np.array(v) for k, v in ref.items()}
thin_a = np.array([-4.15, 10])

out()
out("NeuralFoil comparison at the CFD angles")
for k in ("tripped", "free"):
    out(f"  {k}:")
    for aa, c_l, c_d in polar:
        m = ref[k][ref[k][:, 0] == aa][0]
        out(f"    {aa:3.0f}  Cl {m[1]:.3f} (CFD {c_l:.3f})  Cd {m[2]:.5f} (CFD {c_d:.5f})")

# ---------------- plots ----------------
def save(fig, name):
    fig.tight_layout()
    fig.savefig("figures/" + name)
    plt.close(fig)

# lift curve
fig, ax = plt.subplots(figsize=(6.4, 4.4))
ax.plot(thin_a, 0.1097 * (thin_a + 4.15), color=GREY, ls="--", lw=1.2, label="Thin aerofoil theory")
ax.plot(ref["free"][:, 0], ref["free"][:, 1], color=AQUA, ls=":", label="NeuralFoil, free transition")
ax.plot(ref["tripped"][:, 0], ref["tripped"][:, 1], color=ORANGE, ls="-.", label="NeuralFoil, tripped at 1 % chord")
ax.plot(a, cl, color=BLUE, marker="o", ms=6, label="Fluent k-ω SST (this work)")
ax.axvline(-4, color=YELLOW, lw=1.2)
ax.text(-3.7, 1.55, "Wind tunnel\nzero lift ≈ -4°", fontsize=8, color="#555555")
ax.set_xlabel("Angle of attack (deg)")
ax.set_ylabel("Lift coefficient Cl")
ax.set_title("NACA 4412 lift curve, Re = 1.03 million", loc="left")
ax.legend(loc="lower right", fontsize=8)
save(fig, "cl_vs_alpha.png")

# drag
fig, ax = plt.subplots(figsize=(6.4, 4.4))
ax.axhspan(0.006, 0.007, color=YELLOW, alpha=0.25, lw=0)
ax.axhline(0.010, color=YELLOW, lw=1.2)
ax.text(16.3, 0.0045, "Wind tunnel min. drag, smooth (0.006-0.007)", fontsize=8, color="#555555", ha="right")
ax.text(16.3, 0.0082, "Wind tunnel, standard roughness (≈ 0.010)", fontsize=8, color="#555555", ha="right")
ax.plot(ref["free"][:, 0], ref["free"][:, 2], color=AQUA, ls=":", label="NeuralFoil, free transition")
ax.plot(ref["tripped"][:, 0], ref["tripped"][:, 2], color=ORANGE, ls="-.", label="NeuralFoil, tripped at 1 % chord")
ax.plot(a, cd, color=BLUE, marker="o", ms=6, label="Fluent k-ω SST (this work)")
ax.set_ylim(0, 0.06)
ax.set_xlim(-4.5, 16.5)
ax.set_xlabel("Angle of attack (deg)")
ax.set_ylabel("Drag coefficient Cd")
ax.set_title("Drag (18° left off the scale: Cd ≈ 0.086)", loc="left")
ax.legend(loc="upper left", fontsize=8, bbox_to_anchor=(0, 0.88))
save(fig, "cd_vs_alpha.png")

# L/D
fig, ax = plt.subplots(figsize=(6.4, 4.0))
ax.plot(ref["tripped"][:, 0], ref["tripped"][:, 1] / ref["tripped"][:, 2], color=ORANGE, ls="-.",
        label="NeuralFoil, tripped")
ax.plot(a, cl / cd, color=BLUE, marker="o", ms=6, label="Fluent k-ω SST")
ax.annotate(f"max {(cl / cd)[j]:.0f} at {a[j]:.0f}°", (a[j], (cl / cd)[j]), xytext=(12, 12), textcoords="offset points",
            fontsize=8, arrowprops=dict(arrowstyle="-", color=GREY, lw=0.8))
ax.set_xlabel("Angle of attack (deg)")
ax.set_ylabel("L/D")
ax.set_title("Lift-to-drag ratio", loc="left")
ax.legend(loc="lower center", fontsize=8)
save(fig, "ld_vs_alpha.png")

# mesh study
fig, axs = plt.subplots(1, 2, figsize=(7.6, 3.4))
for ax, aoa in zip(axs, (4, 14)):
    g = [m for m in ms if m[0] == aoa]
    n = [m[2] for m in g]
    ax.plot(n, [m[7] for m in g], color=BLUE, marker="o", ms=7)
    for m in g:
        ax.annotate(f"{m[1]}\n{m[7]:.4f}", (m[2], m[7]), textcoords="offset points",
                    xytext=(0, 8), ha="center", fontsize=8)
    ax.set_xlabel("Cells")
    ax.set_xlim(14000, 71000)
    ax.set_title(f"Cl at {aoa}°", loc="left")
    span = max(m[7] for m in g) - min(m[7] for m in g)
    ax.set_ylim(min(m[7] for m in g) - span - 0.002, max(m[7] for m in g) + span + 0.004)
axs[0].set_ylabel("Lift coefficient Cl")
save(fig, "mesh_study.png")

# Cp and y+ from Fluent XY exports
def read_xy(fn):
    v = [l.split() for l in open(fn) if re.match(r"^\s*-?[\d.]", l)]
    return np.array(v, dtype=float).T

fig, ax = plt.subplots(figsize=(6.4, 4.2))
for fn, col, lab in [("results/cp_data_aoa4.xy", BLUE, "4°"), ("results/cp_data_aoa16.xy", ORANGE, "16°")]:
    x, cp = read_xy(fn)
    ax.plot(x, cp, ls="none", marker="o", ms=2.2, color=col, label=lab)
ax.invert_yaxis()
ax.set_xlabel("x / c")
ax.set_ylabel("Pressure coefficient Cp (negative up)")
ax.set_title("Surface pressure, upper branch is the suction side", loc="left")
ax.legend(fontsize=8, markerscale=3)
save(fig, "cp_distribution.png")

fig, ax = plt.subplots(figsize=(6.4, 3.6))
for fn, col, lab in [("results/yplus_data_aoa4.xy", BLUE, "4°"), ("results/yplus_data_aoa16.xy", ORANGE, "16°")]:
    x, yp = read_xy(fn)
    ax.plot(x, yp, ls="none", marker="o", ms=2.2, color=col, label=f"{lab}, max {yp.max():.2f}")
    out(f"y+ {lab}: max {yp.max():.2f}, mean {yp.mean():.2f}")
ax.axhline(1, color=GREY, ls="--", lw=1)
ax.set_xlabel("x / c")
ax.set_ylabel("Wall y+")
ax.set_title("First-cell y+ on the aerofoil", loc="left")
ax.legend(fontsize=8, markerscale=3)
save(fig, "yplus.png")

# 18 deg history
fig, ax = plt.subplots(figsize=(6.4, 3.4))
ax.plot(np.arange(1, len(cl18) + 1), cl18, color=BLUE, lw=1)
ax.axhline(cl18[last].mean(), color=GREY, ls="--", lw=1)
ax.axvspan(len(cl18) - 500, len(cl18), color=YELLOW, alpha=0.18, lw=0)
ax.set_ylim(1.2, 1.8)
ax.set_xlabel("Iteration")
ax.set_ylabel("Cl")
ax.set_title("18°: Cl never settles (shaded: last 500 iterations averaged)", loc="left")
save(fig, "cl_history_aoa18.png")

open("results/postprocess_output.txt", "w").write("\n".join(log) + "\n")
