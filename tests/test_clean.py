"""Un test par règle de nettoyage, puis la chaîne complète.

Chaque test construit à la main un petit tableau, avec au moins un cas à garder et
un cas à retirer ou à marquer, applique la règle et vérifie le résultat. Il vérifie
aussi que l'entrée n'a pas été modifiée.
"""
import pandas as pd
import pytest

from trainrev import clean


def test_supprimer_colonnes_vides():
    df = pd.DataFrame({"Title": ["Vélo", "Run"], "CoachComments": [None, None]})
    out = clean.supprimer_colonnes_vides(df)
    assert list(out.columns) == ["Title"]
    assert "CoachComments" in df.columns  # l'entrée n'est pas modifiée


def test_convertir_unites():
    df = pd.DataFrame({
        "DistanceInMeters": [5000.0, None],
        "PlannedDistanceInMeters": [None, 2000.0],
        "VelocityAverage": [2.5, None],
    })
    out = clean.convertir_unites(df)
    assert out.loc[0, "distance_km"] == 5.0
    assert pd.isna(out.loc[1, "distance_km"])  # une valeur absente reste absente
    assert out.loc[1, "distance_prevue_km"] == 2.0
    assert out.loc[0, "vitesse_kmh"] == pytest.approx(9.0)  # 2,5 m/s = 9 km/h
    assert "DistanceInMeters" not in out.columns
    assert "DistanceInMeters" in df.columns


def test_garder_realisees():
    df = pd.DataFrame({
        "WorkoutType": ["Day Off", "Run", "Bike"],
        "PlannedDuration": [None, 0.5, 2],
        "TimeTotalInHours": [None, None, 2],  # un jour de repos, une séance pas faite et une séance faite
    })
    out = clean.garder_realisees(df)
    assert out["TimeTotalInHours"].notna().all()
    assert len(out) == 1
    assert out.loc[2, "TimeTotalInHours"] == 2
    assert len(df) == 3  # on ne veut pas modifier l'entrée


def test_supprimer_doublons_exacts():
    df = pd.DataFrame({
        "WorkoutDay": ["2026-04-28", "2026-04-28", "2026-08-18", "2026-08-18", "2026-08-31", "2026-08-31"],
        "WorkoutType": ["Swim", "Swim", "Other", "Other", "Run", "Run"],
        "TimeTotalInHours": [1, 1, 0.5, 0.5, 0.75, 1.5],
        "HeartRateAverage": [140, 140, None, None, 135, 155],
    })
    out = clean.supprimer_doublons_exacts(df)
    assert len(out) == 5
    assert 1 not in out.index  # le doublon avec FC est retiré ; sans FC, on ne tranche pas
    assert [0, 2, 3, 4, 5] == list(out.index)
    assert len(df) == 6


def test_marquer_duree_aberrante():
    df = pd.DataFrame({
        "WorkoutType": ["Run", "Bike", "Run", "Other"],
        "TimeTotalInHours": [7, 7, 2, 6],  # 6 h pile n'est pas marqué
    })
    out = clean.marquer_duree_aberrante(df)
    assert "suspect_duree" in out.columns
    assert len(out) == 4
    assert out["suspect_duree"].tolist() == [True, False, False, False]
    assert "suspect_duree" not in df.columns
    assert len(df) == 4


def test_marquer_fc_suspecte():
    df = pd.DataFrame({"HeartRateMax": [180, 215, 200, None]})
    out = clean.marquer_fc_suspecte(df)
    assert "suspect_fc" in out.columns
    assert len(out) == 4
    assert out["suspect_fc"].tolist() == [False, True, False, False]
    assert "suspect_fc" not in df.columns
    assert len(df) == 4


def test_marquer_if_non_fiable():
    df = pd.DataFrame({"WorkoutType": ["Run", "Bike", "Swim", "Brick", "Other"]})
    out = clean.marquer_if_non_fiable(df)
    assert "if_non_fiable" in out.columns
    assert len(out) == 5
    assert out["if_non_fiable"].tolist() == [True, False, False, True, False]
    assert "if_non_fiable" not in df.columns
    assert len(df) == 5


def test_nettoyer_applique_les_regles_dans_l_ordre():
    df = pd.DataFrame({
        "WorkoutDay": ["2026-03-02", "2026-03-02", "2026-03-03", "2026-03-04"],
        "WorkoutType": ["Run", "Run", "Day Off", "Other"],
        "TimeTotalInHours": [1.0, 1.0, None, 8.0],
        "HeartRateAverage": [150, 150, None, None],
        "HeartRateMax": [180, 180, None, None],
        "DistanceInMeters": [10000.0, 10000.0, None, None],
        "PlannedDistanceInMeters": [10000.0, 10000.0, None, None],
        "VelocityAverage": [2.78, 2.78, None, None],
        "CoachComments": [None, None, None, None],
    })
    propre, rapport = clean.nettoyer(df)
    assert len(propre) == 2  # le doublon et le jour de repos sont retirés
    assert "CoachComments" not in propre.columns
    assert propre["suspect_duree"].tolist() == [False, True]
    assert propre["if_non_fiable"].tolist() == [True, False]
    assert rapport["règle"].tolist() == [etape.__name__ for etape in clean.ETAPES]
    assert rapport["retirées"].sum() == 2
    assert len(df) == 4
