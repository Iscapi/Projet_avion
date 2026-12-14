# Projet Avion — Mirage 50 (v3)

Avion RC de 50 cm d'envergure, style Mirage 2000, imprimé en 3D (12 pièces, plateau 256 mm),
moteur propulsif, radio maison ESP32-C3 + nRF24.

Voir le [récapitulatif du projet](RECAPITULATIF.md) (état, décisions, points ouverts).

## Documents (`docs/`)

| Fichier | Contenu |
|---|---|
| [00_CONTEXTE_PROJET.md](docs/00_CONTEXTE_PROJET.md) | Document de reprise : contraintes, historique des décisions, conception v3 |
| [01_NOMENCLATURE.md](docs/01_NOMENCLATURE.md) | Liste d'achats et prix (nov. 2026) |
| [02_ELECTRONIQUE_FIRMWARE.md](docs/02_ELECTRONIQUE_FIRMWARE.md) | Câblage, radio, spécification du firmware |
| [03_NOTICE_FABRICATION.md](docs/03_NOTICE_FABRICATION.md) | Impression et montage |
| [04_SERVOS.md](docs/04_SERVOS.md) | Proposition de placement des servos (27/11, à valider) |
| [05_MAQUETTE.md](docs/05_MAQUETTE.md) | Maquette d'aspect réduite imprimable (1:3, 1:4, 1:5) |
| [06_MASSE_CENTRAGE.md](docs/06_MASSE_CENTRAGE.md) | Bilan de masse, centrage, vitesses mini, virage |
| [07_COUT_PERFORMANCES.md](docs/07_COUT_PERFORMANCES.md) | Coût et performances estimés |
| [simulation/index.html](docs/simulation/index.html) | Simulation aérodynamique (CFD, XFoil, VLM) : circulation de l'air, entrées d'air, profil, équilibre |

> Note : 00 et 03 indiquent encore les servos d'élevons à y = ±79. Le modèle `cao/mirage50.py`
> applique la proposition de `04_SERVOS.md` (y = ±110), en attente de validation.

## CAO (`cao/`)

- `mirage50.py` : modèle paramétrique CadQuery (v3). `python3 cao/mirage50.py` régénère STEP et STL dans `cao/export/`.
- `maquette.py` : maquette pleine à l'échelle réduite (importe `mirage50.py`).

Dépendances : `pip install cadquery trimesh`.

## Simulation (`simulation/`)

Soufflerie numérique construite à partir de `cao/mirage50.py` : CFD OpenFOAM de l'avion complet (intérieur compris)
à 30, 40, 60 et 80 km/h, polaires XFoil du profil, VLM de l'aile pour l'équilibre, modèle 1D du circuit d'air interne.
Résultats dans [docs/simulation/index.html](docs/simulation/index.html) ; mode d'emploi dans [simulation/README.md](simulation/README.md).

## Maquette (`maquette/`)

STL prêts à imprimer de la maquette d'aspect (cellule + moteur) aux échelles 1:3, 1:4 et 1:5.
