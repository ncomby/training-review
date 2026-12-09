"""Revue de la saison 2026 : de l'export TrainingPeaks brut aux chiffres et aux figures.

Depuis la racine du dépôt :

    python scripts/revue_saison.py

Lit data/raw/workouts/workouts.csv, applique les règles de nettoyage, affiche les
chiffres clés et enregistre les trois figures dans figures/.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # pas de fenêtre : les figures vont dans des fichiers
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # trainrev/ est à la racine

from trainrev import clean, saison  # noqa: E402
from trainrev import figures as fg  # noqa: E402
from trainrev.load import ajouter_sport, charger_seances  # noqa: E402

pd.set_option("display.width", 160)


def nb(x: float, decimales: int = 1) -> str:
    """Un nombre avec la virgule décimale."""
    return f"{x:.{decimales}f}".replace(".", ",")


def semaine(dimanche: pd.Timestamp) -> str:
    """La semaine du lundi au dimanche, à partir de son étiquette (le dimanche)."""
    return f"{dimanche - pd.Timedelta(days=6):%d.%m}–{dimanche:%d.%m}"


def titre(texte: str) -> None:
    print(f"\n== {texte} " + "=" * (70 - len(texte)))


def export_et_nettoyage(brut: pd.DataFrame, rapport: pd.DataFrame) -> None:
    titre("Export et nettoyage")
    debut, fin = brut["WorkoutDay"].min(), brut["WorkoutDay"].max()
    if (debut, fin) != (saison.DEBUT, saison.FIN):
        raise ValueError(f"L'export va du {debut:%d.%m.%Y} au {fin:%d.%m.%Y} : "
                         "mettre à jour DEBUT et FIN dans trainrev/saison.py")
    vides = brut.columns[brut.isna().all()]
    print(f"export : {len(brut)} lignes, {brut.shape[1]} colonnes dont {len(vides)} vides, "
          f"du {debut:%d.%m.%Y} au {fin:%d.%m.%Y}")
    sans_temps = brut[brut["TimeTotalInHours"].isna()]
    repos = sans_temps["WorkoutType"] == "Day Off"
    prevues = ~repos & sans_temps["PlannedDuration"].notna()
    print(f"lignes sans temps enregistré : {len(sans_temps)} = {repos.sum()} jours de repos, "
          f"{prevues.sum()} séances prévues non réalisées, {(~repos & ~prevues).sum()} entrées sans durée")
    print(f"lignes entièrement identiques à une ligne précédente : {brut.duplicated().sum()}")
    print(rapport.to_string(index=False))


def controles_des_regles(seances: pd.DataFrame) -> None:
    """Les chiffres qui justifient les seuils de clean.py."""
    titre("Contrôles des règles")
    duree = seances["TimeTotalInHours"]
    vitesse = seances["vitesse_kmh"] / (seances["distance_km"] / duree)
    print("vitesse moyenne ÷ (distance ÷ durée), médiane par type :",
          vitesse.groupby(seances["WorkoutType"]).median().round(2).dropna().to_dict())
    hors_velo = duree[seances["WorkoutType"] != "Bike"]
    velo = duree[seances["WorkoutType"] == "Bike"].nlargest(2)
    print(f"durée hors vélo : rien entre {nb(hors_velo[hors_velo <= 6].max(), 2)} h et "
          f"{nb(hors_velo[hors_velo > 6].min())} h ; les deux plus longues sorties vélo : "
          f"{nb(velo.iloc[1])} h et {nb(velo.iloc[0])} h")
    courtes = seances[duree < 5 / 60]
    print(f"séances de moins de 5 min : {len(courtes)} "
          f"({courtes['WorkoutType'].value_counts().to_dict()}), "
          f"{nb(courtes['TimeTotalInHours'].sum() * 60, 0)} min au total")
    fc = seances["HeartRateMax"]
    au_dessus = seances.loc[fc > 200, ["WorkoutType", "HeartRateMax"]].sort_values("HeartRateMax")
    print(f"FC max : la plus haute sous le seuil {fc[fc <= 200].max():.0f} bpm ; au-dessus : "
          + ", ".join(f"{t} {v:.0f} bpm" for t, v in au_dessus.itertuples(index=False)))

    # Couverture FC, essayée puis abandonnée : minutes en zones 1 à 7 ÷ minutes de la séance.
    zones = seances[[f"HRZone{i}Minutes" for i in range(1, 8)]].sum(axis=1, min_count=1)
    basse = zones / (duree * 60) < 0.5
    print(f"couverture FC sous 50 % : {basse.sum()} séances, dont {(basse & (seances['HeartRateAverage'] < 126)).sum()} "
          f"avec une FC moyenne sous 126 bpm ; courses : {(basse & (seances['WorkoutType'] == 'Run')).sum()}")

    puissance = {"Swim": 3}  # la natation suit IF³, les autres IF²
    exposant = seances["WorkoutType"].map(puissance).fillna(2)
    ratio = seances["TSS"] / (100 * duree * seances["IF"] ** exposant)
    print("TSS ÷ (100 × heures × IF^k), médiane par type :",
          ratio.groupby(seances["WorkoutType"]).median().round(2).dropna().to_dict())
    print("IF médian par type :", seances.groupby("WorkoutType")["IF"].median().round(2).dropna().to_dict())
    titres = seances["Title"].fillna("").str.lower()
    courses = seances["WorkoutType"].isin(["Run", "Brick"])
    faciles = courses & titres.str.contains("easy|endurance")
    print(f"courses et enchaînements titrés « easy » ou « endurance » : {faciles.sum()}, "
          f"IF médian {nb(seances.loc[faciles, 'IF'].median(), 2)}")
    natation = seances["WorkoutType"] == "Swim"
    for libelle, masque in [("toutes", natation),
                            ("titrées « endurance »", natation & titres.str.contains("endurance")),
                            ("titrées « tech »", natation & titres.str.contains("tech"))]:
        avec_if = masque & seances["IF"].notna()
        print(f"natation, {libelle} : {avec_if.sum()} avec un IF, IF médian {nb(seances.loc[avec_if, 'IF'].median(), 2)}")
    sans_tss = seances["TSS"].isna()
    print(f"séances sans TSS : {sans_tss.sum()} ({nb(duree[sans_tss].sum())} h)")
    nulle = seances["distance_km"] == 0
    print(f"distance nulle : {nulle.sum()} séances, types {seances.loc[nulle, 'WorkoutType'].value_counts().to_dict()}")


def volume(seances: pd.DataFrame, vol: pd.DataFrame) -> None:
    titre("Volume par semaine")
    bol_dor = seances[seances["suspect_duree"]]
    print(f"mis à part : {len(bol_dor)} séance, {nb(bol_dor['TimeTotalInHours'].sum())} h le "
          + ", ".join(f"{d:%d.%m}" for d in bol_dor["WorkoutDay"]))
    print(f"toutes les séances : {len(seances)}, {nb(seances['TimeTotalInHours'].sum())} h ; "
          f"sans le Bol d'Or : {len(vol)} séances, {nb(vol['TimeTotalInHours'].sum())} h, "
          f"du {saison.DEBUT:%d.%m} au {saison.FIN:%d.%m}")
    jours_course = seances[seances["WorkoutDay"].isin(pd.to_datetime(list(saison.COURSES.values())))]
    print(f"jours de course : séances par sport {jours_course['sport'].value_counts().to_dict()}")
    for libelle, table in [("avec le Bol d'Or", seances), ("sans le Bol d'Or", vol)]:
        hebdo = saison.volume_hebdo(table)
        completes = saison.semaines_completes(hebdo)
        print(f"{libelle:17}: {len(hebdo)} semaines, moyenne {nb(hebdo.mean())} h, médiane {nb(hebdo.median())} h"
              f" | {len(completes)} semaines complètes, moyenne {nb(completes.mean())} h, "
              f"médiane {nb(completes.median())} h | max {nb(completes.max())} h ({semaine(completes.idxmax())})")
    hebdo = saison.volume_hebdo(seances)
    vides = hebdo[hebdo == 0]
    print("semaines sans séance :", ", ".join(semaine(d) for d in vides.index))
    par_groupby = seances.groupby(seances["WorkoutDay"].dt.to_period("W"))["TimeTotalInHours"].sum()
    print(f"toutes les séances, groupby par semaine : {len(par_groupby)} semaines, moyenne {nb(par_groupby.mean())} h "
          f"(resample : {len(hebdo)} semaines, {nb(hebdo.mean())} h)")


def regularite(seances: pd.DataFrame, vol: pd.DataFrame) -> None:
    titre("Régularité, trous, course")
    jours = saison.jours_export()
    par_semaine = saison.jours_par_semaine(seances)
    print(f"jours avec au moins une séance : {seances['WorkoutDay'].nunique()} sur {len(jours)} ; "
          f"par semaine : moyenne {nb(par_semaine.mean())}, médiane {par_semaine.median():.0f} "
          f"({len(par_semaine)} semaines)")
    trous = saison.trous(seances)
    print(f"trous de 3 jours ou plus : {len(trous)}")
    for t in trous.itertuples():
        print(f"  {t.du:%d.%m}–{t.au:%d.%m} : {t.jours_sans} jours")
    course = saison.course_par_mois(vol)
    affichage = course.rename(index=lambda d: f"{d:%m.%Y}").round(1)
    print("course par mois, sans le Bol d'Or (n, heures, durée médiane en min, part du volume en %) :")
    print(affichage.to_string())
    mars_nov = course.loc["2026-03":"2026-11", "part"]
    print(f"part de la course de mars à novembre : de {nb(mars_nov.min())} à {nb(mars_nov.max())} %")


def charge(vol: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    titre("Charge (sans le Bol d'Or)")
    jours = saison.jours_export()
    en_heures = saison.calculer_charge(saison.charge_par_jour(vol, "TimeTotalInHours", jours), facteur=7)
    en_tss = saison.calculer_charge(saison.charge_par_jour(vol, "TSS", jours))
    for libelle, c, unite in [("heures", en_heures, " h par semaine"), ("TSS", en_tss, "")]:
        forme = c["forme"]
        print(f"forme en {libelle} : maximum {nb(forme.max())}{unite} le {forme.idxmax():%d.%m}, "
              f"{nb(forme.iloc[-1])}{unite} le {forme.index[-1]:%d.%m}")
    parts = saison.parts_par_sport(vol)
    print("heures et TSS par sport :")
    print(parts.round(1).to_string())
    return en_heures, en_tss


def dessiner(vol: pd.DataFrame, en_heures: pd.DataFrame, en_tss: pd.DataFrame) -> None:
    titre("Figures")
    fg.style()
    fig, _ = fg.barres_semaines(
        saison.volume_par_sport(vol),
        "Volume d'entraînement par semaine et par discipline, 01.01–08.12.2026",
        "Sans le Bol d'Or du Léman (régate de 19,1 h, 06.06) · semaines incomplètes aux bords : "
        "01–04.01 et 07–08.12 · traits : courses",
        courses=saison.COURSES)
    chemins = [fg.sauver(fig, "volume_hebdo_sport")]
    fig_h, _ = fg.courbes_charge(
        en_heures, titre="Forme, fatigue et fraîcheur, charge en heures, 01.01–08.12.2026",
        unite="heures par semaine",
        sous_titre="En heures parce que l'IF de course et de natation n'est pas fiable · sans le Bol d'Or · "
                   "la forme part de 0 au 01.01 : sous-estimée en janvier et février",
        courses=saison.COURSES)
    chemins.append(fg.sauver(fig_h, "charge"))
    fig_t, _ = fg.courbes_charge(
        en_tss, titre="Forme, fatigue et fraîcheur, charge en TSS, 01.01–08.12.2026",
        unite="TSS par jour",
        sous_titre="Pour comparaison, le TSS de TrainingPeaks tel quel : gonflé en course (seuil mal réglé) · "
                   "sans le Bol d'Or",
        courses=saison.COURSES)
    chemins.append(fg.sauver(fig_t, "charge_tss"))
    plt.close("all")
    for chemin in chemins:
        print(chemin.relative_to(fg.RACINE))


def main() -> None:
    brut = charger_seances()
    propre, rapport = clean.nettoyer(brut)
    seances = ajouter_sport(propre)
    vol = saison.sans_bol_dor(seances)

    export_et_nettoyage(brut, rapport)
    controles_des_regles(seances)
    volume(seances, vol)
    print("\nheures par sport, sans le Bol d'Or (%) :",
          {s: nb(p) for s, p in saison.parts_par_sport(vol)["part_heures"].items()})
    regularite(seances, vol)
    en_heures, en_tss = charge(vol)
    dessiner(vol, en_heures, en_tss)


if __name__ == "__main__":
    main()
