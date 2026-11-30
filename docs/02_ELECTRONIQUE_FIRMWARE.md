# Électronique et firmware — Mirage 50 (spécification, rien n'est encore codé)

## 1. Architecture
```
TÉLÉCOMMANDE (ESP32 + nRF24 PA/LNA + joysticks)  ⇄ 2,4 GHz ⇄  AVION (ESP32-C3 + nRF24)
                                                               ├─ ESC 20 A → moteur 22xx
                                                               ├─ 2 servos élevons
                                                               ├─ 3 servos train
                                                               └─ mesure tension batterie (ADC)
```
Alimentation avion : LiPo 3S → ESC ; BEC 5 V → servos + ESP32-C3 (broche 5V). Le nRF24 en 3,3 V propre
(régulateur de l'ESP32-C3 ou petit régulateur dédié), condensateur 10–100 µF soudé au plus près.
Masse commune obligatoire. 5 servos sur un BEC de 2 A : prévoir un condensateur 470–1000 µF sur le 5 V
(pics de courant du train) ou un BEC séparé 3 A.

## 2. Brochage proposé — ESP32-C3 SuperMini (à valider sur ta carte)
GPIO disponibles : 0–10, 20, 21. Strapping : 2, 8, 9 (9 = bouton BOOT, éviter ; 2 et 8 utilisables en sortie
après démarrage). LED intégrée sur GPIO 8 (logique inversée). ADC1 : GPIO 0–4. LEDC : 6 canaux.

| Fonction | GPIO |
|---|---|
| nRF24 SCK / MISO / MOSI | 4 / 5 / 6 |
| nRF24 CSN / CE | 7 / 10 |
| Mesure batterie (pont 100 k / 22 k → 12,6 V ≈ 2,27 V) | 3 (ADC, atténuation 11 dB) |
| ESC | 0 |
| Élevon gauche / droit | 1 / 2 |
| Servo train avant | 20 |
| Servos train principal (G et D) | 21 (les deux sur la même sortie si montés en miroir) ou 8 |

Remarque : 6 sorties PWM (ESC + 5 servos) = tous les canaux LEDC du C3. Mettre les deux servos du train
principal sur une seule sortie (montés en miroir) libère un canal. GPIO 20/21 = UART0 ; le C3 SuperMini
utilise l'USB natif pour le moniteur série, donc pas de conflit.

## 3. Signaux
- ESC et servos : PWM 50 Hz, 1000–2000 µs (bibliothèque `ESP32Servo`, ou LEDC direct).
- Armement ESC : 1000 µs à la mise sous tension. Calibration de la plage une fois (notice ESC).
- ESC : activer **frein moteur** (BLHeli_S « brake on stop ») pour que l'hélice repliable s'arrête et se replie.
- Élevons : mixage delta → `gauche = neutre + tangage + roulis`, `droit = neutre + tangage − roulis`
  (signes à ajuster selon le montage), débattement ±20° mécaniques, limites logicielles, inversion par servo.
- Train : 2 positions (sorti / rentré) avec **mouvement lent** (rampe ~1 s) pour limiter les pics de courant
  et les chocs ; fins de course réglables par servo.

## 4. Liaison radio nRF24
Réglages : `RF24_250KBPS`, `RF24_PA_MAX` (ou HIGH sur PA+LNA), canal ≥ 100 (hors Wi-Fi), auto-ACK,
`setRetries(3, 5)`, payload fixe. Payload ACK pour la télémétrie retour.

Trame montante (télécommande → avion), ~50 Hz, binaire fixe :
| Champ | Type |
|---|---|
| numéro de séquence | uint8 |
| gaz | uint16 (1000–2000) |
| tangage, roulis | int16 (−500…+500) |
| drapeaux : armé, train sorti, mode atterrissage | uint8 (bits) |
| CRC-8 ou checksum | uint8 |

Télémétrie (avion → télécommande, dans l'ACK) : tension batterie (mV), taux de paquets reçus (%), état train.

## 5. Sécurités (obligatoires)
- **Failsafe** : aucun paquet valide depuis 500 ms → gaz à 1000 µs, élevons au neutre (ou léger virage), train inchangé.
- Paquet au CRC faux ou séquence incohérente → ignoré.
- Moteur non armé tant que l'interrupteur d'armement n'est pas activé **et** gaz à zéro.
- Alarme basse tension : 3,6 V/élément (10,8 V) → alerte télécommande ; 3,4 V/élément → limiter les gaz.
- Limiteur de gaz ~60 % pour les premiers vols.
- Tests au banc **hélice démontée**.

## 6. Séquence « atterrissage » (une commande)
1. Bouton mode atterrissage → train sorti (rampe lente).
2. Gaz forcés à zéro au moment du dernier virage / à la commande « coupure » → frein ESC → hélice repliée.
3. Arrondi au tangage, toucher sur les roues principales à ~8–10° de cabré.
Décollage : lancé à la main, train **rentré**, plein gaz progressif.

## 7. Essais à prévoir
1. Banc : sens de rotation (propulsif : croiser 2 fils moteur), courant plein gaz au wattmètre (< ~15 A).
2. Servos : sens, neutres, débattements, fins de course du train.
3. Portée au sol : avion posé, s'éloigner en surveillant le taux de paquets ; ≥ 1,5 × distance de vol (~300 m) sans failsafe.
4. Antenne : sortie verticale sur le dos (x = 400), loin du moteur/ESC.
