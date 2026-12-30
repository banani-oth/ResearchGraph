"""Sources de données du tableau de bord et agrégations du corpus filtré."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
import json
from pathlib import Path

import streamlit as st
from pymongo.errors import PyMongoError

from algorithms.graphes import (
    construire_citations, construire_collaborations, graphe_citations, graphe_collaborations,
)
from algorithms.louvain import detecter_communautes
from algorithms.pagerank import classement
from config.mongodb import db


DATA = Path(__file__).resolve().parents[1] / "data"
COLLECTIONS = ["publications", "chercheurs", "institutions", "thematiques", "revues"]


@st.cache_data(ttl=300, show_spinner=False)
def catalogue():
    try:
        tables = {nom: list(db[nom].find({}, {"_id": 0})) for nom in COLLECTIONS}
        if not tables["publications"]:
            raise ValueError("Catalogue vide")
        source = "MongoDB"
    except (PyMongoError, ValueError):
        tables = {nom: json.loads((DATA / f"{nom}.json").read_text(encoding="utf-8-sig"))
                  for nom in COLLECTIONS}
        source = "Fichiers JSON"
    return {nom: {doc["id"]: doc for doc in docs} for nom, docs in tables.items()}, source


def charger_aura():
    citations = graphe_citations()
    collaborations = graphe_collaborations()
    if not citations or not collaborations:
        raise ValueError("Graphe vide")
    return citations, collaborations


@st.cache_resource(ttl=300, show_spinner=False)
def lecture_aura():
    # Les graphiques locaux sont disponibles pendant la connexion distante.
    pool = ThreadPoolExecutor(max_workers=1)
    lecture = pool.submit(charger_aura)
    pool.shutdown(wait=False)
    return lecture


def collaborations_locales(publications, chercheurs, themes):
    articles = []
    for article in publications:
        articles.append({
            "auteurs": [a["id"] for a in article["auteurs"]],
            "themes": [themes[article["thematique_id"]]["nom"]],
        })
    return construire_collaborations(chercheurs, articles)


@st.cache_data(ttl=300, show_spinner=False)
def analyser(distant):
    if distant:
        citations, collaborations = lecture_aura().result()
    else:
        tables, _ = catalogue()
        articles = tables["publications"].values()
        citations = construire_citations(articles)
        collaborations = collaborations_locales(
            articles, tables["chercheurs"].values(), tables["thematiques"]
        )
    groupes, modularite = detecter_communautes(collaborations)
    return citations, collaborations, groupes, modularite, classement(citations)


def collaborations_institutions(articles, tables):
    totaux = Counter()
    chercheurs = tables["chercheurs"]
    for article in articles:
        ids = {chercheurs[a["id"]]["institution_id"] for a in article["auteurs"]}
        totaux.update(combinations(sorted(ids), 2))
    return sorted(totaux.items(), key=lambda paire: (-paire[1], paire[0]))


def actualiser():
    catalogue.clear()
    lecture_aura.clear()
    analyser.clear()
