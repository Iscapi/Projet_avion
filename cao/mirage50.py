"""
Mirage 50 (v3) — avion RC style Mirage 2000, 50 cm d'envergure, imprimé en 3D
==============================================================================
Modèle paramétrique CadQuery.
Propulsion : moteur brushless 2204-2206 (~2300 KV, fixation M3 16x16) en propulsif au
bout du fuselage, hélice 5" propulsive, ESC 20 A, LiPo 3S 850 mAh. Commandes : 2 élevons
(servos 5 g), ESP32-C3 SuperMini + nRF24L01. Lancement à la main, atterrissage sur le ventre.

Nouveautés v2 : nez pointu (ogive de Von Kármán), dessous plat, demi-cônes d'entrée d'air
plaqués sur une paroi intérieure, ailes démontables (2 tronçons par côté) avec clés carbone
et languette vissée, tronçons alignés par goupilles, dérive démontable.

Repère : x vers l'arrière (0 = pointe du nez), y vers la droite, z vers le haut. mm.

Usage :
    python3 mirage50.py           -> exporte tout dans ./export
    python3 mirage50.py --info    -> affiche le dimensionnement seulement

Sorties :
    export/modifiable/  STEP par pièce NON découpée (à modifier dans SolidWorks/Fusion)
    export/impression/  STL découpés pour un plateau de 256 x 256 mm (à imprimer)
"""
import math
import os
import sys
import numpy as np
import cadquery as cq
from cadquery import Vector

# ----------------------------------------------------------------------------
# PARAMÈTRES
# ----------------------------------------------------------------------------
# Aile delta
SPAN = 500.0
ROOT_LE_X = 214.0          # bord d'attaque à l'emplanture (axe de l'avion)
ROOT_CHORD = 443.0
TIP_CHORD = 43.0           # bord de fuite droit -> flèche BA 58° comme le Mirage
WING_Z = -10.0             # aile médiane-basse
THICK_SCALE = 0.65         # MH 46 aminci à ~7,4 % d'épaisseur
TE_MIN = 0.8               # épaisseur mini du bord de fuite pour l'impression

# Dessous plat (fuselage, entrées d'air et emplanture d'aile)
FLAT_Z = -18.0

# Élevons (sur les ailes démontables uniquement)
HINGE_X = 621.0
ELEVON_Y = (45.0, 236.0)
HINGE_GAP = 0.5
HINGE_V_DEG = 20.0

# Fuselage
FUSE_END_X = 671.0
NOSE_L = 175.0             # longueur de l'ogive (Von Kármán = nez pointu)
NOSE_W, NOSE_H = 43.0, 44.0
BODY_W, BODY_H = 46.0, 50.0
TAIL_W, TAIL_H = 30.0, 30.0
TAIL_ZC = FLAT_Z + TAIL_H / 2   # l'arrière descend pour garder le dessous plat
BODY_X = (214.0, 514.0)    # zone à section constante
WALL = 3.0                 # épaisseur de paroi autour de la soute
BAY_START_X = 55.0

# Verrière
CANOPY_X = (110.0, 229.0)
CANOPY_W, CANOPY_H = 27.0, 26.0
CANOPY_SINK = 6.0

# Entrées d'air : demi-cônes plaqués sur la paroi intérieure (plan y = ±INTAKE_WALL_Y)
INTAKE_X = (200.0, 457.0)
INTAKE_FULL_TO = 343.0
INTAKE_Y, INTAKE_Z = 26.0, -4.0
INTAKE_W, INTAKE_H = 26.0, 31.0
INTAKE_LIP = 1.6           # épaisseur de la lèvre
INTAKE_WALL_Y = 22.5       # paroi intérieure du conduit (côté fuselage)
DUCT_TO = 336.0            # fin du conduit ; il débouche dans la soute (refroidissement ESC)
VENT_X = (300.0, 330.0)
CONE_R, CONE_L, CONE_AHEAD = 7.0, 27.0, 13.0

# Dérive démontable (tenon + goupille transversale M3)
FIN_ROOT_X = (457.0, 636.0)
FIN_TIP_X = (586.0, 629.0)
FIN_Z0, FIN_TIP_Z = 0.0, 125.0
FIN_T = 0.07
FIN_CUT_Z = 10.0           # bas du tenon
FIN_CLEAR = 0.2
FIN_PIN_X, FIN_PIN_Z, FIN_PIN_D = 530.0, 15.0, 3.3

# Trappe batterie aimantée (inclut la verrière ; le pare-brise reste fixe)
HATCH_X = (143.0, 285.0)
HATCH_HALF_Y = 21.5
HATCH_Z = 12.0
RAIL_Y = 16.5              # rails intérieurs qui portent la trappe (passage batterie 33 mm)
MAGNET_D, MAGNET_H, MAGNET_Y = 3.2, 2.2, 19.0     # aimants 3x2 mm

# Jonction aile démontable / fuselage (plan y = ±JOINT_Y)
JOINT_Y = 42.0
CLE_D = 3.2                # clés en jonc carbone Ø3
FRONT_CLE_X, FRONT_CLE_IN, FRONT_CLE_OUT = 380.0, 24.0, 62.0
TONGUE_X, TONGUE_W, TONGUE_L, TONGUE_T = 465.0, 20.0, 18.0, 4.0   # languette
TONGUE_CLEAR = 0.2
SCREW_Y = 33.0             # vis M3 verticale à travers languette (écrou en haut)
SCREW_D, NUT_AF, NUT_H, HEAD_D, HEAD_H = 3.3, 5.7, 2.6, 6.2, 2.0
PLUG_X, PLUG_DY, PLUG_H = (505.0, 517.0), 12.0, 7.0   # logement des prises servo

# Longeron (continu, sert aussi de clé), servos, fils
SPAR_X, SPAR_HALF = 571.0, 207.0
SPAR_Z_Y = 107.0           # envergure où l'axe du jonc est centré dans l'épaisseur
# Servo d'élevon couché sur le flanc, axe de sortie selon y vers le saumon.
# Logement à la taille SG90 (22,8 x 12,2 x 22,7 mm) ; un ES9051 s'y monte avec une cale imprimée.
SERVO_Y = 110.0                                  # bout de la gaine de fils
SERVO_X, SERVO_BODY_Y = (499.7, 523.3), (92.6, 116.4)
SERVO_TAB_X, SERVO_TAB_Y = (494.6, 528.4), (107.6, 111.6)   # pattes de fixation
SERVO_ARM_X, SERVO_ARM_Y = (506.0, 526.0), (116.0, 125.0)   # débattement du palonnier
SERVO_H = 12.6                                   # hauteur utile, depuis l'intrados
WIRE_X, WIRE_D, WIRE_Z_Y = 511.0, 5.0, 43.0

# Goupilles d'alignement entre tronçons (Ø3, 2 x 10 mm)
PIN_D, PIN_DEPTH, BOSS_D = 3.2, 10.0, 8.0
FUSE_CUTS = (172.0, 425.0)   # 1re jonction devant la batterie
FUSE_PINS = ([(14.0, -11.0), (-14.0, -11.0), (15.0, 4.0), (-15.0, 4.0)],   # (y, z) au 1er plan
             [(15.0, -11.0), (-15.0, -11.0), (0.0, 19.5)])                  # (y, z) au 2e plan
WING_CUT_X = 450.0
WING_PIN_Y = (60.0, 115.0)

# Antenne, Pitot, repères de centrage
ANTENNA_X, ANTENNA_Y, ANTENNA_D = 400.0, 7.0, 6.5
PITOT_D, PITOT_L = 0.0, 25.0   # mettre 2.1 pour percer un tube de Pitot Ø2 dans la pointe
CG_MARK_Y = 35.0                # repères sous l'emplanture (visibles ailes démontées)

# Train tricycle rentrant (servo 5 g par jambe, jambes en corde à piano Ø1,5)
WHEEL_D, WHEEL_W = 20.0, 8.0
PIVOT_D = 1.7                   # axe de pivot : corde à piano Ø1,5
NOSE_GEAR_H = 49.0              # ventre -> sol au train avant
MAIN_GEAR_H = 45.0              # ventre -> sol au train principal
NG_X, NG_PIVOT_Z = 150.0, -6.0  # train avant : pivot (axe selon y), se replie vers l'avant
NG_BLOCK_Y, NG_SLOT = (6.8, 12.0), 13.0   # rainure élargie : la jambe contourne la roue
MG_X, MG_Y = 435.0, 48.0        # trains principaux : pivot (axe selon x), se replient vers le saumon
# Servo de train ES9052MD (19,9 x 8,3 x 25,5 mm), axe vers l'arrière, longueur selon y
MGS_X, MGS_Y = (393.5, 418.4), 68.0              # corps ; y = axe de sortie
MGS_BODY_Y, MGS_Z = (63.0, 83.5), (-300.0, -5.5)
MGS_TAB_X, MGS_TAB_Y = (410.0, 413.4), (59.4, 87.1)
MGS_LINK_X, MGS_LINK_Y, MGS_LINK_Z = (418.0, 426.5), (42.0, 74.0), 0.8   # palonnier, tringle, levier
NGS_BOX = (((155.3, 164.3), (-15.2, 0.0), (-7.0, 14.2)),    # servo de train avant (dégagements)
           ((155.3, 166.0), (0.0, 17.5), (-7.0, 14.2)))    # côté palonnier et tringle
MG_WELL_IN = 3.0                # puits de roue prolongé vers l'emplanture : la roue entre en biais
MG_PLUG_X = (400.0, 412.0)

# ----------------------------------------------------------------------------
# VARIANTE « dessus » (MIRAGE_VARIANTE=dessus python3 mirage50.py) :
#  - servos d'élevons logés et commandés par l'extrados (dessous lisse) ;
#  - jambes de train imprimées en C (PETG), paliers rapportés en PETG.
# ----------------------------------------------------------------------------
DESSUS = os.environ.get("MIRAGE_VARIANTE", "") == "dessus"
SERVO_TOP_Z = -12.7             # fond du logement de servo, ouvert vers le haut
if DESSUS:
    PIVOT_D = 2.2
    NG_SLOT = 13.6
    WING_CUT_X = 482.0          # jonction reculée : le puits de roue passe à x 446-470
MGR_X, MGR_WHEEL_X = (426.6, 456.0), 458.0    # platine de train, essieu (bras tiré)
MGR_Y, MGR_Z = (42.0, 53.7, 57.4), (0.8, -9.0)

# Support moteur (moteur 22xx : 4 trous M3 en carré 16x16)
MOUNT_D, MOUNT_T, SPIGOT_L = 32.0, 4.0, 8.0
MOUNT_SQUARE = 16.0

STATIC_MARGIN = 0.12

# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------
# PROFIL MH 46 (M. Hepperle) — % de corde
# ----------------------------------------------------------------------------
MH46 = np.array([
    [100.000, 0.000], [99.671, -0.029], [98.666, -0.098], [96.976, -0.156],
    [94.635, -0.164], [91.678, -0.099], [88.145, 0.063], [84.082, 0.360],
    [79.575, 0.843], [74.757, 1.524], [69.745, 2.365], [64.641, 3.321],
    [59.546, 4.337], [54.556, 5.317], [49.689, 6.134], [44.895, 6.741],
    [40.164, 7.163], [35.531, 7.415], [31.030, 7.510], [26.705, 7.457],
    [22.593, 7.266], [18.737, 6.945], [15.170, 6.501], [11.926, 5.946],
    [9.033, 5.288], [6.513, 4.542], [4.386, 3.724], [2.663, 2.856],
    [1.356, 1.963], [0.464, 1.080], [0.000, 0.268], [0.066, -0.402],
    [0.717, -0.998], [1.899, -1.594], [3.574, -2.156], [5.719, -2.669],
    [8.304, -3.111], [11.311, -3.459], [14.732, -3.703], [18.544, -3.849],
    [22.716, -3.903], [27.211, -3.878], [31.980, -3.781], [36.974, -3.624],
    [42.139, -3.417], [47.419, -3.173], [52.751, -2.904], [58.070, -2.620],
    [63.313, -2.332], [68.416, -2.045], [73.314, -1.766], [77.948, -1.497],
    [82.262, -1.241], [86.205, -1.004], [89.727, -0.790], [92.782, -0.599],
    [95.331, -0.432], [97.341, -0.284], [98.793, -0.148], [99.689, -0.041],
    [100.000, 0.000],
])
_I_LE = 30
UPPER = MH46[:_I_LE + 1][::-1]
LOWER = MH46[_I_LE:]


def z_up(r):
    return THICK_SCALE * np.interp(r * 100, UPPER[:, 0], UPPER[:, 1]) / 100


def z_lo(r):
    return THICK_SCALE * np.interp(r * 100, LOWER[:, 0], LOWER[:, 1]) / 100


def le_x(y):
    return ROOT_LE_X + (ROOT_CHORD - TIP_CHORD) * abs(y) / (SPAN / 2)


def chord(y):
    return ROOT_CHORD - (ROOT_CHORD - TIP_CHORD) * abs(y) / (SPAN / 2)


def wing_z(x, y, upper=True):
    c, r = chord(y), (x - le_x(y)) / chord(y)
    return WING_Z + (z_up(r) if upper else z_lo(r)) * c




# ----------------------------------------------------------------------------
# Profils du fuselage
# ----------------------------------------------------------------------------
def _von_karman(x, v_end):
    """Ogive de Von Kármán (nez pointu des radômes)."""
    th = math.acos(max(-1.0, min(1.0, 1 - 2 * x / NOSE_L)))
    return v_end * math.sqrt(max(0.0, th - math.sin(2 * th) / 2) / math.pi)


def _taper(x, a, b, x0, x1):
    return a + (b - a) * (x - x0) / (x1 - x0)


def fuse_w(x):
    if x <= NOSE_L:
        return max(_von_karman(x, NOSE_H), 2.0)
    if x <= BODY_X[0]:
        return _taper(x, NOSE_H, BODY_W, NOSE_L, BODY_X[0])
    if x <= BODY_X[1]:
        return BODY_W
    return _taper(x, BODY_W, TAIL_W, BODY_X[1], FUSE_END_X)


def fuse_h(x):
    if x <= NOSE_L:
        return max(_von_karman(x, NOSE_H), 2.0)
    if x <= BODY_X[0]:
        return _taper(x, NOSE_H, BODY_H, NOSE_L, BODY_X[0])
    if x <= BODY_X[1]:
        return BODY_H
    return _taper(x, BODY_H, TAIL_H, BODY_X[1], FUSE_END_X)


def fuse_zc(x):
    """Axe du fuselage : horizontal, puis descend à l'arrière pour garder le dessous plat."""
    return 0.0 if x <= BODY_X[1] else _taper(x, 0.0, TAIL_ZC, BODY_X[1], FUSE_END_X)


NOSE_XS = [NOSE_L * f for f in (0.004, 0.015, 0.04, 0.08, 0.14, 0.22, 0.32, 0.45, 0.6, 0.8, 1.0)]
NOSE_XS += [(NOSE_L + BODY_X[0]) / 2, BODY_X[0]]


def nose_r(x):
    return _von_karman(x, NOSE_H) / 2


def fuse_solid(off=0.0, x_start=0.0, x_end=FUSE_END_X):
    """Fuselage (ou soute si off>0).
    Radôme : révolution d'un profil de Von Kármán continu (pointe nette, sans ondulation),
    puis transition rond -> ellipse, puis corps réglé."""
    wf = lambda x: fuse_w(x) - 2 * off
    hf = lambda x: fuse_h(x) - 2 * off
    x0 = x_start
    xs = np.linspace(x0, NOSE_L, 60)
    pts = [Vector(x, 0, max(nose_r(x) - off, 0.0)) for x in xs]
    a, b = Vector(NOSE_L, 0, 0), Vector(x0, 0, 0)
    if pts[0].z > 1e-6:
        prof = [cq.Edge.makeLine(b, pts[0]), cq.Edge.makeSpline(pts)]
    else:
        prof = [cq.Edge.makeSpline(pts)]
    prof += [cq.Edge.makeLine(pts[-1], a), cq.Edge.makeLine(a, b)]
    face = cq.Face.makeFromWires(cq.Wire.assembleEdges(prof))
    nose = cq.Solid.revolve(face, 360, Vector(0, 0, 0), Vector(1, 0, 0))
    r_end = nose_r(NOSE_L) - off
    trans = cq.Solid.makeLoft([ellipse_wire(NOSE_L, 2 * r_end, 2 * r_end),
                               ellipse_wire(BODY_X[0], wf(BODY_X[0]), hf(BODY_X[0]))], True)
    body = loft_sections([BODY_X[0], BODY_X[1], x_end], wf, hf, zf=fuse_zc, ruled=True)
    return nose.fuse(trans).fuse(body).clean()


def sizing():
    lam = TIP_CHORD / ROOT_CHORD
    area = SPAN * (ROOT_CHORD + TIP_CHORD) / 2
    mac = 2 / 3 * ROOT_CHORD * (1 + lam + lam ** 2) / (1 + lam)
    y_mac = SPAN / 6 * (1 + 2 * lam) / (1 + lam)
    x_le_mac = le_x(y_mac)
    x_np = x_le_mac + 0.25 * mac
    return dict(area_dm2=area / 1e4, mac=mac, y_mac=y_mac, x_le_mac=x_le_mac, x_np=x_np,
                x_cg=x_np - STATIC_MARGIN * mac, aspect=SPAN ** 2 / area,
                sweep=math.degrees(math.atan((ROOT_CHORD - TIP_CHORD) / (SPAN / 2))))


CG_X = sizing()["x_cg"]


# ----------------------------------------------------------------------------
# Outils géométriques
# ----------------------------------------------------------------------------
def ellipse_wire(x, w, h, yc=0.0, zc=0.0):
    wp = cq.Workplane(cq.Plane(origin=(x, yc, zc), xDir=(0, 1, 0), normal=(1, 0, 0)))
    return wp.ellipse(max(w, 0.6) / 2, max(h, 0.6) / 2).val()


def loft_sections(xs, wf, hf, yc=0.0, zf=lambda x: 0.0, ruled=False):
    return cq.Solid.makeLoft([ellipse_wire(x, wf(x), hf(x), yc, zf(x)) for x in xs], ruled)


def box(x0, x1, y0, y1, z0=-300.0, z1=300.0):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))


def cyl(p, d, length, direction):
    return cq.Solid.makeCylinder(d / 2, length, Vector(*p), Vector(*direction))


def mirror_y(s):
    return s.mirror("XZ")


def airfoil_wire(y):
    c, x0 = chord(y), le_x(y)
    tmin = TE_MIN / c
    pts = []
    for i, (xp, zp) in enumerate(MH46):
        r = xp / 100
        d = max(0.0, tmin - (z_up(r) - z_lo(r))) / 2
        zz = THICK_SCALE * zp / 100 + (d if i <= _I_LE else -d)
        pts.append(Vector(x0 + r * c, y, WING_Z + zz * c))
    return cq.Wire.assembleEdges([cq.Edge.makeSpline(pts), cq.Edge.makeLine(pts[-1], pts[0])])


def sym_section(x_le, c, z, t, y0=0.0):
    """Section symétrique (NACA 00xx) dans le plan horizontal z, pour la dérive."""
    n = 24
    up, lo = [], []
    for i in range(n + 1):
        r = (1 - math.cos(math.pi * i / n)) / 2
        th = max(t / 0.2 * (0.2969 * math.sqrt(r) - 0.1260 * r - 0.3516 * r ** 2
                            + 0.2843 * r ** 3 - 0.1036 * r ** 4) * c, 0.4)
        up.append(Vector(x_le + r * c, y0 + th, z))
        lo.append(Vector(x_le + r * c, y0 - th, z))
    e1 = cq.Edge.makeSpline(up)
    e2 = cq.Edge.makeSpline(lo[::-1])
    e3 = cq.Edge.makeLine(lo[0], up[0])
    e4 = cq.Edge.makeLine(up[-1], lo[-1])
    return cq.Wire.assembleEdges([e1, e4, e2, e3])


def fin_solid(extra_t=0.0):
    c0 = FIN_ROOT_X[1] - FIN_ROOT_X[0]
    c1 = FIN_TIP_X[1] - FIN_TIP_X[0]
    w0 = sym_section(FIN_ROOT_X[0], c0, FIN_Z0, FIN_T + extra_t / c0 * 2)
    w1 = sym_section(FIN_TIP_X[0], c1, FIN_TIP_Z, FIN_T + extra_t / c1 * 2)
    return cq.Solid.makeLoft([w0, w1], True)



def xz_prism(pts_xz, y0, y1):
    """Prisme : polygone dans le plan x-z extrudé de y0 à y1."""
    w0 = cq.Wire.makePolygon([Vector(x, y0, z) for x, z in pts_xz], close=True)
    w1 = cq.Wire.makePolygon([Vector(x, y1, z) for x, z in pts_xz], close=True)
    return cq.Solid.makeLoft([w0, w1], True)


def hex_prism_z(x, y, af, z0, z1):
    r = af / math.sqrt(3)
    pts = [(x + r * math.cos(math.pi / 3 * k), y + r * math.sin(math.pi / 3 * k)) for k in range(6)]
    wire = cq.Wire.makePolygon([Vector(px, py, z0) for px, py in pts], close=True)
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire), Vector(0, 0, z1 - z0))


def wing_mid_z(x, y):
    return (wing_z(x, y, True) + max(wing_z(x, y, False), FLAT_Z)) / 2


def both_sides(fn):
    """Applique fn(s) pour s = +1 (droite) et -1 (gauche) et réunit le résultat."""
    a, b = fn(1), fn(-1)
    return a.fuse(b)


# ----------------------------------------------------------------------------
# CONSTRUCTION
# ----------------------------------------------------------------------------
def build():
    half = SPAN / 2
    fuse = fuse_solid()

    # verrière
    cx = 0.5 * sum(CANOPY_X)
    cl = 0.5 * (CANOPY_X[1] - CANOPY_X[0])
    cw = lambda x: CANOPY_W * math.sqrt(max(0.0, 1 - ((x - cx) / cl) ** 2))
    chh = lambda x: CANOPY_H * math.sqrt(max(0.0, 1 - ((x - cx) / cl) ** 2))
    cxs = np.linspace(CANOPY_X[0] + 2, CANOPY_X[1] - 2, 15)
    fuse = fuse.fuse(loft_sections(cxs, cw, chh, zf=lambda x: fuse_h(x) / 2 - CANOPY_SINK))

    # carénages d'entrées d'air
    def intake_dim(x, full, end):
        return full if x <= INTAKE_FULL_TO else _taper(x, full, end, INTAKE_FULL_TO, INTAKE_X[1])

    ixs = list(np.linspace(INTAKE_X[0], INTAKE_FULL_TO, 4)) + list(np.linspace(INTAKE_FULL_TO, INTAKE_X[1], 4))[1:]
    for s in (1, -1):
        fuse = fuse.fuse(loft_sections(ixs, lambda x: intake_dim(x, INTAKE_W, 4),
                                       lambda x: intake_dim(x, INTAKE_H, 6),
                                       yc=s * INTAKE_Y, zf=lambda x: INTAKE_Z, ruled=True))

    # aile + dessous plat
    wing = cq.Solid.makeLoft([airfoil_wire(-half), airfoil_wire(0.0), airfoil_wire(half)], True)
    body = fuse.fuse(wing).clean().cut(box(-100, 1000, -400, 400, -300, FLAT_Z))

    # élevons (charnière adhésive sur l'extrados, coupe en V dessous)
    t = math.tan(math.radians(HINGE_V_DEG))
    hz = lambda y: wing_z(HINGE_X, y, True)

    def region(gap, y0, y1):
        xh = HINGE_X + gap
        sg = 1 if gap > 0 else -1

        def wire(y):
            pts = [(xh, 100.0), (FUSE_END_X + 200, 100.0), (FUSE_END_X + 200, -100.0),
                   (xh + sg * t * (hz(y) + 100.0), -100.0), (xh, hz(y))]
            return cq.Wire.makePolygon([Vector(px, y, pz) for px, pz in pts], close=True)
        return cq.Solid.makeLoft([wire(y0), wire(y1)], True)

    elev_keep = region(+HINGE_GAP, *ELEVON_Y)
    elev_cut = region(-HINGE_GAP, ELEVON_Y[0] - 1, ELEVON_Y[1] + 1)
    elevon_r = body.intersect(elev_keep)
    body = body.cut(elev_cut).cut(mirror_y(elev_cut))

    # conduits d'entrée d'air : paroi intérieure plane, débouchent dans la soute
    dxs = np.linspace(INTAKE_X[0] - 3, DUCT_TO, 5)
    for s in (1, -1):
        duct = loft_sections(dxs, lambda x: INTAKE_W - 2 * INTAKE_LIP, lambda x: INTAKE_H - 2 * INTAKE_LIP,
                             yc=s * INTAKE_Y, zf=lambda x: INTAKE_Z, ruled=True)
        y_in, y_out = (INTAKE_WALL_Y, 100) if s > 0 else (-100, -INTAKE_WALL_Y)
        duct = duct.intersect(box(0, 1000, y_in, y_out, FLAT_Z + INTAKE_LIP, 300))
        body = body.cut(duct)
        # fenêtre conduit -> soute (refroidissement de l'ESC)
        body = body.cut(box(VENT_X[0], VENT_X[1], min(s * 15, s * (INTAKE_WALL_Y + 1)),
                            max(s * 15, s * (INTAKE_WALL_Y + 1)), INTAKE_Z - 8, INTAKE_Z + 8))

    # soute (décalée de WALL vers l'intérieur, plancher plat) + ouverture arrière
    bay = fuse_solid(WALL, BAY_START_X, FUSE_END_X - 5).cut(box(-100, 1000, -400, 400, -300, FLAT_Z + WALL))
    bay = bay.fuse(cyl((FUSE_END_X - 10, 0, TAIL_ZC), TAIL_W - 2 * WALL, 20, (1, 0, 0)))
    hatch_box = box(HATCH_X[0], HATCH_X[1], -HATCH_HALF_Y, HATCH_HALF_Y, HATCH_Z, 300)
    hatch = body.intersect(hatch_box).cut(bay)
    body = body.cut(hatch_box).cut(bay)

    # demi-cônes (souris) plaqués sur la paroi intérieure + voile de raccord au fuselage
    for s in (1, -1):
        apex = INTAKE_X[0] - CONE_AHEAD
        cone = cq.Solid.makeCone(0.4, CONE_R, CONE_L, Vector(apex, s * INTAKE_WALL_Y, INTAKE_Z), Vector(1, 0, 0))
        y_in, y_out = (INTAKE_WALL_Y, 100) if s > 0 else (-100, -INTAKE_WALL_Y)
        cone = cone.intersect(box(0, 1000, y_in, y_out))
        tri = [(apex + 2, INTAKE_Z + 0.9), (apex + CONE_L, INTAKE_Z + CONE_R),
               (apex + CONE_L, INTAKE_Z - CONE_R), (apex + 2, INTAKE_Z - 0.9)]
        web = xz_prism(tri, min(s * 20.5, s * INTAKE_WALL_Y), max(s * 20.5, s * INTAKE_WALL_Y))
        body = body.fuse(cone).fuse(web)

    # rails de trappe + aimants
    for s in (1, -1):
        rail = box(HATCH_X[0] + 30, HATCH_X[1], min(s * RAIL_Y, s * (BODY_W / 2)),
                   max(s * RAIL_Y, s * (BODY_W / 2)), HATCH_Z - 6, HATCH_Z)
        body = body.fuse(rail.intersect(fuse_solid()))
    for xm in (HATCH_X[0] + 40, HATCH_X[1] - 10):
        for ym in (-MAGNET_Y, MAGNET_Y):
            body = body.cut(cyl((xm, ym, HATCH_Z - MAGNET_H), MAGNET_D, MAGNET_H, (0, 0, 1)))
            hatch = hatch.cut(cyl((xm, ym, HATCH_Z), MAGNET_D, MAGNET_H, (0, 0, 1)))

    # bossages intérieurs pour les goupilles entre tronçons de fuselage
    for xc, pts in zip(FUSE_CUTS, FUSE_PINS):
        for py, pz in pts:
            b = cyl((xc - PIN_DEPTH, py, pz), BOSS_D, 2 * PIN_DEPTH, (1, 0, 0)).intersect(fuse_solid())
            body = body.fuse(b)

    # dérive démontable : tenon dans une mortaise du dos + goupille transversale
    fin = fin_solid().intersect(box(0, 1000, -100, 100, FIN_CUT_Z, 300))
    body = body.cut(fin_solid(FIN_CLEAR).intersect(box(0, 1000, -100, 100, FIN_CUT_Z, 300)))
    fin_pin = cyl((FIN_PIN_X, -40, FIN_PIN_Z), FIN_PIN_D, 80, (0, 1, 0))
    body, fin = body.cut(fin_pin), fin.cut(fin_pin)

    # longeron continu (clé arrière), gaine des fils servos, logements servos
    zs = wing_mid_z(SPAR_X, SPAR_Z_Y)
    body = body.cut(cyl((SPAR_X, -SPAR_HALF, zs), CLE_D, 2 * SPAR_HALF, (0, 1, 0)))
    zw = wing_mid_z(WIRE_X, WIRE_Z_Y)
    body = body.cut(cyl((WIRE_X, -SERVO_Y, zw), WIRE_D, 2 * SERVO_Y, (0, 1, 0)))
    zl = wing_z(sum(SERVO_X) / 2, SERVO_Y, False)
    for s in (1, -1):
        for (xa, xb), ys_ in ((SERVO_X, SERVO_BODY_Y), (SERVO_TAB_X, SERVO_TAB_Y), (SERVO_ARM_X, SERVO_ARM_Y)):
            y0, y1 = sorted((s * ys_[0], s * ys_[1]))
            body = body.cut(box(xa, xb, y0, y1, SERVO_TOP_Z, 300) if DESSUS
                            else box(xa, xb, y0, y1, -300, zl + SERVO_H))

    # sortie d'antenne, perçage tube de Pitot, repères de centrage
    body = body.cut(cyl((ANTENNA_X, ANTENNA_Y, 0.0), ANTENNA_D, 100, (0, 0, 1)))
    if PITOT_D > 0:
        body = body.cut(cyl((-5.0, 0.0, 0.0), PITOT_D, PITOT_L + 5, (1, 0, 0)))
    for ys in (-CG_MARK_Y, CG_MARK_Y):
        zc = max(wing_z(CG_X, ys, False), FLAT_Z)
        body = body.cut(cyl((CG_X, ys, zc - 5), 3.0, 6.0, (0, 0, 1)))

    # ---- train avant : paliers sur le plancher, puits ouvert sous le nez ----
    ng_leg = NG_PIVOT_Z - (FLAT_Z - NOSE_GEAR_H) - WHEEL_D / 2
    for s in () if DESSUS else (1, -1):     # variante : paliers rapportés, collés sur le plancher
        y0, y1 = sorted((s * NG_BLOCK_Y[0], s * NG_BLOCK_Y[1]))
        body = body.fuse(box(NG_X - 5, NG_X + 5, y0, y1, FLAT_Z, NG_PIVOT_Z + 4).intersect(fuse_solid()))
    if not DESSUS:
        body = body.cut(cyl((NG_X, -NG_BLOCK_Y[1] - 1, NG_PIVOT_Z), PIVOT_D, 2 * NG_BLOCK_Y[1] + 2, (0, 1, 0)))
    body = body.cut(box(NG_X - ng_leg - WHEEL_D / 2 - 2, NG_X + 3, -NG_SLOT / 2, NG_SLOT / 2,
                        -300, NG_PIVOT_Z + WHEEL_D / 2 + 1.5))

    if DESSUS:      # écrou de la roue avant, train rentré
        body = body.cut(box(NG_X - ng_leg - 6, NG_X - ng_leg + 6, 0, 10.4, -300, NG_PIVOT_Z + 1))

    # dégagement du servo de train avant : entaille l'avant des bossages de goupilles, pas la paroi
    for (nx0, nx1), (ny0, ny1), (nz0, nz1) in NGS_BOX:
        body = body.cut(box(nx0, nx1, ny0, ny1, nz0, nz1).intersect(bay))

    # ---- trains principaux : pivot dans l'aile, jambe et roue rentrent vers le saumon ----
    mg_z = wing_mid_z(MG_X, MG_Y)
    mg_leg = mg_z - (FLAT_Z - MAIN_GEAR_H) - WHEEL_D / 2
    zg = wing_mid_z(sum(MGS_X) / 2, JOINT_Y)
    for s in (1, -1):
        def cut_y(xa, xb, ya, yb, z1):
            ya, yb = sorted((s * ya, s * yb))
            return box(xa, xb, ya, yb, -300, z1)
        yw = s * (MG_Y + mg_leg)
        if DESSUS:
            body = body.cut(cut_y(*MGR_X, MGR_Y[0], MGR_Y[1], MGR_Z[0]))          # platine : paliers
            body = body.cut(cut_y(*MGR_X, MGR_Y[0], MGR_Y[2], MGR_Z[1]))          # platine : renfort et vis
            body = body.cut(cut_y(435.6, 446.8, MG_Y - 2.6, 72.0, mg_z + 4.9))    # col de la jambe
            body = body.cut(cut_y(427.0, 447.2, 56.5, 90.0, mg_z + 4.9))          # ressort en C
            body = body.cut(cut_y(427.0, 463.2, 68.0, 101.5, mg_z + 6.4))         # bras
            for dy, z1 in ((0.0, 5.0), (MG_WELL_IN, 0.0)):
                body = body.cut(cyl((MGR_WHEEL_X, yw - s * dy, -300), WHEEL_D + 4, 300 + mg_z + z1, (0, 0, 1)))
            body = body.cut(cyl((MGR_WHEEL_X, yw, -300), 8.0, 300 + mg_z + 7.7, (0, 0, 1)))   # bout d'essieu
        else:
            body = body.cut(cyl((MG_X - 9, s * MG_Y, mg_z), PIVOT_D, 18, (1, 0, 0)))          # axe
            y0, y1 = sorted((s * (MG_Y - 2), s * (MG_Y + mg_leg)))
            body = body.cut(box(MG_X - 2, MG_X + 2, y0, y1, -300, mg_z + 1.5))                # rainure de jambe
            # puits : la roue rentrée est couchée, centrée à la hauteur du pivot
            body = body.cut(cyl((MG_X, yw, -300), WHEEL_D + 2, 300 + mg_z + WHEEL_W / 2 + 1, (0, 0, 1)))
            body = body.cut(cyl((MG_X, yw - s * MG_WELL_IN, -300), WHEEL_D + 2, 300 + mg_z, (0, 0, 1)))
        for (xa, xb), ys_, z1 in ((MGS_X, MGS_BODY_Y, MGS_Z[1]), (MGS_TAB_X, MGS_TAB_Y, MGS_Z[1]),
                                  (MGS_LINK_X, MGS_LINK_Y, MGS_LINK_Z)):
            y0, y1 = sorted((s * ys_[0], s * ys_[1]))
            body = body.cut(box(xa, xb, y0, y1, -300, z1))
        y0, y1 = sorted((s * 16.0, s * MGS_Y))
        body = body.cut(box(sum(MGS_X) / 2 - 2.5, sum(MGS_X) / 2 + 2.5, y0, y1, zg - 2.5, zg + 2.5))  # fils

    # ---- séparation fuselage / ailes démontables ----
    fuselage = body.intersect(box(-100, 1000, -JOINT_Y, JOINT_Y))
    wing_r = body.intersect(box(-100, 1000, JOINT_Y, 400))

    # clé avant (jonc Ø3 collé dans l'aile, glisse dans le fuselage)
    zf = wing_mid_z(FRONT_CLE_X, JOINT_Y)
    front = cyl((FRONT_CLE_X, FRONT_CLE_IN, zf), CLE_D, FRONT_CLE_OUT - FRONT_CLE_IN, (0, 1, 0))
    fuselage = fuselage.cut(front).cut(mirror_y(front))
    wing_r = wing_r.cut(front)

    # languette de l'aile + fente du fuselage + vis M3 verticale
    zt = wing_mid_z(TONGUE_X, SCREW_Y)
    tx0, tx1 = TONGUE_X - TONGUE_W / 2, TONGUE_X + TONGUE_W / 2
    tongue = box(tx0, tx1, JOINT_Y - TONGUE_L, JOINT_Y + 2, zt - TONGUE_T / 2, zt + TONGUE_T / 2)
    slot = box(tx0 - TONGUE_CLEAR, tx1 + TONGUE_CLEAR, JOINT_Y - TONGUE_L - TONGUE_CLEAR, JOINT_Y + 1,
               zt - TONGUE_T / 2 - TONGUE_CLEAR, zt + TONGUE_T / 2 + TONGUE_CLEAR)
    wing_r = wing_r.fuse(tongue)
    fuselage = fuselage.cut(slot).cut(mirror_y(slot))
    z_top = wing_z(TONGUE_X, SCREW_Y, True)
    screw = cyl((TONGUE_X, SCREW_Y, FLAT_Z - 1), SCREW_D, 60, (0, 0, 1))
    screw = screw.fuse(hex_prism_z(TONGUE_X, SCREW_Y, NUT_AF, z_top - NUT_H, z_top + 5))
    screw = screw.fuse(cyl((TONGUE_X, SCREW_Y, FLAT_Z - 1), HEAD_D, HEAD_H + 1, (0, 0, 1)))
    fuselage = fuselage.cut(screw).cut(mirror_y(screw))
    wing_r = wing_r.cut(screw)

    # logement des prises servo à la jonction (côté fuselage)
    zp = wing_mid_z(sum(PLUG_X) / 2, JOINT_Y)
    plug = box(PLUG_X[0], PLUG_X[1], JOINT_Y - PLUG_DY, JOINT_Y + 0.5, zp - PLUG_H / 2, zp + PLUG_H / 2)
    fuselage = fuselage.cut(plug).cut(mirror_y(plug))
    zg = wing_mid_z(sum(MGS_X) / 2, JOINT_Y)
    plug = box(MG_PLUG_X[0], MG_PLUG_X[1], JOINT_Y - PLUG_DY, JOINT_Y + 0.5, zg - PLUG_H / 2, zg + PLUG_H / 2)
    fuselage = fuselage.cut(plug).cut(mirror_y(plug))

    # support moteur propulsif (PETG/PLA rempli)
    x0 = FUSE_END_X
    spig = TAIL_W - 2 * WALL - 0.5
    mount = cyl((x0, 0, TAIL_ZC), MOUNT_D, MOUNT_T, (1, 0, 0))
    mount = mount.fuse(cyl((x0 - SPIGOT_L, 0, TAIL_ZC), spig, SPIGOT_L, (1, 0, 0)))
    mount = mount.cut(cyl((x0 - SPIGOT_L, 0, TAIL_ZC), spig - 4, SPIGOT_L, (1, 0, 0)))
    h = MOUNT_SQUARE / 2
    holes = [(h, h), (-h, h), (h, -h), (-h, -h), (11.5, 0), (-11.5, 0), (0, 11.5), (0, -11.5)]
    for i, (hy, hzz) in enumerate(holes):
        mount = mount.cut(cyl((x0 - 20, hy, TAIL_ZC + hzz), 3.3 if i < 4 else 4.0, 40, (1, 0, 0)))
    mount = mount.cut(cyl((x0 - 20, 0, TAIL_ZC), 7.0, 40, (1, 0, 0)))

    return dict(fuselage=fuselage, aile_D=wing_r, aile_G=mirror_y(wing_r), derive=fin, trappe=hatch,
                elevon_D=elevon_r, elevon_G=mirror_y(elevon_r), support_moteur=mount)


def pin_holes_x(xc, pts):
    """Trous de goupilles traversant le plan x = xc."""
    out = None
    for py, pz in pts:
        c = cyl((xc - PIN_DEPTH, py, pz), PIN_D, 2 * PIN_DEPTH, (1, 0, 0))
        out = c if out is None else out.fuse(c)
    return out


def split(parts):
    out = {}
    fus = parts["fuselage"]
    # goupilles : bossages intérieurs + emplanture d'aile au 2e plan de coupe
    p1 = FUSE_PINS[0]
    zs = wing_mid_z(FUSE_CUTS[1], 32.0)
    p2 = FUSE_PINS[1] + [(32.0, zs), (-32.0, zs)]
    fus = fus.cut(pin_holes_x(FUSE_CUTS[0], p1)).cut(pin_holes_x(FUSE_CUTS[1], p2))
    cuts = [-100.0, *FUSE_CUTS, FUSE_END_X + 300]
    for k in range(3):
        out[f"fuselage_{k + 1}"] = fus.intersect(box(cuts[k], cuts[k + 1], -400, 400))

    for side, s in (("D", 1), ("G", -1)):
        w = parts[f"aile_{side}"]
        pts = [(s * y, wing_mid_z(WING_CUT_X, y)) for y in WING_PIN_Y]
        w = w.cut(pin_holes_x(WING_CUT_X, pts))
        out[f"aile_{side}1"] = w.intersect(box(-100, WING_CUT_X, -400, 400))
        out[f"aile_{side}2"] = w.intersect(box(WING_CUT_X, 1000, -400, 400))
    for k in ("elevon_D", "elevon_G", "derive", "trappe", "support_moteur"):
        out[k] = parts[k]
    return out


COLORS = {"fuselage": "lightsteelblue", "aile": "lightsteelblue1", "elevon": "orange",
          "derive": "steelblue", "trappe": "gold", "support": "gray30"}


def color(name):
    return cq.Color(COLORS[name.split("_")[0]])


def export_stl(shape, path):
    cq.exporters.export(cq.Workplane().add(shape), path, tolerance=0.06, angularTolerance=0.15)
    try:  # referme le maillage à la pointe du nez (point singulier) — optionnel : pip install trimesh
        import trimesh
        mesh = trimesh.load(path)
        if not mesh.is_watertight:
            mesh.merge_vertices()
            mesh.update_faces(mesh.nondegenerate_faces())
            mesh.remove_unreferenced_vertices()
            trimesh.repair.fill_holes(mesh)
            mesh.export(path)
    except ImportError:
        pass


if __name__ == "__main__":
    s = sizing()
    print("Surface {area_dm2:.1f} dm² | allongement {aspect:.2f} | flèche BA {sweep:.1f}° | "
          "CMA {mac:.0f} mm | foyer x={x_np:.0f} | CG visé x={x_cg:.0f} (depuis le nez)".format(**s))
    if "--info" in sys.argv:
        sys.exit()
    os.makedirs("export/modifiable", exist_ok=True)
    os.makedirs("export/impression", exist_ok=True)
    parts = build()
    asm = cq.Assembly(name="mirage50")
    for name, shp in parts.items():
        cq.exporters.export(cq.Workplane().add(shp), f"export/modifiable/{name}.step")
        asm.add(shp, name=name, color=color(name))
    asm.export("export/modifiable/mirage50_assemblage.step")
    pieces = split(parts)
    for name, shp in pieces.items():
        export_stl(shp, f"export/impression/{name}.stl")
    print(f"{len(parts)} pièces modifiables, {len(pieces)} pièces à imprimer exportées dans ./export")
