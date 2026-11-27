"""
Maquette d'aspect du Mirage 50 (v3) — version réduite, pleine, NON volante
=========================================================================
Réutilise les profils et les cotes de mirage50.py (même dossier) pour fabriquer
une seule pièce pleine : fuselage + verrière + entrées d'air + demi-cônes + aile + dérive,
dessous plat, lignes de charnière des élevons gravées. Pas de soute, pas de logements,
pas de trous : rien de fragile. Le moteur est une petite pièce séparée (à coller).

Épaisseurs mini garanties à l'échelle choisie : bords de fuite, saumons et dérive
gardent au moins EP_MINI mm une fois imprimés.

Usage :
    python3 maquette.py              -> 1:3, 1:4 et 1:5 dans ./export/maquette
    python3 maquette.py 4            -> 1:4 seulement
"""
import math
import os
import sys

import cadquery as cq
from cadquery import Vector

import mirage50 as m

EP_MINI = 1.2        # épaisseur mini imprimée (mm) pour les bords minces
GRAVURE = 0.5        # profondeur / largeur des gravures imprimées (mm)


def fin_section(x_le, c, z, t, floor):
    """Comme mirage50.sym_section, avec une demi-épaisseur mini `floor`."""
    n = 24
    up, lo = [], []
    for i in range(n + 1):
        r = (1 - math.cos(math.pi * i / n)) / 2
        th = max(t / 0.2 * (0.2969 * math.sqrt(r) - 0.1260 * r - 0.3516 * r ** 2
                            + 0.2843 * r ** 3 - 0.1036 * r ** 4) * c, floor)
        up.append(Vector(x_le + r * c, th, z))
        lo.append(Vector(x_le + r * c, -th, z))
    return cq.Wire.assembleEdges([cq.Edge.makeSpline(up), cq.Edge.makeLine(up[-1], lo[-1]),
                                  cq.Edge.makeSpline(lo[::-1]), cq.Edge.makeLine(lo[0], up[0])])


def exterieur(echelle):
    """Forme extérieure pleine, en cotes RÉELLES (mm de l'avion)."""
    k = echelle                       # 4 pour 1:4
    m.TE_MIN = EP_MINI * k            # épaisseur mini de l'aile (bord de fuite + saumon)
    half = m.SPAN / 2

    fuse = m.fuse_solid()
    # verrière
    cx = 0.5 * sum(m.CANOPY_X)
    cl = 0.5 * (m.CANOPY_X[1] - m.CANOPY_X[0])
    f = lambda x: math.sqrt(max(0.0, 1 - ((x - cx) / cl) ** 2))
    cxs = [m.CANOPY_X[0] + 2 + i * (m.CANOPY_X[1] - m.CANOPY_X[0] - 4) / 14 for i in range(15)]
    fuse = fuse.fuse(m.loft_sections(cxs, lambda x: m.CANOPY_W * f(x), lambda x: m.CANOPY_H * f(x),
                                     zf=lambda x: m.fuse_h(x) / 2 - m.CANOPY_SINK))

    # carénages d'entrées d'air (pleins)
    def dim(x, full, end):
        return full if x <= m.INTAKE_FULL_TO else m._taper(x, full, end, m.INTAKE_FULL_TO, m.INTAKE_X[1])
    a, b, c = m.INTAKE_X[0], m.INTAKE_FULL_TO, m.INTAKE_X[1]
    ixs = [a + i * (b - a) / 3 for i in range(4)] + [b + i * (c - b) / 3 for i in range(1, 4)]
    for s in (1, -1):
        fuse = fuse.fuse(m.loft_sections(ixs, lambda x: dim(x, m.INTAKE_W, 4), lambda x: dim(x, m.INTAKE_H, 6),
                                         yc=s * m.INTAKE_Y, zf=lambda x: m.INTAKE_Z, ruled=True))

    wing = cq.Solid.makeLoft([m.airfoil_wire(-half), m.airfoil_wire(0.0), m.airfoil_wire(half)], True)
    body = fuse.fuse(wing).clean()

    # bouche d'entrée d'air : creux peu profond (aspect), plus les demi-cônes
    bouche = max(12.0, 3.0 * k)
    for s in (1, -1):
        duct = m.loft_sections([m.INTAKE_X[0] - 3, m.INTAKE_X[0] + bouche],
                               lambda x: m.INTAKE_W - 2 * m.INTAKE_LIP * max(1.0, k / 3),
                               lambda x: m.INTAKE_H - 2 * m.INTAKE_LIP * max(1.0, k / 3),
                               yc=s * m.INTAKE_Y, zf=lambda x: m.INTAKE_Z, ruled=True)
        y0, y1 = (m.INTAKE_WALL_Y, 100) if s > 0 else (-100, -m.INTAKE_WALL_Y)
        body = body.cut(duct.intersect(m.box(0, 1000, y0, y1, m.FLAT_Z + m.INTAKE_LIP * k / 3, 300)))
        apex = m.INTAKE_X[0] - m.CONE_AHEAD
        cone = cq.Solid.makeCone(0.4, m.CONE_R, m.CONE_L, Vector(apex, s * m.INTAKE_WALL_Y, m.INTAKE_Z),
                                 Vector(1, 0, 0)).intersect(m.box(0, 1000, y0, y1))
        body = body.fuse(cone)

    # dérive (épaisseur mini) fusionnée
    floor = EP_MINI * k / 2
    c0 = m.FIN_ROOT_X[1] - m.FIN_ROOT_X[0]
    c1 = m.FIN_TIP_X[1] - m.FIN_TIP_X[0]
    fin = cq.Solid.makeLoft([fin_section(m.FIN_ROOT_X[0], c0, m.FIN_Z0, m.FIN_T, floor),
                             fin_section(m.FIN_TIP_X[0], c1, m.FIN_TIP_Z, m.FIN_T, floor)], True)
    body = body.fuse(fin)

    # dessous plat
    body = body.cut(m.box(-100, 1000, -400, 400, -300, m.FLAT_Z))

    # gravures : charnière des élevons (extrados) + fentes en bout d'élevon
    g = GRAVURE * k
    for s in (1, -1):
        y0, y1 = sorted((s * m.ELEVON_Y[0], s * m.ELEVON_Y[1]))
        zh = m.wing_z(m.HINGE_X, (m.ELEVON_Y[0] + m.ELEVON_Y[1]) / 2, True)
        body = body.cut(m.box(m.HINGE_X - g / 2, m.HINGE_X + g / 2, y0, y1, zh - g, 300))
        for ye in m.ELEVON_Y:
            body = body.cut(m.box(m.HINGE_X, 1000, s * ye - g / 2, s * ye + g / 2, -300, 300))
    return body.clean()


def moteur():
    """Moteur + cône d'hélice (pièce séparée, se colle au bout du fuselage)."""
    x0, z = m.FUSE_END_X, m.TAIL_ZC
    cloche = m.cyl((x0, 0, z), 28.0, 26.0, (1, 0, 0))
    cone = cq.Solid.makeCone(9.0, 3.0, 14.0, Vector(x0 + 26.0, 0, z), Vector(1, 0, 0))
    return cloche.fuse(cone)


def mise_a_echelle(shape, k):
    return shape.scale(1.0 / k)


def exporter(k, dossier):
    os.makedirs(dossier, exist_ok=True)
    corps = mise_a_echelle(exterieur(k), k)
    mot = mise_a_echelle(moteur(), k)
    noms = {}
    for nom, shp in (("cellule", corps), ("moteur", mot)):
        path = os.path.join(dossier, f"maquette_1-{k}_{nom}.stl")
        m.export_stl(shp, path)
        noms[nom] = path
    bb = corps.BoundingBox()
    print(f"1:{k}  envergure {bb.ylen:.0f} mm, longueur {bb.xlen:.0f} mm (+ moteur {26 / k:.0f} mm), "
          f"hauteur {bb.zlen:.0f} mm, volume {corps.Volume() / 1000:.1f} cm³")
    return noms


if __name__ == "__main__":
    echelles = [int(a) for a in sys.argv[1:]] or [3, 4, 5]
    for k in echelles:
        exporter(k, "export/maquette")
