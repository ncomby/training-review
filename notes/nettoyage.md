# Le nettoyage

Les règles sont dans `trainrev/clean.py` : une fonction par règle, chacune avec son test dans `tests/test_clean.py`. Elles s'appliquent dans l'ordre du tableau.

Deux sortes de règles : retirer une ligne qui n'est pas une séance, ou marquer une séance dont une valeur est douteuse. Dans le doute, je marque : la séance reste dans la table, et c'est l'analyse qui décide quoi en faire.

Résultat : 571 lignes, 461 séances (526,0 h). Aucune séance avec un temps enregistré n'est retirée.

| Règle | Seuil | Touchées |
|---|---|---|
| `supprimer_colonnes_vides` | colonne sans aucune valeur | 10 colonnes retirées |
| `convertir_unites` | m en km, m/s en km/h | toutes |
| `garder_realisees` | un temps enregistré | 110 lignes retirées |
| `supprimer_doublons_exacts` | même jour, sport, durée et FC moyenne, avec une FC | 0 |
| `marquer_duree_aberrante` | plus de 6 h, sauf à vélo | 1 séance marquée |
| `marquer_fc_suspecte` | FC max au-dessus de 200 bpm | 2 séances marquées |
| `marquer_if_non_fiable` | course et enchaînement | 140 séances marquées |

## Unités

Avant de convertir `VelocityAverage`, je vérifie qu'elle vaut distance ÷ durée sur tous les sports : ce sont bien des m/s.

## Séance réalisée

Une séance réalisée, c'est une ligne avec un temps enregistré. L'export mélange le prévu et le réalisé : les 110 lignes sans temps sont 42 jours de repos, 42 séances prévues non réalisées et 26 entrées sans durée. Sans cette règle, je compterais 571 séances au lieu de 461.

## Doublons

Un doublon : même jour, même sport, même durée et même FC moyenne. Le jour et le sport ne suffisent pas : il m'arrive de courir deux fois dans la journée.

La FC est un garde-fou. La seule paire de lignes identiques de l'export, ce sont deux vraies séances d'étirement, saisies à la main, sans aucune donnée de capteur : identique ne veut pas dire doublon quand rien n'est mesuré. La règle ne retire donc rien ici, mais elle attraperait une séance enregistrée deux fois.

## Durée

Au-dessus de 6 h (strictement), sauf à vélo. Hors vélo, aucune séance entre 2,25 h et 19,1 h : le seuil tombe dans un vide. À vélo, pas de seuil : les temps allongés en Ironman, avec le vélo qui attend en transition, ne le permettent pas, et les deux plus longues sorties font 7,6 h et 8,1 h.

Une séance marquée : le Bol d'Or du Léman, une régate de 19,1 h le 06.06. La durée est vraie ; elle est marquée pour ne pas fausser le volume par semaine.

Pas de seuil bas : les 7 séances de moins de 5 minutes (5 courses et 2 « Other », 16 min au total) sont de vrais essais pendant la blessure.

## Fréquence cardiaque

FC max au-dessus de 200 bpm, tous sports. Aucune valeur entre 192 et 212 bpm. Deux séances marquées : un renforcement à 212 bpm et une natation à 215 bpm.

J'ai aussi essayé de repérer les décrochages du capteur avec la couverture : les minutes passées dans les zones de FC 1 à 7, divisées par la durée de la séance. Elle mesurait surtout l'intensité : ma zone 1 commence à 126 bpm, donc le temps passé en dessous n'est compté nulle part. Sur les 51 séances sous 50 %, 40 ont une FC moyenne inférieure à 126 bpm, et les 13 courses sous 50 % sont des footings de reprise. J'ai abandonné cet indicateur et gardé seulement les pics.

## IF et TSS

Le TSS suit bien la formule de TrainingPeaks : TSS = 100 × heures × IF² pour le vélo, la course et l'enchaînement (rapport médian de 0,98 à 1,00), avec IF³ pour la natation (1,00).

L'IF, lui, est faux en course. IF médian de 1,12 en course et de 1,22 en enchaînement, et encore 1,09 sur les 48 courses et enchaînements titrés « easy » ou « endurance » : des footings au-dessus du seuil, ce n'est pas possible. Le seuil de course est mal réglé dans TrainingPeaks, et le TSS en dépend au carré. Les 140 courses et enchaînements sont marqués `if_non_fiable`. Je ne corrige pas leur TSS : je mesure la charge en heures (voir [charge.md](charge.md)).

## Sans règle

Les 12 séances à distance nulle sont toutes du renforcement : rien à corriger.
