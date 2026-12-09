"""Tests du chargement et du regroupement en sports."""
import pandas as pd
import pytest

from trainrev import load


def test_sport_par_type_couvre_les_sept_types():
    types = {"Swim", "Bike", "Run", "Brick", "Strength", "Other", "Custom"}
    assert set(load.SPORT_PAR_TYPE) == types
    assert load.SPORT_PAR_TYPE["Brick"] == "Course"


def test_charger_seances_convertit_la_date(tmp_path):
    chemin = tmp_path / "workouts.csv"
    pd.DataFrame({"WorkoutDay": ["2026-01-05", "2026-01-07"], "WorkoutType": ["Run", "Bike"]}).to_csv(chemin, index=False)
    out = load.charger_seances(chemin)
    assert pd.api.types.is_datetime64_any_dtype(out["WorkoutDay"])
    assert out["WorkoutType"].tolist() == ["Run", "Bike"]


def test_ajouter_sport():
    df = pd.DataFrame({"WorkoutType": ["Bike", "Brick", "Custom"]})
    out = load.ajouter_sport(df)
    assert out["sport"].tolist() == ["Vélo", "Course", "Autre"]
    assert "sport" not in df.columns  # l'entrée n'est pas modifiée


def test_ajouter_sport_echoue_sur_un_type_inconnu():
    df = pd.DataFrame({"WorkoutType": ["Bike", "Rowing"]})
    with pytest.raises(ValueError, match="Rowing"):
        load.ajouter_sport(df)
