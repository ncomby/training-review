"""Style des figures et fonctions de dessin.

Le script choisit quoi montrer (les tableaux, le titre, les courses) ; ce module
ne fait que dessiner, toujours de la même façon :
- une couleur fixe par sport, dans un ordre fixe (palette vérifiée pour les
  principaux daltonismes) ;
- traits fins, grille horizontale discrète, pas de cadre ;
- une légende dès qu'il y a deux courbes ou plus ; le texte reste gris ou noir,
  jamais de la couleur d'une courbe ;
- un seul axe vertical par panneau. Deux unités différentes : deux panneaux.

Quatre couleurs sur cinq sont claires sur fond blanc (contraste < 3:1) : la
légende et les chiffres affichés par le script portent l'information.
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


def _entete(ax, titre: str, sous_titre: str | None, legende: bool) -> None:
    """De haut en bas : titre, sous-titre, légende, puis le graphique.

    La légende a sa propre bande au-dessus du graphique : elle ne cache ni les
    données ni les noms des courses.
    """
    y = 4  # points au-dessus du graphique
    if legende:
        poignees, _ = ax.get_legend_handles_labels()
        ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=len(poignees),
                  borderaxespad=0.2, handlelength=1.4, columnspacing=1.6)
        y += 20
    if sous_titre:
        ax.annotate(sous_titre, xy=(0, 1), xycoords="axes fraction", xytext=(0, y),
                    textcoords="offset points", va="bottom", color=ENCRE_2, fontsize=9)
        y += 15
    ax.set_title(titre, pad=y + 4)


def _marge_haute(ax, facteur: float = 1.4) -> None:
    """Laisse de la place en haut pour les noms des courses, au-dessus des données."""
    bas, haut = ax.get_ylim()
    ax.set_ylim(bas, haut * facteur)


def marquer_courses(ax, courses: dict) -> None:
    """Un trait vertical fin et le nom de la course, pour chaque date connue.

    `courses` : {nom: "AAAA-MM-JJ"} ; une date à None est ignorée.
    """
    for nom, date in courses.items():
        if date is None:
            continue
        x = pd.Timestamp(date)
        ax.axvline(x, color=AXE, linewidth=0.8, zorder=0)
        ax.text(x, 0.98, " " + nom, transform=ax.get_xaxis_transform(), rotation=90,
                va="top", ha="right", fontsize=7.5, color=ENCRE_2)


def barres_semaines(donnees, titre: str, sous_titre: str | None = None,
                    unite: str = "heures par semaine", courses: dict | None = None):
    """Barres hebdomadaires : une Series (une couleur) ou un DataFrame (empilé par sport).

    L'index doit être celui de `resample("W")` : le dimanche qui termine chaque
    semaine. Chaque barre est centrée sur le jeudi, le milieu de la semaine.
    Renvoie (fig, ax).
    """
    fig, ax = plt.subplots()
    x = donnees.index - pd.Timedelta(days=3)
    largeur = 5.2  # jours ; l'espace entre deux barres reste blanc
    if isinstance(donnees, pd.Series):
        ax.bar(x, donnees.values, width=largeur, color=COURBES[0], linewidth=0)
    else:
        inconnus = [c for c in donnees.columns if c not in COULEURS]
        if inconnus:
            raise ValueError(f"Colonnes sans couleur : {inconnus} (attendu : {SPORTS})")
        bas = pd.Series(0.0, index=donnees.index)
        for sport in [s for s in SPORTS if s in donnees.columns]:
            ax.bar(x, donnees[sport].values, width=largeur, bottom=bas.values,
                   color=COULEURS[sport], edgecolor="white", linewidth=0.8, label=sport)
            bas = bas + donnees[sport]
    ax.set_ylabel(unite)
    _entete(ax, titre, sous_titre, legende=isinstance(donnees, pd.DataFrame))
    _axe_mois(ax)
    if courses:
        _marge_haute(ax)
        marquer_courses(ax, courses)
    return fig, ax


def courbes_charge(charge: pd.DataFrame, titre: str, unite: str,
                   sous_titre: str | None = None, courses: dict | None = None):
    """Deux panneaux : forme et fatigue en haut, fraîcheur (forme − fatigue) en bas.

    `charge` : index quotidien, colonnes `forme`, `fatigue`, `fraicheur`.
    Deux panneaux, parce que la fraîcheur tourne autour de zéro alors que la forme
    et la fatigue sont toujours positives. Renvoie (fig, (haut, bas)).
    """
    manquantes = {"forme", "fatigue", "fraicheur"} - set(charge.columns)
    if manquantes:
        raise ValueError(f"Colonnes manquantes dans charge : {sorted(manquantes)}")
    fig, (haut, bas) = plt.subplots(2, 1, figsize=(11, 6), sharex=True,
                                    gridspec_kw={"height_ratios": [2, 1], "hspace": 0.12})
    haut.plot(charge.index, charge["forme"], color=COURBES[0], linewidth=2.0, label="forme (42 jours)", zorder=3)
    haut.plot(charge.index, charge["fatigue"], color=COURBES[1], linewidth=1.0, label="fatigue (7 jours)")
    haut.set_ylabel(unite)
    haut.set_ylim(bottom=0)
    _entete(haut, titre, sous_titre, legende=True)
    bas.axhline(0, color=AXE, linewidth=0.8)
    bas.plot(charge.index, charge["fraicheur"], color=COURBES[2], linewidth=1.4)
    bas.set_ylabel("fraîcheur\n(forme − fatigue)")
    _axe_mois(bas)
    if courses:
        _marge_haute(haut)
        marquer_courses(haut, courses)
        for nom, date in courses.items():
            if date is not None:
                bas.axvline(pd.Timestamp(date), color=AXE, linewidth=0.8, zorder=0)
    return fig, (haut, bas)


def sauver(fig, nom: str) -> Path:
    """Enregistre la figure dans figures/<nom>.png et renvoie le chemin."""
    FIGURES.mkdir(exist_ok=True)
    chemin = FIGURES / f"{nom}.png"
    fig.savefig(chemin)
    return chemin
