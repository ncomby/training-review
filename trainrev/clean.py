"""Règles de nettoyage de workouts.csv.

Une fonction par règle : elle prend un DataFrame et en renvoie un nouveau, sans
modifier l'entrée. Une règle retire les lignes qui ne sont pas des séances, ou
marque une séance douteuse dans une colonne booléenne. Les seuils sont justifiés
dans notes/methode.md.
"""
import pandas as pd


def supprimer_colonnes_vides(df: pd.DataFrame) -> pd.DataFrame:
    """Retire les colonnes sans aucune valeur."""
    return df.dropna(axis="columns", how="all")


def convertir_unites(df: pd.DataFrame) -> pd.DataFrame:
    """Distances de m en km, vitesse de m/s en km/h. Les durées restent en heures."""
    out = df.copy()
    out["distance_km"] = out["DistanceInMeters"] / 1000
    out["distance_prevue_km"] = out["PlannedDistanceInMeters"] / 1000
    out["vitesse_kmh"] = out["VelocityAverage"] * 3.6
    return out.drop(columns=["DistanceInMeters", "PlannedDistanceInMeters", "VelocityAverage"])


def garder_realisees(df: pd.DataFrame) -> pd.DataFrame:
    """Ne garde que les séances réalisées : les lignes avec un temps enregistré."""
    masque = df["TimeTotalInHours"].notna()
    return df[masque].copy()


def supprimer_doublons_exacts(df: pd.DataFrame) -> pd.DataFrame:
    """Retire une séance enregistrée deux fois : même jour, sport, durée et FC moyenne.

    Le jour et le sport ne suffisent pas : deux courses le même jour, ça arrive.
    Sans FC (séance saisie à la main), on ne tranche pas et les deux lignes restent.
    """
    doublons = df["HeartRateAverage"].notna() & df.duplicated(
        subset=["WorkoutDay", "WorkoutType", "TimeTotalInHours", "HeartRateAverage"])
    return df[~doublons].copy()


def marquer_duree_aberrante(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute `suspect_duree` : plus de 6 h, sauf à vélo, où les longues sorties sont normales."""
    out = df.copy()
    out["suspect_duree"] = (out["TimeTotalInHours"] > 6) & (out["WorkoutType"] != "Bike")
    return out


def marquer_fc_suspecte(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute `suspect_fc` : une FC max au-dessus de 200 bpm, tous sports."""
    out = df.copy()
    out["suspect_fc"] = out["HeartRateMax"] > 200
    return out


def marquer_if_non_fiable(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute `if_non_fiable` : toutes les courses (Run et Brick), le seuil de course étant mal réglé."""
    out = df.copy()
    out["if_non_fiable"] = out["WorkoutType"].isin(["Run", "Brick"])
    return out


ETAPES = [
    supprimer_colonnes_vides,
    convertir_unites,
    garder_realisees,
    supprimer_doublons_exacts,
    marquer_duree_aberrante,
    marquer_fc_suspecte,
    marquer_if_non_fiable,
]


def nettoyer(df: pd.DataFrame, etapes=ETAPES) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Applique les règles dans l'ordre. Renvoie (séances propres, rapport).

    Le rapport donne, pour chaque règle, les lignes avant et après, et le nombre de
    séances marquées dans chaque colonne booléenne qu'elle a créée.
    """
    rapport = []
    for etape in etapes:
        avant, colonnes_avant = len(df), set(df.columns)
        df = etape(df)
        nouvelles = [c for c in df.columns if c not in colonnes_avant and df[c].dtype == bool]
        rapport.append({
            "règle": etape.__name__,
            "lignes_avant": avant,
            "lignes_après": len(df),
            "retirées": avant - len(df),
            "marquées": {c: int(df[c].sum()) for c in nouvelles} or "",
        })
    return df, pd.DataFrame(rapport)
