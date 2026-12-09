"""Lecture de l'export TrainingPeaks et regroupement des types de séance en sports."""
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
RAW = RACINE / "data" / "raw"

# Les 7 types de TrainingPeaks regroupés en 5 sports. « Brick » est la course
# enchaînée après le vélo : elle compte comme de la course. « Custom » rejoint
# « Other ».
SPORT_PAR_TYPE = {
    "Swim": "Natation",
    "Bike": "Vélo",
    "Run": "Course",
    "Brick": "Course",
    "Strength": "Renforcement",
    "Other": "Autre",
    "Custom": "Autre",
}


def charger_seances(chemin: Path = RAW / "workouts" / "workouts.csv") -> pd.DataFrame:
    """Lit workouts.csv tel quel ; seule la date est convertie en datetime."""
    df = pd.read_csv(chemin)
    df["WorkoutDay"] = pd.to_datetime(df["WorkoutDay"], format="%Y-%m-%d")
    return df


def ajouter_sport(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute la colonne `sport` (5 valeurs) à partir de `WorkoutType`.

    Échoue si un type de séance n'a pas de sport : un nouveau type dans un autre
    export ne doit pas disparaître des volumes sans bruit.
    """
    out = df.copy()
    out["sport"] = out["WorkoutType"].map(SPORT_PAR_TYPE)
    inconnus = sorted(out.loc[out["sport"].isna(), "WorkoutType"].unique())
    if inconnus:
        raise ValueError(f"Types sans sport dans SPORT_PAR_TYPE : {inconnus}")
    return out
