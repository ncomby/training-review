"""Tests des agrégations de saison, sur de petits tableaux inventés."""
import pandas as pd
import pytest

from trainrev import saison


@pytest.fixture
def seances():
    """Trois semaines : deux séances la première, aucune la deuxième, une la troisième."""
    return pd.DataFrame({
        "WorkoutDay": pd.to_datetime(["2026-01-05", "2026-01-07", "2026-01-19"]),  # lundi, mercredi, lundi
        "sport": ["Vélo", "Course", "Vélo"],
        "TimeTotalInHours": [1.0, 2.0, 1.5],
        "TSS": [50.0, 150.0, None],
        "suspect_duree": [False, False, False],
    })


def test_jours_export():
    jours = saison.jours_export("2026-01-01", "2026-01-10")
    assert len(jours) == 10
    assert jours[0] == pd.Timestamp("2026-01-01")


def test_sans_bol_dor(seances):
    seances.loc[1, "suspect_duree"] = True
    out = saison.sans_bol_dor(seances)
    assert out.index.tolist() == [0, 2]
    assert len(seances) == 3  # l'entrée n'est pas modifiée


def test_volume_hebdo_garde_les_semaines_vides(seances):
    hebdo = saison.volume_hebdo(seances)
    assert hebdo.tolist() == [3.0, 0.0, 1.5]
    assert hebdo.index.tolist() == pd.to_datetime(["2026-01-11", "2026-01-18", "2026-01-25"]).tolist()
    assert hebdo.mean() == pytest.approx(1.5)  # un groupby donnerait 2,25


def test_semaines_completes():
    hebdo = pd.Series([1.0, 2.0, 3.0, 4.0], index=pd.to_datetime(
        ["2026-01-04", "2026-01-11", "2026-01-18", "2026-01-25"]))  # des dimanches
    # Du jeudi 01.01 au mardi 20.01 : seules les semaines du 05.01 et du 12.01 sont entières.
    out = saison.semaines_completes(hebdo, pd.Timestamp("2026-01-01"), pd.Timestamp("2026-01-20"))
    assert out.tolist() == [2.0, 3.0]
    # Du lundi 29.12 au dimanche 25.01 : toutes.
    assert len(saison.semaines_completes(hebdo, pd.Timestamp("2025-12-29"), pd.Timestamp("2026-01-25"))) == 4


def test_semaines_completes_sur_un_tableau(seances):
    par_sport = saison.volume_par_sport(seances)
    out = saison.semaines_completes(par_sport, pd.Timestamp("2026-01-12"), pd.Timestamp("2026-01-25"))
    assert out.index.tolist() == pd.to_datetime(["2026-01-18", "2026-01-25"]).tolist()


def test_volume_par_sport(seances):
    par_sport = saison.volume_par_sport(seances)
    assert par_sport.shape == (3, 2)
    assert par_sport["Course"].tolist() == [2.0, 0.0, 0.0]
    assert par_sport["Vélo"].tolist() == [1.0, 0.0, 1.5]
    assert par_sport.sum(axis=1).tolist() == saison.volume_hebdo(seances).tolist()


def test_jours_par_semaine():
    seances = pd.DataFrame({
        "WorkoutDay": pd.to_datetime(["2026-01-05", "2026-01-05", "2026-01-07", "2026-01-19"]),
        "TimeTotalInHours": [1.0, 0.5, 2.0, 1.5],
    })
    # deux séances le même lundi : un seul jour
    assert saison.jours_par_semaine(seances).tolist() == [2, 0, 1]


def test_trous():
    jours = pd.to_datetime(["2026-02-01", "2026-02-02", "2026-02-05", "2026-02-06",
                            "2026-02-12", "2026-02-16", "2026-02-16"])
    seances = pd.DataFrame({"WorkoutDay": jours})
    out = saison.trous(seances, seuil=3)
    # écarts : 0 jour (01→02), 2 jours (03–04), 0, 5 jours (07–11), 3 jours (13–15)
    assert out["jours_sans"].tolist() == [5, 3]
    assert out["du"].tolist() == pd.to_datetime(["2026-02-07", "2026-02-13"]).tolist()
    assert out["au"].tolist() == pd.to_datetime(["2026-02-11", "2026-02-15"]).tolist()
    assert len(saison.trous(seances, seuil=2)) == 3


def test_course_par_mois():
    seances = pd.DataFrame({
        "WorkoutDay": pd.to_datetime(["2026-01-05", "2026-01-12", "2026-01-14", "2026-02-03"]),
        "sport": ["Course", "Course", "Vélo", "Course"],
        "TimeTotalInHours": [0.5, 1.0, 2.5, 1.0],
    })
    out = saison.course_par_mois(seances)
    assert out["n"].tolist() == [2, 1]
    assert out["heures"].tolist() == [1.5, 1.0]
    assert out["mediane_min"].tolist() == pytest.approx([45.0, 60.0])
    assert out["part"].tolist() == pytest.approx([37.5, 100.0])  # 1,5 h sur 4 h, puis 1 h sur 1 h


def test_charge_par_jour(seances):
    jours = saison.jours_export("2026-01-01", "2026-01-20")
    out = saison.charge_par_jour(seances, "TimeTotalInHours", jours)
    assert len(out) == 20
    assert out.iloc[0] == 0  # 01.01 : aucune séance
    assert out.loc["2026-01-07"] == 2.0
    assert out.sum() == pytest.approx(4.5)


def test_calculer_charge():
    jours = pd.date_range("2026-01-01", periods=3)
    charge = saison.calculer_charge(pd.Series([0.0, 100.0, 100.0], index=jours))
    assert charge["forme"].round(3).tolist() == [0.0, 2.381, 4.705]  # 100/42, puis 2,381 + (100 − 2,381)/42
    assert charge["fatigue"].round(3).tolist() == [0.0, 14.286, 26.531]
    assert (charge["fraicheur"] == charge["forme"] - charge["fatigue"]).all()
    assert charge.index.tolist() == jours.tolist()


def test_calculer_charge_part_de_zero_et_facteur():
    # Une séance dès le premier jour : la forme part de 0 la veille, pas de 100.
    charge = saison.calculer_charge(pd.Series([100.0, 100.0]))
    assert charge["forme"].round(3).tolist() == [2.381, 4.705]
    hebdo = saison.calculer_charge(pd.Series([1.0, 1.0]), facteur=7)
    assert hebdo["forme"].tolist() == pytest.approx((saison.calculer_charge(pd.Series([1.0, 1.0]))["forme"] * 7).tolist())


def test_parts_par_sport(seances):
    out = saison.parts_par_sport(seances)
    assert out.loc["Vélo", "heures"] == 2.5
    assert out.loc["Vélo", "part_heures"] == pytest.approx(2.5 / 4.5 * 100)
    assert out.loc["Course", "part_tss"] == pytest.approx(75.0)  # 150 sur 200 : une séance sans TSS compte 0
    assert out.loc["Vélo", "part_tss"] == pytest.approx(25.0)
    assert out.index[0] == "Vélo"  # trié par heures
