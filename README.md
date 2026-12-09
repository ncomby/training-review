# Revue de la saison 2026

Je nettoie l'export TrainingPeaks de ma saison 2026 de triathlon et je décris la saison : volume, régularité, blessure, charge d'entraînement.

Auteur : Nicolas Comby

![Volume par semaine et par sport](figures/volume_hebdo_sport.png)

## Ce que montre la saison

- 460 séances et 506,9 h du 01.01 au 08.12 ; 10,4 h par semaine en moyenne et 10,0 h en médiane sur les 48 semaines complètes.
- Vélo 49,1 % des heures, natation 23,0 %, course 20,3 %, renforcement 5,5 %, autre 2,2 %.
- 259 jours d'entraînement sur 342, et 7 trous de 3 jours ou plus (examens, maladie, deux chutes, repos après course) ; le plus long dure 13 jours (17–29.09).
- Aucun trou ne correspond à la fracture de fatigue : pendant la reprise, la durée médiane des courses passe de 17 min en janvier à 52,5 min en juin, et la course passe de 4,3 % du volume en janvier à 15,8–27,0 % chaque mois de mars à novembre.
- Mesurée en heures, la forme culmine à 14,3 h par semaine le 05.08 et vaut 9,6 h le 08.12.

![Forme, fatigue et fraîcheur en heures](figures/charge.png)

## Méthode

Les choix qui changent les chiffres :
- le Bol d'Or du Léman, une régate de 19,1 h, est mis à part : avec lui, la moyenne passe à 10,8 h ;
- les deux semaines incomplètes aux bords de l'export sont exclues des moyennes : sinon 10,1 h ;
- `resample` plutôt que `groupby` : `groupby` ignore la semaine sans séance et donne 10,7 h au lieu de 10,5 h ;
- la charge est en heures, pas en TSS : le seuil de course est mal réglé, et la course fait 37,1 % du TSS pour 20,3 % des heures.

Règles de nettoyage, seuils et charge : [notes/methode.md](notes/methode.md).

## Limites

Une seule personne, des données d'observation : description seulement, aucune conclusion causale ni prédiction. Le TSS est gonflé en course et douteux en natation ; les heures, elles, ne mesurent pas l'intensité. La forme part de 0 au 01.01 : elle est sous-estimée en janvier et février.

## Reproduire

Les données ne sont pas publiées. Placer le fichier des séances de l'export TrainingPeaks à `data/raw/workouts/workouts.csv`, puis :

```bash
pip install -r requirements.txt
python scripts/revue_saison.py
pytest
```

Le script affiche les chiffres et réécrit les figures dans `figures/`.

## Structure

```
trainrev/load.py      lecture de l'export, types de séance regroupés en 5 sports
trainrev/clean.py     une fonction par règle de nettoyage
trainrev/saison.py    volume, trous, course par mois, charge
trainrev/figures.py   style et dessin des figures
scripts/              le script de la revue
tests/                un test par règle et par agrégation, sur de petits tableaux inventés
notes/methode.md      le détail du nettoyage et de la charge
```

Python 3.12, pandas, matplotlib, pytest.
