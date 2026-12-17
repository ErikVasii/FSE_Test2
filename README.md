# MEC8470 – Travaux pratiques

Dépôt de l'équipe : énoncés, sources et fichiers de départ des travaux pratiques de MEC8470 (Éléments finis en mécanique du solide), Polytechnique Montréal.

> **Ce dépôt est public.** N'y mettez ni corrigé, ni résultat attendu, ni question d'oral. Un fichier supprimé reste visible dans l'historique.

## Contenu

| TP | Sujet | Énoncé | Sources |
|---|---|---|---|
| TP0 | Introduction : treillis plan | [PDF](TP0/enonce/enonce.pdf) | [`TP0/sources/`](TP0/sources) |
| TP1 | Bouclier anti-radiation | [PDF](TP1/enonce/enonce.pdf) | [`TP1/sources/`](TP1/sources) |

Chaque dossier `TPx/` contient :

- `sources/` : les fichiers Quarto (`.qmd`). **C'est ici qu'on modifie l'énoncé.**
- `enonce/` : les pages HTML et le PDF générés. Ne les modifiez pas à la main : ils sont remplacés à chaque génération.
- `fichiers-etudiants/` : les fichiers de départ.

## Lire l'énoncé

Téléchargez le dépôt (**Code → Download ZIP**), extrayez tout le dossier, puis ouvrez `TPx/enonce/index.html`. Les liens entre les pages ne fonctionnent que si les fichiers restent ensemble. Sur GitHub, lisez plutôt le PDF.

## Modifier un énoncé

### Installation (une seule fois)

1. Installez [Quarto](https://quarto.org/docs/get-started/) et Python 3.
2. À la racine du dépôt :

   ```bash
   pip install -r TP1/sources/requirements.txt   # les mêmes pour tous les TP
   quarto install tinytex
   ```

   TinyTeX ne sert qu'au PDF.

### À chaque modification

1. Récupérez la dernière version : `git pull`.
2. Modifiez le fichier voulu dans `TPx/sources/` :

   | Fichier | Contenu |
   |---|---|
   | `index.qmd` | Présentation |
   | TP0 : `demonstration.qmd`, `exercice.qmd` | Problème modèle et exercice |
   | TP1 : `seance-1.qmd` à `seance-4.qmd` | Une page par séance |
   | `_profils-*.qmd`, `_formules-*.qmd`, `_ref-*.qmd`, `_exercice-donnees.qmd` | Tableaux, formules et rappels repris dans plusieurs pages |
   | `_credits.qmd` | Crédits, affichés à la fin de la présentation et du PDF |
   | `_tp0.py`, `_tp1.py` | Format des cartes, schémas explicatifs et extraits du `.F06` |
   | `figures/` | Images tirées du syllabus et des diapos (TP1) |
   | `_menu.html`, `_pied.html` | Menu et liens « précédent / suivant » |

3. Régénérez l'énoncé, par exemple pour le TP1 :

   ```bash
   cd TP1/sources
   python generer.py seance-2   # une seule page, pour vérifier
   python generer.py            # toutes les pages et le PDF, avant l'envoi
   ```

4. Envoyez les sources et l'énoncé ensemble :

   ```bash
   git add -A
   git commit -m "TP1 : description du changement"
   git push
   ```
