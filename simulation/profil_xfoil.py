"""
Profil d'aile du Mirage 50 : MH 46 aminci à 65 % (≈ 7,4 % d'épaisseur), analysé avec XFoil 6.99.

Pour chaque vitesse de vol (30, 40, 60, 80 km/h) et chaque corde (emplanture, CMA, mi-envergure, saumon),
on calcule la polaire (cl, cd, cm, transition) au nombre de Reynolds correspondant, puis la répartition
de pression Cp(x) à la portance demandée par l'équilibre.

    python3 profil_xfoil.py <dossier_sortie> [nb_processus]   -> polaires/*.txt, cp/*.txt, profil.dat, xfoil.json
"""
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cao"))
import mirage50 as m  # noqa: E402

NU = 1.5e-5                  # viscosité cinématique de l'air à ~15 °C (m²/s)
SPEEDS_KMH = [30, 40, 60, 80]
CHORDS = {"emplanture": 443.0, "CMA": 298.0, "mi_envergure": 243.0, "saumon_y200": 123.0}
NCRIT = 9                    # air calme ; 5-7 si air turbulent


def write_profile(path, chord_mm, n=181):
    """Coordonnées du profil tel qu'imprimé : MH 46 x 0,65, bord de fuite épaissi à TE_MIN.
    Les 61 points de la table sont lissés par une spline (abscisse curviligne) puis rééchantillonnés
    avec un resserrement au bord d'attaque, sinon XFoil refuse le profil (bord d'attaque trop grossier)."""
    from scipy.interpolate import splprep, splev
    tmin = m.TE_MIN / chord_mm
    pts = []
    for i, (xp, zp) in enumerate(m.MH46):
        r = xp / 100
        d = max(0.0, tmin - (m.z_up(r) - m.z_lo(r))) / 2
        zz = m.THICK_SCALE * zp / 100 + (d if i <= m._I_LE else -d)
        pts.append((r, zz))
    p = np.array(pts)
    tck, u = splprep([p[:, 0], p[:, 1]], s=2e-8, k=3)
    u_le = u[m._I_LE]
    n1 = n // 2 + 1
    t1, t2 = np.linspace(0, 1, n1), np.linspace(0, 1, n - n1 + 1)[1:]
    s1 = u_le * (1 - np.cos(np.pi * t1)) / 2               # extrados : BF -> BA (resserré aux deux bouts)
    s2 = u_le + (1 - u_le) * (1 - np.cos(np.pi * t2)) / 2  # intrados : BA -> BF
    uu = np.concatenate([s1, s2])
    x, z = splev(uu, tck)
    with open(path, "w") as f:
        f.write(f"MH46x0.65 c{chord_mm:.0f}\n")
        for xi, zi in zip(x, z):
            f.write(f"{xi:.6f} {zi:.6f}\n")


def _xfoil(prof, re, alphas, polar_path, ncrit, timeout=12):
    """Un balayage d'incidences dans un seul processus XFoil (chaque point part du précédent).
    XFoil ajoute chaque point convergé au fichier polaire au fur et à mesure."""
    cmds = ["PLOP", "G F", "", f"LOAD {prof}", "PANE", "OPER", "VPAR", f"N {ncrit}", "",
            f"VISC {re:.0f}", "ITER 150", "PACC", polar_path, ""]
    cmds += [f"ALFA {a:.2f}" for a in alphas]
    cmds += ["PACC", "", "QUIT"]
    try:
        subprocess.run(["xfoil"], input="\n".join(cmds) + "\n", text=True, capture_output=True,
                       timeout=timeout, env=xfoil_env())
    except subprocess.TimeoutExpired:
        pass        # XFoil boucle parfois sur un point non convergé : on garde ce qui est écrit


def run_xfoil(prof, re, alphas, polar_path, ncrit=NCRIT):
    """Polaire complète : balayage montant depuis 0° puis descendant depuis 0°, en relançant XFoil
    après le dernier point convergé si un point le bloque."""
    if os.path.exists(polar_path):
        os.remove(polar_path)
    done = []
    for branch in ([a for a in alphas if a >= 0], [a for a in alphas if a < 0][::-1]):
        todo = list(branch)
        tries = 0
        while todo and tries < 6:
            tries += 1
            tmp = polar_path + ".part"
            if os.path.exists(tmp):
                os.remove(tmp)
            _xfoil(prof, re, todo, tmp, ncrit)
            got = read_polar(tmp) if os.path.exists(tmp) else np.zeros((0, 7))
            if len(got):
                done.extend(got.tolist())
                last = got[-1, 0] if branch[0] >= 0 else got[0, 0]
                todo = [a for a in todo if (a > last if branch[0] >= 0 else a < last)]
            # saute le point qui bloque
            todo = todo[1:]
    if os.path.exists(polar_path + ".part"):
        os.remove(polar_path + ".part")
    a = np.array(sorted(done, key=lambda r: r[0])) if done else np.zeros((0, 7))
    if len(a):
        _, idx = np.unique(a[:, 0], return_index=True)
        a = a[idx]
    np.savetxt(polar_path, a, fmt="%.5f", header="alpha CL CD CDp CM Top_Xtr Bot_Xtr")
    return a


def cp_at_cl(prof, re, cl, out_path, ncrit=NCRIT):
    """Distribution de Cp (et épaisseur de déplacement) au cl demandé."""
    dump = out_path.replace(".txt", "_bl.txt")
    cmds = ["PLOP", "G F", "", f"LOAD {prof}", "PANE", "OPER", "VPAR", f"N {ncrit}", "",
            f"VISC {re:.0f}", "ITER 200", "ALFA 0", f"CL {cl:.4f}", f"CPWR {out_path}", f"DUMP {dump}", "", "QUIT"]
    for p in (out_path, dump):
        if os.path.exists(p):
            os.remove(p)
    try:
        r = subprocess.run(["xfoil"], input="\n".join(cmds) + "\n", text=True, capture_output=True,
                           timeout=60, env=xfoil_env())
        txt = r.stdout
    except subprocess.TimeoutExpired as e:
        txt = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
    import re as _re
    al = _re.findall(r"a =\s*([-0-9.]+)\s+CL =\s*([-0-9.]+)", txt)
    return float(al[-1][0]) if al else None


def xfoil_env():
    """Le paquet Debian/Ubuntu de XFoil active les exceptions flottantes (SIGFPE dès PANE ou VISC).
    On neutralise _gfortran_set_fpe par LD_PRELOAD d'une petite bibliothèque compilée à la volée."""
    lib = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "libnofpe.so")
    if not os.path.exists(lib):
        os.makedirs(os.path.dirname(lib), exist_ok=True)
        src = lib[:-3] + ".c"
        open(src, "w").write("void _gfortran_set_fpe(int v) { (void)v; }\n")
        subprocess.run(["gcc", "-shared", "-fPIC", "-o", lib, src], check=True)
    return dict(os.environ, LD_PRELOAD=lib)


def read_polar(path):
    rows = []
    with open(path) as f:
        lines = f.readlines()
    try:
        start = next(i for i, l in enumerate(lines) if l.strip().startswith("------")) + 1
    except StopIteration:
        start = 0
    for l in lines[start:]:
        if l.startswith("#"):
            continue
        v = l.split()
        if len(v) >= 7:
            try:
                rows.append([float(x) for x in v[:7]])  # alpha CL CD CDp CM Top_Xtr Bot_Xtr
            except ValueError:
                pass
    a = np.array(sorted(rows, key=lambda r: r[0])) if rows else np.zeros((0, 7))
    return a


def _polar_job(job):
    out, cname, c, v, alphas = job
    re = v / 3.6 * c / 1000 / NU
    a = run_xfoil(f"{out}/profil_{cname}.dat", re, alphas, f"{out}/polaires/{cname}_{v}kmh.txt")
    return cname, c, v, re, a


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "xfoil_out"
    jobs = int(sys.argv[2]) if len(sys.argv) > 2 else 1     # nombre de XFoil en parallèle
    os.makedirs(f"{out}/polaires", exist_ok=True)
    os.makedirs(f"{out}/cp", exist_ok=True)
    alphas = np.round(np.arange(-5, 16.01, 0.5), 2)
    res = {}
    for cname, c in CHORDS.items():
        write_profile(f"{out}/profil_{cname}.dat", c)
    todo = [(out, cname, c, v, alphas) for cname, c in CHORDS.items() for v in SPEEDS_KMH]
    if jobs > 1:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(jobs) as ex:
            results = list(ex.map(_polar_job, todo))
    else:
        results = [_polar_job(j) for j in todo]
    for cname, c, v, re, a in results:
        res[f"{cname}_{v}"] = dict(chord=c, V=v, Re=re, polar=a.tolist())
        if len(a):
            print(f"{cname:14s} {v:3d} km/h Re={re/1e3:6.0f}k  pts={len(a):3d}  clmax={a[:,1].max():.2f} "
                  f"(α={a[np.argmax(a[:,1]),0]:.1f}°)  cdmin={a[:,2].min()*1e4:.0f} cts  "
                  f"(l/d)max={(a[:,1]/a[:,2]).max():.0f}", flush=True)
        else:
            print(f"{cname} {v}: aucun point convergé", flush=True)
    # répartition de pression à la portance d'équilibre (CL = poids / (q S)), corde moyenne
    S, W = 0.1215, 0.360 * 9.81
    for v in SPEEDS_KMH:
        V = v / 3.6
        cl = W / (0.5 * 1.225 * V ** 2 * S)
        c = CHORDS["CMA"]
        re = V * c / 1000 / NU
        path = f"{out}/cp/CMA_{v}kmh.txt"
        a = cp_at_cl(f"{out}/profil_CMA.dat", re, cl, path)
        pts = []
        if os.path.exists(path):
            for l in open(path):
                vals = l.split()
                try:
                    pts.append([float(x) for x in vals])
                except ValueError:
                    pass
        res[f"cp_CMA_{v}"] = dict(V=v, Re=re, cl=cl, alpha=a, cp=pts)
        print(f"Cp CMA {v} km/h : cl={cl:.3f} -> α={a}  ({len(pts)} points)", flush=True)
    json.dump(res, open(f"{out}/xfoil.json", "w"))
