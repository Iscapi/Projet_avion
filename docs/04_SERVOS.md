# Placement des servos — Mirage 50 (v3) — proposition du 27/11/2026

Repère habituel : x vers l'arrière depuis la pointe du nez, y vers la droite, z vers le haut, mm.

![Vue de dessus](img/servos_vue_dessus.png)

## En bref
| Servo | Rôle | Position | Changement proposé |
|---|---|---|---|
| S1 | train avant | soute, sur l'axe, x 153–175 | aucun déplacement ; ajouter un berceau et un levier |
| S2 / S3 | train principal D / G | sous l'aile, x 395–418, y = ±66 | même logement, **servo tourné de 90°** (axe vers l'arrière) |
| S4 / S5 | élevons D / G | sous l'aile, x 500–523 | **y = ±79 → ±110** (déjà appliqué dans `mirage50.py` : `SERVO_Y = 110`) |

## 1. Élevons (S4/S5)
- **Pourquoi décaler vers y = 110 :** l'élevon va de y = 45 à 236 (191 mm de long, en LW-PLA, peu rigide en torsion).
  Avec le guignol à y = 79 il est attaqué à 18 % de sa longueur : le bout se tord et flotte.
  À y = 110, on est à 34 %, plus près du milieu : moins de torsion, moins de jeu au saumon.
- **Place disponible :** épaisseur de l'aile à x 500–523 : 18 mm à y = 79, 18 mm à y = 110 (vérifié sur le modèle).
  Pas d'interférence : le puits de roue est à x 424–446, les goupilles d'aile à x 440–460.
  Le passage de fils à x = 511 s'allonge tout seul (il suit `SERVO_Y`) ; les prises restent à l'emplanture x 505–517.
- **Montage :** servo couché sur le flanc, axe de sortie selon y, palonnier qui sort sous l'aile et tourne dans le plan x-z.
  Tringle en corde à piano Ø1 mm (ou jonc carbone Ø1,5 avec embouts en corde à piano), longueur ≈ 100 mm,
  bien droite et parallèle à x. Côté servo : pli en Z ; côté guignol : chape ou EZ-connecteur pour régler le neutre.
- **Guignol :** sous l'élevon (la charnière est sur l'extrados), trou à ≈ 8–10 mm sous l'axe de charnière.
  Palonnier : trou à ≈ 8 mm de l'axe → ±20° de gouverne pour environ ±20–25° de servo, finition dans le code.
- **Centrage :** aucun effet (seul y change).

## 2. Train principal (S2/S3)
- La jambe pivote autour d'un axe **selon x** (x = 426 → 444, y = ±48) et bascule dans le plan **y-z** vers le saumon.
  Un servo couché « axe selon y » ferait tourner son palonnier dans le plan x-z : pas dans le même plan que la jambe,
  il faudrait un renvoi d'angle.
- **Proposition :** même logement 23 × 22 mm, mais servo tourné de 90° (sa longueur selon y, **axe de sortie vers l'arrière**).
  Son palonnier tourne alors dans le plan y-z, comme la jambe.
- **Tringlerie :** la corde à piano de la jambe dépasse à l'avant du palier (x ≈ 424) et est pliée en levier (≈ 8 mm).
  Tringle courte (≈ 20 mm) en Z entre palonnier (x ≈ 420) et ce levier : quadrilatère presque parallélogramme, 90° ↔ ~90°.
- **Verrouillage train sorti :** régler pour qu'en position sortie le palonnier et la tringle soient **alignés (point mort)** :
  les chocs d'atterrissage poussent alors dans l'axe de la tringle et ne remontent pas dans les pignons du servo.
  Servos à pignons métal conseillés (déjà dans la nomenclature).
- Montés en miroir, S2 et S3 peuvent partager une sortie PWM (voir `02_ELECTRONIQUE_FIRMWARE.md`).
- **Centrage :** aucun effet (servo au même endroit, x ≈ 406, quasiment sur le CG).

## 3. Train avant (S1)
- Pivot selon y à x = 150, z = −6 ; la jambe bascule dans le plan x-z vers l'avant.
- Servo couché sur le flanc dans la soute (x 153–175, axe de sortie selon y) : son palonnier tourne déjà dans le bon plan.
- Levier vertical (≈ 8 mm) plié sur l'axe de pivot, vers le haut ; tringle ≈ 15–20 mm vers le palonnier. Même règle du point mort train sorti.
- **À ajouter au modèle :** un petit berceau sur le plancher (deux joues + vis Ø2) — non modélisé aujourd'hui.
- Hauteur intérieure de soute à cet endroit ≈ 37 mm : le servo couché (≈ 12 mm) laisse la place pour l'ESC devant et la batterie derrière (x ≥ 190).

## 4. Effet des servos sur le centrage
Moments autour du CG visé (x = 398), servos de 5 g :

| Servo | x | Masse | Bras | Moment |
|---|---|---|---|---|
| S1 train avant | 164 | 5 g | −234 | −1 170 g·mm |
| S2+S3 train principal | 406 | 10 g | +8 | +80 g·mm |
| S4+S5 élevons | 511 | 10 g | +113 | +1 130 g·mm |
| **Total** | | 25 g | | **≈ +40 g·mm → 0,1 mm de CG** |

Les servos s'équilibrent presque. Avancer les servos d'élevons de 40 mm ne ferait gagner que ≈ 1 mm de CG
(≈ 1 g de lest au nez) au prix de tringles de 140 mm qui fléchissent : **ça ne vaut pas le coup**.
Le placement des servos n'est donc pas un levier pour le problème de centrage (lest ou place, décision en attente).

## 5. Reste à faire (modèle)
- Berceau du servo de train avant.
- Fentes de sortie de palonnier sous l'aile si besoin (le logement est ouvert par-dessous, ça devrait suffire).
- Leviers en corde à piano : à plier et ajuster à la main, fins de course réglées dans le firmware.
