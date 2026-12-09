# Les données

Un export TrainingPeaks de ma saison 2026, du jeudi 01.01 au mardi 08.12 : 342 jours, 50 semaines du lundi au dimanche, dont 2 incomplètes (01–04.01 et 07–08.12). L'export n'est pas publié.

## Ce que l'export contient

- **Le résumé des séances** (`workouts.csv`) : une ligne par séance prévue ou réalisée, 571 lignes et 45 colonnes, dont 10 entièrement vides. C'est la seule source de ce dépôt.
- **Des mesures quotidiennes** et **les fichiers détaillés des appareils** (FIT) : je ne les utilise pas ici.

Les colonnes du résumé qui servent :

| Colonne | Contenu |
|---|---|
| `WorkoutDay` | la date |
| `WorkoutType` | le type de séance |
| `Title` | le titre de la séance |
| `TimeTotalInHours` | le temps enregistré, en heures ; vide si la séance n'a pas été faite |
| `PlannedDuration` | le temps prévu |
| `DistanceInMeters`, `VelocityAverage` | la distance (m) et la vitesse moyenne (m/s) |
| `HeartRateAverage`, `HeartRateMax` | la FC moyenne et la FC max |
| `IF`, `TSS` | l'intensité par rapport au seuil, et la charge de la séance, calculées par TrainingPeaks |

## Les types de séance et les sports

TrainingPeaks a 7 types de séance. Je les regroupe en 5 sports (`trainrev/load.py`) :

| Type TrainingPeaks | Sport |
|---|---|
| Swim | natation |
| Bike | vélo |
| Run, Brick | course |
| Strength | renforcement |
| Other, Custom | autre |

« Brick » est la course enchaînée après le vélo : elle compte comme de la course. Si un autre export contient un type inconnu, le chargement échoue au lieu de le perdre sans bruit.

## Ce que l'export ne contient pas

- **Le lien entre une séance et son fichier détaillé** : aucune colonne du résumé ne relie une ligne à son fichier FIT.
- **La natation des jours de course** : ces jours-là, l'export contient le vélo et la course, mais aucune natation. Le volume de ces jours est un peu sous-compté.
- **Un TSS pour toutes les séances** : 54 séances (28,9 h) n'en ont pas.
- **Un IF de course juste** : le seuil de course est mal réglé dans TrainingPeaks (voir [nettoyage.md](nettoyage.md)).
