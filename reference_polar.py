"""
Reference data for checking the Fluent results.

1. Thin aerofoil theory for the NACA 4412 camber line
   (zero-lift angle and lift slope).
2. NeuralFoil polars at the same Reynolds number as the CFD
   (Re = 1.03e6), once with free transition and once with the
   boundary layer tripped at 1 % chord on both sides, which is
   the closest match to a fully turbulent RANS run.
   NeuralFoil is a neural-network fit to a very large set of XFOIL
   runs, so it behaves like XFOIL (Sharpe, MIT, 2024).
3. Wind tunnel figures quoted from Abbott and von Doenhoff,
   Theory of Wing Sections (Re = 3 to 9 million), as summarised
   in Marchman, Aerodynamics and Aircraft Performance, Appendix A.

Writes results/reference_polar.csv and results/thin_aerofoil.txt
Needs: numpy, neuralfoil, aerosandbox
"""
import numpy as np

RE = 1.225 * 15 * 1.0 / 1.7894e-5      # same as the Fluent case
M, P = 0.04, 0.40                       # NACA 4412 camber line


# ---------- thin aerofoil theory ----------
def dzdx(x):
    return np.where(x < P,
                    2 * M / P**2 * (P - x),
                    2 * M / (1 - P)**2 * (P - x))


theta = np.linspace(0, np.pi, 20001)
x = 0.5 * (1 - np.cos(theta))
alpha0 = -1 / np.pi * np.trapezoid(dzdx(x) * (np.cos(theta) - 1), theta)
slope = 2 * np.pi * np.pi / 180         # per degree

lines = [
    f"Reynolds number used: {RE:.4g}",
    f"Thin aerofoil theory, zero-lift angle: {np.degrees(alpha0):.2f} deg",
    f"Thin aerofoil theory, lift slope: {slope:.4f} per deg (2 pi per rad)",
    "Wind tunnel (Abbott and von Doenhoff, Re 3-9 million):",
    "  zero-lift angle about -4 deg, lift curve linear to about 14 deg,",
    "  minimum drag 0.006-0.007 smooth, about 0.010 with standard roughness,",
    "  drag bucket centred near Cl = 0.4",
]
open("results/thin_aerofoil.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))

# ---------- NeuralFoil ----------
import aerosandbox as asb
import neuralfoil as nf

af = asb.Airfoil("naca4412")
alpha = np.arange(-4, 18.1, 1.0)
rows = []
for name, xtr in [("free", 1.0), ("tripped", 0.01)]:
    out = nf.get_aero_from_airfoil(af, alpha=alpha, Re=RE, model_size="xxlarge",
                                   xtr_upper=xtr, xtr_lower=xtr)
    for i, a in enumerate(alpha):
        rows.append((name, a, float(out["CL"][i]), float(out["CD"][i]),
                     float(out["analysis_confidence"][i])))

with open("results/reference_polar.csv", "w") as f:
    f.write("case,alpha_deg,cl,cd,confidence\n")
    for r in rows:
        f.write(f"{r[0]},{r[1]:.1f},{r[2]:.4f},{r[3]:.5f},{r[4]:.2f}\n")
print("wrote results/reference_polar.csv")
