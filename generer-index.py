#!/usr/bin/env python3
"""
Générateur automatique de la page d'accueil (index.html).

Comment ça marche :
- Ce script parcourt le dossier où il se trouve, à la recherche de tous les
  fichiers .html (sauf index.html et lui-même).
- Pour chaque fichier trouvé, il lit trois balises <meta> dans son <head> :

    <meta name="game-title" content="Nom du jeu">
    <meta name="game-description" content="Une phrase qui décrit le jeu.">
    <meta name="game-emoji" content="🎲">
    <meta name="game-tags" content="Tag1,Tag2,Tag3">   (optionnel)

- Il regénère ensuite index.html avec une carte pour chaque jeu trouvé.

Pour ajouter un nouveau jeu :
  1. Place le fichier .html du jeu dans ce même dossier.
  2. Ajoute les balises <meta> ci-dessus dans son <head>.
  3. Relance ce script :  python3 generer-index.py
  4. Le bouton apparaît automatiquement dans index.html, sans y toucher.

Si un fichier n'a pas de balises meta, il sera quand même listé, avec des
valeurs par défaut de secours (le titre <title> et une icône générique).
"""

import re
import os
import sys

DOSSIER = os.path.dirname(os.path.abspath(__file__))
INDEX_PATH = os.path.join(DOSSIER, "index.html")
SCRIPT_NAME = os.path.basename(__file__)
IGNORER = {"index.html", SCRIPT_NAME}

MARQUEUR_DEBUT = "/* GAMES_START */"
MARQUEUR_FIN = "/* GAMES_END */"


def extraire_meta(html, nom):
    m = re.search(
        rf'<meta\s+name=["\']{nom}["\']\s+content=["\'](.*?)["\']\s*/?>',
        html, re.IGNORECASE | re.DOTALL
    )
    return m.group(1).strip() if m else None


def extraire_title(html):
    m = re.search(r'<title>(.*?)</title>', html, re.IGNORECASE | re.DOTALL)
    return m.group(1).strip() if m else None


def js_string(s):
    """Échappe une chaîne pour l'insérer dans du JavaScript entre guillemets simples."""
    return s.replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ")


def scanner_jeux():
    jeux = []
    for nom_fichier in sorted(os.listdir(DOSSIER)):
        if not nom_fichier.lower().endswith(".html"):
            continue
        if nom_fichier in IGNORER:
            continue
        chemin = os.path.join(DOSSIER, nom_fichier)
        try:
            with open(chemin, "r", encoding="utf-8", errors="ignore") as f:
                html = f.read()
        except OSError:
            continue

        titre = extraire_meta(html, "game-title") or extraire_title(html) or nom_fichier
        description = extraire_meta(html, "game-description") or "Pas de description fournie."
        emoji = extraire_meta(html, "game-emoji") or "🎮"
        tags_brut = extraire_meta(html, "game-tags") or ""
        tags = [t.strip() for t in tags_brut.split(",") if t.strip()]

        jeux.append({
            "fichier": nom_fichier,
            "titre": titre,
            "description": description,
            "emoji": emoji,
            "tags": tags,
            "mtime": os.path.getmtime(chemin),
        })

    # Le plus récemment ajouté / modifié apparaît en premier
    jeux.sort(key=lambda j: j["mtime"], reverse=True)
    return jeux


def construire_bloc_js(jeux):
    lignes = [MARQUEUR_DEBUT, "const GAMES = ["]
    for j in jeux:
        tags_js = ", ".join(f"'{js_string(t)}'" for t in j["tags"])
        lignes.append("  {")
        lignes.append(f"    titre: '{js_string(j['titre'])}',")
        lignes.append(f"    description: '{js_string(j['description'])}',")
        lignes.append(f"    fichier: '{js_string(j['fichier'])}',")
        lignes.append(f"    emoji: '{js_string(j['emoji'])}',")
        lignes.append(f"    tags: [{tags_js}],")
        lignes.append("  },")
    lignes.append("];")
    lignes.append(MARQUEUR_FIN)
    return "\n".join(lignes)


def regenerer_index(jeux):
    if not os.path.exists(INDEX_PATH):
        print("Erreur : index.html introuvable. Génère-le une première fois avant de relancer ce script.")
        sys.exit(1)

    with open(INDEX_PATH, "r", encoding="utf-8") as f:
        contenu = f.read()

    if MARQUEUR_DEBUT not in contenu or MARQUEUR_FIN not in contenu:
        print("Erreur : les marqueurs GAMES_START / GAMES_END sont introuvables dans index.html.")
        sys.exit(1)

    avant = contenu.split(MARQUEUR_DEBUT)[0]
    apres = contenu.split(MARQUEUR_FIN)[1]
    nouveau_bloc = construire_bloc_js(jeux)

    nouveau_contenu = avant + nouveau_bloc + apres

    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        f.write(nouveau_contenu)


if __name__ == "__main__":
    jeux = scanner_jeux()
    regenerer_index(jeux)
    print(f"index.html mis à jour avec {len(jeux)} jeu(x) :")
    for j in jeux:
        print(f"  {j['emoji']}  {j['titre']}  →  {j['fichier']}")
