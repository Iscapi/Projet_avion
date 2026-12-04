"""
Rassemble les résultats (CFD, VLM, XFoil, modèle 1D) dans un seul JSON compact pour la page de résultats.

    python3 rapport_data.py <resultats_cfd> <vlm.json> <xfoil.json> <circuit_interne.json> <sortie.json>
"""
import json
import math
import sys

import numpy as np

cfd_dir, vlm_p, xf_p, ci_p, out = sys.argv[1:6]
SPEEDS = [30, 40, 60, 80]
r3 = lambda v, n=3: None if v is None else round(float(v), n)

vlm = json.load(open(vlm_p))
xf = json.load(open(xf_p))
ci = json.load(open(ci_p))
cfd = {v: json.load(open(f"{cfd_dir}/cfd_{v}kmh.json")) for v in SPEEDS}

data = dict(speeds=SPEEDS, cfd={}, vlm={}, xfoil={}, circuit=[], meta={})


def v_zone(v, x0, x1, z0, z1):
    """Vitesse moyenne de l'air (m/s) dans une zone du plan de symétrie (coupe CFD), parties fluides seulement."""
    z = np.load(f"{cfd_dir}/coupes_{v}kmh.npz")
    a, b, U, ok = (z[f"sym__{k}"] for k in ("a", "b", "U", "valid"))
    A, B = np.meshgrid(a, b)
    sel = ok & (A >= x0) & (A <= x1) & (B >= z0) & (B <= z1)
    return float(np.linalg.norm(U, axis=-1)[sel].mean())


for v in SPEEDS:
    r = cfd[v]
    e = r["efforts"]
    d = r["debit_total_Ls"]
    data["cfd"][v] = dict(
        alpha=r["alpha"], q=r3(r["q"], 1), iterations=r["iterations"],
        CL=r3(e["total"]["CL"]), CD=r3(e["total"]["CD"], 4), Cm=r3(e["total"]["Cm"], 4),
        CD_p=r3(e["pression"]["CD"], 4), CD_f=r3(e["frottement"]["CD"], 4),
        L_N=r3(e["total"]["L_N"], 2), D_N=r3(e["total"]["D_N"], 3),
        Q={k: r3(val, 2) for k, val in d.items()}, bilan=r["bilan_soute_Ls"],
        MFR=r3(r["MFR_entree"]), eta=r3(r["recuperation_p0_conduit"]),
        Cp_soute=[r3(r["Cp_soute_nez"], 2), r3(r["Cp_soute_centre"], 2), r3(r["Cp_soute_arriere"], 2)],
        Cp_ext=dict(puits=r3(r["Cp_ext_puits"], 2), culot=r3(r["Cp_ext_culot_moteur"], 2),
                    dos=r3(r["Cp_ext_dos_antenne"], 2)),
        V_ESC=r3(r["V_ESC_ms"], 2), V_batt=r3(r["V_batterie_ms"], 2),
        axial=[[round(x * 1000), r3(q, 2)] for x, q, a in r["soute_debit_axial"]],
        ram_N=r3(1.225 * d["fenêtre_soute"] / 1e3 * r["V"], 3),
        V_fen=r3(v_zone(v, 0.300, 0.340, 0.0, 0.020), 2),     # soute entre les deux fenêtres (place possible de l'ESC)
    )
# foyer complet d'après la CFD : pente de Cm(CL) sur les 4 calculs
CL = np.array([data["cfd"][v]["CL"] for v in SPEEDS])
CM = np.array([data["cfd"][v]["Cm"] for v in SPEEDS])
slope, cm0 = np.polyfit(CL, CM, 1)
x_np_cfd = vlm["x_cg"] - slope * vlm["MAC"]
CLa = np.polyfit([data["cfd"][v]["alpha"] for v in SPEEDS], CL, 1)[0]
data["meta"] = dict(x_cg=r3(vlm["x_cg"] * 1000, 1), x_np_vlm=r3(vlm["x_ac"] * 1000, 1),
                    x_np_modele=r3(vlm["x_np_modele"] * 1000, 1), x_np_cfd=r3(x_np_cfd * 1000, 1),
                    marge_cfd=r3(-slope, 3), Cm0_cfd=r3(cm0, 4), CLa_cfd=r3(CLa, 4), CLa_vlm=r3(vlm["cla_deg"], 4),
                    MAC=r3(vlm["MAC"] * 1000, 1), S_dm2=r3(vlm["S"] * 100, 2), e_vlm=r3(vlm["e"], 2),
                    cld=r3(vlm["cld_deg"], 4), cmd=r3(vlm["cmd_deg"], 4))
for v in SPEEDS:
    s = vlm["speeds"][str(v)]
    row = dict(CL=r3(s["CL"]), Re=round(s["Re_mac"]))
    for k in ("sans_tourbillon", "tourbillon_50pc"):
        t = s[k]
        row[k] = dict(alpha=r3(t.get("alpha"), 2), delta=r3(t.get("delta"), 1), ok=t.get("ok", False),
                      CDi=r3(t.get("CDi"), 4),
                      load=[[round(l["y"] * 1000, 1), r3(l["cl"])] for l in t.get("load", [])])
    data["vlm"][v] = row
data["equilibre"] = {k: dict(x_cg=r3(c["x_cg"] * 1000, 1),
                             pts=[[p["alpha"], r3(p["delta"], 1), r3(p["CL"]), r3(p["V_kmh"], 1),
                                   r3(p["CL_v"]), r3(p["V_kmh_v"], 1)] for p in c["pts"]])
                     for k, c in vlm["equilibre"].items()}
for k, val in xf.items():
    if k.startswith("cp_"):
        cp = val["cp"]
        data["xfoil"][k] = dict(V=val["V"], Re=round(val["Re"]), cl=r3(val["cl"]), alpha=val["alpha"],
                                cp=[[r3(p[0], 4), r3(p[-1], 3)] for p in cp[::2]])
    else:
        data["xfoil"][k] = dict(chord=val["chord"], V=val["V"], Re=round(val["Re"]),
                                polar=[[r3(p[0], 2), r3(p[1], 3), r3(p[2], 5), r3(p[4], 4), r3(p[5], 3), r3(p[6], 3)]
                                       for p in val["polar"]])
data["circuit"] = [dict(V=c["V_kmh"], regime=c["regime"], T=r3(c["T_N"], 2), dCp=r3(c["dCp_helice"], 2),
                        Cp_soute=r3(c["Cp_soute"], 2), Q={k: r3(q, 2) for k, q in c["Q_Ls"].items()},
                        V_ESC=r3(c["V_ESC"], 2), ram=r3(c["trainee_captation_N"], 3), D=r3(c["trainee_totale_N"], 2),
                        dT_ESC=r3(c["dT_ESC_K"], 0), tau=r3(c.get("tau_ESC_s"), 0)) for c in ci["cas"]]
data["cd_circuit"] = {k: r3(v, 2) for k, v in ci["cd"].items()}
data["variantes"] = [dict(V=c["V_kmh"], variante=c["variante"], Q=r3(c["Q_Ls"]["entrees"], 2), V_ESC=r3(c["V_ESC"], 2),
                          ram=r3(c["trainee_captation_N"], 3)) for c in ci.get("variantes", [])]
json.dump(data, open(out, "w"), ensure_ascii=False, separators=(",", ":"))
print("écrit", out, f"foyer CFD x = {x_np_cfd*1000:.0f} mm, marge {-slope*100:.1f} %, Cm0 = {cm0:+.4f}, CLα = {CLa:.4f}/°")
