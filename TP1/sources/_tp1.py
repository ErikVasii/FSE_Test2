"""Outils pour les pages du TP1 (bouclier anti-radiation).

Les figures du maillage, des conditions limites et du chargement sont tracées
à partir du fichier distribué aux étudiants : si le fichier change, les figures
suivent. Les illustrations 3D sont dans figures/ (extraites du syllabus).

Ce fichier est modifiable par l'équipe enseignante. Les pages l'importent avec
`from _tp1 import *`.
"""
import re
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch

FICHIER_DEPART = "../fichiers-etudiants/TP1_fichier_depart.dat"
F06_DEMO = "demo-mystran/TP1_fichier_depart.F06"
CONSOLE_DEMO = "demo-mystran/console.txt"

ACCENT = "#d95f02"
GRIS = "0.78"
BLEU = "#1f5fa8"

# Sections (PID -> libellé, couleur, épaisseur de trait)
SECTIONS = {
    10: ("Bogie", "#222222", 4.5),
    11: ("2 MC 460 × 77,2 (sans NSM)", "#1f77b4", 3.2),
    12: ("2 MC 460 × 77,2 (avec NSM, béton)", "#6baed6", 3.2),
    13: ("W 460 × 128", "#2ca02c", 2.6),
    14: ("S 460 × 81", "#9467bd", 1.8),
    15: ("S 460 × 81 sur le plan de symétrie", "#9467bd", 1.8),
}

# ---------------------------------------------------------------------------
# Lecture du fichier d'instructions
# ---------------------------------------------------------------------------
def _champs(ligne):
    return [c.strip() for c in ligne.split("$")[0].split(",")]


def _reel(txt):
    """Réel au format Nastran, y compris la notation abrégée 200.0+3."""
    txt = txt.strip()
    m = re.match(r"^([-+]?\d*\.\d*)([-+]\d+)$", txt)
    return float(f"{m.group(1)}e{m.group(2)}") if m else float(txt)


def lire_modele(chemin=FICHIER_DEPART):
    """Nœuds {id: (x, y)}, barres {eid: (pid, ga, gb)}, forces {sid: {nœud: Fz}}."""
    noeuds, barres, forces = {}, {}, {}
    for l in open(chemin):
        c = _champs(l)
        if c[0] == "GRID":
            noeuds[int(c[1])] = (_reel(c[3]), _reel(c[4]))
        elif c[0] == "CBAR":
            barres[int(c[1])] = (int(c[2]), int(c[3]), int(c[4]))
        elif c[0] == "FORCE":
            sid, n, f = int(c[1]), int(c[2]), _reel(c[4])
            forces.setdefault(sid, {})[n] = forces.get(sid, {}).get(n, 0) + f
    return noeuds, barres, forces


NOEUDS, BARRES, FORCES = lire_modele()
X_SYM = max(x for x, _ in NOEUDS.values())          # plan de symétrie


# ---------------------------------------------------------------------------
# Figures du modèle
# ---------------------------------------------------------------------------
def _cercle(ax, x, y, txt, couleur="black", taille=8.5):
    ax.text(x, y, txt, ha="center", va="center", fontsize=taille, color=couleur,
            bbox=dict(boxstyle="circle,pad=0.25", fc="white", ec=couleur, lw=0.9), zorder=6)


def dessiner_maillage(ax=None, taille=(10, 6.2), num_elements=True, num_noeuds=True,
                      cotes=True, legende=True, noeuds_actifs=(), elements_actifs=(),
                      gris=False, couleur_active=ACCENT):
    """Maillage de la demi-structure (vue de dessus), couleurs par section.
    gris=True : tout en gris, sauf les nœuds et éléments « actifs »."""
    if ax is None:
        fig, ax = plt.subplots(figsize=taille)
    for e, (pid, a, b) in BARRES.items():
        (x1, y1), (x2, y2) = NOEUDS[a], NOEUDS[b]
        nom, coul, lw = SECTIONS.get(pid, ("?", "k", 2))
        actif = e in elements_actifs
        c = couleur_active if actif else (GRIS if gris else coul)
        ax.plot([x1, x2], [y1, y2], color=c, lw=lw + (1 if actif else 0),
                solid_capstyle="butt", zorder=2)
        if num_elements and (not gris or actif):
            dx, dy = x2 - x1, y2 - y1
            L = np.hypot(dx, dy)
            nx, ny = -dy / L, dx / L
            _cercle(ax, (x1 + x2) / 2 + 190 * nx, (y1 + y2) / 2 + 190 * ny, str(e),
                    couleur=c if actif else "black", taille=7.5)
    for n, (x, y) in NOEUDS.items():
        actif = n in noeuds_actifs
        c = couleur_active if actif else (GRIS if gris else "black")
        ax.plot(x, y, "o", ms=6.5 if actif else 4.5, color=c, zorder=5)
        if num_noeuds:
            ax.text(x + 70, y + 90, str(n), fontsize=9, weight="bold", color=c, zorder=6)
    # ligne de symétrie
    ymin, ymax = min(y for _, y in NOEUDS.values()), max(y for _, y in NOEUDS.values())
    ax.plot([X_SYM, X_SYM], [ymin - 300, ymax + 400], ls=(0, (8, 4)), color="0.45", lw=1)
    ax.text(X_SYM, ymax + 480, "℄", ha="center", fontsize=13, color="0.35")
    if cotes:
        yb = ymin - 650
        xs = sorted({round(x) for x, _ in NOEUDS.values()} - {0})
        for x in xs:
            ax.plot([x, x], [yb - 60, yb + 60], color="0.4", lw=0.8)
            ax.text(x, yb - 230, f"{x}", ha="center", fontsize=8.5, color="0.35")
        ax.plot([0, X_SYM], [yb, yb], color="0.4", lw=0.8)
        ax.text(0, yb - 230, "0", ha="center", fontsize=8.5, color="0.35")
        for y, t in [(NOEUDS[11][1], "−480"), (0, "0"), (NOEUDS[13][1], "915")]:
            ax.text(-420, y, t, ha="right", va="center", fontsize=8.5, color="0.35")
        # L1 et L2
        for (x, n1, n2, t) in [(-250, 13, 14, "$L_1$"), (NOEUDS[21][0] - 330, 21, 23, "$L_2$")]:
            y1, y2 = NOEUDS[n1][1], NOEUDS[n2][1]
            ax.annotate("", xy=(x, y2), xytext=(x, y1),
                        arrowprops=dict(arrowstyle="<->", color="0.35", lw=0.9))
            ax.text(x - 60, (y1 + y2) / 2, t, ha="right", va="center", fontsize=12, color="0.25")
    if legende and not gris:
        vus = {}
        for pid, a, b in BARRES.values():
            vus[pid] = SECTIONS[pid]
        poignees = []
        for pid, (nom, coul, lw) in sorted(vus.items()):
            h, = ax.plot([], [], color=coul, lw=lw, label=f"PBAR {pid} : {nom}")
            poignees.append(h)
        ax.legend(handles=poignees, loc="upper center", bbox_to_anchor=(0.5, -0.04),
                  ncol=2, fontsize=8.5, frameon=False)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_xlim(-900, X_SYM + 500)
    return ax


def figure_maillage(**kw):
    dessiner_maillage(**kw)
    plt.show()


def figure_conditions_limites():
    fig, ax = plt.subplots(figsize=(10, 5.8))
    dessiner_maillage(ax, num_elements=False, cotes=False, legende=False, gris=True)
    for n in (11, 14):
        x, y = NOEUDS[n]
        ax.plot(x, y, "o", ms=11, mfc="none", mec=ACCENT, mew=2, zorder=7)
        ax.text(x - 350, y, "$T_z = 0$\n(appui)", ha="right", va="center",
                color=ACCENT, fontsize=10, weight="bold")
    for n in (27, 33, 43):
        x, y = NOEUDS[n]
        ax.plot(x, y, "s", ms=10, mfc="none", mec=BLEU, mew=2, zorder=7)
        ax.text(x + 420, y, "$T_x = R_y = R_z = 0$\n(symétrie)", ha="left", va="center",
                color=BLEU, fontsize=9.5)
    ax.text(0, NOEUDS[14][1] + 650,
            "À tous les nœuds : $T_x$, $T_y$ et $R_z$ bloqués (champ PS = 126 des cartes GRID)",
            fontsize=10, color="0.2")
    ax.set_xlim(-1900, X_SYM + 2700)
    plt.show()


def figure_chargement():
    fig, ax = plt.subplots(figsize=(10, 6))
    dessiner_maillage(ax, num_elements=False, cotes=False, legende=False, gris=True)
    # poutres avec béton (NSM)
    for e, (pid, a, b) in BARRES.items():
        if pid == 12:
            (x1, y1), (x2, y2) = NOEUDS[a], NOEUDS[b]
            ax.plot([x1, x2], [y1, y2], color="#9db8d6", lw=9, alpha=0.6, zorder=1,
                    solid_capstyle="butt")
    # dalles (contour pointillé) d'après les nœuds chargés
    ytop, ybot = NOEUDS[24][1], NOEUDS[30][1]
    for (x0, x1, nom) in [(NOEUDS[22][0], NOEUDS[25][0], "Dalle 1"),
                          (NOEUDS[25][0], X_SYM, "Dalle 2")]:
        ax.add_patch(Rectangle((x0 + 60, ybot + 120), x1 - x0 - 120, ytop - ybot - 240,
                               fill=False, ls="--", ec="0.45", lw=1))
        ax.text((x0 + x1) / 2, (ytop + ybot) / 2, f"{nom}\n52 kN", ha="center",
                va="center", fontsize=10, color="0.35")
    total = {}
    for sid in (201, 202):
        for n, f in FORCES.get(sid, {}).items():
            total[n] = total.get(n, 0) + f
    for n, f in total.items():
        x, y = NOEUDS[n]
        dy = 300 if y > (ytop + ybot) / 2 else -300
        ax.text(x, y + dy, f"{f/1000:g}", ha="center", va="center", fontsize=9,
                color=ACCENT, weight="bold",
                bbox=dict(boxstyle="square,pad=0.25", fc="white", ec=ACCENT, lw=1), zorder=8)
    ax.plot([], [], color="#9db8d6", lw=9, alpha=0.6, label="Poutres remplies de béton (NSM = 2,83 N/mm)")
    ax.plot([], [], ls="", marker="s", mfc="white", mec=ACCENT, label="Force verticale au nœud (kN, vers le bas)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=1, frameon=False, fontsize=9)
    plt.show()


# ---------------------------------------------------------------------------
# Anatomie du fichier d'instructions du TP1
# ---------------------------------------------------------------------------
BLOCS = [  # (titre, marqueur de début dans le fichier, éléments de la figure)
    ("Executive control", None, "exec"),
    ("Case control", None, "case"),
    ("Nœuds", "$ ### NOEUDS ###", "noeuds"),
    ("Matériau", "$ ### MATERIAUX ###", "tout"),
    ("Propriétés de section", "$ ### PROPRIETES DE SECTION ###", "tout"),
    ("Éléments", "$ ### ELEMENTS ###", "tout"),
    ("Chargement", "$ ### CHARGEMENT ###", "charges"),
    ("Conditions aux limites", "$ ### CONDITIONS AUX LIMITES ###", "cl"),
]


def _decouper_fichier(chemin=FICHIER_DEPART):
    lignes = [l.rstrip("\n") for l in open(chemin)]
    i_cend = next(i for i, l in enumerate(lignes) if l.strip().upper() == "CEND")
    i_bulk = next(i for i, l in enumerate(lignes) if l.strip().upper().startswith("BEGIN BULK"))
    i_end = next(i for i, l in enumerate(lignes) if l.strip().upper().startswith("ENDDATA"))
    debuts = [next(i for i, l in enumerate(lignes) if l.strip() == m) for _, m, _ in BLOCS[2:]]
    bornes = {0: (0, i_cend + 1), 1: (i_cend + 1, i_bulk)}
    for k, d in enumerate(debuts):
        fin = debuts[k + 1] if k + 1 < len(debuts) else i_end
        bornes[k + 2] = (d, fin)
    return lignes, bornes, i_bulk, i_end


def bloc_fichier(k):
    """Lignes du bloc k du fichier distribué."""
    lignes, bornes, _, _ = _decouper_fichier()
    a, b = bornes[k]
    return "\n".join(lignes[a:b]).strip("\n")


def figure_fichier_tp1(k):
    """Le fichier entier, replié : le bloc k est déplié et surligné, les autres
    blocs sont résumés sur une ligne ; à droite, ce que le bloc décrit."""
    lignes, bornes, i_bulk, i_end = _decouper_fichier()
    POL = 8.6
    lc, hl = 0.602 * POL / 72, 1.3 * POL / 72
    larg = 64
    a, b = bornes[k]
    actif = [l for l in lignes[a:b]][:30]
    rang = []   # (zone, texte, style)
    for j, (titre, _, _) in enumerate(BLOCS):
        zone = "exec" if j == 0 else "case" if j == 1 else "bulk"
        if j == 2:
            rang.append(("bulk", "BEGIN BULK", "fixe"))
        if j == k:
            for l in actif:
                rang.append((zone, l[:larg], "actif"))
        else:
            n = bornes[j][1] - bornes[j][0]
            rang.append((zone, f"⋯ {titre} ({n} lignes)", "replie"))
    rang.append(("bulk", "ENDDATA", "fixe"))
    n_lignes_max = 8 + 30
    haut = (n_lignes_max + 4) * hl
    fig = plt.figure(figsize=(larg * lc + 4.6, haut))
    wf = larg * lc / (larg * lc + 4.6)
    ax = fig.add_axes([0, 0, wf, 1])
    ax.set_xlim(0, larg)
    ax.set_ylim(n_lignes_max + 4, 0)
    ax.axis("off")
    fonds = {"exec": "#dbe7f6", "case": "#fbe3d2", "bulk": "#ececec"}
    y = 0.6
    zone_prec = None
    for zone, texte, style in rang:
        if zone != zone_prec:
            if zone_prec is not None:
                y += 0.35
            zone_prec = zone
            debut_zone = y
            # rectangle de zone : on le dessine après coup
        if style == "actif":
            ax.add_patch(Rectangle((0.2, y - 0.5), larg - 0.4, 1, fc="#ffd9b8", ec="none", zorder=0.5))
        ax.text(0.6, y, texte, family="DejaVu Sans Mono", fontsize=POL, va="center",
                color=ACCENT if style == "actif" else ("0.45" if style == "replie" else "black"),
                style="italic" if style == "replie" else "normal",
                weight="bold" if style == "fixe" else "normal")
        rang_zone = zone
        y += 1
        # mémorise l'étendue de la zone
        fig._zones = getattr(fig, "_zones", {})
        z0, z1 = fig._zones.get(zone, (debut_zone, y))
        fig._zones[zone] = (min(z0, debut_zone), y)
    for zone, (z0, z1) in fig._zones.items():
        ax.add_patch(Rectangle((0, z0 - 0.6), larg, z1 - z0 + 0.2, fc=fonds[zone], ec="none", zorder=0))
        ax.text(larg - 0.5, z0 - 0.45, {"exec": "Executive control", "case": "Case control",
                                         "bulk": "Bulk data"}[zone],
                ha="right", va="top", fontsize=7.5, style="italic", color="0.4")
    # croquis à droite
    ax2 = fig.add_axes([wf + 0.01, 0.12, 1 - wf - 0.02, 0.76])
    cible = BLOCS[k][2]
    if cible == "noeuds":
        dessiner_maillage(ax2, num_elements=False, cotes=False, legende=False, gris=True,
                          noeuds_actifs=set(NOEUDS))
    elif cible == "charges":
        charges = set()
        for d in FORCES.values():
            charges |= set(d)
        dessiner_maillage(ax2, num_elements=False, cotes=False, legende=False, gris=True,
                          noeuds_actifs=charges, num_noeuds=False)
    elif cible == "cl":
        dessiner_maillage(ax2, num_elements=False, cotes=False, legende=False, gris=True,
                          noeuds_actifs={11, 14, 27, 33, 43})
    elif cible == "tout":
        dessiner_maillage(ax2, num_elements=False, num_noeuds=False, cotes=False, legende=False)
    else:
        dessiner_maillage(ax2, num_elements=False, num_noeuds=False, cotes=False,
                          legende=False, gris=True)
    plt.show()


# ---------------------------------------------------------------------------
# Format des cartes
# ---------------------------------------------------------------------------
FORMATS = {
    "GRID": (["GRID", "ID", "CP", "X1", "X2", "X3", "CD", "PS"],
             {"ID": "Numéro du nœud",
              "X1, X2, X3": "Coordonnées (mm)",
              "PS": "Degrés de liberté bloqués en permanence. Ici 126 : $T_x$, $T_y$ et $R_z$, "
                    "pour tous les nœuds (hypothèses de travail du TP)"}),
    "MAT1": (["MAT1", "MID", "E", "G", "NU", "RHO", "A", "TREF", "GE",
              "↵", "ST", "SC", "SS"],
             {"E, NU": "Module d'Young (MPa) et coefficient de Poisson",
              "RHO": "Masse volumique (t/mm³ dans le système {N, mm, s})",
              "ST, SC, SS": "Contraintes admissibles en traction, compression et cisaillement "
                            "(seconde ligne) : servent au calcul de la marge de sécurité"}),
    "PBAR": (["PBAR", "PID", "MID", "A", "I1", "I2", "J", "NSM",
              "↵", "C1", "C2", "D1", "D2", "E1", "E2", "F1", "F2", "↵", "K1", "K2"],
             {"A, I1, I2, J": "Aire, moments quadratiques (plans 1 et 2) et constante de torsion",
              "NSM": "Masse non structurale par unité de longueur (béton)",
              "C, D, E, F": "Coordonnées $(y, z)$ des 4 points de calcul des contraintes",
              "K1, K2": "Facteurs de cisaillement transverse ($A_{\\text{âme}}/A$)"}),
    "CBAR": (["CBAR", "EID", "PID", "GA", "GB", "X1", "X2", "X3",
              "↵", "PA", "PB", "W1A", "W2A", "W3A", "W1B", "W2B", "W3B"],
             {"GA, GB": "Nœuds d'extrémité (définissent l'axe local $\\bar{x}$)",
              "X1, X2, X3": "Vecteur d'orientation $\\vec{v}$ : définit le plan 1 ($\\bar{x}$, $\\bar{y}$)",
              "PA, PB": "Degrés de liberté relâchés aux extrémités A et B, "
                        "**dans le repère local de l'élément**",
              "W1A … W3B": "Excentricités des extrémités A et B (repère global)"}),
    "FORCE": (["FORCE", "SID", "G", "CID", "F", "N1", "N2", "N3"],
              {"SID": "Numéro de l'ensemble de charges", "F, N1, N2, N3": "Force $= F\\,(N_1, N_2, N_3)$"}),
    "MOMENT": (["MOMENT", "SID", "G", "CID", "M", "N1", "N2", "N3"],
               {"M, N1, N2, N3": "Moment $= M\\,(N_1, N_2, N_3)$ (excentricité des dalles)"}),
    "GRAV": (["GRAV", "SID", "CID", "A", "N1", "N2", "N3"],
             {"A, N1, N2, N3": "Accélération $= A\\,(N_1, N_2, N_3)$ ; ici 9810 mm/s² vers le bas"}),
    "LOAD": (["LOAD", "SID", "S", "S1", "L1", "S2", "L2", "S3", "L3"],
             {"SID": "Numéro du nouvel ensemble de charges",
              "S, Si, Li": "Combinaison : $S \\times \\sum_i S_i \\cdot L_i$"}),
    "SPC1": (["SPC1", "SID", "C", "G1", "G2", "G3"],
             {"C": "Degrés de liberté bloqués (1 à 6, repère global)", "G1, G2, …": "Nœuds"}),
    "MPC": (["MPC", "SID", "G1", "C1", "A1", "G2", "C2", "A2",
             "↵", "", "G3", "C3", "A3", "G4", "C4", "A4"],
            {"Gi, Ci, Ai": "Relation linéaire $\\sum_i A_i\\, u_{G_i, C_i} = 0$",
             "Ligne de suite": "Commence par **un champ vide** : `    , , G3, C3, A3, …`"}),
    "RBE2": (["RBE2", "EID", "GN", "CM", "GM1", "GM2", "GM3"],
             {"GN": "Nœud maître (indépendant)",
              "CM": "Degrés de liberté liés (123456 : lien rigide complet)",
              "GM1, GM2, …": "Nœuds esclaves (dépendants)"}),
    "CSHEAR": (["CSHEAR", "EID", "PID", "G1", "G2", "G3", "G4"],
               {"G1 … G4": "Nœuds, **dans l'ordre de parcours** du contour"}),
    "PSHEAR": (["PSHEAR", "PID", "MID", "T", "NSM", "F1", "F2"],
               {"T": "Épaisseur", "F1, F2": "Facteurs d'efficacité (rigidité en extension des bords)"}),
    "CQUAD4": (["CQUAD4", "EID", "PID", "G1", "G2", "G3", "G4"],
               {"G1 … G4": "Nœuds, **dans l'ordre de parcours** du contour"}),
    "PSHELL": (["PSHELL", "PID", "MID1", "T", "MID2", "12I/T³", "MID3"],
               {"MID1, T": "Matériau et épaisseur en membrane",
                "MID2": "Matériau en flexion : **vide = membrane seule**"}),
}


def format_carte(nom):
    champs, sens = FORMATS[nom]
    lignes, cur = [], []
    for c in champs:
        if c == "↵":
            lignes.append(cur); cur = [""]
        else:
            cur.append(c)
    lignes.append(cur)
    n = max(len(l) for l in lignes)
    print(f"\nFormat de la carte `{nom}` :\n")
    print("| " + " | ".join(str(i + 1) for i in range(n)) + " |")
    print("|" + "|".join(":-:" for _ in range(n)) + "|")
    for l in lignes:
        l = l + [""] * (n - len(l))
        print("| " + " | ".join(f"`{c}`" if c else "" for c in l) + " |")
    print("\n| Champ | Signification |\n|---|---|")
    for c, s in sens.items():
        print(f"| `{c}` | {s} |")
    print()


def bloc(texte, nom=None, langage="default"):
    attr = f' filename="{nom}"' if nom else ""
    print(f"\n```{{.{langage}{attr}}}\n{texte.rstrip()}\n```\n")


# ---------------------------------------------------------------------------
# Schémas explicatifs
# ---------------------------------------------------------------------------
def figure_repere_cbar():
    """Repère local d'un élément CBAR, sur l'exemple de l'élément 2 (12 → 13)."""
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    P = lambda x, y, z: np.array([x - 0.55 * y, 0.35 * y + z])   # projection oblique
    def fl(a, b, c, t, dt=(0.05, 0.05), lw=2):
        ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=c, lw=lw))
        ax.text(b[0] + dt[0], b[1] + dt[1], t, color=c, fontsize=13)
    GA, GB = P(0, 0, 0), P(0, 3, 0)
    ax.plot(*np.c_[GA, GB], color="0.2", lw=6, solid_capstyle="round", alpha=0.35)
    for p, t in [(GA, "GA = 12"), (GB, "GB = 13")]:
        ax.plot(*p, "o", color="black", ms=7)
        ax.text(p[0] + 0.12, p[1] - 0.25, t, fontsize=10)
    fl(GA, P(0, 1.4, 0), ACCENT, r"$\bar{x}$")
    fl(GA, P(0, 0, 1.3), BLEU, r"$\vec{v} = (0, 0, 1)$  →  $\bar{y}$", dt=(0.08, 0.0))
    fl(GA, P(1.4, 0, 0), "#2ca02c", r"$\bar{z} = \bar{x} \times \bar{y}$", dt=(0.05, -0.25))
    O = np.array([3.4, -0.9])
    for v, t in [((0.8, 0, 0), "x"), ((0, 0.8, 0), "y"), ((0, 0, 0.8), "z")]:
        b = O + P(*v)
        ax.annotate("", xy=b, xytext=O, arrowprops=dict(arrowstyle="-|>", color="0.4", lw=1.2))
        ax.text(b[0] + 0.04, b[1] + 0.04, t, color="0.35", fontsize=11)
    ax.text(O[0] - 0.1, O[1] - 0.35, "repère global", fontsize=9, color="0.4")
    ax.set_xlim(-2.2, 4.8); ax.set_ylim(-1.5, 2.3)
    ax.set_aspect("equal"); ax.axis("off")
    plt.show()


def figure_symetrie():
    """Principe : chargement quelconque = partie symétrique + partie antisymétrique."""
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 2.6))
    cas = [("Chargement réel", (1.0, 0.4)), ("Partie symétrique", (0.7, 0.7)),
           ("Partie antisymétrique", (0.3, -0.3))]
    for ax, (titre, (p1, p2)) in zip(axes, cas):
        ax.plot([0, 10], [0, 0], color="0.2", lw=4)
        ax.plot([5, 5], [-0.8, 1.6], ls=(0, (5, 3)), color="0.5", lw=1)
        for x in (0, 10):
            ax.fill([x, x - 0.45, x + 0.45], [0, -0.6, -0.6], fc="white", ec="0.2")
        for x, p, lab in [(2.5, p1, "$P_1$"), (7.5, p2, "$P_2$")]:
            if abs(p) > 1e-9:
                y0 = 1.3 * abs(p) + 0.15
                ax.annotate("", xy=(x, 0.12 if p > 0 else -0.12),
                            xytext=(x, y0 if p > 0 else -y0),
                            arrowprops=dict(arrowstyle="-|>", color=ACCENT, lw=2.2))
        ax.set_title(titre, fontsize=10.5)
        ax.set_xlim(-1, 11); ax.set_ylim(-1.8, 1.8); ax.axis("off")
    axes[0].text(2.5, 1.65, "$P_1$", ha="center", color=ACCENT)
    axes[0].text(7.5, 0.85, "$P_2$", ha="center", color=ACCENT)
    axes[1].text(5, -1.55, r"$\frac{P_1+P_2}{2}$ de chaque côté", ha="center", fontsize=10)
    axes[2].text(5, -1.55, r"$\pm\frac{P_1-P_2}{2}$", ha="center", fontsize=10)
    fig.text(0.355, 0.5, "=", fontsize=20, ha="center", va="center")
    fig.text(0.675, 0.5, "+", fontsize=20, ha="center", va="center")
    plt.show()


def figure_zone_plaques():
    """Vue de dessus de la zone 12-13-20-21 avec la grille des plaques (exercices H à J)."""
    fig, ax = plt.subplots(figsize=(7.5, 4.3))
    (x12, y12), (x13, y13) = NOEUDS[12], NOEUDS[13]
    (x20, y20), (x21, y21) = NOEUDS[20], NOEUDS[21]
    xs = np.linspace(x12, x20, 4)
    ys = np.linspace(y12, y13, 3)
    for x in xs:
        ax.plot([x, x], [ys[0], ys[-1]], color="0.55", lw=1, ls="--")
    for y in ys:
        ax.plot([xs[0], xs[-1]], [y, y], color="0.55", lw=1, ls="--")
    for e in (2, 15, 16, 40):
        pid, a, b = BARRES[e]
        (xa, ya), (xb, yb) = NOEUDS[a], NOEUDS[b]
        ax.plot([xa, xb], [ya, yb], color=SECTIONS[pid][1], lw=SECTIONS[pid][2] + 1)
    for x in xs:
        for y in ys:
            bord = x in (xs[0], xs[-1]) or y in (ys[0], ys[-1])
            ax.plot(x, y, "o", ms=7, mfc=ACCENT if bord else "white", mec=ACCENT, zorder=5)
    for n in (12, 13, 20, 21):
        x, y = NOEUDS[n]
        ax.text(x + 40, y + 50, str(n), fontsize=11, weight="bold")
    ax.plot([], [], "o", mfc=ACCENT, mec=ACCENT, label="Nœud de bord : relié à la poutre par un RBE2")
    ax.plot([], [], "o", mfc="white", mec=ACCENT, label="Nœud intérieur : relié aux plaques seulement")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.02), frameon=False, fontsize=9)
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_xlim(-300, 2300)
    plt.show()


# ---------------------------------------------------------------------------
# Lecture du .F06 de MYSTRAN
# ---------------------------------------------------------------------------
def extrait_f06(entete, chemin=F06_DEMO, n_max=40, largeur=None):
    lignes = open(chemin).read().splitlines()
    debut = next(i for i, l in enumerate(lignes) if entete in l)
    out = []
    for l in lignes[debut:]:
        if out and ("OUTPUT FOR SUBCASE" in l or l.startswith(" >>")):
            break
        if l.strip():
            out.append(l.rstrip())
        if len(out) >= n_max:
            out.append("   ⋯")
            break
    marge = min(len(l) - len(l.lstrip()) for l in out if l.strip())
    out = [l[marge:] for l in out]
    if largeur:
        out = [l[:largeur] for l in out]
    return "\n".join(out)


def deplacement(noeud, composante=3, chemin=F06_DEMO):
    for l in open(chemin):
        m = re.match(rf"\s+{noeud}\s+0\s+(.*)", l)
        if m:
            return float(m.group(1).split()[composante - 1])


def _lignes_donnees(entete, chemin=F06_DEMO):
    lignes = open(chemin).read().splitlines()
    debut = next(i for i, l in enumerate(lignes) if entete in l)
    out = []
    for l in lignes[debut + 1:]:
        if "MAX*" in l or "OUTPUT FOR" in l or l.startswith(" >>") or "----" in l:
            if out:
                break
            continue
        t = l.split()
        if t and re.match(r"^-?\d", t[0]) and len(t) >= 4:
            out.append(t)
        elif out and t and re.match(r"^-?\d", t[0]):
            out.append(t)
    return out


def _tableau(titre, entetes, lignes, n_max, largeur=14, note=None):
    w0 = 9
    fmt = lambda cells: (f"{cells[0]:>{w0}}" + "".join(f"{c:>{largeur}}" for c in cells[1:])).rstrip()
    corps = [fmt(h) for h in entetes] + [fmt(l) for l in lignes[:n_max]]
    if len(lignes) > n_max:
        corps.append("      ⋯")
    w = max(len(c) for c in corps)
    tete = [t.center(w).rstrip() for t in titre]
    return "\n".join(tete + corps + ([note] if note else []))


def extrait_deplacements(n_max=20, entete="D I S P L A C E M E N T S",
                         titre=("D I S P L A C E M E N T S",), chemin=F06_DEMO):
    """Colonnes non nulles seulement : T3, R1, R2 (T1, T2 et R3 sont bloqués partout)."""
    d = _lignes_donnees(entete, chemin)
    rows = [[t[0], t[4], t[5], t[6]] for t in d]
    return _tableau(titre, [["GRID", "T3", "R1", "R2"]], rows, n_max)


def extrait_efforts_barres(n_max=8, chemin=F06_DEMO):
    """Efforts dans le plan 1 et couple (plan 2 et effort axial nuls dans ce modèle)."""
    d = _lignes_donnees("E L E M E N T   E N G I N E E R I N G   F O R C E S", chemin)
    rows = [[t[0], t[1], t[3], t[5], t[8]] for t in d if len(t) >= 9]
    return _tableau(("E L E M E N T   E N G I N E E R I N G   F O R C E S",
                     "F O R   E L E M E N T   T Y P E   B A R"),
                    [["Element", "Bend-Moment", "Bend-Moment", "- Shear -", "Torque"],
                     ["ID", "End A Pl. 1", "End B Pl. 1", "Plane 1", ""]], rows, n_max)


def extrait_contraintes_barres(n_max=4, chemin=F06_DEMO):
    """Contraintes aux points C (SA1/SB1) et D (SA2/SB2), aux extrémités A et B."""
    d = _lignes_donnees("E L E M E N T   S T R E S S E S", chemin)
    rows, i = [], 0
    while i + 1 < len(d) and len(rows) < 2 * n_max:
        a, b = d[i], d[i + 1]
        rows.append([a[0], a[1], a[2], a[6], a[7]])
        rows.append(["", b[0], b[1], b[4], b[5]])
        i += 2
    t = _tableau(("E L E M E N T   S T R E S S E S   ( B A R )",),
                 [["Element", "SA1", "SA2", "SA-Max", "SA-Min"],
                  ["ID", "SB1", "SB2", "SB-Max", "SB-Min"]], rows, 2 * n_max)
    return t + "\n      ⋯"

