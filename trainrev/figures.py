"""Style des figures et fonctions de dessin.

Une couleur fixe par sport, une légende au-dessus du graphique, un seul axe
vertical par panneau : deux unités différentes, deux panneaux.
"""
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from trainrev.load import RACINE

FIGURES = RACINE / "figures"

# Ordre du triathlon, puis le reste. La couleur suit le sport, jamais son rang.
SPORTS = ["Natation", "Vélo", "Course", "Renforcement", "Autre"]
COULEURS = {
    "Natation": "#257de0",      # bleu
    "Vélo": "#f47230",          # orange
    "Course": "#00b894",        # vert d'eau
    "Renforcement": "#f2a600",  # jaune
    "Autre": "#ee7fac",         # rose
}
# Pour les courbes qui ne sont pas des sports (forme, fatigue, fraîcheur)
COURBES = ["#257de0", "#f47230", "#00b894"]

ENCRE = "#191919"
ENCRE_2 = "#666666"
GRILLE = "#e7e7e7"
AXE = "#c2c2c2"

MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin",
        "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def style() -> None:
    """Règle matplotlib une fois pour toutes, avant de dessiner."""
    plt.rcParams.update({
        "figure.figsize": (11, 4.2),
        "figure.dpi": 110,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 10,
        "text.color": ENCRE,
        "axes.labelcolor": ENCRE_2,
        "axes.titlesize": 12,
        "axes.titleweight": "semibold",
        "axes.titlelocation": "left",
        "axes.edgecolor": AXE,
        "axes.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "axes.axisbelow": True,
        "grid.color": GRILLE,
        "grid.linewidth": 0.8,
        "grid.linestyle": "-",
        "xtick.color": ENCRE_2,
        "ytick.color": ENCRE_2,
        "ytick.left": False,
        "lines.linewidth": 1.6,
        "lines.solid_capstyle": "round",
        "lines.solid_joinstyle": "round",
        "legend.frameon": False,
        "legend.fontsize": 9,
        "savefig.bbox": "tight",
        "savefig.dpi": 200,
    })


def _axe_mois(ax) -> None:
    """Graduations au début de chaque mois, en français."""
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: MOIS[mdates.num2date(x).month - 1]))


def _entete(ax, titre: str, sous_titre: str) -> None:
    """De haut en bas : titre, sous-titre, légende, puis le graphique.

    La légende a sa propre bande : elle ne cache ni les données ni les noms des courses.
    """
    poignees, _ = ax.get_legend_handles_labels()
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=len(poignees),
              borderaxespad=0.2, handlelength=1.4, columnspacing=1.6)
    ax.annotate(sous_titre, xy=(0, 1), xycoords="axes fraction", xytext=(0, 24),
                textcoords="offset points", va="bottom", color=ENCRE_2, fontsize=9)
    ax.set_title(titre, pad=43)


def _courses(ax, courses: dict, noms: bool = True) -> None:
    """Un trait vertical fin par course et, si `noms`, le nom en haut du panneau."""
    if noms:
        bas, haut = ax.get_ylim()
        ax.set_ylim(bas, haut * 1.4)  # de la place pour les noms, au-dessus des données
    for nom, date in courses.items():
        x = pd.Timestamp(date)
        ax.axvline(x, color=AXE, linewidth=0.8, zorder=0)
        if noms:
            ax.text(x, 0.98, " " + nom, transform=ax.get_xaxis_transform(), rotation=90,
                    va="top", ha="right", fontsize=7.5, color=ENCRE_2)


def barres_semaines(par_sport: pd.DataFrame, titre: str, sous_titre: str, courses: dict):
    """Heures par semaine, empilées par sport.

    L'index est celui de `resample("W")`, le dimanche : chaque barre est centrée sur le jeudi.
    """
    fig, ax = plt.subplots()
    x = par_sport.index - pd.Timedelta(days=3)
    bas = pd.Series(0.0, index=par_sport.index)
    for sport in [s for s in SPORTS if s in par_sport.columns]:
        ax.bar(x, par_sport[sport].values, width=5.2, bottom=bas.values,
               color=COULEURS[sport], edgecolor="white", linewidth=0.8, label=sport)
        bas = bas + par_sport[sport]
    ax.set_ylabel("heures par semaine")
    _entete(ax, titre, sous_titre)
    _axe_mois(ax)
    _courses(ax, courses)
    return fig


def courbes_charge(charge: pd.DataFrame, titre: str, unite: str, sous_titre: str, courses: dict):
    """Deux panneaux : forme et fatigue en haut, fraîcheur en bas.

    Deux panneaux, parce que la fraîcheur tourne autour de zéro alors que la forme et
    la fatigue sont toujours positives.
    """
    fig, (haut, bas) = plt.subplots(2, 1, figsize=(11, 6), sharex=True,
                                    gridspec_kw={"height_ratios": [2, 1], "hspace": 0.12})
    haut.plot(charge.index, charge["forme"], color=COURBES[0], linewidth=2.0, label="forme (42 jours)", zorder=3)
    haut.plot(charge.index, charge["fatigue"], color=COURBES[1], linewidth=1.0, label="fatigue (7 jours)")
    haut.set_ylabel(unite)
    haut.set_ylim(bottom=0)
    _entete(haut, titre, sous_titre)
    bas.axhline(0, color=AXE, linewidth=0.8)
    bas.plot(charge.index, charge["fraicheur"], color=COURBES[2], linewidth=1.4)
    bas.set_ylabel("fraîcheur\n(forme − fatigue)")
    _axe_mois(bas)
    _courses(haut, courses)
    _courses(bas, courses, noms=False)
    return fig


def sauver(fig, nom: str) -> Path:
    """Enregistre la figure dans figures/<nom>.png et renvoie le chemin."""
    FIGURES.mkdir(exist_ok=True)
    chemin = FIGURES / f"{nom}.png"
    fig.savefig(chemin)
    return chemin
