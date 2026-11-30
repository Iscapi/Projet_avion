# Mirage 50 — masse, centrage et vitesses

> Export du document Claude du 26/11/2026 : https://claude.ai/artifact/CJBoS5R6v6QBnZAXu89EBg
> (la version en ligne reste la référence si elle est modifiée).

Masse estimée ≈ 360 g avec un CG à x ≈ 398 mm, pile sur la cible. Décrochage vers 8 m/s (≈ 30 km/h). Le cercle de 100 m de rayon ne demande que 13 à 22° d'inclinaison : aucun problème.

## 1. Masse et centrage

Masse totale estimée **≈ 360 g** (et non 340 g) et CG à **x ≈ 398 mm** avec la batterie à sa place nominale (centre 218), soit une marge statique de 12 %. La cellule a été calculée sur le modèle v3 régénéré (surface STL × 0,45 mm × 0,65 g/cm³, position = centre des surfaces).

| Élément | Masse (g) | x (mm) | Source |
|---|---|---|---|
| fuselage_1 | 7,6 | 112 | modèle |
| fuselage_2 | 30,0 | 305 | modèle |
| fuselage_3 | 25,5 | 536 | modèle |
| aile_D1 + aile_G1 | 17,0 | 398 | modèle |
| aile_D2 + aile_G2 | 37,8 | 541 | modèle |
| élevons D + G | 8,2 | 639 | modèle |
| dérive | 7,7 | 572 | modèle |
| trappe | 4,1 | 215 | modèle |
| support moteur (PETG) | 2,6 | 672 | modèle (volume) |
| couches pleines, colle, marge (+8 %) | 11,3 | 450 | hypothèse |
| **Cellule imprimée** | **152** | **450** | |
| moteur 22xx + 4 vis | 32 | 683 | estimation |
| hélice repliable + cône | 10 | 706 | estimation |
| ESC 20 A | 8 | 111 | doc |
| fils moteur ESC → moteur (3 × 56 cm, 20 AWG) | 9 | 390 | estimation |
| LiPo 3S 850 | 70 | 218 | doc |
| XT30 + fils batterie | 5 | 165 | estimation |
| servos élevons (2) | 10 | 512 | doc |
| servos train principal (2) | 10 | 407 | doc |
| servo train avant | 5 | 164 | doc |
| rallonges servos, tringles, charnières | 10 | 400 | estimation |
| ESP32-C3 + nRF24 PA+LNA + composants | 13 | 78 | estimation |
| antenne + câble | 3 | 330 | estimation |
| train avant (roue, jambe, tringle) | 3 | 150 | estimation |
| trains principaux (2) | 7 | 435 | estimation |
| carbone (longerons, clés, 13 goupilles) | 8 | 492 | calculé |
| vis aile/dérive, aimants | 5 | 450 | estimation |
| **Total** | **≈ 360** | **398,2** | |

CG visé x = 397,9 mm, foyer x = 433,6 mm, CMA 298 mm. L'écart estimé est donc nul, mais l'incertitude réelle est d'environ ± 8 mm.

**Plage de la batterie : problème vers l'avant.** J'ai testé dans le modèle une boîte 57 × 31 × 23 mm décalée par pas de 5 mm. Vers l'arrière, elle passe jusqu'à +40 mm. Vers l'avant, elle touche la structure dès −10 mm (bossages de goupilles à x = 172 et rétrécissement du nez), et le servo de train avant (x 153–175) bloque aussi. La plage utile est donc **−5 / +40 mm**, et non ± 40.

| Position batterie | CG (mm) | Marge statique |
|---|---|---|
| −5 mm (maxi avant) | 397,2 | 12,3 % |
| nominale | 398,2 | 11,9 % |
| +40 mm (maxi arrière) | 406,0 | 9,3 % |

Conclusion : si l'avion réel est un peu lourd de l'arrière (moteur plus lourd, cellule plus lourde), la batterie ne pourra pas compenser. Il faudra du lest au nez : **environ 1 g à x ≈ 55 mm par mm de CG à avancer**. Ordres de grandeur :

- +5 g au moteur ou à l'hélice → CG +4 mm → 4 g de lest.
- Cellule +15 % (≈ +20 g, centrée à 450) → CG +3 mm → 3 g de lest.
- Batterie 3S 850 de 80 g au lieu de 70 g → CG −5 mm (favorable).

Pour les premiers vols, je conseille un CG un peu avant, vers x = 392 (marge 14 %) : environ 6 g de lest dans le nez. La batterie reculera ensuite pour affiner. Une alternative propre est de prévoir de la place devant la batterie (servo de train avant déplacé ou bossages de x = 172 réduits) pour retrouver une vraie course vers l'avant.

## 2. Vitesse minimale

Le décrochage se situe vers **7,7 à 8,9 m/s (28 à 32 km/h)** à 360 g, avec une valeur probable de **8,2 m/s (30 km/h)**. Charge alaire 29,6 g/dm², ρ = 1,225 kg/m³, S = 12,15 dm².

Un delta d'allongement 2 peut monter à CL ≈ 1 vers 30° d'incidence grâce aux tourbillons d'apex. Mais avec un profil reflex, des élevons braqués vers le haut pour équilibrer et une marge de 12 %, le CL max *équilibré* réaliste est de 0,6 à 0,8.

| CL max équilibré | Vs à 340 g | Vs à 360 g |
|---|---|---|
| 0,6 (prudent) | 8,6 m/s (31 km/h) | 8,9 m/s (32 km/h) |
| 0,7 (probable) | 8,0 m/s (29 km/h) | 8,2 m/s (30 km/h) |
| 0,8 (optimiste) | 7,5 m/s (27 km/h) | 7,7 m/s (28 km/h) |

**Approche conseillée : 1,3 × Vs ≈ 11 m/s (≈ 40 km/h)**, train sorti, moteur coupé.

**Toucher limité par la queue.** Avec 45 mm sous le ventre au train principal (x = 435) et la queue à x ≈ 671–700, la queue touche le sol vers 10° de cabré. À 10°, un delta d'allongement 2,06 ne donne que CL ≈ 0,45–0,5 (pente de portance ≈ 0,046 /°). Le toucher se fera donc vers **9,5–10 m/s (35 km/h)**, plus vite que le décrochage. Sans frein, il faut compter plusieurs dizaines de mètres de roulage sur une piste lisse.

## 3. Cercle de 100 m de rayon

**Oui, très largement.** À une croisière réaliste de 15 m/s (54 km/h), il suffit de 13° d'inclinaison et d'un facteur de charge de 1,03. La vitesse de décrochage en virage ne monte qu'à 8,3 m/s : on vole à 1,8 fois cette vitesse.

Formules : tan φ = V² / (g R), n = 1 / cos φ, Vs virage = Vs × √n (avec Vs = 8,2 m/s, CL max 0,7, 360 g).

| Vitesse | Inclinaison | Facteur de charge n | Vs en virage | CL demandé |
|---|---|---|---|---|
| 11 m/s (approche) | 7° | 1,01 | 8,3 m/s | 0,40 |
| 15 m/s (croisière) | 13° | 1,03 | 8,3 m/s | 0,22 |
| 20 m/s (≈ plein gaz) | 22° | 1,08 | 8,6 m/s | 0,13 |
| 25 m/s (piqué) | 32° | 1,19 | 9,0 m/s | 0,09 |

La vitesse de croisière de 15 m/s vient de l'hélice 7×4 à ~13 000 tr/min, dont la vitesse de pas théorique est d'environ 22 m/s.

**Rayon minimal raisonnable : environ 20–25 m** (15 m/s, 45°, n = 1,4, CL 0,30). En serrant à 60° (n = 2) on descend vers 13 m à 15 m/s, mais un delta d'allongement 2 perd alors beaucoup de vitesse par traînée induite. La limite théorique au décrochage tend vers Vs²/g ≈ 7 m, sans intérêt pratique.

Sur un cercle de 100 m, ce n'est donc pas l'aérodynamique qui limite, mais la vue et la radio. Si le cercle passe au-dessus de toi, l'avion s'éloigne jusqu'à 200 m, la limite visée pour la liaison. À cette distance, un avion de 50 cm devient très difficile à orienter à l'œil. Un cercle centré sur toi garde l'avion à 100 m, ce qui est plus confortable. Par vent, l'inclinaison varie au cours du tour (vitesse sol plus grande vent arrière), sans poser de problème à ces niveaux.

## 4. Hypothèses et vérifications

- La masse de la cellule suppose du LW-PLA expansé à 0,65 g/cm³ en 1 périmètre de 0,45 mm. Une température plus basse donne un filament plus dense : **peser chaque pièce imprimée** et comparer au tableau.
- Moteur (30 g), hélice (10 g), fils et câblage sont des estimations. **Peser le groupe moteur avant de le monter** : c'est l'élément le plus influent (1 g au moteur = 0,8 mm de CG).
- La position réelle des fils moteur dépend du routage ; avec l'ESC dans le nez, ils pèsent ≈ 9 g sur toute la longueur.
- Le foyer (x = 434) est une estimation de type « 25 % de la CMA », sans effet du fuselage. Le vol plané d'essai reste la vraie validation.
- CL max non mesuré : prendre 0,6 tant que les premiers vols ne l'ont pas confirmé.
- Rentrer le train avant déplace 3 g de 50 mm vers l'avant : effet sur le CG ≈ 0,4 mm, négligeable.

**Procédure de centrage** : avion complet, train sorti, batterie en place, poser sur deux doigts aux repères x = 398 (y = ± 35). Si l'arrière descend, ajouter du lest au nez (≈ 1 g par mm). Si le nez descend, reculer la batterie.
