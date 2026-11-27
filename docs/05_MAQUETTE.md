# Maquette d'aspect (non volante) — Mirage 50 (v3)

Pièce pleine, générée à partir des mêmes cotes que l'avion (`cao/maquette.py`, qui importe `cao/mirage50.py`).
Pas de soute, pas de logements, pas de trous ; bords de fuite, saumons et dérive épaissis à **1,2 mm mini** une fois imprimés.
Lignes de charnière des élevons gravées. Le moteur est une petite pièce à coller au bout du fuselage.

| Échelle | Envergure × longueur × hauteur | Fichiers |
|---|---|---|
| 1:3 | 167 × 224 × 48 mm | `maquette/maquette_1-3_cellule.stl` + `_moteur.stl` |
| **1:4 (conseillée)** | 125 × 168 × 36 mm | `maquette/maquette_1-4_cellule.stl` + `_moteur.stl` |
| 1:5 | 100 × 134 × 29 mm | `maquette/maquette_1-5_cellule.stl` + `_moteur.stl` |

## Impression
- **PLA normal** (pas LW-PLA), buse 0,4, couches 0,12–0,16 mm, remplissage 15 %, 3 périmètres.
- **Orientation conseillée : debout, la queue sur le plateau, le nez vers le haut.** Les ailes et la dérive sont alors
  verticales (aucun surplomb), le bord d'attaque monte à 32° de la verticale. Supports « depuis le plateau uniquement »
  sous le bord de fuite des ailes (≈ 3,5 mm de haut à 1:4) + **bordure (brim) 5–8 mm** pour la stabilité.
- Variante : à plat sur le ventre (le dessous est plat) avec supports arborescents sous les ailes ; plus stable,
  mais l'intrados sera marqué par les supports.
- Le moteur s'imprime à plat sur sa face arrière, puis se colle (cyanoacrylate) au bout du fuselage.

## Régénérer
`cd cao && python3 maquette.py` (toutes les échelles) ou `python3 maquette.py 4` (1:4 seulement).
Dépendances : `pip install cadquery trimesh`. `EP_MINI` en tête du fichier règle l'épaisseur mini.
