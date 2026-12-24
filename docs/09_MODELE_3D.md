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
| Jambes principales | imprimées en PETG, lame en C de 12,4 mm de large et 5 mm d'épaisseur, environ 7 g ; tourillons Ø6 et levier d'un seul bloc ; roue à x 458 au lieu de 435 |
| Âme des pivots | jonc carbone Ø3 collé dans les tourillons (32 mm, 25 mm à l'avant) |
| Paliers principaux | platine PETG collée dans l'aile, brides vissées M2 x 8 : la jambe se démonte par-dessous |
| Train avant | même principe, platine PETG avec berceau de servo, deux chapeaux vissés |
| Axes de roue | vis M2 (classe 8.8) x 16 aux roues principales, x 14 à l'avant, écrou frein |
| Hélice 7x4 repliable | porte-pales, pales articulées à 11 mm de l'axe, 0 à 88° vers l'arrière |

## Résistance à l'atterrissage (estimations)
Hypothèses : 430 g, descente à 1 m/s, PETG, 6 parois, 100 % de remplissage, jambe imprimée à plat. Énergie absorbée par les seules jambes principales : environ 35 N par jambe sur deux roues, 49 N sur une seule.

| Test | Charge | Facteur, impression courante | Facteur, impression mal soudée |
|---|---|---|---|
| Jambe principale, deux roues | 35 N | 2,0 (6 mm de course) | environ 1,0 |
| Jambe principale, une roue | 60 N, soit plus que les 49 N calculés | 1,2 (11 mm de course) | 0,6 |
| Jambe avant | 30 N | 2,5 | non relevé |
| Platine principale | 81 N | 13 | non relevé |

- Les deux tests de la jambe principale sont approximatifs : la pièce se déforme trop pour un calcul exact.
- Non vérifiés : efforts de côté, levier et servo, vis d'axe de roue, collage, aile en LW-PLA, fatigue, froid.

## Impression des jambes
PETG (ou PA12), à plat dans l'orientation des STL, 6 parois, 100 % de remplissage, supports sous le moyeu. Pas de LW-PLA ni de PLA. En imprimer d'avance : ce sont des pièces d'usure.

## Centrage estimé de la variante
Masses estimées, batterie de 70 g centrée à x 218,5 : environ 403 g.

| Cas | CG (mm) | Marge, foyer 434 | Marge, foyer 463 (simulation) |
|---|---|---|---|
| ES9051, train sorti | 403,5 | 10 % | 20 % |
| ES9051, train rentré | 402,9 | 10 % | 20 % |
| SG90, train sorti | 405,0 | 10 % | 19 % |
| Cas lourd de l'arrière (SG90, moteur +5 g, cellule +15 %) | 410,5 | 8 % | 18 % |
| ES9051 avec 5 g de lest à x 55 | 399,3 | 12 % | 21 % |
| ES9051 avec 10 g de lest à x 55 | 395,1 | 13 % | 23 % |

- Course de la batterie : 8 mm vers l'avant (bossages de goupilles), 3 mm vers l'arrière (support de l'ESP32). Elle ne déplace le CG que d'environ 1 mm pour 6 mm : le réglage se fait au lest.
- Premier vol : viser un CG entre 395 et 398, à vérifier sur l'avion fini et pesé.

## Points d'attention
- Pales ouvertes, l'hélice descend sous le niveau des roues : la couper et la replier avant de toucher le sol, pales arrêtées à l'horizontale si possible.
- Collisions : contrôle rapide de chaque articulation sans contact ; contrôle exact non fait.
- Faire vérifier la conception par une personne compétente avant de voler.
