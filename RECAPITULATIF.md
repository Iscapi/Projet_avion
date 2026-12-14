# Récapitulatif du projet — Mirage 50 (v3)

> État au 14/12/2026. Ce fichier résume où en est le projet ; le détail est dans les documents de `docs/`.
> Pour reprendre le projet, lire d'abord ce récapitulatif, puis [docs/00_CONTEXTE_PROJET.md](docs/00_CONTEXTE_PROJET.md).

## 1. Le projet en bref

Avion RC **style Mirage 2000**, de **50 cm d'envergure** (671 mm de long), imprimé en 3D en LW-PLA
(**12 pièces**, toutes ≤ 256 mm pour un plateau 256 × 256), avec électronique et radiocommande **faites maison**.

- Auteur : Rémy, BUT GEII 2e année (IUT de Cachan), stage à l'Innovlab.
- Distance de vol visée : ≤ 200 m.
- Aile delta (flèche BA 58°, 12,2 dm², profil MH 46 aminci à ~7,4 %), 2 élevons, dérive démontable.
- Moteur **propulsif** à l'arrière, hélice **repliable 7×4**, moteur 22xx ~1400 KV, ESC 20 A, LiPo 3S 850 mAh.
- Radio maison : **ESP32-C3 SuperMini + nRF24L01+PA+LNA** à bord, ESP32 + nRF24 dans la télécommande.
- **Train tricycle rentrant** utilisé seulement à l'atterrissage : décollage lancé main train rentré,
  atterrissage moteur coupé, hélice repliée (garde au sol 45–50 mm).

## 2. Chiffres clés

| Grandeur | Valeur | Source |
|---|---|---|
| Masse en vol | **360 g** (valeur de travail) ; pesée de la maquette 1:5 → ≈ 320 g (290–350 g) | [06](docs/06_MASSE_CENTRAGE.md), pesée du 10/12 |
| Cellule imprimée | ≈ 140–150 g (≈ 110 g d'après la maquette 1:5) | [06](docs/06_MASSE_CENTRAGE.md) |
| Centre de gravité | **x ≈ 398 mm** (batterie centrée à x = 218) | [06](docs/06_MASSE_CENTRAGE.md) |
| Foyer | **≈ 463 mm** (simulation), et non 434 mm (estimation initiale) | [simulation](docs/simulation/index.html) |
| Marge statique | **≈ 22 %** au CG 398 → avion très stable, **pas de lest au nez** | [simulation](docs/simulation/index.html) |
| Décrochage / approche | ≈ 30 km/h estimé ; en pratique approche **≈ 45–50 km/h** (queue au sol vers 10°) | [06](docs/06_MASSE_CENTRAGE.md), [simulation](docs/simulation/index.html) |
| Vitesse max / croisière | ≈ 80 km/h (75–90) / 45–55 km/h | [07](docs/07_COUT_PERFORMANCES.md) |
| Poussée / poids | ≈ 1,4 (poussée statique 450–550 g) | [07](docs/07_COUT_PERFORMANCES.md) |
| Plein gaz | ≈ 11 A / 120 W (à vérifier au wattmètre) | [07](docs/07_COUT_PERFORMANCES.md) |
| Autonomie | ≈ 8–12 min en vol mixte | [07](docs/07_COUT_PERFORMANCES.md) |
| Masse maximale | bon jusqu'à ~450 g, limite dure ~500 g (limitée par l'atterrissage) | [07](docs/07_COUT_PERFORMANCES.md) |
| Coût | avion + consommables ≈ 140–255 € (≈ 195 € typique) ; télécommande ≈ 12–40 € ; options ≈ 65–100 € | liste d'achats du 11/12 |

Le coût annoncé le 27/11 (≈ 110–170 € avion seul, 150–250 € tout compris) ne comptait pas le filament,
la colle, le BEC séparé ni la rallonge d'antenne ; la liste d'achats du 11/12 est la référence.

## 3. Décisions prises

1. **Liaison radio** : nRF24L01 (Wi-Fi et Bluetooth écartés) ; module **PA+LNA** nécessaire pour 200 m.
2. **Format** : Mirage 50 cm, 12 pièces (après une aile volante 1 m et un Mirage 70 cm abandonnés).
3. **Propulsion** : hélice propulsive arrière plutôt qu'un EDF ; hélice repliable 7×4 ⇒ moteur ~1400 KV
   (une 7×4 sur 2300 KV détruirait l'ESC 20 A).
4. **Train** : seulement pour l'atterrissage ; décollage lancé main.
5. **v3** : nez refait par révolution, train tricycle rentrant, 5 servos placés, jonction de fuselage à x = 172.
6. **Centrage** : pas de lest au nez (simulation du 04/12). Premiers vols au CG 398, puis reculer la batterie
   progressivement (jusqu'à +40 mm, CG ≈ 406) en vérifiant au vol plané.

## 4. Ce qui est fait

| Élément | Où |
|---|---|
| Modèle 3D paramétrique CadQuery v3 (STEP + STL, 12 pièces vérifiées sans interférence) | [cao/mirage50.py](cao/mirage50.py) |
| Nomenclature et prix | [docs/01_NOMENCLATURE.md](docs/01_NOMENCLATURE.md) |
| Spécification électronique et firmware (brochage, radio, sécurités, séquence atterrissage) | [docs/02_ELECTRONIQUE_FIRMWARE.md](docs/02_ELECTRONIQUE_FIRMWARE.md) |
| Notice d'impression et de montage | [docs/03_NOTICE_FABRICATION.md](docs/03_NOTICE_FABRICATION.md) |
| Proposition de placement des servos | [docs/04_SERVOS.md](docs/04_SERVOS.md) |
| Maquette d'aspect 1:3 / 1:4 / 1:5 (STL), 1:5 imprimée et pesée (≈ 10 g) | [docs/05_MAQUETTE.md](docs/05_MAQUETTE.md), [maquette/](maquette/) |
| Bilan masse, centrage, vitesses mini, virage | [docs/06_MASSE_CENTRAGE.md](docs/06_MASSE_CENTRAGE.md) |
| Coût et performances | [docs/07_COUT_PERFORMANCES.md](docs/07_COUT_PERFORMANCES.md) |
| Schéma des connexions électriques et mécaniques | [docs/08_SCHEMA_CONNEXIONS.html](docs/08_SCHEMA_CONNEXIONS.html) |
| Simulation aérodynamique (CFD OpenFOAM 30/40/60/80 km/h, XFoil, VLM, circuit d'air interne) | [docs/simulation/index.html](docs/simulation/index.html), [simulation/](simulation/) |
| Liste d'achats détaillée à cocher (11/12) | dossier du projet (`liste-achats/09_LISTE_ACHATS.md`), pas encore dans le dépôt |

### Ce que la simulation a appris (04/12)
- Foyer ≈ 463 mm → marge ≈ 22 % : lest inutile.
- L'air entre par les entrées, traverse la soute par les fenêtres (x 300–330) et ressort à ~80 % par le puits
  du train avant (≈ 5 L/s à 60 km/h). Une trappe étanche sur ce puits ferait chuter le débit à ~1 L/s.
- L'ESC dans le nez (x ~111) est mal ventilé ; entre les fenêtres il recevrait 3–4 fois plus d'air.
- Les entrées d'air n'avalent qu'environ la moitié de l'air capté.

## 5. Points ouverts

| # | Point | Options | Statut |
|---|---|---|---|
| 1 | **Antenne nRF24** : antenne prévue sur le dos à x = 400, module dans le nez (x 60–89) | rallonge coaxiale IPEX→SMA ~33 cm, ou déplacer le module près de x = 400 | à trancher |
| 2 | **Servos** : élevons à y = ±110 (au lieu de ±79), servos de train principal tournés de 90°, berceau du servo de train avant | proposition du 27/11 appliquée dans `cao/mirage50.py` ; 00 et 03 indiquent encore ±79 | à valider |
| 3 | **Position de l'ESC** | rester dans le nez ou passer entre les fenêtres (mieux refroidi) | suggestion |
| 4 | **Moteur** : choix précis (≤ 35 g, Ø d'axe) puis moyeu d'hélice repliable assorti | — | avant commande |
| 5 | **BEC** : BEC séparé 5 V 3 A inutile si celui de l'ESC fait ≥ 3 A | — | avant commande |
| 6 | **Masse réelle** : peser une pièce 1:1 en LW-PLA et comparer au slicer | — | à faire |

## 6. Reste à faire

- Commander les composants (liste d'achats du 11/12).
- Tringlerie servos ↔ jambes de train, fins de course ; trappes de train (absentes) ; berceaux ESP32/nRF/ESC/servo avant.
- **Télécommande** : matériel et boîtier, non conçus.
- **Firmware** avion et télécommande : spécifié dans 02, pas encore écrit.
- Banc moteur au wattmètre (poussée, courant).
- Impression, montage, pesée réelle, centrage.
- Essais : portée au sol (≥ 300 m sans failsafe), vol plané, premier vol au CG 398.
- Vérifier la réglementation DGAC (aéromodélisme) avant de voler.

## 7. Liens

- Bilan masse / centrage (Claude Doc) : https://claude.ai/artifact/CJBoS5R6v6QBnZAXu89EBg
- Schéma des connexions : https://claude.ai/artifact/THbzjfYRd3m9qkKZfFELrX
- Simulation aérodynamique : https://claude.ai/artifact/C8iuhYZBoCVvWpDZjCPyC2
- Pull requests fusionnées : [#1 documents](https://github.com/Iscapi/Projet_avion/pull/1),
  [#2 schéma des connexions](https://github.com/Iscapi/Projet_avion/pull/2),
  [#3 simulation](https://github.com/Iscapi/Projet_avion/pull/3)
