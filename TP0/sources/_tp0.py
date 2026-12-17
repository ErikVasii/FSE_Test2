"""Outils pour les pages du TP0 : figures, construction pas à pas du fichier
d'instructions et lecture du .F06 de MYSTRAN.

Ce fichier est modifiable par l'équipe enseignante. Les pages
l'importent avec `from _tp0 import *`.
"""
import re
import numpy as np
import matplotlib.pyplot as plt

ACCENT = "#d95f02"     # ce qui est ajouté à l'étape courante
GRIS = "0.75"          # le reste du modèle

# ---------------------------------------------------------------------------
# Problème modèle
# ---------------------------------------------------------------------------
MODELE = dict(
    noeuds={1: (0, 0), 2: (10, 0), 3: (10, 10)},
    barreaux={1: (1, 2), 2: (2, 3), 3: (1, 3)},
    pivots=(1,), rouleaux=(2,),
    forces=[(3, (2.0, 1.0))],
)

FICHIER_DEPART = "../fichiers-etudiants/TP0_fichier_depart.dat"
F06_DEMO = "demo-mystran/TP0_fichier_depart.F06"
CONSOLE_DEMO = "demo-mystran/console.txt"

# Étapes de construction : (titre, section, lignes ajoutées, parties actives de la figure)
ETAPES = [
    ("Type d'analyse", "exec", ["SOL 101"], set()),
    ("Nœuds", "bulk", ["$",
                       "GRID, 1, , 0.0, 0.0, 0.0, , 3456",
                       "GRID, 2, , 10.0, 0.0, 0.0, , 3456",
                       "GRID, 3, , 10.0, 10.0, 0.0, , 3456"], {"noeuds"}),
    ("Éléments", "bulk", ["$",
                          "CROD, 1, 1, 1, 2",
                          "CROD, 2, 2, 2, 3",
                          "CROD, 3, 3, 1, 3"], {"barreaux"}),
    ("Propriétés", "bulk", ["$",
                            "PROD, 1, 1, 100.0",
                            "PROD, 2, 1, 50.0",
                            "PROD, 3, 1, 282.843"], {"barreaux"}),
    ("Matériau", "bulk", ["$", "MAT1, 1, 1.0"], {"barreaux"}),
    ("Chargement", "bulk", ["$", "FORCE, 100, 3, , 1.0, 2.0, 1.0, 0.0"], {"force"}),
    ("Conditions limites", "bulk", ["$",
                                    "SPC1, 101, 12, 1",
                                    "SPC1, 101, 2, 2",
                                    "$"], {"appuis"}),
    ("Cas de chargement", "case", ["LOAD = 100", "SPC = 101"], {"force", "appuis"}),
    ("Résultats demandés", "case", ["$", "DISP = ALL", "FORCE = ALL",
                                    "SPCFORCES = ALL"], set()),
]

# Format des cartes (champs 1 à 9) et signification des champs utilisés
FORMATS = {
    "SOL": (["SOL", "n"], {"n": "Type de solution : 101 = statique linéaire"}),
    "GRID": (["GRID", "ID", "CP", "X1", "X2", "X3", "CD", "PS", "SEID"],
             {"ID": "Numéro du nœud (entier > 0)",
              "CP": "Repère des coordonnées (vide = repère global)",
              "X1, X2, X3": "Coordonnées du nœud (réels)",
              "CD": "Repère des déplacements (vide = repère global)",
              "PS": "Degrés de liberté bloqués en permanence : 3456 bloque uz et les trois rotations"}),
    "CROD": (["CROD", "EID", "PID", "G1", "G2"],
             {"EID": "Numéro de l'élément",
              "PID": "Numéro de la propriété PROD",
              "G1, G2": "Nœuds reliés par le barreau"}),
    "PROD": (["PROD", "PID", "MID", "A", "J", "C", "NSM"],
             {"PID": "Numéro de la propriété",
              "MID": "Numéro du matériau MAT1",
              "A": "Aire de la section (réel)",
              "J, C, NSM": "Torsion et masse non structurale : inutiles ici, laissés vides"}),
    "MAT1": (["MAT1", "MID", "E", "G", "NU", "RHO", "A", "TREF", "GE"],
             {"MID": "Numéro du matériau",
              "E": "Module d'Young (réel)",
              "G, NU, …": "Inutiles pour un barreau en traction-compression : laissés vides"}),
    "FORCE": (["FORCE", "SID", "G", "CID", "F", "N1", "N2", "N3"],
              {"SID": "Numéro du cas de chargement (appelé par LOAD = SID)",
               "G": "Nœud chargé",
               "CID": "Repère (vide = repère global)",
               "F": "Facteur d'échelle",
               "N1, N2, N3": "Composantes du vecteur : la force vaut F × (N1, N2, N3)"}),
    "SPC1": (["SPC1", "SID", "C", "G1", "G2", "…"],
             {"SID": "Numéro de l'ensemble de conditions limites (appelé par SPC = SID)",
              "C": "Degrés de liberté bloqués : 1 = ux, 2 = uy, 12 = les deux",
              "G1, G2, …": "Nœuds concernés"}),
}
CARTE_ETAPE = ["SOL", "GRID", "CROD", "PROD", "MAT1", "FORCE", "SPC1", None, None]


def fichier_jusqua(k):
    """Fichier d'instructions après les étapes 0 à k (incluse)."""
    sec = {"exec": [], "case": [], "bulk": []}
    for _, s, lignes, _ in ETAPES[:k + 1]:
        sec[s] += lignes
    return "\n".join(sec["exec"] + ["CEND"] + sec["case"] +
                     ["BEGIN BULK"] + sec["bulk"] + ["ENDDATA"])


def bloc(texte, nom=None, langage="default"):
    """Affiche un bloc de code Markdown (cellule avec `output: asis`)."""
    attr = f' filename="{nom}"' if nom else ""
    print(f"\n```{{.{langage}{attr}}}\n{texte.rstrip()}\n```\n")


def lignes_ajoutees(k):
    bloc("\n".join(l for l in ETAPES[k][2]), nom="Lignes ajoutées")


def format_carte(nom):
    """Format d'une carte, comme dans un fichier .dat : virgules entre les champs et
    lignes de suite en retrait ; puis signification des champs."""
    champs, sens = FORMATS[nom]
    lignes = " ".join(c if c == "↵" else c + "," for c in champs).split(" ↵ ")
    lignes = [lignes[0]] + ["    , " + l for l in lignes[1:]]
    lignes[-1] = lignes[-1].rstrip(",")
    print(f"\nFormat de la carte `{nom}` :")
    bloc("\n".join(lignes))
    print("| Champ | Signification |\n|---|---|")
    for c, s in sens.items():
        print(f"| `{c}` | {s} |")
    print('\n: {tbl-colwidths="[25,75]"}\n')


def verifier_fichier_depart():
    """Le fichier distribué doit être identique à la construction pas à pas."""
    distribue = open(FICHIER_DEPART).read().split()
    construit = fichier_jusqua(len(ETAPES) - 1).split()
    assert distribue == construit, (
        "TP0_fichier_depart.dat ne correspond plus aux étapes de _tp0.py")


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def dessiner_treillis(noeuds, barreaux, appuis_mur=(), rouleaux=(), pivots=(),
                      forces=(), cotes=(), taille=(6, 4), echelle_force=0.25,
                      actif=None, numeros=True):
    """Trace un treillis plan. `actif` (ensemble parmi 'noeuds', 'barreaux',
    'force', 'appuis') met ces parties en couleur et le reste en gris."""
    def coul(partie, defaut="black"):
        if actif is None:
            return defaut
        return ACCENT if partie in actif else GRIS

    fig, ax = plt.subplots(figsize=taille)
    span = max(max(abs(x), abs(y)) for x, y in noeuds.values())
    ymin = min(y for _, y in noeuds.values())
    for e, (i, j) in barreaux.items():
        (x1, y1), (x2, y2) = noeuds[i], noeuds[j]
        ax.plot([x1, x2], [y1, y2], color=coul("barreaux"), lw=2, zorder=1)
        if numeros:
            dx, dy = x2 - x1, y2 - y1
            n = np.array([-dy, dx]) / np.hypot(dx, dy)
            ax.text((x1 + x2) / 2 + 0.06*span*n[0], (y1 + y2) / 2 + 0.06*span*n[1],
                    f"({e})", ha="center", va="center", fontsize=10,
                    color=coul("barreaux"))
    for n, (x, y) in noeuds.items():
        ax.plot(x, y, "o", ms=10, mfc="white", mec=coul("noeuds"), mew=1.8, zorder=3)
        bas = y == ymin and len(noeuds) > 3
        ax.text(x + 0.04*span, y - 0.09*span if bas else y + 0.05*span, str(n),
                fontsize=11, weight="bold", color=coul("noeuds"))
    ca = coul("appuis")
    if appuis_mur:
        ys = [noeuds[n][1] for n in appuis_mur]
        x0 = noeuds[appuis_mur[0]][0]
        ax.plot([x0, x0], [min(ys) - 0.08*span, max(ys) + 0.08*span], color=ca, lw=3)
        for y in np.linspace(min(ys) - 0.06*span, max(ys) + 0.08*span, 12):
            ax.plot([x0, x0 - 0.05*span], [y, y - 0.05*span], color=ca, lw=1)
    for n in pivots:
        x, y = noeuds[n]
        h = 0.09*span
        ax.fill([x, x - h*0.7, x + h*0.7], [y, y - h, y - h], fc="white", ec=ca, lw=1.5, zorder=2)
        ax.plot([x - h, x + h], [y - h]*2, color=ca, lw=2)
    for n in rouleaux:
        x, y = noeuds[n]
        ax.plot([x - 0.08*span, x + 0.08*span], [y - 0.07*span]*2, color=ca, lw=2)
        ax.plot([x], [y - 0.045*span], "o", ms=5, mfc="white", mec=ca)
    cf = coul("force", "tab:orange")
    for n, (fx, fy) in forces:
        x, y = noeuds[n]
        L = echelle_force*span / np.hypot(fx, fy)
        ax.plot([x + fx*L*1.3], [y + fy*L*1.3], alpha=0)
        ax.annotate("", xy=(x + fx*L, y + fy*L), xytext=(x, y),
                    arrowprops=dict(arrowstyle="-|>", color=cf, lw=2.2))
        ax.text(x + fx*L + 0.03*span, y + fy*L, r"$\vec F$", color=cf, fontsize=13)
    for (x1, y1), (x2, y2), txt, off in cotes:
        ax.plot([x1 + off[0]*1.8, x2 + off[0]*1.8], [y1 + off[1]*1.8, y2 + off[1]*1.8], alpha=0)
        ax.annotate("", xy=(x2 + off[0], y2 + off[1]), xytext=(x1 + off[0], y1 + off[1]),
                    arrowprops=dict(arrowstyle="<->", color="0.5"))
        ax.text((x1 + x2)/2 + off[0]*1.6, (y1 + y2)/2 + off[1]*1.6, txt,
                color="0.4", ha="center", va="center", fontsize=11)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax


def figure_etape(k):
    fig, _ = dessiner_treillis(**MODELE, taille=(3.6, 3.4), echelle_force=0.3,
                               actif=ETAPES[k][3])
    plt.show()


# ---------------------------------------------------------------------------
# Lecture du .F06 de MYSTRAN
# ---------------------------------------------------------------------------
ENTETES_F06 = {
    "deplacements": "D I S P L A C E M E N T S",
    "reactions": "S P C   F O R C E S",
    "efforts": "E L E M E N T   E N G I N E E R I N G   F O R C E S",
}


def extrait_f06(cle, chemin=F06_DEMO, compact=False):
    """Renvoie le bloc du .F06 qui suit l'en-tête demandé (sans lignes vides).
    compact=True retire les colonnes toujours nulles en 2D (R1 à R3, Torque)
    pour que l'extrait tienne dans la largeur d'une page."""
    lignes = open(chemin).read().splitlines()
    debut = next(i for i, l in enumerate(lignes) if ENTETES_F06[cle] in l)
    bloc_ = []
    for l in lignes[debut:]:
        if bloc_ and ("OUTPUT FOR SUBCASE" in l or l.startswith(" >>")):
            break
        if l.strip():
            bloc_.append(l.rstrip())
    if compact:
        idx = next(i for i, l in enumerate(bloc_) if "GRID" in l or "Element" in l)
        titres = [l.strip() for l in bloc_[:idx]]
        corps = bloc_[idx:]
        if cle == "efforts":
            # retire les colonnes Torque (plages de caractères fixes)
            plages = []
            for l in corps:
                plages += [m.span() for m in re.finditer(r"Torque", l)]
                plages += [m.span(2) for m in re.finditer(
                    r"(-?\d\.\d{6}E[+-]\d\d)\s+(-?\d\.\d{6}E[+-]\d\d)", l)]
            garder = lambda l: "".join(c for i, c in enumerate(l)
                                       if not any(a - 1 <= i < b for a, b in plages))
            corps = [garder(l).rstrip() for l in corps]
        else:
            t3 = next(l.index("T3") for l in corps if "T3" in l)
            corps = [l[:t3 + 6].rstrip() for l in corps]
        marge = min(len(l) - len(l.lstrip()) for l in corps if l.strip())
        bloc_ = titres + [l[marge:] for l in corps]
    return "\n".join(bloc_)


def _nombres(l):
    return [float(x) for x in re.findall(r"-?\d+\.\d+(?:E[+-]\d+)?", l)]


def lire_f06(chemin=F06_DEMO):
    """Déplacements, réactions et efforts axiaux lus dans le .F06."""
    dep, rea, eff = {}, {}, {}
    for cle, cible in (("deplacements", dep), ("reactions", rea)):
        for l in extrait_f06(cle, chemin).splitlines():
            m = re.match(r"\s+(\d+)\s+0\s+(.*)", l)
            if m:
                v = _nombres(m.group(2))
                cible[int(m.group(1))] = (v[0], v[1])
    for l in extrait_f06("efforts", chemin).splitlines():
        for eid, n in re.findall(r"\s(\d+)\s+(-?\d\.\d+E[+-]\d+)\s+-?\d\.\d+E[+-]\d+", l):
            eff[int(eid)] = float(n)
    return dep, rea, eff


def figure_resultats(chemin=F06_DEMO):
    """Problème modèle annoté avec les résultats lus dans le .F06."""
    dep, rea, eff = lire_f06(chemin)
    fig, ax = dessiner_treillis(**MODELE, taille=(5.5, 5), echelle_force=0.3,
                                numeros=False)
    noeuds, barreaux = MODELE["noeuds"], MODELE["barreaux"]
    for e, (i, j) in barreaux.items():
        (x1, y1), (x2, y2) = noeuds[i], noeuds[j]
        ang = np.degrees(np.arctan2(y2 - y1, x2 - x1))
        ax.text((x1 + x2)/2 - 0.6*np.sin(np.radians(ang)) * (1 if e != 3 else -1),
                (y1 + y2)/2 + 0.6*np.cos(np.radians(ang)) * (1 if e != 3 else -1),
                f"N = {eff[e]:.2f}", color="tab:red", rotation=ang,
                ha="center", va="center", fontsize=10, weight="bold")
    pos_u = {1: (-1.0, 0.9, "right"), 2: (1.0, 0.4, "left"), 3: (0.9, -1.0, "left")}
    for n, (ux, uy) in dep.items():
        x, y = noeuds[n]
        dx, dy, ha = pos_u.get(n, (0.8, 0.6, "left"))
        ax.text(x + dx, y + dy, f"u = ({ux:.3g} ; {uy:.3g})", color="tab:blue",
                fontsize=9.5, ha=ha)
    for n, (rx, ry) in rea.items():
        x, y = noeuds[n]
        ax.text(x, y - 2.3, f"R = ({rx:.3g} ; {ry:.3g})", color="tab:orange",
                ha="center", fontsize=9.5)
    ax.plot([-5, 15], [-2.8, 12], alpha=0)
    plt.show()


# ---------------------------------------------------------------------------
# Vue d'ensemble du fichier d'instructions (comme les diapositives)
# ---------------------------------------------------------------------------
ZONES = {   # couleur de fond, nom affiché
    "exec": ("#dbe7f6", "Executive control"),
    "case": ("#fbe3d2", "Case control"),
    "bulk": ("#ececec", "Bulk data"),
}
LIBELLES = ["Type d'analyse", "Les nœuds", "Les éléments", "Les propriétés",
            "Le matériau", "Le chargement", "Les conditions\nlimites",
            "Chargement et\nconditions actifs", "Résultats\ndemandés"]
SURLIGNE = "#ffd9b8"
POLICE = 10            # taille de la police du fichier (pt)
L_CAR = 0.602 * POLICE / 72   # largeur d'un caractère (pouces)
H_LIG = 1.32 * POLICE / 72    # hauteur d'une ligne (pouces)

# couleurs des renvois de numéros (vue « comment les cartes sont reliées »)
LIENS = {"PID": "#1f77b4", "MID": "#2ca02c", "LOAD": "#d95f02", "SPC": "#7b3294"}


def _champs_colores(ligne):
    """Découpe une ligne en segments (texte, couleur) selon les renvois de numéros."""
    nom = ligne.split(",")[0].strip()
    regles = {"CROD": {2: "PID"}, "PROD": {1: "PID", 2: "MID"}, "MAT1": {1: "MID"},
              "FORCE": {1: "LOAD"}, "SPC1": {1: "SPC"}}
    if ligne.startswith("LOAD"):
        return [("LOAD = ", None), ("100", LIENS["LOAD"])]
    if ligne.startswith("SPC ="):
        return [("SPC = ", None), ("101", LIENS["SPC"])]
    if nom not in regles:
        return [(ligne, None)]
    champs = ligne.split(",")
    segs = []
    for i, c in enumerate(champs):
        cle = regles[nom].get(i)
        segs.append((c, LIENS[cle] if cle else None))
        if i < len(champs) - 1:
            segs.append((",", None))
    return segs


def _lignes_par_zone(k):
    """Lignes présentes après l'étape k, avec l'indice de l'étape qui les a ajoutées."""
    z = {"exec": [], "case": [], "bulk": []}
    for i, (_, s, lignes, _) in enumerate(ETAPES[:k + 1]):
        z[s] += [(l, i) for l in lignes]
    return z


def figure_fichier(k, liens=False, structure=False, modele=True):
    """Dessine le fichier d'instructions complet après l'étape k : les trois zones
    colorées, les lignes ajoutées à l'étape k surlignées, et le modèle à droite.
    structure=True : squelette du fichier avec la description de chaque zone.
    liens=True : fichier final avec les numéros qui se renvoient en couleur."""
    final = _lignes_par_zone(len(ETAPES) - 1)
    n_slots = {"exec": len(final["exec"]) + 1,          # + CEND
               "case": len(final["case"]),
               "bulk": len(final["bulk"]) + 2}          # + BEGIN BULK, ENDDATA
    presentes = _lignes_par_zone(k) if k >= 0 else {"exec": [], "case": [], "bulk": []}
    larg_fichier, marge_g = 40, 17                      # en caractères
    pad = 0.6                                           # espace autour d'une zone (lignes)
    total = sum(n_slots.values()) + 2*pad*3 + 0.6
    larg_fig = (larg_fichier + marge_g) * L_CAR + (3.4 if modele else 0.2)
    haut_fig = total * H_LIG + 0.2
    fig = plt.figure(figsize=(larg_fig, haut_fig))
    w_ax = (larg_fichier + marge_g) * L_CAR / larg_fig
    ax = fig.add_axes([0, 0, w_ax, 1])
    ax.set_xlim(-marge_g, larg_fichier)
    ax.set_ylim(total, 0)
    ax.axis("off")
    mono = dict(family="DejaVu Sans Mono", fontsize=POLICE, va="center")

    def ecrire(y, texte, couleur="black", gras=False, segs=None):
        x = 0.8
        for t, c in (segs or [(texte, couleur)]):
            ax.text(x, y, t, color=c or couleur,
                    weight="bold" if (gras or (c and liens)) else "normal", **mono)
            x += len(t)

    y = 0.3
    descr = {"exec": "Type d'analyse (obligatoire)",
             "case": "• Chargements actifs\n• Conditions limites actives\n• Résultats demandés",
             "bulk": "Toutes les données du modèle :\n1) les nœuds\n2) les éléments\n"
                     "3) les propriétés des éléments\n4) les chargements\n5) les conditions limites"}
    for zone in ("exec", "case", "bulk"):
        fond, nom = ZONES[zone]
        h = n_slots[zone] + 2*pad
        ax.add_patch(plt.Rectangle((0, y), larg_fichier, h, fc=fond, ec="none", zorder=0))
        if not structure:
            ax.text(larg_fichier - 0.6, y + 0.25, nom, ha="right", va="top", fontsize=8.5,
                    style="italic", color="0.35")
        yy = y + pad + 0.5
        lignes = list(presentes[zone])
        if zone == "bulk":
            ecrire(yy, "BEGIN BULK"); yy += 1
        for texte, etape in lignes:
            nouvelle = etape == k and not liens
            if nouvelle:
                ax.add_patch(plt.Rectangle((0.3, yy - 0.5), larg_fichier - 0.6, 1,
                                           fc=SURLIGNE, ec="none", zorder=0.5))
            ecrire(yy, texte, couleur=ACCENT if nouvelle else "black", gras=nouvelle,
                   segs=_champs_colores(texte) if liens else None)
            yy += 1
        if structure:
            ax.text(1.0 if zone != "exec" else 9, y + pad + (0.5 if zone == "case" else
                    1.6 if zone == "bulk" else 1.0), descr[zone], fontsize=9.5,
                    va="top" if zone != "exec" else "center", color="0.25", linespacing=1.35)
        # dernière ligne fixe de la zone
        if zone == "exec":
            ecrire(y + h - pad - 0.5, "CEND", gras=True)
        if zone == "bulk":
            ecrire(y + h - pad - 0.5, "ENDDATA", gras=True)
        # libellé de l'étape courante, à gauche de ses lignes
        if 0 <= k and not liens and not structure and ETAPES[k][1] == zone:
            ajout = [i for i, (_, e) in enumerate(lignes) if e == k]
            y_lib = y + pad + 0.5 + (1 if zone == "bulk" else 0) + np.mean(ajout)
            ax.text(-0.8, y_lib, LIBELLES[k], ha="right", va="center", color=ACCENT,
                    fontsize=10.5, weight="bold", linespacing=1.15)
            ax.annotate("", xy=(0.2, y_lib), xytext=(-0.7, y_lib),
                        arrowprops=dict(arrowstyle="-|>", color=ACCENT, lw=1.5))
        if structure:
            ax.text(-0.8, y + h/2, nom.replace(" ", "\n"), ha="right", va="center",
                    fontsize=10.5, weight="bold", color="0.3")
        y += h + 0.3
    if liens:
        legende = [("PID : élément → propriété", LIENS["PID"]),
                   ("MID : propriété → matériau", LIENS["MID"]),
                   ("LOAD = 100 → FORCE", LIENS["LOAD"]),
                   ("SPC = 101 → SPC1", LIENS["SPC"])]
        for i, (t, c) in enumerate(legende):
            ax.text(-0.8, 8 + 2.2*i, t, ha="right", va="center", color=c,
                    fontsize=9.5, weight="bold")
    if modele:
        ax2 = fig.add_axes([w_ax + 0.01, 0.05, 1 - w_ax - 0.02, 0.5])
        _dessiner_dans(ax2, ETAPES[k][3] if (k >= 0 and not liens) else None)
    plt.show()


def _dessiner_dans(ax, actif):
    """Petit croquis du problème modèle dans un axe existant."""
    _treillis_sur_axe(ax, actif)


def _treillis_sur_axe(ax, actif):
    noeuds, barreaux = MODELE["noeuds"], MODELE["barreaux"]
    c = lambda p, d="black": d if actif is None else (ACCENT if p in actif else GRIS)
    for e, (i, j) in barreaux.items():
        (x1, y1), (x2, y2) = noeuds[i], noeuds[j]
        ax.plot([x1, x2], [y1, y2], color=c("barreaux"), lw=2)
        ax.text((x1 + x2)/2 + (-0.9 if e == 3 else 0.8 if e == 2 else 0),
                (y1 + y2)/2 + (0.9 if e == 3 else 0 if e == 2 else 0.8),
                f"({e})", ha="center", va="center", fontsize=9, color=c("barreaux"))
    for n, (x, y) in noeuds.items():
        ax.plot(x, y, "o", ms=8, mfc="white", mec=c("noeuds"), mew=1.6, zorder=3)
        ax.text(x + 0.5, y + 0.6, str(n), fontsize=10, weight="bold", color=c("noeuds"))
    ca = c("appuis")
    ax.fill([0, -0.7, 0.7], [0, -1, -1], fc="white", ec=ca, lw=1.4, zorder=2)
    ax.plot([-1, 1], [-1, -1], color=ca, lw=2)
    ax.plot([9.2, 10.8], [-0.7, -0.7], color=ca, lw=2)
    ax.plot([10], [-0.45], "o", ms=4, mfc="white", mec=ca)
    cf = c("force", "tab:orange")
    ax.annotate("", xy=(12.7, 11.35), xytext=(10, 10),
                arrowprops=dict(arrowstyle="-|>", color=cf, lw=2))
    ax.text(12.9, 11.5, r"$\vec F(2,1)$", color=cf, fontsize=10)
    ax.set_xlim(-1.5, 15.5)
    ax.set_ylim(-1.6, 12.5)
    ax.set_aspect("equal")
    ax.axis("off")


def figure_exercice(taille=(7, 4.2)):
    """Treillis de l'exercice (présentation et page de l'exercice)."""
    fig = dessiner_treillis(
        noeuds={1: (0, 1), 2: (0, 0), 3: (1, 1), 4: (1, 0), 5: (2, 1)},
        barreaux={1: (1, 3), 2: (3, 5), 3: (3, 4), 4: (2, 4), 5: (2, 3), 6: (4, 5)},
        appuis_mur=(1, 2),
        forces=[(5, (0.0, -1.0))],
        cotes=[((0, 0), (1, 0), "1 m", (0, -0.25)),
               ((1, 0), (2, 0), "1 m", (0, -0.25)),
               ((0, 0), (0, 1), "1 m", (-0.3, 0))],
        taille=taille, echelle_force=0.2)
    plt.show()
