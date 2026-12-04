# Simulation aérodynamique du Mirage 50

Tous les scripts lisent `cao/mirage50.py` : une cote modifiée dans le modèle se retrouve dans la simulation.
La page de résultats est [`docs/simulation/index.html`](../docs/simulation/index.html).

| Script | Rôle |
|---|---|
| `geom_cfd.py` | Géométrie de calcul : avion complet avec entrées d'air, conduits, soute, puits du train avant, support moteur percé, moteur (STL/STEP) |
| `cfd/make_case.py` | Cas OpenFOAM : maillage snappyHexMesh (`mesh`) et calcul simpleFoam k-ω SST à une vitesse et une incidence (`run`) |
| `cfd/post_cfd.py` | Efforts (CL, CD, Cm), débits internes, pressions, coupes et pression pariétale |
| `profil_xfoil.py` | Polaires XFoil du profil (4 cordes × 4 vitesses) et Cp à la portance d'équilibre |
| `aile_vlm.py` | VLM de l'aile : foyer, équilibre aux élevons, répartition de portance |
| `circuit_interne.py` | Modèle 1D du circuit d'air interne calé sur la CFD : effet de l'hélice, refroidissement de l'ESC, variantes du puits |
| `figures.py` | Figures des champs (clair et sombre, WebP) |
| `rapport_data.py`, `build_page.py`, `page_template.html` | Page de résultats |
| `lancer_tout.sh` | Toute la chaîne (~2 h sur 4 cœurs) |

Dépendances (Ubuntu 24.04) : `sudo apt install openfoam xfoil` puis `pip install cadquery trimesh shapely pyvista scipy matplotlib`.

```
cd simulation
./lancer_tout.sh          # résultats dans simulation/resultats/, page dans docs/simulation/
```

Notes pratiques :
- Le paquet Debian de XFoil plante (SIGFPE) : `profil_xfoil.py` compile une petite bibliothèque et la charge par `LD_PRELOAD`.
- Les « function objects » OpenFOAM (forces, débits) ne fonctionnent pas avec le paquet OpenFOAM 1912 d'Ubuntu :
  tout est calculé après coup par `post_cfd.py` (pyvista).
- Le calcul est un demi-avion (plan de symétrie) : le trou d'antenne, décentré, est compté deux fois.
