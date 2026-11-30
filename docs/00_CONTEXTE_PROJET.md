# Projet avion RC « Mirage 50 » — document de reprise

> À lire en premier dans toute nouvelle conversation. État au 26/11/2026 (version de conception **v3**).
> Fichiers associés dans le projet :
> `01_NOMENCLATURE.md` (achats), `02_ELECTRONIQUE_FIRMWARE.md` (câblage, radio, code),
> `03_NOTICE_FABRICATION.md` (impression, montage), `mirage50.py` (modèle 3D paramétrique CadQuery).

## 1. Qui, quoi, contraintes
- Auteur : Rémy, étudiant BUT GEII 2e année (IUT de Cachan), stage à l'Innovlab (FabLab de l'IUT).
  À l'aise en embarqué (ESP32, SPI, FreeRTOS), firmware + appli PC. Conversation en **français**.
- Objectif : avion RC **style Mirage 2000**, imprimé en 3D, électronique et radiocommande faites maison.
- Logiciel CAO : **SolidWorks** (préféré), Fusion 360 possible. Les fichiers STEP sont livrés pour ça.
- Imprimante : plateau **256 × 256 mm** (type Bambu Lab). Préférence : **peu de pièces, plus grosses**.
- Distance de vol visée : **≤ 200 m**.

## 2. Historique des décisions (pour ne pas refaire le chemin)
1. Départ : ESP32 + servos + brushless. Liaison radio : Wi-Fi et Bluetooth écartés (portée, reconnexion),
   ESP-NOW ou **nRF24L01** retenus. Rémy possède des nRF24L01 **sans antenne externe** → insuffisant pour
   200 m en vol ; conseil : module **nRF24L01+PA+LNA** au moins côté télécommande (idéalement des deux côtés).
2. Propulsion envisagée au début : SunnySky X2212 980KV + Hobbywing Skywalker 40A + LiPo 3S 2200
   (dimensionnée pour un avion ~800 g). **Plus adaptée à la taille actuelle** (voir §4).
3. Conception 3D v0 : aile volante delta 1 m (malentendu) → abandonnée : Rémy voulait un **chasseur type Mirage/Rafale**.
4. Mirage 70 cm (70 cm, X2212 propulsif, 23 pièces) → réduit car trop grand.
5. Comparatif propulsion pour avoir un train : EDF 64 mm (+190–290 €) / hélice arrière sans train / hélice arrière
   + grand train → **choix : hélice propulsive arrière**.
6. **Mirage 50** (50 cm, électronique légère, plateau 256 mm, 12 pièces).
7. v2 : nez pointu, dessous plat, demi-cônes d'entrée d'air sur paroi, ailes démontables en 2 pièces/côté,
   tronçons à goupilles, dérive démontable. (Aile d'un seul tenant impossible sur plateau 256 mm.)
8. Train : avec une hélice propulsive 5", il faudrait ~105 mm de garde au sol pour décoller → impossible.
   **Décision : train utilisé uniquement à l'atterrissage** ; décollage lancé main, train rentré ;
   à l'atterrissage moteur coupé + **hélice repliable** → garde au sol 45–50 mm suffit (seule la queue limite).
   Hélice repliable 7×4 ⇒ moteur **~1400 KV** au lieu de 2300 KV (voir §4).
9. v3 (actuelle) : nez refait par révolution (plus de creux, pointe pleine, plus de trou de Pitot),
   train tricycle rentrant, 5 servos placés, implantation revue pour le centrage, 1re jonction de fuselage à x = 172.

## 3. Conception actuelle (v3)
Repère du modèle : **x vers l'arrière, 0 = pointe du nez** ; y vers la droite ; z vers le haut ; mm.

| Grandeur | Valeur |
|---|---|
| Envergure × longueur | 500 × 671 mm (+ moteur) |
| Aile | delta, flèche BA 58°, corde emplanture 443 mm (BA à x = 214), saumon 43 mm, bord de fuite droit x = 657 |
| Profil | MH 46 (reflex, M. Hepperle) aminci à 65 % → ~7,4 % d'épaisseur |
| Surface / allongement | 12,2 dm² / 2,06 |
| CMA / foyer estimé | 298 mm / x = 434 mm |
| **Centre de gravité visé** | **x = 398 mm** (marge statique 12 %) — repères sous l'emplanture à y = ±35 |
| Masse en vol estimée | ≈ 340 g → ≈ 28 g/dm² |
| Fuselage | radôme ogive de Von Kármán (L 175, Ø44), corps 46 × 50 mm, queue 30 × 30, **dessous plat à z = −18** |
| Entrées d'air | x 200 → 457, paroi intérieure plane à y = ±22,5, demi-cônes Ø14 × 27 ; débouchent dans la soute (refroidissement ESC) |
| Gouvernes | 2 élevons, charnière adhésive sur l'extrados à x = 621, y 45 → 236, débattement ±20° |
| Dérive | démontable, tenon dans le dos + vis M3 transversale à x = 530 |
| Trappe | verrière + dos, x 143 → 285, 4 aimants 3×2 mm sur rails ; pare-brise fixe |
| Ailes | démontables à y = ±42 : clé arrière = longeron carbone Ø3 (x = 571), clé avant Ø3 (x = 380), languette + vis M3 verticale (x = 465, y = ±33) |
| Train | tricycle rentrant, roues Ø20 × 8, jambes corde à piano Ø1,5 (détails §5) |
| Propulsion | moteur 22xx ~1400 KV en propulsif au bout du fuselage (x = 671, axe z = −3), hélice **repliable 7×4** |

### Pièces imprimées (12, toutes ≤ 256 mm)
fuselage_1 (0–172), fuselage_2 (172–425, avec emplanture), fuselage_3 (425–671), aile_D1/G1 (avant, x < 450),
aile_D2/G2 (arrière), elevon_D/G, derive, trappe, support_moteur. Cellule imprimée ≈ 140 g en LW-PLA.

## 4. Propulsion et électronique retenues
| Élément | Choix | Masse |
|---|---|---|
| Moteur | brushless 22xx ~1400 KV, fixation M3 carré 16 × 16 | ~30 g |
| Hélice | repliable 7×4 propulsive (ex. Aeronaut CAM Carbon 7x4) + support/cône | ~10 g |
| ESC | 20 A, BLHeli_S, **frein moteur activé** | ~8 g |
| Batterie | LiPo 3S 850 mAh (~57 × 31 × 23 mm), XT30 | ~70 g |
| Servos | 5 × 5 g (2 élevons, 3 train) | 25 g |
| Contrôleur | **ESP32-C3 SuperMini** | ~4 g |
| Radio | nRF24L01 (PA+LNA conseillé) | ~6 g |

Pourquoi ~1400 KV : puissance absorbée ∝ D⁴ × pas × n³ ; une 7×4 sur 2300 KV 3S (~21 000 tr/min) ≈ 500 W / 45 A
→ destruction ESC 20 A. À ~1400 KV (~13 000 tr/min) : ≈ 120 W / 11 A, poussée ≈ 450–500 g. **Estimations à vérifier au wattmètre.**

## 5. Implantation (x depuis la pointe du nez)
| Élément | Position |
|---|---|
| ESP32-C3 + nRF24 | debout côte à côte dans le nez, x 60–89 |
| ESC | à plat au-dessus du puits de roue avant, x 98–123 |
| Train avant | pivot x = 150, z = −6 (axe selon y, paliers sur le plancher) ; jambe 51 mm ; rentre vers l'avant, roue debout dans le nez ; garde au sol 49 mm |
| Servo de train avant | dans la soute, sur l'axe, x 153–175 |
| Batterie | sous la verrière, x 190–247 (centre ≈ 218), calée 3 mm au-dessus du plancher (coins vs parois rondes) |
| Antenne nRF24 | sortie verticale sur le dos, x = 400, y = 7 |
| Trains principaux | pivot x = 435, y = ±48 dans l'aile (axe selon x) ; jambe 48 mm ; rentrent vers le saumon, roue couchée dans un puits (centre y = ±95,6) ; garde au sol 45 mm ; voie 96 mm |
| Servos de train principal | sous l'aile, x 395–418, y = ±66 ; prises à l'emplanture x 400–412 |
| Servos d'élevons | sous l'aile, x 500–523, y = ±79 ; prises à l'emplanture x 505–517 |
| Moteur | x = 671 → ~700, axe z = −3 |

Vérifié sur le modèle (v3) : aucune interférence entre pièces ; batterie, électronique, servos, roues rentrées et
jambes sorties libres ; trous de vis/clés/goupilles alignés ; 12 STL étanches.

## 6. Ce qui n'est PAS encore fait (pistes pour la suite)
- Tringlerie servos ↔ jambes de train (leviers en corde à piano) — non modélisée ; fins de course à régler.
- Trappes de train (absentes).
- Choix précis du moteur ~1400 KV et vérification de la poussée/courant au banc.
- **Télécommande** (matériel + boîtier) : non conçue.
- **Firmware** avion + télécommande : spécifié dans `02_ELECTRONIQUE_FIRMWARE.md`, pas écrit.
- Fixation de l'ESP32/nRF/ESC/servo avant (berceaux) : à ajouter si besoin.
- Pesée réelle, centrage, vol plané d'essai, test de portée au sol (≥ 300 m sans failsafe).
- Réglementation : vérifier les règles DGAC (aéromodélisme) avant de voler.

## 7. Comment reprendre le modèle 3D
- `python3 mirage50.py` régénère tout dans `./export` (STEP modifiables par corps + STL découpés).
  `python3 mirage50.py --info` : dimensionnement seul. Dépendances : `pip install cadquery trimesh`.
- Tous les paramètres sont en tête du fichier (sections commentées). Modifier une cote → relancer.
- Dans SolidWorks : importer les STEP de `export/modifiable/` (corps solides, sans arbre ; édition directe).
- Le script vérifie implicitement la découpe ≤ 256 mm via `FUSE_CUTS`, `WING_CUT_X`, `JOINT_Y`.
- Méthode de contrôle utilisée : export STL + `trimesh` (étanchéité, dimensions, masse ≈ surface × 0,45 mm × 0,65 g/cm³
  pour LW-PLA 1 périmètre), et `Solid.isInside()` sur des points pour tester les volumes libres.
