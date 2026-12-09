"""Revue de la saison 2026 : de l'export TrainingPeaks aux chiffres clés et aux figures.

Depuis la racine du dépôt : python scripts/revue_saison.py
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # pas de fenêtre : les figures vont dans des fichiers
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # trainrev/ est à la racine
from trainrev import clean, saison  # noqa: E402
from trainrev import figures as fg  # noqa: E402
from trainrev.load import ajouter_sport, charger_seances  # noqa: E402


def nb(x: float, decimales: int = 1) -> str:
    return f"{x:.{decimales}f}".replace(".", ",")


def semaine(dimanche: pd.Timestamp) -> str:
    return f"{dimanche - pd.Timedelta(days=6):%d.%m}–{dimanche:%d.%m}"


brut = charger_seances()
if (brut["WorkoutDay"].min(), brut["WorkoutDay"].max()) != (saison.DEBUT, saison.FIN):
    raise ValueError("L'export ne couvre pas DEBUT–FIN : mettre à jour trainrev/saison.py")
seances, rapport = clean.nettoyer(brut)
seances = ajouter_sport(seances)
vol = saison.sans_bol_dor(seances)
jours = pd.date_range(saison.DEBUT, saison.FIN)

print("== Nettoyage")
print(rapport.to_string(index=False))
print(f"{len(seances)} séances, {nb(seances['TimeTotalInHours'].sum())} h ; "
      f"sans le Bol d'Or : {len(vol)} séances, {nb(vol['TimeTotalInHours'].sum())} h")

print("\n== Ce qui justifie les seuils")
duree, fc, type_ = seances["TimeTotalInHours"], seances["HeartRateMax"], seances["WorkoutType"]
hors_velo = duree[type_ != "Bike"]
print(f"durée hors vélo : rien entre {nb(hors_velo[hors_velo <= 6].max(), 2)} h et {nb(hors_velo[hors_velo > 6].min())} h")
print(f"FC max : rien entre {fc[fc <= 200].max():.0f} et {fc[fc > 200].min():.0f} bpm")
if_median = seances.groupby("WorkoutType")["IF"].median()
titre = seances["Title"].fillna("")
facile = type_.isin(["Run", "Brick"]) & titre.str.contains("easy|endurance", case=False)
endurance = (type_ == "Swim") & titre.str.contains("endurance", case=False)
print(f"IF médian : course {nb(if_median['Run'], 2)}, enchaînement {nb(if_median['Brick'], 2)}, "
      f"courses « easy » ou « endurance » {nb(seances.loc[facile, 'IF'].median(), 2)} ; "
      f"natation {nb(if_median['Swim'], 2)}, natation « endurance » {nb(seances.loc[endurance, 'IF'].median(), 2)}")
sans_tss = seances["TSS"].isna()
print(f"séances sans TSS : {sans_tss.sum()} ({nb(duree[sans_tss].sum())} h)")
zones = seances[[f"HRZone{i}Minutes" for i in range(1, 8)]].sum(axis=1, min_count=1)
basse = zones / (duree * 60) < 0.5
print(f"couverture FC sous 50 % : {basse.sum()} séances, dont "
      f"{(basse & (seances['HeartRateAverage'] < 126)).sum()} avec une FC moyenne sous 126 bpm")

print("\n== Volume par semaine")
for nom, table in [("avec le Bol d'Or", seances), ("sans le Bol d'Or", vol)]:
    hebdo = saison.volume_hebdo(table)
    completes = saison.semaines_completes(hebdo)
    print(f"{nom} : {len(hebdo)} semaines, moyenne {nb(hebdo.mean())} h | {len(completes)} semaines complètes, "
          f"moyenne {nb(completes.mean())} h, médiane {nb(completes.median())} h, "
          f"max {nb(completes.max())} h ({semaine(completes.idxmax())})")
hebdo = saison.volume_hebdo(seances)
print("semaines sans séance :", ", ".join(semaine(d) for d in hebdo.index[hebdo == 0]))
par_groupby = seances.groupby(seances["WorkoutDay"].dt.to_period("W"))["TimeTotalInHours"].sum()
print(f"avec groupby : {len(par_groupby)} semaines, moyenne {nb(par_groupby.mean())} h "
      f"(resample : {len(hebdo)} semaines, {nb(hebdo.mean())} h)")

print("\n== Sports, régularité, course")
parts = saison.parts_par_sport(vol)
print("part des heures (%) :", {s: nb(p) for s, p in parts["part_heures"].items()})
print(f"jours avec au moins une séance : {seances['WorkoutDay'].nunique()} sur {len(jours)}")
trous = saison.trous(seances)
print(f"trous de 3 jours ou plus : {len(trous)} :",
      ", ".join(f"{t.du:%d.%m}–{t.au:%d.%m} ({t.jours_sans} j)" for t in trous.itertuples()))
course = saison.course_par_mois(vol)
print(course.rename(index=lambda d: f"{d:%m.%Y}").round(1).to_string())
mars_nov = course.loc["2026-03":"2026-11", "part"]
print(f"part de la course de mars à novembre : de {nb(mars_nov.min())} à {nb(mars_nov.max())} %")

print("\n== Charge, sans le Bol d'Or")
en_heures = saison.calculer_charge(saison.charge_par_jour(vol, "TimeTotalInHours", jours), facteur=7)
en_tss = saison.calculer_charge(saison.charge_par_jour(vol, "TSS", jours))
for nom, charge in [("heures (h par semaine)", en_heures), ("TSS", en_tss)]:
    forme = charge["forme"]
    print(f"forme en {nom} : maximum {nb(forme.max())} le {forme.idxmax():%d.%m}, "
          f"{nb(forme.iloc[-1])} le {forme.index[-1]:%d.%m}")
print(parts.round(1).to_string())

fg.style()
fg.sauver(fg.barres_semaines(
    saison.volume_par_sport(vol),
    "Volume d'entraînement par semaine et par discipline, 01.01–08.12.2026",
    "Sans le Bol d'Or du Léman (régate de 19,1 h, 06.06) · semaines incomplètes aux bords : "
    "01–04.01 et 07–08.12 · traits : courses",
    saison.COURSES), "volume_hebdo_sport")
fg.sauver(fg.courbes_charge(
    en_heures, "Forme, fatigue et fraîcheur, charge en heures, 01.01–08.12.2026", "heures par semaine",
    "En heures parce que l'IF de course et de natation n'est pas fiable · sans le Bol d'Or · "
    "la forme part de 0 au 01.01 : sous-estimée en janvier et février",
    saison.COURSES), "charge")
fg.sauver(fg.courbes_charge(
    en_tss, "Forme, fatigue et fraîcheur, charge en TSS, 01.01–08.12.2026", "TSS par jour",
    "Pour comparaison, le TSS de TrainingPeaks tel quel : gonflé en course (seuil mal réglé) · "
    "sans le Bol d'Or",
    saison.COURSES), "charge_tss")
print("\nfigures enregistrées dans figures/")
