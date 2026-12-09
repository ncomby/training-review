# Méthode

## Les données

Un export TrainingPeaks, du jeudi 01.01 au mardi 08.12.2026 : 342 jours, 50 semaines du lundi au dimanche, dont 2 incomplètes. Seul le résumé des séances sert (`workouts.csv`, une ligne par séance prévue ou réalisée) ; les mesures quotidiennes et les fichiers FIT ne sont pas utilisés.

Les 7 types de TrainingPeaks deviennent 5 sports : natation (Swim), vélo (Bike), course (Run, et Brick, la course enchaînée après le vélo), renforcement (Strength), autre (Other, Custom).

Ce qui manque à l'export : la natation des jours de course, donc le volume de ces jours est un peu sous-compté ; le TSS de 54 séances ; un IF de course juste.

## Le nettoyage

Une fonction par règle dans `trainrev/clean.py`, chacune testée. Dans le doute, je marque au lieu de retirer : la séance reste, et l'analyse décide quoi en faire. Résultat : 571 lignes, 461 séances (526,0 h).

| Règle | Seuil et raison | Touchées |
|---|---|---|
| Séance réalisée | un temps enregistré ; les autres lignes sont des jours de repos, des séances prévues non faites et des entrées sans durée | 110 retirées |
| Doublon | même jour, sport, durée et FC moyenne, avec une FC ; la seule paire identique de l'export, ce sont deux vraies séances d'étirement saisies à la main | 0 |
| Durée | plus de 6 h, sauf à vélo : hors vélo, aucune séance entre 2,25 h et 19,1 h ; pas de seuil bas, les séances très courtes sont des essais pendant la blessure | 1 marquée, le Bol d'Or |
| FC | FC max au-dessus de 200 bpm : aucune valeur entre 192 et 212 | 2 marquées |
| IF | course et enchaînement : IF médian de 1,12 et 1,22, et 1,09 même sur les courses titrées « easy » ou « endurance » ; le seuil de course est mal réglé | 140 marquées |

Essayé puis abandonné : repérer les décrochages du capteur de FC par la part de la séance passée dans les zones. Ma zone 1 commence à 126 bpm, donc l'indicateur mesurait surtout l'intensité : 40 des 51 séances signalées avaient une FC moyenne sous 126 bpm.

## Le volume

- `resample("W")` plutôt que `groupby` : une semaine sans séance compte, à 0.
- Le Bol d'Or du Léman (régate de 19,1 h, 06.06) est mis à part : pas de l'entraînement de triathlon.
- Les semaines du 01–04.01 et du 07–08.12 sont incomplètes : exclues des moyennes.

## La charge

Trois courbes, calculées par `calculer_charge` :
- la forme, moyenne exponentielle de la charge quotidienne sur 42 jours (CTL dans TrainingPeaks) ;
- la fatigue, la même sur 7 jours (ATL) ;
- la fraîcheur, forme − fatigue (TSB).

Les jours sans séance comptent pour 0. L'export commence au 01.01 : la forme part de 0 et elle est sous-estimée en janvier et février.

Je mesure la charge en heures, pas en TSS. Le TSS dépend d'un seuil réglé pour chaque sport, et il en dépend au carré. Le seuil de course est mal réglé. En natation, l'IF médian vaut 1,00, et 0,99 sur les séances titrées « endurance » : des séances faciles au seuil, ce n'est pas crédible. Et 54 séances (28,9 h) n'ont pas de TSS. Le prix des heures : une heure facile pèse autant qu'une heure dure.

Ce que le TSS change, sans le Bol d'Or :

| Sport | Part des heures | Part du TSS |
|---|---|---|
| Vélo | 49,1 % | 31,1 % |
| Natation | 23,0 % | 29,9 % |
| Course | 20,3 % | 37,1 % |
| Renforcement | 5,5 % | 1,9 % |
| Autre | 2,2 % | 0,0 % |

Avec le TSS tel quel, la forme culmine à 134,3 le 05.06 ; en heures, le 05.08.

![Forme, fatigue et fraîcheur en TSS](../figures/charge_tss.png)
