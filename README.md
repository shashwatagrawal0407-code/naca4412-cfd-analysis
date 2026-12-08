# NACA 4412 2D CFD in ANSYS Fluent

Lift and drag of the NACA 4412 aerofoil from -4° to 18°, solved in ANSYS Fluent 2026 R1 (Student) with the k-ω SST model at 15 m/s and a 1 m chord (Re = 1.03 million). It includes a three-mesh study, a y+ check, and a comparison with thin aerofoil theory, NeuralFoil (XFOIL-trained) and published wind tunnel data.

The full write-up is in [`report/NACA4412_CFD_Report.pdf`](report/NACA4412_CFD_Report.pdf).

![Lift curve](figures/cl_vs_alpha.png)

## Main results (medium mesh, 34,099 cells)

| α | Cl | Cd | L/D |
|---|---|---|---|
| -4° | -0.008 | 0.0117 | ≈ 0 |
| -2° | 0.208 | 0.0115 | 18 |
| 0° | 0.423 | 0.0119 | 36 |
| 2° | 0.634 | 0.0128 | 49 |
| 4° | 0.838 | 0.0143 | 59 |
| 6° | 1.034 | 0.0163 | 63 |
| 8° | 1.216 | 0.0190 | 64 |
| 10° | 1.378 | 0.0229 | 60 |
| 12° | 1.510 | 0.0286 | 53 |
| 14° | 1.601 | 0.0377 | 42 |
| 16° | 1.628 | 0.0539 | 30 |
| 18° | 1.52 ± 0.05 | 0.086 | 18 |

18° does not settle in a steady run (the flow is unsteady past stall); the value is the mean of the last 500 iterations.

| Check | Result | Reference |
|---|---|---|
| Zero-lift angle | -3.96° | -4.15° thin aerofoil theory, about -4° wind tunnel |
| Lift slope | 0.106 per deg | 0.110 per deg (2π per rad) |
| Highest Cl | 1.63 at 16° | 1.64 at 16° NeuralFoil |
| Cd at 0° | 0.0119 | 0.0119 NeuralFoil tripped at 1 % chord |
| Wall y+ | max 1.0 at 4°, 1.8 at 16° | SST needs about 1 |
| Mesh study | Cl within 0.1 % at 4°, 0.5 % at 14° of a 65k-cell mesh | |

Drag is about twice the smooth-wing wind tunnel value because the run is fully turbulent from the leading edge; it matches a prediction with the same assumption. See Section 4.1 of the report.

## Set-up in brief

- **Geometry:** NACA 4-digit equations, 150 cosine-spaced points per surface, blunt 2.5 mm trailing edge, drawn by `naca4412_cmesh_spaceclaim.py` in SpaceClaim
- **Domain:** C-shape, 20 chords radius, outlet 20 chords behind the trailing edge
- **Mesh:** quad-dominant, 250 biased divisions per surface, 35 inflation layers from a 0.02 mm first cell, 34,099 cells
- **Solver:** pressure-based steady, coupled, second order, residuals to 10⁻⁶
- **Angle sweep:** the angle is a Fluent named expression driving the inlet velocity components, run as 12 Workbench design points; lift and drag are rotated from the x and y force coefficients:
  ```
  Cl = -cx sin α + cy cos α
  Cd =  cx cos α + cy sin α
  ```

## Files

| Path | Contents |
|---|---|
| `naca4412_cmesh_spaceclaim.py` | SpaceClaim script: aerofoil and C-domain |
| `postprocess.py` | builds the tables and plots from the Fluent and Workbench outputs |
| `reference_polar.py` | thin aerofoil theory and NeuralFoil reference polars |
| `results/design_points.csv` | Workbench design point table (angle, mesh settings, cx, cy, cells) |
| `results/cp_data_*.xy`, `yplus_data_*.xy` | Cp and y+ along the aerofoil at 4° and 16° (Fluent exports) |
| `results/c*_history_aoa18.out` | force history at 18° |
| `results/polar_cfd.csv`, `mesh_study.csv`, `postprocess_output.txt` | processed results |
| `figures/` | Fluent contour images, mesh views and generated plots |
| `report/` | report as PDF and Word |

To regenerate the plots:

```
pip install numpy matplotlib neuralfoil aerosandbox
python reference_polar.py
python postprocess.py
```

## Limitations

Fully turbulent (no transition model), steady RANS past stall, wind tunnel data at 3 to 9 million Reynolds number rather than 1 million, 2D section only. The next step would be Transition SST to capture the laminar region and bring low-angle drag down to the smooth-wing values.

## Earlier version

The first version of this project used a 376-node mesh with symmetry walls on the top and bottom of the domain, and gave Cl ≈ 1.1 at -4°. Appendix A of the report lists what was changed.
