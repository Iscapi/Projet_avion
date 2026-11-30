# Mirage 50 (v3) — avion RC style Mirage 2000 imprimé en 3D

Envergure 500 mm, longueur 671 mm (+ moteur), surface 12,2 dm², flèche 58°, masse en vol ≈ 340 g.
Nez pointu et lisse (révolution d'une ogive de Von Kármán), dessous plat, demi-cônes d'entrée d'air.
Ailes et dérive démontables. Train tricycle rentrant, utilisé pour l'atterrissage.
Décollage : lancé à la main (train rentré). Atterrissage : sur roues, hélice repliable arrêtée.

## Électronique et propulsion
- Moteur brushless 22xx **~1400 KV** (fixation 4 × M3 en carré 16 × 16 mm), en **propulsif**
- Hélice **repliable 7×4** propulsive + cône/support de pales adapté à l'axe moteur
- ESC 20 A avec frein moteur activé (« brake on stop »), LiPo 3S 850 mAh (≈ 57 × 31 × 23 mm, ≈ 70 g)
- 5 servos 5 g : 2 élevons + 3 pour le train
- ESP32-C3 SuperMini + nRF24L01 — 6 sorties PWM utilisées (ESC + 5 servos), soit toutes celles du C3

### Pourquoi un moteur de plus faible KV ?
La puissance absorbée par une hélice croît comme diamètre⁴ × pas × vitesse³.
Une 7×4 absorbe environ 4 fois plus qu'une 5×4 à la même vitesse : sur un 2300 KV en 3S
(≈ 21 000 tr/min), elle demanderait ≈ 500 W, soit ≈ 45 A → moteur et ESC 20 A détruits.
Avec ~1400 KV (≈ 13 000 tr/min), la 7×4 consomme ≈ 120 W, soit ≈ 11 A, pour une poussée d'environ
450–500 g : largement assez pour 340 g, avec un meilleur rendement (grande hélice lente).
(Valeurs estimées : vérifier au wattmètre au premier essai.)

## Fichiers
- `export/modifiable/` : une pièce STEP par corps, **non découpée** — à ouvrir dans SolidWorks ou Fusion 360.
- `export/impression/` : 12 STL pour un plateau de 256 × 256 mm.
- `mirage50.py` : modèle paramétrique (CadQuery). Modifier les cotes en tête de fichier puis
  `python3 mirage50.py`. Dépendances : `pip install cadquery trimesh`.

## Les 12 pièces
| Pièce | Taille max | Orientation conseillée |
|---|---|---|
| fuselage_1 (nez, pare-brise, puits du train avant) | 172 mm | debout, pointe vers le haut |
| fuselage_2 (soute batterie, emplanture d'aile) | 253 mm | debout, ou à plat sur le ventre |
| fuselage_3 (emplanture d'aile, mortaise de dérive) | 246 mm | debout, ou à plat sur le ventre |
| aile_D1 / aile_G1 (avant, train principal + servo) | 169 mm | debout sur la face de coupe |
| aile_D2 / aile_G2 (arrière, languette, servo d'élevon) | 226 mm | debout sur la face de coupe |
| elevon_D / elevon_G | 191 mm | à plat |
| derive | 168 mm | à plat |
| trappe (avec verrière) | 142 mm | à plat |
| support_moteur | 32 mm | à plat, PETG ou PLA rempli à 40 % ou plus |

LW-PLA : 1 périmètre, 0 % de remplissage, 2 à 3 couches pleines sur les faces de coupe.

## Train d'atterrissage (tricycle rentrant)
| | Train avant | Trains principaux |
|---|---|---|
| Position du pivot | x = 150 mm, dans le nez | x = 435 mm, y = ±48 mm, dans l'aile démontable |
| Hauteur ventre → sol | 49 mm | 45 mm |
| Jambe (pivot → axe de roue) | 51 mm | 48 mm |
| Rentrée | vers l'avant, roue debout dans le nez | vers le saumon, roue couchée dans l'aile |
| Roue | Ø20 × 8 mm (mousse ou EPDM) | Ø20 × 8 mm |
| Axe de pivot | corde à piano Ø1,5, dans les 2 paliers du plancher | corde à piano Ø1,5, trou selon x |
| Voie | — | 96 mm |

Les jambes sont en corde à piano Ø1,5 mm, pliées en L : une branche sert d'axe de pivot, l'autre de jambe,
et un petit levier soudé ou ligaturé reçoit la tringle du servo. Réglez les fins de course dans le code
(train sorti = jambe verticale, rentré = jambe à 90°). Pas de trappes de train dans cette version.

## Emplacements des servos et de l'électronique
| Élément | Emplacement (x depuis la pointe du nez) |
|---|---|
| Servos d'élevons | logements sous l'aile, x 500–523, y = ±79 |
| Servos de train principal | logements sous l'aile, x 395–418, y = ±66 |
| Servo de train avant | dans la soute, sur l'axe, x 153–175, juste derrière le pivot |
| ESP32-C3 + nRF24 | debout côte à côte dans le nez, x 60–89 |
| ESC | à plat au-dessus du puits de roue avant, x 98–123 |
| Batterie | sous la verrière, x 190–247 (centre 218), calée 3 mm au-dessus du plancher |
| Antenne nRF24 | sortie verticale sur le dos à x = 400 mm |

Les fils des servos d'aile passent par des gaines jusqu'à des logements de prises à l'emplanture
(x 400–412 pour le train, x 505–517 pour l'élevon) : on débranche avant de retirer l'aile.

## Fixations et quincaillerie
| Liaison | Système | À prévoir |
|---|---|---|
| Tronçons de fuselage (2 jonctions, x = 172 et 425) | goupilles Ø3 dans bossages + colle | 9 goupilles de 20 mm (jonc carbone Ø3) |
| Tronçons d'aile (avant/arrière) | 2 goupilles Ø3 par aile + colle | 4 goupilles de 20 mm |
| Aile ↔ fuselage (démontable) | clé arrière = longeron Ø3 ; clé avant Ø3 ; languette + vis M3 verticale | 2 joncs Ø3 × 190 mm, 2 joncs Ø3 × 40 mm, 2 vis M3 × 20 (nylon), 2 écrous M3 |
| Dérive (démontable) | tenon dans le dos + vis M3 transversale | 1 vis M3 × 40 + écrou |
| Trappe / verrière | 4 aimants sur rails | 8 aimants néodyme 3 × 2 mm |
| Train | pivots en corde à piano | corde à piano Ø1,5 (≈ 40 cm), 3 roues Ø20, 3 tringles |

## Centrage
- **Centre de gravité : x = 398 mm depuis la pointe du nez** (repères sous l'emplanture, y = ±35).
- Valeurs estimées : peser l'avion, ajuster la batterie (±40 mm de débattement), puis vol plané d'essai.

## Atterrissage
Approche moteur coupé (frein ESC → l'hélice s'arrête et se replie), train sorti, toucher sur les roues
principales à ~8–10° de cabré. Piste lisse (bitume, herbe très rase).
