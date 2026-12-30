"""Profils bibliographiques et abonnements du réseau local."""
from base64 import b64encode
from functools import lru_cache
from html import escape
import json
from pathlib import Path

import streamlit as st

from config.mongodb import db
from services.actions import abonnement, moi
from services.connexion import enregistrer_favori
from services.libre_acces import DOSSIER, index_ouvert
from services.social import aimer, suivre
from services.visuels import photo_theme

EXT_FILE = Path(__file__).resolve().parents[1] / "data" / "profils_externes.json"


@lru_cache(maxsize=1)
def charger_externes():
    if not EXT_FILE.is_file():
        return {"profils": [], "publications": []}
    return json.loads(EXT_FILE.read_text(encoding="utf-8"))


def profils_externes():
    return {p["nom"]: p for p in charger_externes().get("profils", [])}


def info_profil_externe(nom):
    return profils_externes().get(nom)


def personne(nom):
    return "auteur:" + nom


def sujet(mot):
    return "theme:" + mot


@lru_cache(maxsize=1)
def par_auteur():
    auteurs = {}
    for p in index_ouvert().values():
        for nom in p["auteurs"]:
            auteurs.setdefault(nom, []).append(p)
    for p in sorted(charger_externes().get("publications", []), key=lambda x: (-x["annee"], -x["citations"])):
        for nom in p["auteurs"]:
            auteurs.setdefault(nom, []).append(p)
    return auteurs


def avatar(nom, photo=None):
    if photo:
        return f'<img class="rg-avatar" alt="" src="data:image/webp;base64,{b64encode(photo).decode()}">'
    parts = nom.split()
    initiales = "".join(m[0] for m in parts[:1]+parts[-1:] if m) if len(parts)>1 else nom[:1]
    return f'<span class="rg-avatar teinte{sum(map(ord,nom))%4}">{escape(initiales.upper())}</span>'


def pertinence(p, suivis, interets=()):
    return (5*sum(personne(a) in suivis for a in p["auteurs"])
            + 3*sum(sujet(m) in suivis for m in p["mots_cles"])
            + len(set(interets) & set(p["mots_cles"])))


def lien_auteur(nom, cle):
    with st.container(horizontal=True, vertical_alignment="center", gap="small", key="auteur_"+cle):
        st.html(avatar(nom), width="content")
        st.page_link("pages/Chercheurs.py", label=nom, query_params={"auteur":nom}, width="stretch")
        abonnement(personne(nom), "abonner_"+cle)


def carte_publication(p, contexte, votes):
    ident = p["id"]
    externe = ident.startswith("Foa_")
    cle = contexte + ident
    nom = p["auteurs"][0]
    actif = ident in st.session_state.favoris_fil
    recommande = moi() in votes
    if externe:
        src_img = photo_theme(p.get("theme_id", "T001"), ident, p.get("mots_cles", ["Recherche"])[0], p.get("annee"))
        cible_page, cible_params = "pages/6_Fil.py", {"article": ident}
        badge_texte = f'OpenAlex · {p.get("citations", 0)} cit.'
        meta_droite = f'{p.get("revue", "")} · DOI {p["doi"]}' if p.get("doi") else p.get("revue", "")
        img_html = f'<img class="couverture-pdf" alt="{escape(p["titre"])}" src="{src_img}" style="width:132px;border-radius:8px">'
    else:
        vignette = b64encode((DOSSIER/(ident[3:]+".png")).read_bytes()).decode()
        cible_page, cible_params = "pages/1_Publications.py", {"article": ident}
        badge_texte = "Texte intégral disponible"
        meta_droite = f'{p["nb_pages"]} pages · DOI {p["doi"]}'
        img_html = f'<img class="couverture-pdf" alt="Première page du PDF" src="data:image/png;base64,{vignette}">'
    with st.container(key="actualite_"+cle):
        with st.container(horizontal=True, gap="small", vertical_alignment="center", key="signature_"+cle):
            st.html(avatar(nom), width="content")
            with st.container(gap=None):
                st.page_link("pages/Chercheurs.py", label=nom, query_params={"auteur":nom})
                autres = len(p["auteurs"])-1
                st.caption((f"et {autres} co-auteur{'s' if autres>1 else ''} · " if autres else "") + str(p["annee"]) + " · " + p["editeur"])
            abonnement(personne(nom), "suivre_"+cle)
        with st.container(horizontal=True, key="article_"+cle):
            with st.container(gap="small"):
                st.html(f'<div class="rg-type">Article <span>{escape(badge_texte)}</span></div>')
                st.page_link(cible_page, label=p["titre"], width="stretch", query_params=cible_params)
                st.html('<div class="rg-meta">'+escape(" · ".join(p["mots_cles"][:4]))+'</div>')
            st.html(img_html, width="content")
        with st.container(horizontal=True, key="ouvrir_pdf_"+cle, vertical_alignment="center"):
            if st.button("Voir la fiche" if externe else "Lire le texte intégral", key="lire_oa_"+cle, icon=":material/description:"):
                st.switch_page(cible_page, query_params=cible_params)
            st.caption(meta_droite)
        with st.container(horizontal=True, gap="small", key="agir_"+cle, vertical_alignment="center"):
            st.button(("Recommandé" if recommande else "Recommander") + (f" · {len(votes)}" if votes else ""),
                      icon=":material/thumb_up:" if recommande else ":material/thumb_up_off_alt:", key="vote_"+cle,
                      type="tertiary", on_click=aimer, args=(db,moi(),ident,not recommande))
            st.button("Enregistré" if actif else "Enregistrer", key="enreg_"+cle, type="tertiary",
                      icon=":material/bookmark:" if actif else ":material/bookmark_border:",
                      on_click=enregistrer_favori,args=(ident,))
            st.page_link("pages/Questions.py",label="Question",icon=":material/chat_bubble_outline:",query_params={"article":ident})
            with st.popover("Partager",icon=":material/share:",key="partage_"+cle):
                st.caption("Lien permanent de l’article")
                lien = "https://doi.org/" + p["doi"] if p.get("doi") else p.get("source", "")
                st.code(lien, language=None)


def liste_publications(articles, cle):
    votes = {r["_id"]:r["membres"] for r in db.reactions.find({"_id":{"$in":[p["id"] for p in articles]}})}
    for p in articles:
        carte_publication(p,cle,votes.get(p["id"],[]))


def bouton_theme(mot, cle):
    cible = sujet(mot)
    actif = cible in st.session_state.suivis
    st.button(mot, key=cle, icon=":material/check:" if actif else ":material/add:",
              help="Ne plus suivre" if actif else "Suivre ce sujet", on_click=suivre, args=(db,moi(),cible,not actif))
