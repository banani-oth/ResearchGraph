"""Index local des publications ouvertes. Le graphe de démonstration reste indépendant."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from services.assistant import normaliser

DOSSIER = Path(__file__).resolve().parents[1] / "data" / "libre_acces"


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


def rechercher_ouverts(texte="", selection=(), tous=True, editeur=None, annee=None):
    synonymes = {"ia": "intelligence artificielle", "ai": "intelligence artificielle",
                 "nlp": "traitement du langage naturel", "tal": "traitement du langage naturel",
                 "ml": "apprentissage automatique", "graph": "graphe", "networks": "reseaux",
                 "database": "donnees", "health": "sante"}
    termes = [synonymes.get(t, t) for t in normaliser(texte).split()
              if t not in {"au", "de", "du", "des", "et", "le", "la", "les", "sur", "en", "article", "articles"}]
    resultats = []
    for p in index_ouvert().values():
        if (editeur and editeur != p["editeur"]) or (annee and annee != p["annee"]):
            continue
        if not avec_mots(p["mots_cles"], selection, tous):
            continue
        champs = normaliser(" ".join([p["titre"], *p["auteurs"], p["editeur"], p["revue"],
                                      p["doi"], str(p["annee"]), *p["mots_cles"]]))
        if all(t in champs for t in termes):
            resultats.append(p)
    return resultats
