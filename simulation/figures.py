"""
Figures des champs CFD (coupes et pression pariétale), en version claire et sombre, au format WebP.

    python3 figures.py <dossier_resultats> <dossier_images>
"""
import glob
import json
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402

THEMES = {
    "clair": dict(bg="#ffffff", ink="#10231f", ink2="#5b6b66", solid="#cfd8d4", solid_edge="#9aa8a3",
                  seq=["#f3f9ec", "#cfe9b6", "#8fcf8a", "#3fa27a", "#0f6e5c", "#00463c"],
                  div=["#1b4fa8", "#6f9ad6", "#e9ecea", "#ff9c86", "#c7361f"], line="#10231f"),
    "sombre": dict(bg="#0e1513", ink="#e8f1ec", ink2="#9fb1aa", solid="#2b3633", solid_edge="#4a5853",
                   seq=["#0f1c19", "#11403a", "#13705d", "#3fa27a", "#9fd88f", "#e6f5c8"],
                   div=["#5b8ee6", "#2f4f7f", "#2c3331", "#a8513f", "#ff7a63"], line="#e8f1ec"),
}
VMAX = 1.45


def cmap_seq(t):
    return LinearSegmentedColormap.from_list("seq", THEMES[t]["seq"])


def cmap_div(t):
    return LinearSegmentedColormap.from_list("div", THEMES[t]["div"])


def load_cuts(path):
    z = np.load(path)
    cuts = {}
    for k in z.files:
        name, key = k.split("__")
        cuts.setdefault(name, {})[key] = z[k]
    return cuts


def style(ax, th):
    ax.set_facecolor(th["solid"])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(colors=th["ink2"], labelsize=8, length=2)
    ax.xaxis.label.set_color(th["ink2"])
    ax.yaxis.label.set_color(th["ink2"])


def thin_arrows(ax, fig, min_px=16):
    """Des lignes de courant parallèles et de même longueur ont leur flèche au même x : on les empile en barre.
    On ne garde qu'une flèche par zone de min_px pixels."""
    from matplotlib.patches import FancyArrowPatch
    fig.canvas.draw()
    kept = []
    for p in list(ax.patches):
        if not isinstance(p, FancyArrowPatch):
            continue
        (xa, ya), (xb, yb) = p._posA_posB
        q = ax.transData.transform(((xa + xb) / 2, (ya + yb) / 2))
        if any((q[0] - k[0]) ** 2 + (q[1] - k[1]) ** 2 < min_px ** 2 for k in kept):
            p.remove()
        else:
            kept.append(q)


def field_plot(c, V, th, t, kind, comps, mirror=False, figsize=(10, 2.6), stream=True, density=2.0, mirror_a=False,
               labels=(), xlabel="x (mm, depuis la pointe du nez)", ylabel="", quiver=False, title=None):
    a, b = c["a"] * 1000, c["b"] * 1000
    valid = c["valid"]
    U = c["U"] / V
    if kind == "speed":
        f = np.linalg.norm(U, axis=-1)
        norm, cm = plt.Normalize(0, VMAX), cmap_seq(t)
    elif kind == "cp":
        f = c["p"] / (0.5 * V ** 2)
        norm, cm = TwoSlopeNorm(0, -1.6, 1.0), cmap_div(t)
    else:  # perte de pression d'arrêt (0 = air intact, 1 = toute la pression dynamique perdue)
        f = 1 - (c["p"] + 0.5 * np.sum(c["U"] ** 2, -1)) / (0.5 * V ** 2)
        norm, cm = plt.Normalize(0, 1.0), cmap_seq(t)
    f = np.where(valid, f, np.nan)
    u1, u2 = U[..., comps[0]], U[..., comps[1]]
    if mirror_a:                                   # symétrie sur le 1er axe (coupe transversale x = cte)
        a = np.r_[-a[::-1], a[1:]]
        f = np.hstack([f[:, ::-1], f[:, 1:]])
        u1 = np.hstack([-u1[:, ::-1], u1[:, 1:]])
        u2 = np.hstack([u2[:, ::-1], u2[:, 1:]])
        valid = np.hstack([valid[:, ::-1], valid[:, 1:]])
    if mirror:
        b = np.r_[-b[::-1], b[1:]]
        f = np.vstack([f[::-1], f[1:]])
        u1 = np.vstack([u1[::-1], u1[1:]])
        u2 = np.vstack([-u2[::-1], u2[1:]])
        valid = np.vstack([valid[::-1], valid[1:]])
    fig, ax = plt.subplots(figsize=figsize, dpi=170)
    fig.patch.set_facecolor(th["bg"])
    style(ax, th)
    im = ax.imshow(f, origin="lower", extent=(a[0], a[-1], b[0], b[-1]), cmap=cm, norm=norm,
                   interpolation="bilinear", aspect="equal")
    ax.contour(a, b, valid.astype(float), levels=[0.5], colors=[th["solid_edge"]], linewidths=0.6)
    if stream:
        uu = np.ma.masked_where(~valid, u1)
        vv = np.ma.masked_where(~valid, u2)
        try:
            ax.streamplot(a, b, uu, vv, density=density, color=th["line"], linewidth=0.45, arrowsize=0.55,
                          broken_streamlines=True)
            thin_arrows(ax, fig)
        except Exception:
            pass
    if quiver:
        st = max(1, len(a) // 40)
        ax.quiver(a[::st], b[::st], np.where(valid, u1, np.nan)[::st, ::st], np.where(valid, u2, np.nan)[::st, ::st],
                  color=th["line"], width=0.0016, scale=6, alpha=0.85)
    for (x, y, txt, ha) in labels:
        ax.annotate(txt, (x, y), color=th["ink"], fontsize=8, ha=ha, va="center",
                    bbox=dict(boxstyle="round,pad=0.25", fc=th["bg"], ec="none", alpha=0.85))
    ax.set_xlabel(xlabel, fontsize=8)
    ax.set_ylabel(ylabel, fontsize=8)
    if title:
        ax.set_title(title, color=th["ink"], fontsize=9, loc="left")
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
    cb.outline.set_visible(False)
    cb.ax.tick_params(colors=th["ink2"], labelsize=7, length=2)
    cb.set_label({"speed": "V / V∞", "cp": "Cp", "p0": "perte de pression d'arrêt"}[kind], color=th["ink2"], fontsize=8)
    fig.tight_layout()
    return fig


def wall_map(w, V, th, t, view="dessus", figsize=(5.4, 6.4), h=1.5):
    """Carte de Cp vue de dessus (ou de dessous) : pour chaque case de h mm, la facette visible
    (la plus haute, resp. la plus basse) donne la couleur."""
    from scipy.ndimage import distance_transform_edt
    c, n, cp = w["c"] * 1000, w["n"], w["cp"]
    sel = n[:, 2] < -0.2 if view == "dessus" else n[:, 2] > 0.2   # n : normale sortante du domaine (vers l'avion)
    x, y, z, v = c[sel, 0], c[sel, 1], c[sel, 2], cp[sel]
    xs = np.arange(-10, 712, h)
    ys = np.arange(0, 262, h)
    ix = np.clip(((x - xs[0]) / h).astype(int), 0, len(xs) - 1)
    iy = np.clip(((y - ys[0]) / h).astype(int), 0, len(ys) - 1)
    key = z if view == "dessus" else -z
    order = np.lexsort((key, ix, iy))              # dernier de chaque case = facette visible
    grid = np.full((len(ys), len(xs)), np.nan)
    grid[iy[order], ix[order]] = v[order]
    grid[0] = grid[1]                              # rangée du plan de symétrie : facettes mal orientées
    empty = np.isnan(grid)
    d, (ii, jj) = distance_transform_edt(empty, return_indices=True)
    filled = grid[ii, jj]
    filled[d > 2.5] = np.nan
    full = np.vstack([filled[::-1], filled[1:]])   # symétrie
    yy = np.r_[-ys[::-1], ys[1:]]
    fig, ax = plt.subplots(figsize=figsize, dpi=170)
    fig.patch.set_facecolor(th["bg"])
    ax.set_facecolor(th["bg"])
    for s_ in ax.spines.values():
        s_.set_visible(False)
    im = ax.imshow(full.T, origin="upper", extent=(yy[0], yy[-1], xs[-1], xs[0]), cmap=cmap_div(t),
                   norm=TwoSlopeNorm(0, -1.6, 1.0), interpolation="nearest", aspect="equal")
    ax.set_xlim(-262, 262)
    ax.set_ylim(715, -10)
    ax.tick_params(colors=th["ink2"], labelsize=7, length=2)
    ax.set_xlabel("y (mm)", fontsize=8, color=th["ink2"])
    ax.set_ylabel("x (mm)", fontsize=8, color=th["ink2"])
    ax.set_title("extrados (vu de dessus)" if view == "dessus" else "intrados (vu de dessous)",
                 color=th["ink"], fontsize=9, loc="left")
    cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    cb.outline.set_visible(False)
    cb.ax.tick_params(colors=th["ink2"], labelsize=7, length=2)
    cb.set_label("Cp", color=th["ink2"], fontsize=8)
    fig.tight_layout()
    return fig


def save(fig, path, th):
    fig.savefig(path, facecolor=th["bg"], pil_kwargs={"quality": 82})
    plt.close(fig)


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for js in sorted(glob.glob(os.path.join(src, "cfd_*kmh.json"))):
        r = json.load(open(js))
        tag = f"{int(r['V_kmh'])}kmh"
        V = r["V"]
        cuts = load_cuts(os.path.join(src, f"coupes_{tag}.npz"))
        wall = dict(np.load(os.path.join(src, f"paroi_{tag}.npz")))
        for t, th in THEMES.items():
            figs = {
                "horiz": field_plot(cuts["horiz_entrees"], V, th, t, "speed", (0, 1), mirror=True, figsize=(10, 2.7),
                                    density=2.6, ylabel="y (mm)",
                                    labels=[(205, 47, "entrée d'air", "left"), (316, 8, "fenêtre → soute", "center"),
                                            (520, 0, "soute", "center"), (660, 22, "support moteur", "right")]),
                "sym": field_plot(cuts["sym"], V, th, t, "speed", (0, 2), figsize=(10, 2.2), density=2.4,
                                  ylabel="z (mm)",
                                  labels=[(120, -38, "puits du train avant", "center"), (330, 8, "soute", "center"),
                                          (690, 30, "moteur", "center")]),
                "conduit": field_plot(cuts["conduit_y29"], V, th, t, "speed", (0, 2), figsize=(7.5, 2.4), density=2.2,
                                      ylabel="z (mm)",
                                      labels=[(160, 20, "lèvre et demi-cône", "left"), (318, 16, "fond du conduit", "center")]),
                "fenetre": field_plot(cuts["fenetre_x315"], V, th, t, "speed", (1, 2), mirror_a=True, figsize=(6.4, 3.6),
                                      stream=True, density=1.6, xlabel="y (mm)", ylabel="z (mm)"),
                "aile": field_plot(cuts["aile_cma"], V, th, t, "cp", (0, 2), figsize=(8, 3.0), density=1.6,
                                   ylabel="z (mm)"),
                "saumon": field_plot(cuts["aile_y200"], V, th, t, "cp", (0, 2), figsize=(7, 3.0), density=1.6,
                                     ylabel="z (mm)"),
                "tourbillon": field_plot(cuts["travers_x700"], V, th, t, "p0", (1, 2), figsize=(6.4, 4.0), stream=True,
                                         density=1.8, xlabel="y (mm)", ylabel="z (mm)"),
                "cp_dessus": wall_map(wall, V, th, t, "dessus"),
                "cp_dessous": wall_map(wall, V, th, t, "dessous"),
            }
            for name, fig in figs.items():
                save(fig, os.path.join(out, f"{name}_{tag}_{t}.webp"), th)
        print("figures", tag)
