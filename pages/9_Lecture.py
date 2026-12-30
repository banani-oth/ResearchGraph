"""Le document et la conversation ne sortent pas de la session de lecture."""
import hashlib
from html import escape

import streamlit as st

from config.mongodb import db
from services.libre_acces import document, index_ouvert
from services.assistant import langue_question, normaliser
from services.dashboard_ui import titre
from services.lecture import extraire_pdf, infos_pdf, repondre_pdf, synthese

titre("Discuter avec un PDF")
etat = st.session_state
gauche, droite = st.columns([1, 1.45])
with gauche, st.container(key="carte_document", border=True):
    article = st.query_params.get("article")
    contenu = None
    if article in index_ouvert():
        st.subheader("Article en accès libre")
        notice = index_ouvert()[article]
        st.html(f'<div class="byline">{escape(notice["titre"])}</div>')
        st.page_link("pages/1_Publications.py", label="Retour à l’article",
                     query_params={"article": article}, icon=":material/arrow_back:")
        try:
            contenu = document(article)
        except (OSError, ValueError):
            st.warning("PDF indisponible. Consultez la page de l’éditeur.")
            contenu = None
        if st.button("Ouvrir un autre PDF", icon=":material/upload_file:"):
            st.query_params.clear()
            st.rerun()
    elif article:
        depot = db.articles_fil.find_one({"_id": article}, {"titre": 1, "pdf": 1})
        st.subheader("Article du fil")
        if depot and depot.get("pdf"):
            st.html(f'<div class="byline">{escape(depot["titre"])}</div>')
            st.caption("Seule votre session conserve les questions et les réponses.")
            contenu = depot["pdf"]
            st.page_link("pages/6_Fil.py", label="Retour à l’article", query_params={"article": article},
                         icon=":material/arrow_back:")
        else:
            st.warning("Cet article ou son PDF n’est plus disponible.")
            contenu = None
        if st.button("Ouvrir un autre PDF", icon=":material/upload_file:"):
            st.query_params.clear()
            st.rerun()
    else:
        st.subheader("Document privé")
        st.caption("Le document reste dans votre session. Il ne sera pas publié dans le fil.")
        f = st.file_uploader("PDF avec texte · 10 Mo et 120 pages maximum", type="pdf", max_upload_size=10)
        if f:
            contenu = f.getvalue()
        else:
            oa_docs = index_ouvert()
            choix_oa = st.selectbox(
                "Ou choisir un article en accès libre",
                [None, *sorted(oa_docs, key=lambda k: oa_docs[k]["titre"])],
                format_func=lambda k: oa_docs[k]["titre"] if k else "Sélectionner un des 21 PDF intégrés…",
                key="select_oa_pdf",
            )
            if choix_oa:
                try:
                    contenu = document(choix_oa)
                except (OSError, ValueError):
                    st.warning("PDF local indisponible.")
    if not contenu:
        etat.pop("pdf_actif", None)
    else:
        empreinte = hashlib.sha256(contenu).hexdigest()
        if etat.get("pdf_actif", {}).get("cle") != empreinte:
            etat.pop("pdf_actif", None)
            try:
                with st.spinner("Lecture et indexation des pages…"):
                    pages = extraire_pdf(contenu)
                etat.pdf_actif = {
                    "cle": empreinte,
                    "pages": pages,
                    "infos": infos_pdf(pages),
                    "journal": [],
                }
            except ValueError as exc:
                st.error(str(exc))
    doc = etat.get("pdf_actif")
    if doc:
        meta = doc.get("infos") or infos_pdf(doc["pages"])
        st.html(
            f'<div class="keywords" style="margin:6px 0">'
            f'<span><b>{meta["nb_pages"]}</b> pages</span>'
            f'<span><b>{meta["nb_mots"]:,}</b> mots</span>'.replace(",", " ")
            + f'<span>{escape(meta["langue"])}</span></div>'
        )
        if meta.get("mots_cles"):
            st.caption("Mots-clés dominants · " + ", ".join(meta["mots_cles"]))
        numero = st.number_input("Consulter la page", 1, len(doc["pages"]), key="no_" + empreinte)
        with st.container(height=230):
            extrait = doc["pages"][numero - 1] or "Cette page ne contient pas de texte."
            st.html(f'<p class="abstract">{escape(extrait)}</p>')
        with st.expander("Résumé automatique"):
            langue = st.radio("Langue du résumé", ["Français", "Darija"], horizontal=True)
            if langue not in doc:
                doc[langue] = synthese(doc["pages"], langue == "Darija")
            st.text(doc[langue])

with droite, st.container(key="carte_chat_pdf", border=True):
    st.subheader("Questions sur ce PDF")
    with st.container(horizontal=True, vertical_alignment="center"):
        mode = st.segmented_control("Langue des réponses", ["Auto", "Français", "Darija"], default="Auto", required=True)
        if doc and st.button("Effacer", icon=":material/delete_sweep:", help="Effacer la discussion"):
            doc["journal"].clear()
    if not doc:
        st.info("Ajoutez un PDF (ou sélectionnez un des 21 articles en accès libre à gauche) pour interroger le document et obtenir des réponses précises avec leurs numéros de page.")
    else:
        st.caption("Questions rapides")
        rapides = [
            ("Résumé", "Résumé du document"),
            ("Objectif", "Quel est l’objectif principal ?"),
            ("Méthode", "Quelle méthode ou architecture est utilisée ?"),
            ("Résultats", "Quels sont les principaux résultats et performances ?"),
            ("Conclusion", "Quelle est la conclusion et les limites ?"),
            ("Auteurs", "Qui sont les auteurs et affiliations ?"),
        ]
        question_clic = None
        cols = st.columns(3)
        for i, (lbl, q_txt) in enumerate(rapides):
            with cols[i % 3]:
                if st.button(lbl, key=f"rapide_{i}_{empreinte[:8]}", width="stretch"):
                    question_clic = q_txt

        journal = st.container(height=360, border=False, autoscroll=True)
        question_saisie = st.chat_input("Posez une question en français, anglais ou darija…", max_chars=500, key="chat_" + empreinte)
        question = question_clic or question_saisie
        if question and question.strip():
            ma = langue_question(normaliser(question), mode, None) == "Darija"
            texte = repondre_pdf(doc["pages"], question, ma)
            doc["journal"].append((question, texte))
            del doc["journal"][:-20]
        with journal:
            if not doc["journal"]:
                st.caption("Posez votre question en français, anglais ou darija. Les réponses citent toujours les passages exacts et leurs numéros de page.")
            for q, r in doc["journal"]:
                st.html(f'<div class="bulle demande">{escape(q)}</div><div class="bulle reponse">{escape(r)}</div>')
