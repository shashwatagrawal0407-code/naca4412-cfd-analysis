# NACA 4412 aerofoil + C-domain for a 2D Fluent run (SpaceClaim, IronPython)
# Run in SpaceClaim: File > Scripting > Run Script (or the Script editor's Run button)
#
# Aerofoil: chord 1 m, leading edge at (0,0), trailing edge at (1,0)
# Domain:   semicircle of radius 20 m centred on the trailing edge,
#           then a box back to x = 21 m (outlet 20 chords behind the TE)
#
# Edges created:
#   upper surface (TE -> LE), lower surface (LE -> TE), TE base line
#   inlet arc, top line, bottom line, outlet line

import math

CHORD = 1.0
M, P, T = 0.04, 0.40, 0.12      # NACA 4412: 4% camber at 40% chord, 12% thick
N = 150                         # points per surface (cosine spaced)
R = 20.0                        # far-field radius, in chords
XOUT = 21.0                     # outlet x position

def naca4(xc):
    yt = 5*T*(0.2969*math.sqrt(xc) - 0.1260*xc - 0.3516*xc**2
              + 0.2843*xc**3 - 0.1015*xc**4)
    if xc < P:
        yc = M/P**2*(2*P*xc - xc**2)
        dy = 2*M/P**2*(P - xc)
    else:
        yc = M/(1-P)**2*((1-2*P) + 2*P*xc - xc**2)
        dy = 2*M/(1-P)**2*(P - xc)
    th = math.atan(dy)
    xu, yu = xc - yt*math.sin(th), yc + yt*math.cos(th)
    xl, yl = xc + yt*math.sin(th), yc - yt*math.cos(th)
    return xu, yu, xl, yl

xs = [0.5*(1 - math.cos(math.pi*i/N)) for i in range(N+1)]   # 0 .. 1
upper = []
lower = []
for xc in xs:
    xu, yu, xl, yl = naca4(xc)
    upper.append((xu*CHORD, yu*CHORD))
    lower.append((xl*CHORD, yl*CHORD))

upper.reverse()                  # upper goes TE -> LE

ViewHelper.SetSketchPlane(Plane.PlaneXY)

def nurbs(pts):
    arr = [Point2D.Create(x, y) for x, y in pts]
    return SketchNurbs.CreateFrom2DPoints(False, arr)

r1 = nurbs(upper)
r2 = nurbs(lower)
te_up = upper[0]
te_lo = lower[-1]
r3 = SketchLine.Create(Point2D.Create(te_lo[0], te_lo[1]),
                       Point2D.Create(te_up[0], te_up[1]))

# C-domain, arc centred on the trailing edge (1, 0)
c = Point2D.Create(CHORD, 0)
top = Point2D.Create(CHORD, R)
bot = Point2D.Create(CHORD, -R)
r4 = SketchArc.CreateSweepArc(c, top, bot, False)       # anticlockwise, through x = -19
r5 = SketchLine.Create(top, Point2D.Create(XOUT, R))
r6 = SketchLine.Create(Point2D.Create(XOUT, R), Point2D.Create(XOUT, -R))
r7 = SketchLine.Create(Point2D.Create(XOUT, -R), bot)

names = ["upper surface", "lower surface", "TE line", "inlet arc",
         "top line", "outlet line", "bottom line"]
for name, r in zip(names, [r1, r2, r3, r4, r5, r6, r7]):
    print(name + ": " + ("OK" if r.Success else "FAILED"))

print("")
print("TE thickness: %.5f m" % (te_up[1] - te_lo[1]))
print("Now click End Sketch (or switch to 3D mode) to turn this into a surface.")
