"""
Aile delta complète du Mirage 50 : méthode des tourbillons en fer à cheval (VLM, écrite ici en numpy)
+ portance tourbillonnaire du bord d'attaque (analogie de succion de Polhamus) en option.

Donne, pour chaque vitesse : CL demandé par le poids, incidence et braquage d'élevons d'équilibre,
répartition de portance en envergure (cl local -> zones qui décrochent en premier), traînée induite,
position du foyer.

    python3 aile_vlm.py <dossier_sortie>  -> vlm.json
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cao"))
import mirage50 as m  # noqa: E402

RHO, G, NU = 1.225, 9.81, 1.5e-5
MASS = 0.360
SPEEDS_KMH = [30, 40, 60, 80]
mm = 1e-3
SZ = m.sizing()
S = SZ["area_dm2"] * 1e-2           # m²
MAC = SZ["mac"] * mm
X_CG = SZ["x_cg"] * mm
B = m.SPAN * mm
CM0_PROFIL = 0.013                  # cm0 du MH 46 aminci (reflex), d'après XFoil


def mesh(ns=24, nc=16):
    """Panneaux de la demi-aile droite puis gauche. Espacement en cosinus en envergure."""
    half = B / 2
    yb = half * (1 - np.cos(np.linspace(0, np.pi / 2, ns + 1)))      # resserré au saumon
    panels = []
    for side in (1, -1):
        for j in range(ns):
            ya, yb_ = yb[j], yb[j + 1]
            ym = 0.5 * (ya + yb_)
            xle, c = m.le_x(ym / mm) * mm, m.chord(ym / mm) * mm
            for i in range(nc):
                f0, f1 = i / nc, (i + 1) / nc
                x0, x1 = xle + f0 * c, xle + f1 * c
                xb = x0 + 0.25 * (x1 - x0)            # tourbillon lié au 1/4 du panneau
                xc = x0 + 0.75 * (x1 - x0)            # point de contrôle au 3/4
                ylo, yhi = (ya, yb_) if side > 0 else (-yb_, -ya)
                elev = (xc > m.HINGE_X * mm) and (m.ELEVON_Y[0] * mm <= ym <= m.ELEVON_Y[1] * mm)
                panels.append((xb, ylo, yhi, xc, side * ym, elev, j, side, (x1 - x0)))
    return np.array(panels, dtype=float)


def seg_v(P, A, Bp):
    """Vitesse induite en P par un segment tourbillon A->B de circulation unité (Biot-Savart)."""
    r1 = P - A
    r2 = P - Bp
    r0 = Bp - A
    cr = np.cross(r1, r2)
    cr2 = np.sum(cr ** 2, axis=-1)
    n1 = np.linalg.norm(r1, axis=-1)
    n2 = np.linalg.norm(r2, axis=-1)
    with np.errstate(divide="ignore", invalid="ignore"):
        k = np.sum(r0 * (r1 / n1[..., None] - r2 / n2[..., None]), axis=-1) / (4 * np.pi * cr2)
    k = np.where(cr2 < 1e-14, 0.0, k)
    return cr * k[..., None]


def influence(pn):
    """Matrice des vitesses induites (3 composantes) aux points de contrôle par chaque fer à cheval."""
    far = 50.0
    A = np.stack([pn[:, 0], pn[:, 1], np.zeros(len(pn))], 1)
    Bv = np.stack([pn[:, 0], pn[:, 2], np.zeros(len(pn))], 1)
    Af = A + np.array([far, 0, 0])
    Bf = Bv + np.array([far, 0, 0])
    P = np.stack([pn[:, 3], pn[:, 4], np.zeros(len(pn))], 1)[:, None, :]
    V = seg_v(P, Af[None], A[None]) + seg_v(P, A[None], Bv[None]) + seg_v(P, Bv[None], Bf[None])
    return V


_PN = mesh()
_AIC = influence(_PN)


def solve(alpha_deg, delta_deg=0.0):
    """delta > 0 : bord de fuite des élevons vers le bas (symétrique)."""
    a, d = math.radians(alpha_deg), math.radians(delta_deg)
    pn = _PN
    dd = np.where(pn[:, 5] > 0.5, d, 0.0)
    n = np.stack([np.sin(dd), np.zeros_like(dd), np.cos(dd)], 1)
    Vinf = np.array([math.cos(a), 0, math.sin(a)])
    Amat = np.einsum("ijk,ik->ij", _AIC, n)
    gam = np.linalg.solve(Amat, -(n @ Vinf))
    # forces (Kutta-Joukowski, vitesse amont seule -> linéaire), par unité de rho*V
    l = np.stack([np.zeros(len(pn)), pn[:, 2] - pn[:, 1], np.zeros(len(pn))], 1)
    F = gam[:, None] * np.cross(Vinf[None], l)
    Fz_lift = F @ np.array([-math.sin(a), 0, math.cos(a)])
    q1 = 0.5                                           # q / (rho V²)
    CL = Fz_lift.sum() / (q1 * S)
    My = -np.sum((pn[:, 0] - X_CG) * F[:, 2]) + np.sum(0 * F[:, 0])
    Cm = My / (q1 * S * MAC)
    # traînée induite (plan de Trefftz)
    strips = {}
    for k, p in enumerate(pn):
        key = (int(p[7]), int(p[6]))
        strips.setdefault(key, [p[1], p[2], 0.0])
        strips[key][2] += gam[k]
    st = np.array(list(strips.values()))
    ya, yb, G_ = st[:, 0], st[:, 1], st[:, 2]
    yc = 0.5 * (ya + yb)
    w = np.zeros(len(st))
    for k in range(len(st)):
        w += -G_[k] / (2 * np.pi) * (1 / (yc - ya[k]) - 1 / (yc - yb[k]))
    Di = -0.5 * np.sum(G_ * w * (yb - ya))            # par unité de rho V² ... (rho/2 * V * Gamma * w)
    CDi = Di / (q1 * S) * 2 * 0.5
    # charge locale par bande (demi-aile droite)
    right = st[:, 0] >= 0
    load = []
    for y0, y1, g in st[right]:
        ym = 0.5 * (y0 + y1)
        c = m.chord(ym / mm) * mm
        load.append(dict(y=ym, chord=c, cl=2 * g / c))
    load.sort(key=lambda r: r["y"])
    return dict(CL=CL, Cm=Cm, CDi=CDi, load=load)


DELTA_MAX = 20.0      # débattement des élevons (03_NOTICE : ±20°)


def coefs():
    r0, r1, rd = solve(0.0), solve(1.0), solve(0.0, 1.0)
    cla, cma = r1["CL"] - r0["CL"], r1["Cm"] - r0["Cm"]
    cld, cmd = rd["CL"] - r0["CL"], rd["Cm"] - r0["Cm"]
    return dict(cla=cla, cma=cma, cld=cld, cmd=cmd, x_ac=X_CG - cma / cla * MAC)


_C = None


def trim_at_alpha(a_deg, vortex=0.0, x_cg=X_CG, cm0=CM0_PROFIL):
    """À incidence donnée : braquage d'élevons (° vers le bas, négatif = vers le haut) qui annule Cm au CG,
    et CL équilibré qui en résulte. vortex : fraction de la portance tourbillonnaire de Polhamus."""
    global _C
    if _C is None:
        _C = coefs()
    c = _C
    kp = c["cla"] * 180 / math.pi
    ar = math.radians(a_deg)
    clp = kp * math.sin(ar) * math.cos(ar) ** 2
    clv = vortex * math.pi * math.cos(ar) * math.sin(ar) ** 2
    x_v = (m.ROOT_LE_X + 2 / 3 * m.ROOT_CHORD) * mm         # portance tourbillonnaire : vers les 2/3 de l'emplanture
    cmd = c["cmd"] + c["cld"] * (X_CG - x_cg) / MAC          # moment des élevons ramené au CG choisi
    cm_free = cm0 - (c["x_ac"] - x_cg) / MAC * clp - (x_v - x_cg) / MAC * clv
    d = -cm_free / cmd
    return d, clp + clv + c["cld"] * d, clv


def trim(cl_req, vortex=0.0, x_cg=X_CG):
    """Incidence et braquage tels que CL = cl_req et Cm(CG) = 0 ; None si les élevons n'y suffisent pas."""
    lo, hi = -2.0, 30.0
    if trim_at_alpha(hi, vortex, x_cg)[1] < cl_req:
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        if trim_at_alpha(mid, vortex, x_cg)[1] < cl_req:
            lo = mid
        else:
            hi = mid
    d, cl, clv = trim_at_alpha(lo, vortex, x_cg)
    return lo, d, clv, bool(abs(d) <= DELTA_MAX)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    r0, r1 = solve(0.0), solve(1.0)
    cla, cma = r1["CL"] - r0["CL"], r1["Cm"] - r0["Cm"]
    x_ac = X_CG - cma / cla * MAC
    print(f"S = {S*1e2:.2f} dm²  CMA = {MAC*1e3:.0f} mm  x_CG = {X_CG*1e3:.0f} mm  allongement = {SZ['aspect']:.2f}")
    print(f"CLα = {cla:.4f}/° ({cla*180/math.pi:.2f}/rad)  foyer aile x = {x_ac*1e3:.0f} mm "
          f"(modèle : {SZ['x_np']:.0f})  marge statique au CG visé = {(x_ac-X_CG)/MAC*100:.1f} %")
    rd = solve(0.0, 1.0)
    print(f"élevons, par degré vers le bas : dCL = {rd['CL']-r0['CL']:+.4f}  dCm = {rd['Cm']-r0['Cm']:+.4f}")
    e = r1["CL"] ** 2 / (math.pi * SZ["aspect"] * r1["CDi"])
    print(f"facteur d'Oswald (potentiel) e = {e:.2f}")
    res = dict(S=S, MAC=MAC, x_cg=X_CG, x_ac=x_ac, x_np_modele=SZ["x_np"] * mm, cla_deg=cla, cma_deg=cma,
               cld_deg=rd["CL"] - r0["CL"], cmd_deg=rd["Cm"] - r0["Cm"], e=e, speeds={})
    for vk in SPEEDS_KMH:
        V = vk / 3.6
        q = 0.5 * RHO * V ** 2
        cl_req = MASS * G / (q * S)
        rows = {}
        for name, frac in (("sans_tourbillon", 0.0), ("tourbillon_50pc", 0.5)):
            t = trim(cl_req, frac)
            if t is None:
                rows[name] = dict(alpha=None, delta=None, ok=False)
                continue
            a, d, clv, ok = t
            r = solve(a, d)
            rows[name] = dict(alpha=a, delta=d, ok=ok, CL_vortex=clv, CDi=r["CDi"], load=r["load"])
        res["speeds"][vk] = dict(V=V, q=q, CL=cl_req, Re_mac=V * MAC / NU, **rows)
        a0, a5 = rows["sans_tourbillon"], rows["tourbillon_50pc"]
        if a0.get("alpha") is None:
            print(f"{vk:3d} km/h  CL={cl_req:.3f}  non équilibrable avec les élevons")
            continue
        clmax = max(l["cl"] for l in a0["load"])
        ymax = max(a0["load"], key=lambda l: l["cl"])["y"]
        a5s = f"{a5['alpha']:5.2f}°" if a5.get("alpha") is not None else "  -  "
        print(f"{vk:3d} km/h  q={q:6.1f} Pa  CL={cl_req:.3f}  α={a0['alpha']:5.2f}° (avec tourb. {a5s})  "
              f"élevons {a0['delta']:+.1f}°{'' if a0['ok'] else ' (HORS DÉBATTEMENT)'}  CDi={a0['CDi']:.4f}  "
              f"cl local max={clmax:.2f} à y={ymax*1e3:.0f} mm")
    # courbe d'équilibre : CL équilibré et vitesse en fonction de l'incidence, pour deux centrages
    curves = {}
    for label, xcg in (("CG_398", X_CG), ("CG_marge12", x_ac - 0.12 * MAC)):
        pts = []
        for a in np.arange(0, 25.01, 1.0):
            for frac in (0.0, 0.5):
                d, cl, _ = trim_at_alpha(a, frac, xcg)
                if frac == 0.0:
                    p0 = (a, d, cl)
                else:
                    p5 = (d, cl)
            vs = lambda cl: math.sqrt(2 * MASS * G / (RHO * S * cl)) * 3.6 if cl > 0.02 else None
            pts.append(dict(alpha=a, delta=p0[1], CL=p0[2], V_kmh=vs(p0[2]), delta_v=p5[0], CL_v=p5[1],
                            V_kmh_v=vs(p5[1]), dans_debattement=bool(abs(p0[1]) <= DELTA_MAX)))
        curves[label] = dict(x_cg=xcg, pts=pts)
        p10 = next(p for p in pts if p["alpha"] == 10.0)
        print(f"{label} (x_CG={xcg*1e3:.0f} mm) : à 10° d'assiette, élevons {p10['delta']:+.1f}°, CL={p10['CL']:.2f} "
              f"-> {p10['V_kmh']:.0f} km/h ({p10['V_kmh_v']:.0f} km/h avec 50 % de tourbillon)")
    res["equilibre"] = curves
    json.dump(res, open(os.path.join(out, "vlm.json"), "w"), indent=1)
