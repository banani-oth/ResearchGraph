from html import escape

import streamlit as st

from config.mongodb import db
from services.connexion import enregistrer_favori
from services.lecture import citation
from services.social import aimer, suivre


def moi():
    return st.session_state.compte_actif["id"]


def abonnement(identifiant, cle):
    actif = identifiant in st.session_state.get("suivis", [])
    if st.button("Ne plus suivre" if actif else "Suivre", key=cle, icon=":material/person_remove:" if actif
                 else ":material/person_add:", type="secondary" if actif else "primary"):
        suivre(db, moi(), identifiant, not actif)
        st.rerun()


def reaction(article, cle, votes=None):
    if votes is None:
        votes = (db.reactions.find_one({"_id": article}) or {}).get("membres", [])
    actif = moi() in votes
    st.button(str(len(votes)), key="coeur_" + cle, type="tertiary",
              help="Retirer mon like" if actif else "J’aime",
              icon=":material/favorite:" if actif else ":material/favorite_border:",
              on_click=aimer, args=(db, moi(), article, not actif))


def favori(article, cle):
    actif = article in st.session_state.favoris_fil
    st.button("Retirer des favoris" if actif else "Ajouter aux favoris", key="sauver_" + cle,
              icon=":material/bookmark_added:" if actif else ":material/bookmark_border:",
              on_click=enregistrer_favori, args=(article,))


def citer(identifiant, titre, noms, annee, revue="", doi="", volume="", numero="", pages=""):
    texte, bib = citation(titre, noms, annee, revue, doi, identifiant, volume, numero, pages)
    with st.expander("Comment citer cet article ?"):
        st.text(texte)
        st.code(bib, language="bibtex", wrap_lines=True)
        st.download_button("Exporter la citation BibTeX", bib.encode("utf-8"), file_name=identifiant[:14] + ".bib",
                           key="bib_" + identifiant, mime="application/x-bibtex", on_click="ignore")


def etiquette(libelle):
    st.html('<div class="etiquettes"><span>' + escape(libelle) + '</span></div>')
