"""Le document et la conversation ne sortent pas de la session de lecture."""
import hashlib
from html import escape

import streamlit as st

from config.mongodb import db
from services.libre_acces import document, index_ouvert
from services.assistant import langue_question, normaliser
from services.dashboard_ui import titre
from services.lecture import extraire_pdf, passages, synthese

titre("Discuter avec un PDF")
etat = st.session_state
gauche, droite = st.columns([1, 1.35])
with gauche, st.container(key="carte_document", border=True):
    article = st.query_params.get("article")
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
        contenu = f.getvalue() if f else None
    if not contenu:
        etat.pop("pdf_actif", None)
    else:
        empreinte = hashlib.sha256(contenu).hexdigest()
        if etat.get("pdf_actif", {}).get("cle") != empreinte:
            etat.pop("pdf_actif", None)
            try:
                with st.spinner("Lecture des pages…"):
                    pages = extraire_pdf(contenu)
                etat.pdf_actif = {"cle": empreinte, "pages": pages, "journal": []}
            except ValueError as exc:
                st.error(str(exc))
    doc = etat.get("pdf_actif")
    if doc:
        numero = st.number_input("Consulter la page", 1, len(doc["pages"]), key="no_" + empreinte)
        with st.container(height=230):
            extrait = doc["pages"][numero-1] or "Cette page ne contient pas de texte."
            st.html(f'<p class="abstract">{escape(extrait)}</p>')
        with st.expander("Résumé automatique"):
            langue = st.radio("Langue du résumé", ["Français", "Darija"], horizontal=True)
            if langue not in doc:
                doc[langue] = synthese(doc["pages"], langue == "Darija")
            st.text(doc[langue])
with droite, st.container(key="carte_chat_pdf", border=True):
    st.subheader("Questions sur ce PDF")
    mode = st.segmented_control("Langue des réponses", ["Auto", "Français", "Darija"], default="Auto", required=True)
    if not doc:
        st.info("Ajoutez un PDF pour retrouver les passages pertinents et leurs numéros de page.")
    else:
        if st.button("Effacer la discussion", icon=":material/delete_sweep:"):
            doc["journal"].clear()
        journal = st.container(height=335, border=False, autoscroll=True)
        question = st.chat_input("Posez une question sur le document…", max_chars=500, key="chat_" + empreinte)
        if question and question.strip():
            ma = langue_question(normaliser(question), mode, None) == "Darija"
            if normaliser(question) in ("resume", "resume ce document", "resume le pdf", "lkhes", "kholasa", "لخص"):
                mode_resume = "Darija" if ma else "Français"
                if mode_resume not in doc:
                    doc[mode_resume] = synthese(doc["pages"], ma)
                texte = doc[mode_resume]
            elif morceaux := passages(doc["pages"], question):
                texte = ("Hadi hiya lma3louma li l9it f PDF" if ma else "Passages trouvés dans ce PDF")
                texte += "\n\n" + "\n\n".join(f"p. {no} · {extrait}" for no, extrait in morceaux)
            else:
                texte = ("Ma l9itch had lma3louma f had PDF. Jarrab chi kelma men texte." if ma else
                         "Je n’ai pas trouvé cette information dans le PDF. Essayez les mots du document.")
            doc["journal"].append((question, texte))
            del doc["journal"][:-15]
        with journal:
            if not doc["journal"]:
                st.caption("Les réponses citent le texte original. Vous pouvez aussi demander « Résumé » ou « Kholasa ».")
            for q, r in doc["journal"]:
                st.html(f'<div class="bulle demande">{escape(q)}</div><div class="bulle reponse">{escape(r)}</div>')
