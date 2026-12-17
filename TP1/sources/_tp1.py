"""Outils pour les pages du TP1 (bouclier anti-radiation).

Contient le format des cartes, deux schémas (repère local, décomposition d'un
chargement) et la lecture du .F06
de démonstration. Les autres figures sont des images, dans figures/ : elles
viennent du syllabus, des présentations des séances 1 à 4 et des diapos
« Post-traitement des contraintes » du TP1.

Ce fichier est modifiable par l'équipe enseignante. Les pages l'importent avec
`from _tp1 import *`.
"""
import re
import numpy as np
import matplotlib.pyplot as plt

F06_DEMO = "demo-mystran/TP1_fichier_depart.F06"

ACCENT = "#d95f02"
BLEU = "#1f5fa8"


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
              "↵", "Cy", "Cz", "Dy", "Dz", "Ey", "Ez", "Fy", "Fz", "↵", "K1", "K2"],
             {"A, I1, I2, J": "Aire, moments d'inertie (plans 1 et 2) et constante de torsion",
              "NSM": "Masse non structurale par unité de longueur (béton)",
              "Cy … Fz": "Coordonnées $(y, z)$ des points `C`, `D`, `E` et `F` de calcul des contraintes (2 points en flexion dans un seul plan, 4 dans deux plans)",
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
    "LOAD": (["LOAD", "SID", "S", "S1", "L1", "S2", "L2", "…"],
             {"SID": "Numéro du nouvel ensemble de charges",
              "S, Si, Li": "Combinaison : $S \\times \\sum_i S_i \\cdot L_i$"}),
    "SPC1": (["SPC1", "SID", "C", "G1", "G2", "…"],
             {"C": "Degrés de liberté bloqués (1 à 6, repère global)", "G1, G2, …": "Nœuds"}),
    "MPC": (["MPC", "SID", "G1", "C1", "A1", "G2", "C2", "A2",
             "↵", "", "G3", "C3", "A3", "…"],
            {"Gi, Ci, Ai": "Relation linéaire $\\sum_i A_i\\, u_{G_i, C_i} = 0$",
             "Ligne de suite": "Commence par **un champ vide** : `    , , G3, C3, A3, …`"}),
    "RBE2": (["RBE2", "EID", "GN", "CM", "GM1", "GM2", "…"],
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


def figure_decomposition(gauche, droite):
    """Décompose un chargement de dalles, vu de côté, en parties symétrique et antisymétrique.

    gauche et droite : nombre de dalles (côté bogie, près du centre) dans chaque moitié.
    """
    reel = [gauche[0], gauche[1], droite[1], droite[0]]
    sym = [(a + b) / 2 for a, b in zip(reel, reel[::-1])]
    anti = [(a - b) / 2 for a, b in zip(reel, reel[::-1])]
    nombre = lambda v: f"{abs(v):g}".replace(".", ",")
    fig, axes = plt.subplots(3, 1, figsize=(8, 6))
    for ax, titre, vals in zip(axes, ("Chargement réel", "= partie symétrique", "+ partie antisymétrique"),
                               (reel, sym, anti)):
        ax.add_patch(plt.Rectangle((0, -0.12), 8, 0.12, fc="0.75", ec="0.2"))
        ax.plot([4, 4], [-0.55, 2.1], ls="--", color="0.3", lw=1)
        for x in (0, 8):
            ax.fill([x, x - 0.16, x + 0.16], [-0.12, -0.42, -0.42], fc="#f0b400", ec="0.2")
        for k, v in enumerate(vals):
            x = 1 + 2 * k
            if v == 0:
                ax.text(x, 0.3, "0", ha="center", va="center", color="0.5", fontsize=12)
                continue
            c = "#c00000" if v > 0 else "#1a8f3c"
            ax.add_patch(plt.Rectangle((x - 0.92, 0), 1.84, 0.6, fc="#9dc3e6", ec="0.2"))
            ax.text(x, 0.3, nombre(v), ha="center", va="center", fontsize=12)
            y = (1.5, 0.68) if v > 0 else (0.68, 1.5)
            ax.annotate("", xy=(x, y[1]), xytext=(x, y[0]), arrowprops=dict(arrowstyle="-|>", color=c, lw=3))
        ax.text(-0.5, 0.3, titre, ha="right", va="center", fontsize=12)
        ax.set_xlim(-3.6, 8.4); ax.set_ylim(-0.6, 2.2); ax.axis("off")
    axes[0].text(2, 2.0, "gauche", ha="center", fontsize=11, color="0.3")
    axes[0].text(6, 2.0, "droite", ha="center", fontsize=11, color="0.3")
    fig.tight_layout()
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

