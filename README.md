# Revue de la saison 2026

Je nettoie l'export TrainingPeaks de ma saison 2026 de triathlon et je décris la saison : volume par semaine et par sport, régularité et trous, blessure, charge d'entraînement.

Auteur : Nicolas Comby

## Les données

Un export TrainingPeaks de 2026, du 01.01 au 08.12. Il n'est pas publié : ce sont mes données d'entraînement.

L'export donne une ligne par séance, prévue ou réalisée : date, type, durée, distance, fréquence cardiaque, IF et TSS. Il contient aussi des mesures quotidiennes et les fichiers détaillés des appareils, que je n'utilise pas ici. Détails dans [notes/donnees.md](notes/donnees.md).

## Ce que montre la saison

- 460 séances et 506,9 h du 01.01 au 08.12, sans le Bol d'Or du Léman ; sur les 48 semaines complètes, 10,4 h par semaine en moyenne et 10,0 h en médiane.
- Le vélo fait 49,1 % des heures, la natation 23,0 %, la course 20,3 %, le renforcement 5,5 % et le reste 2,2 %.
- Je me suis entraîné 259 jours sur 342, avec 7 trous de 3 jours ou plus : des examens, une maladie, deux chutes et un repos après course, selon mes notes ; le plus long dure 13 jours (17–29.09).
- Aucun trou ne correspond à la fracture de fatigue : pendant la reprise, la durée médiane des courses passe de 17 min en janvier à 52,5 min en juin.
- La course fait 4,3 % du volume en janvier, puis entre 15,8 et 27,0 % chaque mois de mars à novembre.
- Mesurée en heures, la forme culmine à 14,3 h par semaine le 05.08 et vaut 9,6 h le 08.12.
- Avec le TSS de TrainingPeaks, la course fait 37,1 % de la charge pour 20,3 % des heures.

![Volume par semaine et par sport](figures/volume_hebdo_sport.png)

La semaine la plus chargée est celle du 20–26.07 (23,8 h), et celle du 21–27.09 est vide.

![Forme, fatigue et fraîcheur en heures](figures/charge.png)

La forme culmine le 05.08, jour de l'Alpe d'Huez, et baisse pendant le trou de septembre.

![Forme, fatigue et fraîcheur en TSS](figures/charge_tss.png)

Avec le TSS tel quel, la forme culmine plus tôt, le 05.06 (134,3), deux mois avant le maximum en heures.

## Méthode

Les choix qui changent les chiffres :

- **Le Bol d'Or du Léman.** Une régate de 19,1 h le 06.06 : pas de l'entraînement de triathlon. Le nettoyage la marque (plus de 6 h hors vélo) et je la mets à part des volumes et de la charge. Avec elle, la semaine la plus chargée passe de 23,8 h à 29,9 h, et la moyenne de 10,4 h à 10,8 h.
- **Les semaines incomplètes.** L'export va du jeudi 01.01 au mardi 08.12 : la première semaine n'a que 4 jours, la dernière 2. Je les exclus des moyennes : 10,4 h au lieu de 10,1 h sur les 50 semaines. Selon ces deux choix, la moyenne va de 10,1 à 10,8 h ; la médiane reste entre 9,8 et 10,0 h.
- **`resample` plutôt que `groupby`.** Un `groupby` par semaine ne voit pas la semaine sans séance (21–27.09) : sur toutes les séances, 49 semaines et 10,7 h de moyenne au lieu de 50 semaines et 10,5 h. `resample` découpe le calendrier et garde cette semaine à 0.
- **La charge en heures plutôt qu'en TSS.** Le TSS dépend d'un seuil réglé pour chaque sport. Mon seuil de course est mal réglé (même les courses titrées « easy » ou « endurance » ont un IF médian de 1,09), l'IF de natation est douteux, et 54 séances n'ont pas de TSS. En heures, la course pèse 20,3 % de la charge au lieu de 37,1 %, et la forme culmine le 05.08 au lieu du 05.06.

Le détail des règles est dans [notes/nettoyage.md](notes/nettoyage.md), la charge dans [notes/charge.md](notes/charge.md).

## Limites

- Une seule personne, des données d'observation.
- Description seulement : aucune conclusion causale, aucune prédiction.
- Le TSS est gonflé en course et douteux en natation. Les heures, elles, mesurent le volume et pas l'intensité : une heure facile pèse autant qu'une heure dure.
- La forme est sous-estimée en janvier et février : l'export commence au 01.01, la forme part de 0.

## Reproduire

Placer le fichier des séances de l'export TrainingPeaks à `data/raw/workouts/workouts.csv` (le dossier `data/` est exclu de git), puis, depuis la racine du dépôt :

```bash
pip install -r requirements.txt
python scripts/revue_saison.py
pytest
```

Le script affiche les chiffres clés et réécrit les trois figures dans `figures/`. Les dates de l'export et des courses sont dans `trainrev/saison.py` : le script s'arrête si l'export ne couvre pas ces dates.

## Structure

```
trainrev/load.py          lecture de l'export, 7 types de séance regroupés en 5 sports
trainrev/clean.py         une fonction par règle de nettoyage, et la chaîne complète
trainrev/saison.py        volume, régularité, trous, course par mois, charge
trainrev/figures.py       style et fonctions de dessin
scripts/revue_saison.py   export brut → nettoyage → chiffres clés → figures
tests/                    un test par règle et par agrégation, sur de petits tableaux inventés
figures/                  les trois figures
notes/                    les données, le nettoyage, la charge
```

## Outils

Python 3.12, pandas, matplotlib, pytest.
