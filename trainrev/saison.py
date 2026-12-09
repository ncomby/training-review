"""Agrégations de la revue de saison : volume, régularité, trous, course, charge.

Les fonctions prennent la table des séances propres (sortie de `clean.nettoyer`,
avec la colonne `sport` de `load.ajouter_sport`) et ne la modifient pas.
Les semaines vont du lundi au dimanche ; `resample("W")` les étiquette par leur
dimanche.
"""
import pandas as pd

# Les dates de l'export TrainingPeaks : du jeudi 01.01 au mardi 08.12.2026.
DEBUT = pd.Timestamp("2026-01-01")
FIN = pd.Timestamp("2026-12-08")

# Mes courses 2026, marquées sur les figures.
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


def jours_export(debut=DEBUT, fin=FIN) -> pd.DatetimeIndex:
    """Tous les jours de l'export, avec ou sans séance."""
    return pd.date_range(debut, fin, freq="D")


def sans_bol_dor(seances: pd.DataFrame) -> pd.DataFrame:
    """Met à part le Bol d'Or du Léman, la seule séance marquée `suspect_duree`.

    Une régate de 19,1 h, pas de l'entraînement de triathlon : elle vaut presque
    deux semaines de volume et fausserait les moyennes, le maximum et la charge.
    """
    return seances[~seances["suspect_duree"]].copy()


def volume_hebdo(seances: pd.DataFrame) -> pd.Series:
    """Heures par semaine.

    `resample` découpe le calendrier : une semaine sans séance vaut 0. Un `groupby`
    par semaine la ferait disparaître, et la moyenne monterait.
    """
    return seances.resample("W", on="WorkoutDay")["TimeTotalInHours"].sum()


def semaines_completes(hebdo, debut=DEBUT, fin=FIN):
    """Ne garde que les semaines dont les 7 jours sont dans l'export.

    L'export commence un jeudi et finit un mardi : la première semaine n'a que
    4 jours, la dernière 2. Les compter tirerait la moyenne vers le bas.
    Marche pour une Series comme pour un DataFrame indexé par semaine.
    """
    lundis = hebdo.index - pd.Timedelta(days=6)
    return hebdo.loc[(lundis >= debut) & (hebdo.index <= fin)]


def volume_par_sport(seances: pd.DataFrame) -> pd.DataFrame:
    """Heures par semaine et par sport : une ligne par semaine, une colonne par sport."""
    par_jour = seances.pivot_table(index="WorkoutDay", columns="sport", values="TimeTotalInHours",
                                   aggfunc="sum", fill_value=0)
    return par_jour.resample("W").sum()


def jours_par_semaine(seances: pd.DataFrame) -> pd.Series:
    """Nombre de jours avec au moins une séance, par semaine (pas le nombre de séances)."""
    return seances.resample("W", on="WorkoutDay")["WorkoutDay"].nunique()


def trous(seances: pd.DataFrame, seuil: int = 3) -> pd.DataFrame:
    """Les suites d'au moins `seuil` jours sans aucune séance, de la plus longue à la plus courte.

    Colonnes : `du` et `au`, le premier et le dernier jour sans séance, et
    `jours_sans`. On ne voit que les trous entre deux séances : ni avant la
    première, ni après la dernière.
    """
    jours = seances["WorkoutDay"].drop_duplicates().sort_values().reset_index(drop=True)
    ecarts = pd.DataFrame({
        "du": jours.shift(1) + pd.Timedelta(days=1),   # le lendemain du dernier jour d'entraînement
        "au": jours - pd.Timedelta(days=1),            # la veille de la reprise
        "jours_sans": jours.diff().dt.days - 1,        # deux jours de suite : écart de 1, aucun jour sans
    })
    out = ecarts[ecarts["jours_sans"] >= seuil].astype({"jours_sans": int})
    return out.sort_values(["jours_sans", "du"], ascending=[False, True]).reset_index(drop=True)


def course_par_mois(seances: pd.DataFrame) -> pd.DataFrame:
    """La course mois par mois : séances, heures, durée médiane et part du volume du mois (%)."""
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
    """La charge de chaque jour (somme de `colonne`), et 0 les jours sans séance.

    Les jours sans séance doivent être présents, à 0 : sans eux, la forme ne
    descendrait pas pendant un trou.
    """
    return seances.resample("D", on="WorkoutDay")[colonne].sum().reindex(jours, fill_value=0)


def calculer_charge(charge_jour: pd.Series, facteur: float = 1) -> pd.DataFrame:
    """Forme (42 jours), fatigue (7 jours) et fraîcheur (forme − fatigue).

    Moyennes exponentielles : chaque jour, la forme fait 1/42 du chemin vers la
    charge du jour, la fatigue 1/7. Les deux partent de 0 la veille du premier
    jour : `ewm` prendrait sinon la première charge comme point de départ.
    Avec des heures par jour, `facteur=7` donne la forme en heures par semaine.
    """
    charges = pd.concat([pd.Series([0.0]), charge_jour.reset_index(drop=True).astype(float)],
                        ignore_index=True)

    def moyenne(jours: int) -> pd.Series:
        lisse = charges.ewm(alpha=1 / jours, adjust=False).mean().iloc[1:]
        return lisse.set_axis(charge_jour.index) * facteur

    forme, fatigue = moyenne(42), moyenne(7)
    return pd.DataFrame({"forme": forme, "fatigue": fatigue, "fraicheur": forme - fatigue})


def parts_par_sport(seances: pd.DataFrame) -> pd.DataFrame:
    """Heures et TSS par sport, et la part de chacun dans le total (%).

    Une séance sans TSS compte pour 0 dans le TSS.
    """
    heures = seances.groupby("sport")["TimeTotalInHours"].sum()
    tss = seances.groupby("sport")["TSS"].sum()
    return pd.DataFrame({
        "heures": heures,
        "part_heures": heures / heures.sum() * 100,
        "tss": tss,
        "part_tss": tss / tss.sum() * 100,
    }).sort_values("heures", ascending=False)
