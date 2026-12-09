"""Règles de nettoyage de workouts.csv.

Une fonction par règle. Chacune prend un DataFrame, en renvoie un nouveau (jamais
de modification sur place) et ne fait qu'une chose. Chaque règle a son test dans
tests/test_clean.py.

Deux sortes de règles :
- retirer : la ligne n'est pas une séance (repos, doublon) ;
- marquer : la séance existe, mais une valeur est douteuse. On ajoute une colonne
  booléenne et c'est l'analyse qui décide quoi en faire.
"""
import pandas as pd


def supprimer_colonnes_vides(df: pd.DataFrame) -> pd.DataFrame:
    """Retire les colonnes sans aucune valeur (10 dans l'export du 08.12.2026)."""
    return df.dropna(axis="columns", how="all")


def convertir_unites(df: pd.DataFrame) -> pd.DataFrame:
    """Distances de mètres en km, vitesse de m/s en km/h.

    VelocityAverage vaut exactement distance ÷ durée totale (rapport de 1,00 sur
    tous les sports) : ce sont bien des m/s. Les durées restent en heures, les
    zones en minutes.
    """
    out = df.copy()
    out["distance_km"] = out["DistanceInMeters"] / 1000
    out["distance_prevue_km"] = out["PlannedDistanceInMeters"] / 1000
    out["vitesse_kmh"] = out["VelocityAverage"] * 3.6
    return out.drop(columns=["DistanceInMeters", "PlannedDistanceInMeters", "VelocityAverage"])


def garder_realisees(df: pd.DataFrame) -> pd.DataFrame:
    """Ne garde que les séances réalisées.

    Ma définition d'une séance réalisée : une ligne avec un temps enregistré. Cela
    enlève les jours de repos, les séances prévues pas faites et les entrées sans
    durée.
    """
    masque = df["TimeTotalInHours"].notna()
    return df[masque].copy()


def supprimer_doublons_exacts(df: pd.DataFrame) -> pd.DataFrame:
    """Retire les doublons exacts.

    Un doublon : deux séances d'un même sport, le même jour, de même durée et de
    même fréquence cardiaque moyenne. Le jour et le sport ne suffisent pas : il
    m'arrive de courir deux fois dans la journée. La fréquence cardiaque est un
    garde-fou : si elle manque (séance entrée à la main), on ne tranche pas et les
    deux lignes restent.
    """
    doublons = df["HeartRateAverage"].notna() & df.duplicated(
        subset=["WorkoutDay", "WorkoutType", "TimeTotalInHours", "HeartRateAverage"])
    return df[~doublons].copy()


def marquer_duree_aberrante(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute la colonne booléenne `suspect_duree`.

    À vélo, pas de seuil : les temps allongés en Ironman, avec le vélo qui attend
    en transition, ne le permettent pas. Pour tout le reste, une séance de plus de
    6 h (strictement) est marquée : hors vélo, aucune séance entre 2,25 h et 19,1 h.
    Le Bol d'Or du Léman, une régate de 19,1 h, est marqué pour ne pas fausser les
    volumes par semaine.

    Pas de seuil bas : les séances très courtes sont de vrais essais pendant la
    blessure, je les garde.
    """
    out = df.copy()
    out["suspect_duree"] = (out["TimeTotalInHours"] > 6) & (out["WorkoutType"] != "Bike")
    return out


def marquer_fc_suspecte(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute la colonne booléenne `suspect_fc` : une FC max aberrante.

    Ma règle : FC max au-dessus de 200 bpm, tous sports. Aucune valeur entre 192 et
    212 bpm : le seuil ne tombe pas sur un cas limite.

    J'ai aussi essayé de repérer les décrochages du capteur avec la part de la
    séance passée dans les zones de FC. Je l'ai abandonné : la zone 1 commence à
    126 bpm, donc de nombreuses séances faciles étaient marquées à tort.
    """
    out = df.copy()
    out["suspect_fc"] = out["HeartRateMax"] > 200
    return out


def marquer_if_non_fiable(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute la colonne booléenne `if_non_fiable`.

    Le seuil de course est mal réglé dans TrainingPeaks : IF médian de 1,12 en
    course et de 1,22 en enchaînement, et encore 1,09 sur les courses titrées
    « easy » ou « endurance ». On marque donc toutes les courses : Run et Brick.
    """
    out = df.copy()
    out["if_non_fiable"] = out["WorkoutType"].isin(["Run", "Brick"])
    return out


# --- Chaîne complète ----------------------------------------------------------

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
