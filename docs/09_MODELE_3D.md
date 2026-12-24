# Modèle 3D des mécanismes et équipements (23/12/2026)

Modèle interactif (3D Builds) : https://claude.ai/artifact/31bLq6JMQMde3bRM8PNqNj
La cellule y est importée depuis `cao/mirage50.py`, qui reste la référence.
Repère : x vers l'arrière depuis la pointe du nez, y à droite, z vers le haut, mm.

## Ce qui change par rapport à 04_SERVOS.md
| Élément | Position | Détail |
|---|---|---|
| Servos d'élevons | axe x 517, z −9,4 ; palonnier à y ±120,7 | logement à la taille SG90 ; l'ES9051 s'y monte avec une cale imprimée qui garde le même axe |
| Tringles d'élevons | Ø1, x 517 → 621 | bras 12 mm au servo, 13 mm sous la charnière : ±22° de servo → ±20° d'élevon |
| Servos de train principal (ES9052MD) | axe x 417, y ±68, z −12, vers l'arrière | palonnier 10 mm, levier 6 mm, entraxe de tringle 13,0 mm ; 68° de servo pour 90° de jambe |
| Servo de train avant (ES9052MD) | axe x 159,8, z 9, vers la droite | palonnier 8 mm, levier 5 mm, entraxe 11,7 mm ; 71° de servo ; berceau imprimé |
| ESC | x 99–123, z 7 | sur un plateau au-dessus de la roue avant rentrée |
| ESP32-C3 | x 253–276 | sous l'arrière de la trappe, USB accessible (avant : x 60–74) |
| nRF24 PA/LNA | x 345–385 | près de l'antenne : coaxial d'environ 4 cm au lieu de 33 |

Train sorti, palonnier et tringle sont alignés (point mort).

## Cellule modifiée (`mirage50.py`)
- logements des servos d'élevons et de train, avec dégagement du palonnier et du levier ;
- rainure de la roue avant : 11 → 13 mm ; paliers de 6,8 à 12 mm ;
- puits des roues principales prolongés de 3 mm vers l'emplanture (la roue touchait en rentrant) ;
- bossages de goupilles à x 172 entaillés à l'avant : couper ces goupilles au montage si elles dépassent.

## Centrage estimé
Masses de `06_MASSE_CENTRAGE.md`, nouvelles positions : CG ≈ 406 mm (ES9051) ou ≈ 408 mm (SG90), au lieu de 398.
Marge ≈ 19 % avec le foyer simulé (463 mm), mais ≈ 9 % seulement avec l'ancien foyer calculé (434 mm).

## À vérifier
- Cotes des servos (pattes, position de l'axe), de l'ESC et du nRF24 : estimées, à mesurer avant d'imprimer.
- Collisions : contrôle rapide, articulation par articulation, sans contact trouvé. Le contrôle exact n'a pas abouti.
- Tracé des câbles indicatif.

# Variante « servos dessus et train renforcé » (24/12/2026)

Modèle interactif : https://claude.ai/artifact/5ffEvdLpaCBrRZCMcV9Ufv (onglet « Try it » pour les mouvements).
Cellule : `MIRAGE_VARIANTE=dessus python cao/mirage50.py`. Sans cette variable, le script produit la version de base, inchangée.

| Élément | Variante |
|---|---|
| Servos d'élevons | axe x 517, z −6,4, logement ouvert sur l'extrados ; bras 13 mm au servo, 14 mm au-dessus de la charnière ; ±22° → ±20° ; intrados lisse |
| Jambes principales | corde à piano Ø2, 3 spires (Ø moyen 9), bras tiré ; roue à x 458 au lieu de 435 |
| Paliers principaux | platine PETG collée dans l'aile (4 parois, 60 %), axe tenu devant et derrière la jambe, brides vissées M2 |
| Train avant | jambe Ø2 à ressort, platine PETG avec berceau de servo, deux chapeaux vissés |
| Hélice 7x4 repliable | porte-pales, pales articulées à 11 mm de l'axe, 0 à 88° vers l'arrière |

## Résistance à l'atterrissage (estimations)
Hypothèses : 430 g, descente à 1 m/s, limite élastique du fil 1 500 MPa.
- Fil (calcul de poutre) : sur deux roues, 33 N et 6,6 mm de course par jambe, environ 1 030 MPa. Sur une seule roue, environ 1 450 MPa, donc à la limite. Limite sur deux roues : environ 1,45 m/s.
- Platine (cas « une seule roue », 84 N au palier arrière) : facteur 2,85 pour une impression courante, mais 0,93 pour une impression mal soudée entre couches. À imprimer avec l'axe de roulis vertical, comme dans les STL.
- Non vérifiés : aile en LW-PLA autour de la platine, collage, vis, soudure du demi-axe, train avant.

## Points d'attention
- Pales ouvertes, l'hélice descend sous le niveau des roues : la couper et la replier avant de toucher le sol, pales arrêtées à l'horizontale si possible.
- Les roues et les platines reculent un peu le centrage (environ 2 mm, à recalculer).
- Collisions : contrôle rapide de chaque articulation sans contact ; contrôle exact non fait.
- Faire vérifier la conception par une personne compétente avant de voler.
