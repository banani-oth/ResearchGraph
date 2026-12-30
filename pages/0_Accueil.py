"""Accueil personnalisé, entièrement calculé sur le catalogue filtré."""

from collections import Counter
from html import escape

import streamlit as st

from services.dashboard_ui import donnees, fiche_article, filtres, titre, tracer
from services.data_service import catalogue, collaborations_institutions, collaborations_locales
from services.interface import portrait
from services.libre_acces import index_ouvert
from services.chat_ui import discussion


tables, (citations, collaborations, groupes, _, _) = donnees()
themes = tables["thematiques"]
chercheurs = tables["chercheurs"]


def icone(nom):
    return f'<span class="symbol" aria-hidden="true">{nom}</span>'


def libelle(article):
    theme = themes[article["thematique_id"]]["nom"]
    return escape(article["titre"].removeprefix(theme + " — ")), escape(theme)


def portraits(article, limite=4):
    auteurs = article["auteurs"]
    images = "".join(portrait(a["nom"]) for a in auteurs[:limite])
    return f'<div class="pile">{images}</div>'


@st.dialog("Publication", width="medium")
def lire(identifiant):
    fiche_article(identifiant, citations)


@st.dialog("Réseau de collaborations", width="large")
def reseau(articles, auteurs):
    graphe = collaborations
    if len(articles) != len(tables["publications"]):
        graphe = collaborations_locales(articles, [chercheurs[i] for i in sorted(auteurs)], themes)
    tracer(graphe, groupes, 360)
    st.subheader("Collaborations entre institutions")
    paires = collaborations_institutions(articles, tables)
    if not paires:
        st.info("Aucune collaboration entre institutions pour ces filtres.")
        return
    institutions = tables["institutions"]
    tout = st.toggle("Tout afficher")
    lignes = [{"Institution A": institutions[a]["nom"], "Institution B": institutions[b]["nom"],
               "Articles communs": n} for (a, b), n in (paires if tout else paires[:5])]
    st.dataframe(lignes, hide_index=True, height=min(420, 38 + len(lignes)*35))


def a_la_une():
    article = index_ouvert()["OA-05372"]
    with st.container(key="une"):
        st.html(f"""<div class="etiquettes"><span>{icone("menu_book")} Article en accès libre</span>
             <span>PDF · {article['nb_pages']} pages</span></div>
             <h2>{escape(article['titre'])}</h2>
             <div class="details">{escape(article['auteurs'][0])} · {article['editeur']} · {article['annee']}</div>""")
        with st.container(horizontal=True, vertical_alignment="center", key="actions_une"):
            if st.button("Lire l’article", key="a_lire", icon=":material/menu_book:"):
                st.switch_page("pages/1_Publications.py", query_params={"article": article["id"]})
            if st.button("Autres publications", icon=":material/arrow_forward:", icon_position="right"):
                st.switch_page("pages/1_Publications.py", query_params={"source":"libre"})


def chiffres(articles, auteurs, top, affiliations):
    nb_themes = len({p["thematique_id"] for p in articles})
    total = sum(n for _, n in top)
    moyenne = f"{total / len(articles):.1f}".replace(".", ",")
    blocs = []
    for symbole, valeur, label, precision in [
        ("description", len(articles), "Publications", f"{nb_themes} thème{'s' if nb_themes > 1 else ''}"),
        ("group", len(auteurs), "Chercheurs actifs", f"{len(affiliations)} instit."),
        ("format_quote", total, "Citations reçues", moyenne + " / art."),
    ]:
        nombre = f"{valeur:,}".replace(",", " ")
        blocs.append(f"""<div class="chiffre"><div>{icone(symbole)}<small>{precision}</small></div>
                         <strong>{nombre}</strong><span>{label}</span></div>""")
    st.html('<div class="chiffres">' + "".join(blocs) + '</div>')


def recents(articles):
    with st.container(key="recents"):
        annee = max(a["annee"] for a in articles)
        st.html(f'<div class="rubrique"><h3>Publications récentes du graphe</h3><small>{icone("calendar_today")} {annee}</small></div>')
        for i, article in enumerate(sorted(articles, key=lambda p: (-p["annee"], p["id"]))[:4]):
            nom, theme = libelle(article)
            with st.container(horizontal=True, key=f"ligne_{i}", vertical_alignment="center"):
                st.html(f"""<div class="ligne">
                    <div class="numero">{article["id"]}<small>{article["annee"]}</small></div>
                    <div class="intitule"><strong title="{nom}">{nom}</strong><small>{theme}</small></div>
                    {portraits(article, 2)}</div>""")
                if st.button("Lire", key="article_" + article["id"], help=article["titre"]):
                    lire(article["id"])


def classement(top):
    with st.container(key="classement"):
        st.html('<div class="rubrique"><h3>Les plus cités</h3><small>Citations</small></div>')
        for i, (identifiant, n) in enumerate(top[:5], 1):
            article = tables["publications"][identifiant]
            with st.container(horizontal=True, vertical_alignment="center", key=f"top_{i}"):
                st.html(f'<b class="ordre">{i:02}</b>', width="content")
                st.page_link("pages/1_Publications.py", width="stretch", label=article["titre"].removeprefix(themes[article["thematique_id"]]["nom"]+" — "), query_params={"article": identifiant})
                st.html(f'<b class="score">{n}</b>', width="content")
        st.page_link("pages/2_Influence.py", label="Voir le classement", icon=":material/arrow_forward:",
                     icon_position="right", query_params={"tri": "citations"})


def profils(auteurs):
    with st.container(key="chercheurs_actifs"):
        st.html(f'<div class="rubrique"><h3>Chercheurs actifs</h3><small>{len(auteurs)} profils</small></div>')
        for i, (identifiant, nombre) in enumerate(auteurs.most_common(4)):
            nom = chercheurs[identifiant]["nom"]
            with st.container(horizontal=True, key=f"profil_rapide_{i}", vertical_alignment="center"):
                st.page_link("pages/Chercheurs.py", label=nom, query_params={"id": identifiant})
                st.html(f'<div class="auteur_compte">{nombre} art. {portrait(nom)}</div>')


with st.container(horizontal=True, vertical_alignment="center", key="bienvenue"):
    salutation = st.container()
    with st.popover("Filtres", icon=":material/tune:", key="filtres_accueil"):
        st.subheader("Filtrer le graphe de démonstration")
        articles = filtres(tables, "accueil")
    if st.button("Reprendre le brouillon" if "brouillon_nouveau" in st.session_state else "Publier un article", type="primary", icon=":material/add:", key="nouveau",
                 disabled=catalogue()[1] != "MongoDB"):
        st.switch_page("pages/Depot.py")

actifs = Counter(a["id"] for p in articles for a in p["auteurs"])
affiliations = {chercheurs[a]["institution_id"] for a in actifs}
pays = {tables["institutions"][i]["pays"] for i in affiliations}
annees = sorted({p["annee"] for p in articles})
with salutation:
    prenom = st.session_state.prenom_local
    titre(f"Bonjour, {prenom}" if prenom else "Bonjour")
    if articles:
        periode = f"{annees[0]} – {annees[-1]}" if len(annees) > 1 else str(annees[0])
        sujet = themes.get(st.session_state.get("accueil_theme"), {}).get("nom", "Toutes les thématiques")
        st.html(f'<div class="contexte">Graphe de démonstration · {periode} &nbsp;·&nbsp; {escape(sujet)} &nbsp;·&nbsp; {len(pays)} pays</div>')
if not articles:
    st.info("Aucune publication. Modifiez les filtres de l’accueil.")
    st.stop()

top = sorted(citations.in_degree([p["id"] for p in articles if p["id"] in citations]),
             key=lambda t: (-t[1], t[0]))
gauche, droite = st.columns([1.84, 1], gap="small")
with gauche:
    a_la_une()
    chiffres(articles, actifs, top, affiliations)
    recents(articles)
    with st.container(horizontal=True, key="raccourcis_accueil", vertical_alignment="center"):
        st.page_link("pages/1_Publications.py", label="Publications en accès libre", icon=":material/library_books:")
        st.page_link("pages/6_Fil.py", label="Voir le fil", icon=":material/dynamic_feed:")
        st.page_link("pages/9_Lecture.py", label="Analyser un PDF", icon=":material/picture_as_pdf:")
with droite:
    profils(actifs)
    classement(top)
    with st.container(key="explorer"):
        with st.container(horizontal=True, gap="small", vertical_alignment="center"):
            st.page_link("pages/5_Carte.py", label="Carte mondiale")
            if st.button("Co-auteurs", key="voir_reseau"):
                reseau(articles, actifs)
            st.page_link("pages/7_Exploration.py", label="Graphe 3D")
        if st.button("Poser une question", icon=":material/auto_awesome:", width="stretch", key="ouvrir_chat"):
            discussion(tables)
