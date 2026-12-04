"""
Géométrie de calcul (CFD) du Mirage 50 v3, construite à partir des paramètres de cao/mirage50.py.

On garde tout ce qui guide l'air :
  - fuselage, verrière, carénages d'entrées d'air, aile (MH 46 aminci), dessous plat, dérive ;
  - conduits d'entrée d'air + demi-cônes + fenêtres conduit -> soute (x 300-330) ;
  - soute intérieure (trappe fermée), puits du train avant (ouvert, train sorti ou rentré sans trappe),
    trou d'antenne sur le dos, support moteur percé (4 trous Ø4 + trou central Ø7) ;
  - moteur simplifié : cylindre Ø28 x 28 mm, 3 mm derrière le support (entretoise de la croix moteur).
On enlève ce qui ne change pas l'écoulement à cette échelle : coupes d'élevons (élevons au neutre),
logements de servos, clés, vis, goupilles, aimants, puits du train principal, hélice.

Usage : python3 geom_cfd.py [dossier_sortie]  -> mirage_cfd.stl + aires.json
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cao"))
import cadquery as cq  # noqa: E402
from cadquery import Vector  # noqa: E402
import mirage50 as m  # noqa: E402

MOTOR_D, MOTOR_L, MOTOR_GAP = 28.0, 28.0, 3.0


def build_cfd():
    half = m.SPAN / 2
    fuse = m.fuse_solid()

    # verrière
    cx = 0.5 * sum(m.CANOPY_X)
    cl = 0.5 * (m.CANOPY_X[1] - m.CANOPY_X[0])
    cw = lambda x: m.CANOPY_W * math.sqrt(max(0.0, 1 - ((x - cx) / cl) ** 2))
    chh = lambda x: m.CANOPY_H * math.sqrt(max(0.0, 1 - ((x - cx) / cl) ** 2))
    cxs = np.linspace(m.CANOPY_X[0] + 2, m.CANOPY_X[1] - 2, 15)
    fuse = fuse.fuse(m.loft_sections(cxs, cw, chh, zf=lambda x: m.fuse_h(x) / 2 - m.CANOPY_SINK))

    # carénages d'entrées d'air
    def intake_dim(x, full, end):
        return full if x <= m.INTAKE_FULL_TO else m._taper(x, full, end, m.INTAKE_FULL_TO, m.INTAKE_X[1])

    ixs = list(np.linspace(m.INTAKE_X[0], m.INTAKE_FULL_TO, 4)) + \
        list(np.linspace(m.INTAKE_FULL_TO, m.INTAKE_X[1], 4))[1:]
    for s in (1, -1):
        fuse = fuse.fuse(m.loft_sections(ixs, lambda x: intake_dim(x, m.INTAKE_W, 4),
                                         lambda x: intake_dim(x, m.INTAKE_H, 6),
                                         yc=s * m.INTAKE_Y, zf=lambda x: m.INTAKE_Z, ruled=True))

    wing = cq.Solid.makeLoft([m.airfoil_wire(-half), m.airfoil_wire(0.0), m.airfoil_wire(half)], True)
    body = fuse.fuse(wing).clean().cut(m.box(-100, 1000, -400, 400, -300, m.FLAT_Z))

    # conduits + fenêtres vers la soute
    dxs = np.linspace(m.INTAKE_X[0] - 3, m.DUCT_TO, 5)
    for s in (1, -1):
        duct = m.loft_sections(dxs, lambda x: m.INTAKE_W - 2 * m.INTAKE_LIP,
                               lambda x: m.INTAKE_H - 2 * m.INTAKE_LIP,
                               yc=s * m.INTAKE_Y, zf=lambda x: m.INTAKE_Z, ruled=True)
        y_in, y_out = (m.INTAKE_WALL_Y, 100) if s > 0 else (-100, -m.INTAKE_WALL_Y)
        duct = duct.intersect(m.box(0, 1000, y_in, y_out, m.FLAT_Z + m.INTAKE_LIP, 300))
        body = body.cut(duct)
        body = body.cut(m.box(m.VENT_X[0], m.VENT_X[1], min(s * 15, s * (m.INTAKE_WALL_Y + 1)),
                              max(s * 15, s * (m.INTAKE_WALL_Y + 1)), m.INTAKE_Z - 8, m.INTAKE_Z + 8))

    # soute (trappe fermée) + ouverture arrière vers le support moteur
    bay = m.fuse_solid(m.WALL, m.BAY_START_X, m.FUSE_END_X - 5).cut(
        m.box(-100, 1000, -400, 400, -300, m.FLAT_Z + m.WALL))
    bay = bay.fuse(m.cyl((m.FUSE_END_X - 10, 0, m.TAIL_ZC), m.TAIL_W - 2 * m.WALL, 20, (1, 0, 0)))
    body = body.cut(bay)

    # demi-cônes + voiles
    for s in (1, -1):
        apex = m.INTAKE_X[0] - m.CONE_AHEAD
        cone = cq.Solid.makeCone(0.4, m.CONE_R, m.CONE_L, Vector(apex, s * m.INTAKE_WALL_Y, m.INTAKE_Z),
                                 Vector(1, 0, 0))
        y_in, y_out = (m.INTAKE_WALL_Y, 100) if s > 0 else (-100, -m.INTAKE_WALL_Y)
        cone = cone.intersect(m.box(0, 1000, y_in, y_out))
        tri = [(apex + 2, m.INTAKE_Z + 0.9), (apex + m.CONE_L, m.INTAKE_Z + m.CONE_R),
               (apex + m.CONE_L, m.INTAKE_Z - m.CONE_R), (apex + 2, m.INTAKE_Z - 0.9)]
        web = m.xz_prism(tri, min(s * 20.5, s * m.INTAKE_WALL_Y), max(s * 20.5, s * m.INTAKE_WALL_Y))
        body = body.fuse(cone).fuse(web)

    # dérive (collée, sans mortaise)
    body = body.fuse(m.fin_solid().intersect(m.box(0, 1000, -100, 100, -5, 300)))

    # trou d'antenne
    body = body.cut(m.cyl((m.ANTENNA_X, m.ANTENNA_Y, 0.0), m.ANTENNA_D, 100, (0, 0, 1)))

    # puits du train avant (ouvert vers le bas)
    ng_leg = m.NG_PIVOT_Z - (m.FLAT_Z - m.NOSE_GEAR_H) - m.WHEEL_D / 2
    body = body.cut(m.box(m.NG_X - ng_leg - m.WHEEL_D / 2 - 2, m.NG_X + 3, -m.NG_SLOT / 2, m.NG_SLOT / 2,
                          -300, m.NG_PIVOT_Z + m.WHEEL_D / 2 + 1.5))

    # support moteur percé
    x0 = m.FUSE_END_X
    spig = m.TAIL_W - 2 * m.WALL - 0.5
    mount = m.cyl((x0, 0, m.TAIL_ZC), m.MOUNT_D, m.MOUNT_T, (1, 0, 0))
    mount = mount.fuse(m.cyl((x0 - m.SPIGOT_L, 0, m.TAIL_ZC), spig, m.SPIGOT_L, (1, 0, 0)))
    mount = mount.cut(m.cyl((x0 - m.SPIGOT_L, 0, m.TAIL_ZC), spig - 4, m.SPIGOT_L, (1, 0, 0)))
    for hy, hz in [(11.5, 0), (-11.5, 0), (0, 11.5), (0, -11.5)]:
        mount = mount.cut(m.cyl((x0 - 20, hy, m.TAIL_ZC + hz), 4.0, 40, (1, 0, 0)))
    mount = mount.cut(m.cyl((x0 - 20, 0, m.TAIL_ZC), 7.0, 40, (1, 0, 0)))
    # entretoises de la croix moteur (4 plots Ø6 sur les vis M3) + moteur
    xm = x0 + m.MOUNT_T
    for hy, hz in [(8, 8), (-8, 8), (8, -8), (-8, -8)]:
        mount = mount.fuse(m.cyl((xm - 0.5, hy, m.TAIL_ZC + hz), 6.0, MOTOR_GAP + 1.0, (1, 0, 0)))
    motor = m.cyl((xm + MOTOR_GAP, 0, m.TAIL_ZC), MOTOR_D, MOTOR_L, (1, 0, 0))
    body = body.fuse(mount).fuse(motor).clean()
    return body


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    body = build_cfd()
    print("valide :", body.isValid(), "volume (cm3) :", body.Volume() / 1e3)
    cq.exporters.export(cq.Workplane().add(body), os.path.join(out, "mirage_cfd.stl"),
                        tolerance=0.05, angularTolerance=0.1)
    cq.exporters.export(cq.Workplane().add(body), os.path.join(out, "mirage_cfd.step"))
    print("STL écrit")
