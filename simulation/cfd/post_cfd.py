"""
Dépouillement des calculs OpenFOAM du Mirage 50 (demi-avion, plan de symétrie y = 0).

Calcule pour chaque vitesse :
  - efforts (pression + frottement) -> CL, CD, Cm au CG (avion complet) ;
  - débits d'air : entrées d'air, fenêtres conduit -> soute, puits de train avant, support moteur, trou d'antenne,
    débit axial dans la soute ; vitesse de l'air autour de l'ESC ; récupération de pression d'arrêt des entrées ;
  - coupes régulières (vitesse, pression) pour les figures, sauvegardées en .npz.

    python3 post_cfd.py <cas_openfoam> <V_kmh> <alpha_deg> <dossier_sortie>
"""
import json
import math
import os
import sys

import numpy as np
import pyvista as pv

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "cao"))
import mirage50 as M  # noqa: E402

RHO = 1.225
S_REF, L_REF, X_CG = 0.12150, 0.298, 0.398
A_CAPTURE = 315e-6          # aire de captation d'une entrée d'air (m²), mesurée sur la géométrie à x = 200 mm


def load(case):
    open(os.path.join(case, "case.foam"), "a").close()
    r = pv.POpenFOAMReader(os.path.join(case, "case.foam"))
    times = [t for t in r.time_values if t > 0]
    r.set_active_time_value(max(times))
    r.cell_to_point_creation = True
    data = r.read()
    return data["internalMesh"], data["boundary"]["mirage"], max(times)


def forces(internal, wall, U, alpha):
    w = wall.compute_cell_sizes(length=False, volume=False)
    w = w.compute_normals(cell_normals=True, point_normals=False, auto_orient_normals=False,
                          consistent_normals=False, split_vertices=False)
    A = w.cell_data["Area"]
    n = w.cell_data["Normals"]                     # normale sortante du domaine (vers l'intérieur de l'avion)
    cf = w.cell_centers().points
    p = w.cell_data["p"] * RHO                     # pression relative (Pa)
    Fp = (p * A)[:, None] * n                      # force de pression sur l'avion
    # frottement : tau = rho (nu + nut_paroi) * U_tangentielle / y (cellule voisine)
    nut = w.cell_data["nut"]
    probe = cf - n * (0.3 * np.sqrt(A))[:, None]
    ids = internal.find_containing_cell(probe)
    ok = ids >= 0
    cc = internal.cell_centers().points
    Uc = internal.cell_data["U"]
    Fv = np.zeros_like(Fp)
    up = Uc[ids[ok]]
    nn = n[ok]
    ut = up - np.sum(up * nn, 1)[:, None] * nn
    y = np.abs(np.sum((cf[ok] - cc[ids[ok]]) * nn, 1))
    y = np.maximum(y, 1e-5)
    tau = RHO * (1.5e-5 + nut[ok])[:, None] * ut / y[:, None]
    Fv[ok] = tau * A[ok][:, None]
    q = 0.5 * RHO * U ** 2
    a = math.radians(alpha)
    lift = np.array([-math.sin(a), 0, math.cos(a)])
    drag = np.array([math.cos(a), 0, math.sin(a)])
    out = {}
    for name, F in (("pression", Fp), ("frottement", Fv), ("total", Fp + Fv)):
        Ft = 2 * F.sum(0)                          # avion complet (symétrie)
        r = cf - np.array([X_CG, 0, 0])
        M = 2 * np.cross(r, F).sum(0)
        out[name] = dict(CL=float(Ft @ lift / (q * S_REF)), CD=float(Ft @ drag / (q * S_REF)),
                         Cm=float(M[1] / (q * S_REF * L_REF)), L_N=float(Ft @ lift), D_N=float(Ft @ drag))
    out["frottement_sondes_valides"] = float(ok.mean())
    # pression pariétale (pour les cartes de Cp)
    out["_wall"] = dict(c=cf, n=n, A=A, cp=p / q)
    return out


def flux(internal, normal, origin, bounds, comp_sign=1.0, radial=None):
    """Débit volumique (m3/s) à travers la partie d'une coupe plane comprise dans `bounds`
    (et, si radial = (yc, zc, r), dans le disque de rayon r autour de l'axe x passant par (yc, zc))."""
    sl = internal.slice(normal=normal, origin=origin)
    if sl.n_cells == 0:
        return 0.0, 0.0, 0.0
    sl = sl.compute_cell_sizes(length=False, volume=False)
    c = sl.cell_centers().points
    b = bounds
    m = ((c[:, 0] >= b[0]) & (c[:, 0] <= b[1]) & (c[:, 1] >= b[2]) & (c[:, 1] <= b[3])
         & (c[:, 2] >= b[4]) & (c[:, 2] <= b[5]))
    if radial is not None:
        m &= np.hypot(c[:, 1] - radial[0], c[:, 2] - radial[1]) <= radial[2]
    nvec = np.array(normal, float) / np.linalg.norm(normal)
    un = sl.cell_data["U"][m] @ nvec * comp_sign
    A = sl.cell_data["Area"][m]
    return float(np.sum(un * A)), float(np.sum(A)), float(np.sum(np.abs(un) * A))


def mean_in_box(internal, box, field="U"):
    c = internal.cell_centers().points
    m = ((c[:, 0] >= box[0]) & (c[:, 0] <= box[1]) & (c[:, 1] >= box[2]) & (c[:, 1] <= box[3])
         & (c[:, 2] >= box[4]) & (c[:, 2] <= box[5]))
    return m, c[m]


def plane_grid(internal, axis, value, r1, r2, h):
    """Grille régulière sur un plan (axis = 'x', 'y' ou 'z'), échantillonnée dans le maillage."""
    a = np.arange(r1[0], r1[1] + 1e-12, h)
    b = np.arange(r2[0], r2[1] + 1e-12, h)
    A_, B_ = np.meshgrid(a, b)
    if axis == "x":
        pts = np.c_[np.full(A_.size, value), A_.ravel(), B_.ravel()]
    elif axis == "y":
        pts = np.c_[A_.ravel(), np.full(A_.size, value), B_.ravel()]
    else:
        pts = np.c_[A_.ravel(), B_.ravel(), np.full(A_.size, value)]
    cloud = pv.PolyData(pts)
    s = cloud.sample(internal, pass_point_data=False)
    valid = s.point_data["vtkValidPointMask"].astype(bool).reshape(A_.shape)
    U = s.point_data["U"].reshape(A_.shape + (3,))
    p = s.point_data["p"].reshape(A_.shape)
    return dict(a=a, b=b, valid=valid, U=U, p=p)


if __name__ == "__main__":
    case, vkmh, alpha, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    os.makedirs(out, exist_ok=True)
    tag = f"{int(vkmh)}kmh"
    V = vkmh / 3.6
    q = 0.5 * RHO * V ** 2
    internal, wall, t = load(case)
    print(f"{case}: temps {t}, {internal.n_cells} mailles")
    res = dict(V_kmh=vkmh, V=V, alpha=alpha, q=q, iterations=t)
    f = forces(internal, wall, V, alpha)
    wl = f.pop("_wall")
    res["efforts"] = f
    np.savez_compressed(os.path.join(out, f"paroi_{tag}.npz"), **wl)

    # ---- débits (demi-avion -> x2 pour l'avion complet ; une entrée d'air de chaque côté) ----
    fl = {}
    duct = (0.0225, 0.0376, -0.0165, 0.0100)       # boîte englobante du conduit (y, z)
    fl["entree_lèvre"] = flux(internal, (1, 0, 0), (0.205, 0, 0), (0.204, 0.206) + duct)
    fl["conduit_x260"] = flux(internal, (1, 0, 0), (0.260, 0, 0), (0.259, 0.261) + duct)
    fl["fenêtre_soute"] = flux(internal, (0, 1, 0), (0, 0.0210, 0), (0.300, 0.330, 0.020, 0.022, -0.012, 0.004),
                               comp_sign=-1.0)
    fl["puits_train_avant"] = flux(internal, (0, 0, 1), (0, 0, -0.0170),
                                   (0.087, 0.153, 0.0, 0.0056, -0.0171, -0.0169), comp_sign=-1.0)
    fl["support_moteur"] = flux(internal, (1, 0, 0), (0.673, 0, 0), (0.672, 0.674, 0.0, 0.016, -0.019, 0.013),
                                radial=(0.0, -0.003, 0.0145))
    fl["trou_antenne"] = flux(internal, (0, 0, 1), (0, 0, 0.0235), (0.396, 0.404, 0.003, 0.011, 0.0234, 0.0236))
    res["debits_m3s_demi"] = {k: dict(Q=v[0], A=v[1], Qabs=v[2]) for k, v in fl.items()}
    Qin = fl["entree_lèvre"][0]
    # avion complet = 2 x demi-modèle (NB : le trou d'antenne, à y = +7 mm, est ainsi compté deux fois)
    res["debit_total_Ls"] = {k: 2 * v[0] * 1e3 for k, v in fl.items()}
    sortie = sum(res["debit_total_Ls"][k] for k in ("puits_train_avant", "support_moteur", "trou_antenne"))
    res["bilan_soute_Ls"] = dict(entree=res["debit_total_Ls"]["fenêtre_soute"], sorties=sortie)
    res["MFR_entree"] = Qin / (V * A_CAPTURE)
    # débit axial dans la soute (x) : >0 vers l'arrière
    xs = np.r_[np.arange(0.070, 0.296, 0.010), np.arange(0.340, 0.666, 0.010)]
    qx = []
    for x in xs:
        if abs(x - 0.400) < 0.006:
            continue
        sl = internal.slice(normal=(1, 0, 0), origin=(x, 0, 0))
        if sl.n_cells == 0:
            continue
        sl = sl.compute_cell_sizes(length=False, volume=False)
        c = sl.cell_centers().points
        xm = x * 1000
        hw = max(M.fuse_w(xm) / 2 - M.WALL, 1.0) / 1000 + 0.0005      # demi-largeur intérieure de la soute
        hh = max(M.fuse_h(xm) / 2 - M.WALL, 1.0) / 1000 + 0.0005
        zc = M.fuse_zc(xm) / 1000
        msk = ((c[:, 1] / hw) ** 2 + ((c[:, 2] - zc) / hh) ** 2 <= 1) & (c[:, 2] >= (M.FLAT_Z + M.WALL) / 1000 - 0.0005)
        Q = float(np.sum(sl.cell_data["U"][msk, 0] * sl.cell_data["Area"][msk]))
        qx.append((float(x), 2 * Q * 1e3, 2 * float(np.sum(sl.cell_data["Area"][msk])) * 1e6))
    res["soute_debit_axial"] = qx           # (x m, Q L/s avion complet, aire mm²)

    # récupération de pression d'arrêt dans le conduit (moyenne pondérée par le débit)
    sl = internal.slice(normal=(1, 0, 0), origin=(0.260, 0, 0)).compute_cell_sizes(length=False, volume=False)
    c = sl.cell_centers().points
    msk = (c[:, 1] > 0.0225) & (c[:, 1] < 0.0376) & (c[:, 2] > -0.0165) & (c[:, 2] < 0.0100)
    Uu = sl.cell_data["U"][msk]
    p0 = sl.cell_data["p"][msk] + 0.5 * np.sum(Uu ** 2, 1)
    wq = np.abs(Uu[:, 0]) * sl.cell_data["Area"][msk]
    res["recuperation_p0_conduit"] = float(np.sum(p0 * wq) / np.sum(wq) / (0.5 * V ** 2))

    # pression moyenne dans la soute et vitesse autour de l'ESC
    cc = internal.cell_centers().points
    Uc, pc = internal.cell_data["U"], internal.cell_data["p"]
    vol = internal.compute_cell_sizes(length=False, area=False).cell_data["Volume"]

    def box_mean(b, arr):
        m = ((cc[:, 0] >= b[0]) & (cc[:, 0] <= b[1]) & (cc[:, 1] >= b[2]) & (cc[:, 1] <= b[3])
             & (cc[:, 2] >= b[4]) & (cc[:, 2] <= b[5]))
        return float(np.sum(arr[m] * vol[m]) / np.sum(vol[m])), int(m.sum())
    res["Cp_soute_centre"] = box_mean((0.380, 0.480, 0.0, 0.015, -0.010, 0.015), pc)[0] / (0.5 * V ** 2)
    res["Cp_soute_nez"] = box_mean((0.090, 0.140, 0.0, 0.010, 0.006, 0.014), pc)[0] / (0.5 * V ** 2)
    res["Cp_soute_arriere"] = box_mean((0.600, 0.650, 0.0, 0.012, -0.010, 0.010), pc)[0] / (0.5 * V ** 2)
    res["V_ESC_ms"] = box_mean((0.098, 0.123, 0.0, 0.012, 0.006, 0.016), np.linalg.norm(Uc, axis=1))[0]
    res["V_batterie_ms"] = box_mean((0.190, 0.247, 0.0, 0.017, -0.012, 0.014), np.linalg.norm(Uc, axis=1))[0]
    # pression extérieure au voisinage des sorties (couche à 2-4 mm de la peau)
    res["Cp_ext_puits"] = box_mean((0.090, 0.150, 0.0, 0.020, -0.023, -0.020), pc)[0] / (0.5 * V ** 2)
    res["Cp_ext_culot_moteur"] = box_mean((0.706, 0.716, 0.0, 0.012, -0.015, 0.009), pc)[0] / (0.5 * V ** 2)
    res["Cp_ext_dos_antenne"] = box_mean((0.390, 0.410, 0.0, 0.015, 0.027, 0.030), pc)[0] / (0.5 * V ** 2)

    # ---- coupes pour les figures ----
    cuts = {
        "horiz_entrees": plane_grid(internal, "z", -0.004, (0.150, 0.720), (0.0, 0.060), 0.0007),
        "sym": plane_grid(internal, "y", 0.0005, (-0.010, 0.760), (-0.045, 0.060), 0.0007),
        "conduit_y29": plane_grid(internal, "y", 0.0255, (0.150, 0.380), (-0.030, 0.030), 0.0004),
        "fenetre_x315": plane_grid(internal, "x", 0.315, (0.0, 0.060), (-0.030, 0.035), 0.0003),
        "aile_cma": plane_grid(internal, "y", 0.0907, (0.300, 0.760), (-0.070, 0.090), 0.0010),
        "aile_y200": plane_grid(internal, "y", 0.200, (0.500, 0.760), (-0.050, 0.060), 0.0006),
        "travers_x600": plane_grid(internal, "x", 0.600, (0.0, 0.300), (-0.050, 0.110), 0.0010),
        "travers_x700": plane_grid(internal, "x", 0.700, (0.0, 0.320), (-0.060, 0.120), 0.0010),
    }
    np.savez_compressed(os.path.join(out, f"coupes_{tag}.npz"),
                        **{f"{k}__{kk}": vv for k, v in cuts.items() for kk, vv in v.items()})
    json.dump(res, open(os.path.join(out, f"cfd_{tag}.json"), "w"), indent=1, ensure_ascii=False)
    e = res["efforts"]["total"]
    print(f"CL={e['CL']:.3f} CD={e['CD']:.4f} Cm={e['Cm']:+.4f}  (pression seule CL={res['efforts']['pression']['CL']:.3f})")
    for k, v in fl.items():
        print(f"  {k:20s} Q(avion)={2*v[0]*1e3:+7.3f} L/s  aire(demi)={v[1]*1e6:7.1f} mm²")
    print(f"  bilan soute : entre {res['bilan_soute_Ls']['entree']:.3f} L/s, sort {res['bilan_soute_Ls']['sorties']:.3f} L/s")
    print(f"  MFR entrée = {res['MFR_entree']:.2f}  p0 conduit = {res['recuperation_p0_conduit']:.2f} q  "
          f"Cp soute {res['Cp_soute_nez']:.2f}/{res['Cp_soute_centre']:.2f}/{res['Cp_soute_arriere']:.2f}  "
          f"V ESC = {res['V_ESC_ms']:.2f} m/s")
