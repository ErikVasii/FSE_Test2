"""Régénère l'énoncé du TP1 dans ../enonce/ à partir des fichiers .qmd.

    python generer.py              toutes les pages et le PDF
    python generer.py seance-2     une seule page (sans le PDF)
    python generer.py pdf          le PDF seulement
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
SORTIE = ICI.parent / "enonce"
PAGES = ["index", "seance-1", "seance-2", "seance-3", "seance-4"]

ENTETE_PDF = """---
title: "TP1 – Bouclier anti-radiation"
subtitle: "MEC8470 – Éléments finis en mécanique du solide"
lang: fr
author: "Voir CREDITS.md"
date: last-modified
date-format: "YYYY/MM/DD"
number-sections: true
toc: true
toc-depth: 2
execute:
  echo: false
format:
  pdf:
    documentclass: article
    papersize: letter
    geometry: margin=2.5cm
---
"""


def quarto(fichier, *options):
    exe = shutil.which("quarto")
    if exe is None:
        sys.exit("Quarto est introuvable. Installez-le : https://quarto.org/docs/get-started/")
    if subprocess.run([exe, "render", fichier, *options], cwd=ICI).returncode:
        sys.exit(f"Échec du rendu de {fichier} : voir les messages ci-dessus.")


def page(nom):
    quarto(f"{nom}.qmd", "--to", "html")
    shutil.move(ICI / f"{nom}.html", SORTIE / f"{nom}.html")


def abaisser_titres(texte):
    """Descend les titres d'un niveau, sauf dans le code et les encadrés."""
    lignes, code, blocs = [], False, []
    for ligne in texte.split("\n"):
        if ligne.startswith("```"):
            code = not code
        elif not code and ligne.startswith(":::"):
            if ligne.strip(": "):
                blocs.append("callout" in ligne)
            elif blocs:
                blocs.pop()
        elif not code and not any(blocs) and re.match(r"#{1,5} ", ligne):
            ligne = "#" + ligne
        lignes.append(ligne)
    return "\n".join(lignes)


def pdf():
    """Réunit les cinq pages dans un fichier temporaire, puis le convertit en PDF."""
    morceaux = [ENTETE_PDF]
    for nom in PAGES:
        _, entete, corps = (ICI / f"{nom}.qmd").read_text(encoding="utf-8").split("---\n", 2)
        titre = re.search(r'(?m)^title: "(.*)"', entete).group(1).replace("TP1 – ", "")
        if nom == "index":
            titre = "Présentation"
        corps = re.sub(r"\((index|seance-\d)\.html\)", r"(#sec-\1)", corps)
        corps = re.sub(r'(?ms)^# Crédits\n.*', "", corps)
        morceaux.append(f"\n\n{{{{< pagebreak >}}}}\n\n# {titre} {{#sec-{nom}}}\n\n" + abaisser_titres(corps))
    morceaux.append("\n\n# Crédits {.unnumbered}\n\nVoir `CREDITS.md`, à la racine du dépôt.\n")
    temporaire = ICI / "enonce.qmd"
    temporaire.write_text("".join(morceaux), encoding="utf-8")
    try:
        quarto("enonce.qmd", "--to", "pdf")
        shutil.move(ICI / "enonce.pdf", SORTIE / "enonce.pdf")
    finally:
        temporaire.unlink()


if __name__ == "__main__":
    demandes = sys.argv[1:] or PAGES + ["pdf"]
    inconnus = [d for d in demandes if d not in PAGES + ["pdf"]]
    if inconnus:
        sys.exit(f"Inconnu : {', '.join(inconnus)}. Choix : {', '.join(PAGES + ['pdf'])}")
    SORTIE.mkdir(exist_ok=True)
    for d in demandes:
        pdf() if d == "pdf" else page(d)
    print(f"Terminé : {SORTIE}")
