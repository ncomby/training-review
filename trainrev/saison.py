"""Agrégations de la revue de saison : volume, régularité, trous, course, charge.

Les fonctions prennent la table des séances propres, avec la colonne `sport`, et
ne la modifient pas. Les semaines vont du lundi au dimanche ; `resample("W")` les
étiquette par leur dimanche.
"""
import pandas as pd

# Dates de l'export TrainingPeaks
DEBUT = pd.Timestamp("2026-01-01")
FIN = pd.Timestamp("2026-12-08")

# Mes courses 2026, marquées sur les figures
COURSES = {
    "Payerne 10 km": "2026-03-01",
    "Oceanside 70.3": "2026-03-28",
    "Salou 70.3": "2026-05-10",
    "Gruyère M": "2026-07-12",
    "Alpe d'Huez L": "2026-08-05",
    "Valais S": "2026-08-16",
    "Yverdon": "2026-09-13",
    "Türkiye 70.3": "2026-11-01",
}


def sans_bol_dor(seances: pd.DataFrame) -> pd.DataFrame:
    """Retire les séances marquées `suspect_duree` : ici, le Bol d'Or du Léman, une régate."""
    return seances[~seances["suspect_duree"]].copy()


def volume_hebdo(seances: pd.DataFrame) -> pd.Series:
    """Heures par semaine. `resample` garde les semaines sans séance, à 0 ; `groupby` les perdrait."""
    return seances.resample("W", on="WorkoutDay")["TimeTotalInHours"].sum()


def semaines_completes(hebdo, debut=DEBUT, fin=FIN):
    """Ne garde que les semaines dont les 7 jours sont dans l'export (Series ou DataFrame)."""
    lundis = hebdo.index - pd.Timedelta(days=6)
    return hebdo.loc[(lundis >= debut) & (hebdo.index <= fin)]


def volume_par_sport(seances: pd.DataFrame) -> pd.DataFrame:
    """Heures par semaine et par sport : une ligne par semaine, une colonne par sport."""
    par_jour = seances.pivot_table(index="WorkoutDay", columns="sport", values="TimeTotalInHours",
                                   aggfunc="sum", fill_value=0)
    return par_jour.resample("W").sum()


def trous(seances: pd.DataFrame, seuil: int = 3) -> pd.DataFrame:
    """Les suites d'au moins `seuil` jours sans séance, de la plus longue à la plus courte.

    `du` et `au` sont le premier et le dernier jour sans séance. Seuls les trous entre
    deux séances sont vus : ni avant la première, ni après la dernière.
    """
    jours = seances["WorkoutDay"].drop_duplicates().sort_values().reset_index(drop=True)
    ecarts = pd.DataFrame({
        "du": jours.shift(1) + pd.Timedelta(days=1),
        "au": jours - pd.Timedelta(days=1),
        "jours_sans": jours.diff().dt.days - 1,  # deux jours de suite : écart de 1, aucun jour sans
    })
    out = ecarts[ecarts["jours_sans"] >= seuil].astype({"jours_sans": int})
    return out.sort_values(["jours_sans", "du"], ascending=[False, True]).reset_index(drop=True)


def course_par_mois(seances: pd.DataFrame) -> pd.DataFrame:
    """La course par mois : séances, heures, durée médiane (min) et part du volume du mois (%)."""
    course = seances[seances["sport"] == "Course"]
    out = course.resample("ME", on="WorkoutDay").agg(
        n=("TimeTotalInHours", "size"),
        heures=("TimeTotalInHours", "sum"),
        mediane_h=("TimeTotalInHours", "median"),
    )
    out["mediane_min"] = out["mediane_h"] * 60
    volume_mois = seances.resample("ME", on="WorkoutDay")["TimeTotalInHours"].sum()
    out["part"] = out["heures"] / volume_mois * 100
    return out.drop(columns="mediane_h")


def charge_par_jour(seances: pd.DataFrame, colonne: str, jours: pd.DatetimeIndex) -> pd.Series:
    """Somme de `colonne` par jour, avec 0 les jours sans séance, pour que la forme baisse pendant un trou."""
    return seances.resample("D", on="WorkoutDay")[colonne].sum().reindex(jours, fill_value=0)


def calculer_charge(charge_jour: pd.Series, facteur: float = 1) -> pd.DataFrame:
    """Forme (moyenne exponentielle sur 42 jours), fatigue (7 jours) et fraîcheur (forme − fatigue).

    `ewm` part de la première valeur : la charge doit commencer par un jour à 0.
    Avec des heures par jour, `facteur=7` donne la forme en heures par semaine.
    """
    forme = charge_jour.ewm(alpha=1 / 42, adjust=False).mean() * facteur
    fatigue = charge_jour.ewm(alpha=1 / 7, adjust=False).mean() * facteur
    return pd.DataFrame({"forme": forme, "fatigue": fatigue, "fraicheur": forme - fatigue})


def parts_par_sport(seances: pd.DataFrame) -> pd.DataFrame:
    """Heures et TSS par sport, et la part de chacun (%). Une séance sans TSS compte pour 0."""
    heures = seances.groupby("sport")["TimeTotalInHours"].sum()
    tss = seances.groupby("sport")["TSS"].sum()
    return pd.DataFrame({
        "heures": heures,
        "part_heures": heures / heures.sum() * 100,
        "tss": tss,
        "part_tss": tss / tss.sum() * 100,
    }).sort_values("heures", ascending=False)
