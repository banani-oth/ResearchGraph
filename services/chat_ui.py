"""Panneau de discussion privé à la session Streamlit courante."""

from html import escape

import streamlit as st

from services.assistant import repondre
from services.data_service import analyser


SOURCES = {
    "accueil": ("Actualites.py", "Accueil"),
    "fil": ("6_Fil.py", "Fil scientifique"),
    "publications": ("1_Publications.py", "Publications"),
    "chercheurs": ("Chercheurs.py", "Chercheurs"),
    "carte": ("5_Carte.py", "Carte mondiale"),
    "influence": ("2_Influence.py", "Influence"),
    "communautes": ("3_Communautes.py", "Communautés"),
    "recommandations": ("4_Recommandations.py", "Recommandations"),
    "espace": ("8_Espace.py", "Mon espace"),
    "exploration": ("7_Exploration.py", "Explorer le réseau"),
    "lecturepdf": ("9_Lecture.py", "Discuter avec un PDF"),
}


@st.dialog("Assistant ResearchGraph", position="right", icon=":material/auto_awesome:")
def discussion(tables):
    etat = st.session_state
    historique = etat.setdefault("conversation", [])
    st.page_link("pages/9_Lecture.py", label="Discuter avec un PDF", icon=":material/picture_as_pdf:")
    with st.container(horizontal=True, vertical_alignment="center", key="entete_bot"):
        choix = st.segmented_control("Langue des réponses", ["Auto", "Darija", "Français"],
                                     default=etat.get("langue_bot", "Auto"), required=True,
                                     label_visibility="collapsed")
        etat.langue_bot = choix
        if st.button("Effacer la discussion", key="vider_bot", icon=":material/delete_sweep:",
                     help="Effacer la discussion", disabled=not historique):
            historique.clear()

    precedente = historique[-1][1] if historique else None
    ma = choix == "Darija" or (choix == "Auto" and precedente and precedente.langue == "Darija")
    exemple = None
    with st.container(key="journal_bot", height=400, border=False, autoscroll=True):
        if not historique:
            intro = ("Swelni ghir 3la les articles, chercheurs, collaborations w kifach tkhdem b ResearchGraph."
                     if ma else "Je réponds uniquement sur le catalogue et les fonctionnalités de ResearchGraph.")
            salut = "Salam !" if ma else ("Salam, bonjour !" if choix == "Auto" else "Bonjour !")
            st.html(f'<div class="intro-bot"><span class="symbol">auto_awesome</span>'
                    f'<h3>{salut}</h3>{intro}</div>')
            propositions = [
                "Articles en accès libre sur Python" if choix == "Français" else "Articles f accès libre 3la Python",
                "Articles les plus cités en IA en 2024" if choix == "Français" else "Ch7al mn article f IA f 2024 ?",
                "Kifach nlo7 un article ?" if choix != "Français" else "Comment publier un article ?",
            ]
            for i, question in enumerate(propositions):
                if st.button(question, key=f"exemple_bot_{i}", icon=":material/arrow_outward:",
                             icon_position="right", width="stretch"):
                    exemple = question
        for question, reponse in historique:
            st.html(f'<div class="bulle demande">{escape(question)}</div>'
                    f'<div class="bulle reponse">{escape(reponse.texte)}</div>')
            if reponse.page in SOURCES:
                fichier, titre = SOURCES[reponse.page]
                est_filtre = reponse.page == "publications" and any(
                    k in reponse.parametres for k in ("q", "theme", "annee", "recherche_oa", "editeur_oa", "annee_oa", "tri")
                )
                libelle = ("Ouvrir avec ce filtre" if not ma else "Fta7 b had lfiltre") if est_filtre else titre
                icone = ":material/filter_list:" if est_filtre else ":material/arrow_forward:"
                st.page_link("pages/" + fichier, label=libelle, icon=icone,
                             icon_position="right", query_params=reponse.parametres)
    st.caption("Ghir ResearchGraph · Bla recherche web" if ma else "ResearchGraph uniquement · Sans recherche web")
    saisie = st.chat_input("Kteb sou2al dyalk…" if ma else "Votre question sur ResearchGraph…",
                           max_chars=500, key="question_bot")
    message = (exemple or saisie or "").strip()
    if message:
        reponse = repondre(message, tables, choix, precedente, analyses=lambda: analyser(etat.aura))
        historique.append((message, reponse))
        del historique[:-15]
        st.rerun(scope="fragment")
