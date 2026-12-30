"""Index local des publications ouvertes. Le graphe de démonstration reste indépendant."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from services.assistant import normaliser

DOSSIER = Path(__file__).resolve().parents[1] / "data" / "libre_acces"

STOP_OA = {
    "au", "aux", "de", "du", "des", "et", "ou", "le", "la", "les", "un", "une",
    "sur", "sous", "en", "dans", "par", "pour", "avec", "sans", "qui", "que", "quoi",
    "dont", "est", "sont", "article", "articles", "publication", "publications",
    "papier", "papiers", "acces", "libre", "open", "access", "texte", "integral",
    "pdf", "original", "reel", "reels", "reelle", "reelles", "donne", "moi", "montre",
    "affiche", "liste", "filtrer", "filtre", "filtrez", "cherche", "chercher",
    "rechercher", "trouve", "trouver", "mot", "mots", "cle", "cles", "top", "plus",
    "recent", "recents", "recente", "recentes", "dernier", "derniers", "tous", "tout",
    "toutes", "depuis", "avant", "apres", "entre", "annee", "annees",
    "bghit", "3tini", "wrini", "werini", "3la", "dyal", "dial", "f", "fi", "mn",
    "li", "had", "chi", "w", "o", "show", "find", "list", "filter", "give", "me",
    "all", "about", "with", "from", "the", "and", "for",
}

SYNONYMES_OA = {
    "ia": "intelligence artificielle",
    "ai": "intelligence artificielle",
    "nlp": "traitement du langage naturel",
    "tal": "traitement du langage naturel",
    "ml": "apprentissage automatique",
    "graph": "graphe",
    "graphs": "graphe",
    "graphes": "graphe",
    "network": "reseau",
    "networks": "reseau",
    "reseaux": "reseau",
    "visualization": "visualisation",
    "visualizations": "visualisation",
    "visualisations": "visualisation",
    "database": "donnees",
    "databases": "donnees",
    "data": "donnees",
    "health": "sante",
    "medical": "sante",
}


def _racine(mot):
    if len(mot) > 4 and mot.endswith("s") and not mot.endswith(("ss", "is", "us")):
        return mot[:-1]
    return mot


@lru_cache(maxsize=1)
def index_ouvert():
    return {p["id"]: p for p in json.loads((DOSSIER / "index.json").read_text(encoding="utf-8"))}


def document(identifiant):
    notice = index_ouvert()[identifiant]
    contenu = (DOSSIER / (notice["id"][3:] + ".pdf")).read_bytes()
    if sha256(contenu).hexdigest() != notice["sha256"]:
        raise ValueError("Le fichier local diffère de la version vérifiée.")
    return contenu


def avec_mots(cles, selection, tous):
    if not selection:
        return True
    tags = {normaliser(t) for t in cles}
    return (all if tous else any)(normaliser(t) in tags for t in selection)


def rechercher_ouverts(texte="", selection=(), tous=True, editeur=None, annee=None,
                       annee_min=None, annee_max=None):
    termes = [
        SYNONYMES_OA.get(t, t)
        for t in normaliser(texte).split()
        if t not in STOP_OA
    ]
    # Décomposer les synonymes multi-mots pour autoriser un appariement souple.
    mots_requete = [m for expr in termes for m in expr.split() if m not in STOP_OA]
    editeur_norm = normaliser(editeur) if editeur else ""
    resultats = []
    for p in index_ouvert().values():
        if editeur_norm and editeur_norm not in normaliser(p["editeur"]):
            continue
        an = p["annee"]
        if annee and annee != an:
            continue
        if annee_min is not None and an < annee_min:
            continue
        if annee_max is not None and an > annee_max:
            continue
        if not avec_mots(p["mots_cles"], selection, tous):
            continue
        champs = normaliser(" ".join([p["titre"], *p["auteurs"], p["editeur"], p["revue"],
                                      p["doi"], str(an), *p["mots_cles"]]))
        racines_champs = {_racine(m) for m in champs.split()}
        if all(t in champs or _racine(t) in racines_champs for t in mots_requete):
            resultats.append(p)
    return resultats
