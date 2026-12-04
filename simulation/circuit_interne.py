"""
Modèle 1D (réseau de pertes de charge) de la circulation d'air interne du Mirage 50, calé sur la CFD.

Nœud unique : la soute (pression p_s). Branches :
  entrées d'air (x2) -> conduits -> fenêtres x 300-330 -> soute            (pression d'arrêt captée : p_inf + eta q)
  soute -> puits du train avant (726 mm², ouvert sous le nez)              (pression extérieure p_inf + Cp_puits q)
  soute -> support moteur (4 trous Ø4 + Ø7) -> moteur -> hélice           (p_inf + (Cp_culot + dCp_hélice) q)
  soute -> trou d'antenne Ø6,5 sur le dos                                  (p_inf + Cp_dos q)
Débit d'une branche : Q = Cd A sqrt(2 |dp| / rho) (signe de dp). On résout la conservation du débit dans la soute.

Les Cd et les Cp extérieurs viennent des calculs CFD (moteur arrêté) ; l'hélice ajoute une dépression
au culot calculée par la théorie du disque sustentateur. On en déduit, selon la vitesse et la manette des gaz :
débits, vitesse de l'air autour de l'ESC, traînée de captation, échauffement de l'ESC.

    python3 circuit_interne.py <dossier_resultats_cfd> <dossier_sortie>
"""
import glob
import json
import math
import os
import sys

import numpy as np
from scipy.optimize import brentq

RHO, NU, K_AIR, PR = 1.225, 1.5e-5, 0.026, 0.71
S_REF, MASS, G = 0.1215, 0.360, 9.81
# hélice 7x4 repliable, ~13 000 tr/min plein gaz (07_COUT_PERFORMANCES) : poussée statique ~4,9 N
PROP_D, T0, V_PITCH = 0.1778, 4.9, 22.0
K_MOYEU = 0.5            # part de la dépression du disque vue au moyeu (0 = rien, 1 = disque uniforme)

AREAS = dict(entrees=2 * 480e-6, puits=726e-6, moteur=89e-6, antenne=33e-6)   # m², avion complet
SPEEDS = [30, 40, 60, 80]


def thrust(V, throttle):
    """Poussée (N) : plein gaz T0 (1 - (V/1.25 Vp)²), manette en fraction de la poussée plein gaz."""
    return throttle * T0 * max(0.0, 1 - (V / (1.25 * V_PITCH)) ** 2)


def induced_velocity(V, T):
    A = math.pi * PROP_D ** 2 / 4
    if T <= 0:
        return 0.0
    return (-V + math.sqrt(V ** 2 + 2 * T / (RHO * A))) / 2


def dcp_prop(V, T):
    vi = induced_velocity(V, T)
    q = 0.5 * RHO * max(V, 1e-3) ** 2
    return -K_MOYEU * RHO * (V * vi + 0.5 * vi ** 2) / q, vi


def branch(cd, A, dp):
    return math.copysign(cd * A * math.sqrt(2 * abs(dp) / RHO), dp)


def solve(V, par, dcp_m=0.0):
    q = 0.5 * RHO * V ** 2

    def flows(cps):
        dp_in = (par["eta"] - cps) * q
        return dict(entrees=branch(par["cd_entrees"], AREAS["entrees"], dp_in),
                    puits=-branch(par["cd_puits"], AREAS["puits"], (cps - par["cp_puits"]) * q),
                    moteur=-branch(par["cd_moteur"], AREAS["moteur"], (cps - par["cp_culot"] - dcp_m) * q),
                    antenne=-branch(par["cd_antenne"], AREAS["antenne"], (cps - par["cp_dos"]) * q))

    cps = brentq(lambda c: sum(flows(c).values()), -20, 5)
    return cps, flows(cps)


def calibrate(cfd):
    """Cd effectifs par branche, moyennés sur les vitesses, à partir des débits et pressions CFD."""
    rows = {k: [] for k in ("entrees", "puits", "moteur", "antenne")}
    for r in cfd:
        V, q = r["V"], r["q"]
        Q = {k: v for k, v in r["debit_total_Ls"].items()}
        cps = r["Cp_soute_centre"]
        # un seul nœud (pression au centre de la soute) : les Cd absorbent les pertes internes vers chaque sortie
        dp = dict(entrees=(r["recuperation_p0_conduit"] - cps) * q,
                  puits=(cps - r["Cp_ext_puits"]) * q,
                  moteur=(cps - r["Cp_ext_culot_moteur"]) * q,
                  antenne=(cps - r["Cp_ext_dos_antenne"]) * q)
        # le demi-modèle symétrique compte deux trous d'antenne (y = ±7 mm) : on ramène à un trou
        Qs = dict(entrees=Q["fenêtre_soute"] / 1e3, puits=Q["puits_train_avant"] / 1e3,
                  moteur=Q["support_moteur"] / 1e3, antenne=Q["trou_antenne"] / 2e3)
        for k in rows:
            if abs(dp[k]) > 1e-9 and Qs[k] * dp[k] > 0:
                rows[k].append(abs(Qs[k]) / (AREAS[k] * math.sqrt(2 * abs(dp[k]) / RHO)))
    cd = {k: (float(np.median(v)) if v else 0.6) for k, v in rows.items()}
    return cd, rows


def h_plate(v, L=0.025):
    """Coefficient d'échange (W/m²K) d'une petite plaque dans un écoulement v (laminaire)."""
    re = max(v, 0.05) * L / NU
    nu_forced = 0.664 * math.sqrt(re) * PR ** (1 / 3)
    return max(nu_forced * K_AIR / L, 8.0)          # plancher ~ convection naturelle


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    cfd = sorted([json.load(open(f)) for f in glob.glob(os.path.join(src, "cfd_*kmh.json"))], key=lambda r: r["V"])
    cd, raw = calibrate(cfd)
    print("Cd effectifs :", {k: round(v, 2) for k, v in cd.items()}, " (bruts :", {k: [round(x, 2) for x in v] for k, v in raw.items()}, ")")
    res = dict(cd=cd, areas=AREAS, k_moyeu=K_MOYEU, cas=[])
    for r in cfd:
        V, q = r["V"], r["q"]
        par = dict(cd_entrees=cd["entrees"], cd_puits=cd["puits"], cd_moteur=cd["moteur"], cd_antenne=cd["antenne"],
                   eta=r["recuperation_p0_conduit"], cp_puits=r["Cp_ext_puits"], cp_culot=r["Cp_ext_culot_moteur"],
                   cp_dos=r["Cp_ext_dos_antenne"])
        D = r["efforts"]["total"]["CD"] * q * S_REF
        q_cfd_puits = r["debit_total_Ls"]["puits_train_avant"]
        for name, T in (("moteur coupé", 0.0), ("croisière (T = traînée)", D), ("plein gaz", thrust(V, 1.0))):
            dcp, vi = dcp_prop(V, T)
            cps, Q = solve(V, par, dcp)
            v_esc = r["V_ESC_ms"] * abs(Q["puits"] * 1e3 / q_cfd_puits) if q_cfd_puits > 1e-6 else r["V_ESC_ms"]
            mdot = RHO * Q["entrees"]
            # pertes ESC : ~1,7 W à 11 A plein gaz, ~0,4 W en croisière (BLHeli_S 20 A, Rds_on ~ 5 mOhm)
            p_esc = 0.0 if T == 0 else (1.7 if name == "plein gaz" else 0.4)
            hA = h_plate(v_esc) * 1.0e-3                 # ~10 cm² d'ESC + fils
            res["cas"].append(dict(V_kmh=r["V_kmh"], regime=name, T_N=T, v_induite=vi, dCp_helice=dcp, Cp_soute=cps,
                                   Q_Ls={k: abs(v) * 1e3 for k, v in Q.items()}, V_ESC=v_esc,
                                   tau_ESC_s=7.0 / hA,
                                   trainee_captation_N=mdot * V, trainee_totale_N=D,
                                   P_ESC_W=p_esc, dT_ESC_K=(p_esc / hA if p_esc else 0.0)))
            c = res["cas"][-1]
            print(f"{r['V_kmh']:3.0f} km/h {name:24s} T={T:4.2f} N  Cp soute={cps:+.2f}  Q entrées={Q['entrees']*1e3:5.2f} "
                  f"puits={Q['puits']*1e3:+5.2f} moteur={Q['moteur']*1e3:+5.2f} antenne={Q['antenne']*1e3:+5.2f} L/s  "
                  f"V ESC={v_esc:4.1f} m/s  traînée captation={mdot*V:.3f} N / {D:.2f} N  ΔT ESC≈{c['dT_ESC_K']:.0f} K")
        # variantes géométriques (moteur coupé) : puits partiellement bouché par la roue rentrée, puits fermé
        for name, k in (("puits ouvert (calcul CFD)", 1.0), ("roue avant rentrée dans le puits (-1/3)", 2 / 3),
                        ("puits fermé par une trappe", 0.0)):
            A0 = AREAS["puits"]
            AREAS["puits"] = A0 * k
            cps, Q = solve(V, par, 0.0)
            AREAS["puits"] = A0
            v_esc = r["V_ESC_ms"] * abs(Q["puits"] * 1e3 / q_cfd_puits) if q_cfd_puits > 1e-6 else 0.0
            res.setdefault("variantes", []).append(dict(V_kmh=r["V_kmh"], variante=name, Cp_soute=cps,
                                                        Q_Ls={kk: abs(v) * 1e3 for kk, v in Q.items()}, V_ESC=v_esc,
                                                        trainee_captation_N=RHO * Q["entrees"] * V))
            print(f"{r['V_kmh']:3.0f} km/h {name:40s} Cp soute={cps:+.2f} Q entrées={Q['entrees']*1e3:5.2f} L/s  V ESC={v_esc:4.1f} m/s")
    json.dump(res, open(os.path.join(out, "circuit_interne.json"), "w"), indent=1, ensure_ascii=False)
