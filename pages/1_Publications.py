from html import escape

import streamlit as st

from services.dashboard_ui import donnees, fiche_article, filtres, tableau_articles, titre
from services.actions import favori
from services.lecture import rechercher
from services.exports import telecharger
from services.libre_acces import index_ouvert, avec_mots
from services.publications_ui import fiche_ouverte, catalogue_ouvert, mots_cles

identifiant = st.query_params.get("article")
if identifiant in index_ouvert():
    fiche_ouverte(index_ouvert()[identifiant])
    st.stop()

with st.container(horizontal=True, vertical_alignment="center", key="haut_catalogue"):
    titre("Publications scientifiques")
    st.page_link("pages/6_Fil.py", label="Fil scientifique", icon=":material/dynamic_feed:")
    if st.button("Reprendre le brouillon" if "brouillon_nouveau" in st.session_state else "Publier un article",
                 icon=":material/add:", type="primary"):
        st.switch_page("pages/Depot.py")
if not identifiant:
    if "source" in st.query_params or "q" in st.query_params:
        st.session_state.source_notices = "Démonstration" if "q" in st.query_params or st.query_params.get("source") == "demo" else "Accès libre"
        if "source" in st.query_params:
            del st.query_params["source"]
    choix = st.segmented_control("Collection", ["Accès libre", "Démonstration"], required=True,
                                 default=None if "source_notices" in st.session_state else "Accès libre",
                                 key="source_notices", label_visibility="collapsed")
    if choix == "Accès libre":
        catalogue_ouvert()
        st.stop()

tables, (citations, _, _, _, _) = donnees()
if identifiant:
    st.page_link("pages/1_Publications.py", label="Retour aux résultats", icon=":material/arrow_back:",
                 query_params={"q": st.session_state.get("derniere_recherche", "")})
    fiche_article(identifiant, citations)
    st.stop()
def effacer():
    for k in ["publications_annee", "publications_theme", "revues", "institutions", "chercheurs"]:
        st.session_state[k] = None
    st.session_state.saisie_catalogue = ""
    st.session_state.demo_tags = []
    st.query_params.clear()


with st.container(horizontal=True, vertical_alignment="center", key="origine_catalogue"):
    st.caption("Catalogue de démonstration · Essayez « les articles les plus cités en IA depuis 2022 ».")
    st.page_link("pages/6_Fil.py", label="Consulter le fil des membres", icon=":material/arrow_forward:", icon_position="right")
if "q" in st.query_params:
    st.session_state.saisie_catalogue = st.query_params["q"]
    del st.query_params["q"]
with st.container(horizontal=True, key="recherche"):
    recherche = st.text_input("Recherche", key="saisie_catalogue",
                              placeholder="Titre, auteur, mots-clés ou question…",
                              icon=":material/search:", label_visibility="collapsed")
    articles = filtres(tables, "publications")
    st.button("Effacer", icon=":material/filter_alt_off:", on_click=effacer)
st.session_state.derniere_recherche = recherche
tags, tous = mots_cles((m for p in tables["publications"].values() for m in p["mots_cles"]), "demo")
articles = [p for p in articles if avec_mots(p["mots_cles"], tags, tous)]

with st.expander("Recherche avancée · revues A–Z, institutions et auteurs"):
    def option(label, table):
        items = tables[table]
        return st.selectbox(label, [None, *sorted(items, key=lambda k: items[k]["nom"])],
                            key=table, format_func=lambda k: items[k]["nom"] if k else "Tous les résultats")
    a, b, c = st.columns(3)
    with a:
        revue = option("Revue", "revues")
    with b:
        org = option("Institution", "institutions")
    with c:
        auteur = option("Auteur", "chercheurs")
    if revue:
        st.caption(tables["revues"][revue]["nom"] + " · " + tables["thematiques"][tables["revues"][revue]["thematique_id"]]["nom"])
articles = [p for p in articles if (not revue or p["revue_id"] == revue) and
            any((not auteur or a["id"] == auteur) and
                (not org or tables["chercheurs"][a["id"]]["institution_id"] == org) for a in p["auteurs"])]
articles = rechercher(articles, recherche, tables)
with st.container(horizontal=True, vertical_alignment="center", key="tri_catalogue"):
    mode = st.segmented_control("Affichage", ["Articles", "Tableau"], required=True,
                                default="Articles", label_visibility="collapsed")
    st.caption(f"{len(articles):,} résultat{'s' if len(articles) != 1 else ''}".replace(",", " "))
    tri = st.selectbox("Ordre des résultats", ["Pertinence", "Plus récents", "Plus cités", "Titre A à Z"], width=190,
                       label_visibility="collapsed")
    outils = st.container(width="content")
if tri == "Plus récents":
    articles.sort(key=lambda a: -a["annee"])
elif tri == "Plus cités":
    articles.sort(key=lambda a: -citations.in_degree(a["id"]) if a["id"] in citations else 0)
elif tri == "Titre A à Z":
    articles.sort(key=lambda a: a["titre"].casefold())
lignes = [{"ID": p["id"], "Publication": p["titre"], "Auteurs": ", ".join(a["nom"] for a in p["auteurs"]),
           "Revue": tables["revues"][p["revue_id"]]["nom"], "Année": p["annee"],
           "Citations": citations.in_degree(p["id"]) if p["id"] in citations else 0} for p in articles]
with outils:
    telecharger(lignes, "Catalogue des publications", "publications")
if mode == "Tableau" or not lignes:
    tableau_articles(articles, citations)
    st.stop()

taille = 8
nb_pages = (len(lignes) + taille - 1) // taille
selection = tuple(p["ID"] for p in lignes)
if st.session_state.get("resultats_catalogue") != selection or "page_resultat" not in st.session_state:
    st.session_state.resultats_catalogue = selection
    st.session_state.page_resultat = 1


def tourner(pas):
    st.session_state.page_resultat += pas


if nb_pages > 1:
    with st.container(horizontal=True, vertical_alignment="center", key="outils_pagination"):
        page = max(1, min(nb_pages, st.session_state.page_resultat))
        st.session_state.page_resultat = page
        st.button("Précédente", icon=":material/arrow_back:", on_click=tourner, args=(-1,), disabled=page <= 1)
        st.selectbox("Page", range(1, nb_pages+1), format_func=lambda n: f"Page {n} sur {nb_pages}",
                     key="page_resultat", label_visibility="collapsed", required=True, width=174)
        st.button("Suivante", icon=":material/arrow_forward:", icon_position="right",
                  on_click=tourner, args=(1,), disabled=page >= nb_pages)
debut = (st.session_state.get("page_resultat", 1) - 1) * taille
for r in lignes[debut:debut + taille]:
    ident = r["ID"]
    article = tables["publications"][ident]
    with st.container(key="carte_notice_" + ident, border=True):
        st.html(f'<div class="notice-source"><b>{r["Année"]}</b> {escape(r["Revue"])}</div>')
        st.page_link("pages/1_Publications.py", label=r["Publication"], query_params={"article": ident},
                     width="stretch", icon=":material/arrow_outward:", icon_position="right")
        st.html(f'<div class="notice-auteurs">{escape(r["Auteurs"])}</div>')
        st.html(f'<div class="notice-resume">{escape(article["resume"])}</div>')
        st.html('<div class="keywords">' + ''.join(f"<span>{escape(m)}</span>" for m in article["mots_cles"]) + '</div>')
        with st.container(horizontal=True, vertical_alignment="center"):
            favori(ident, "catalogue_" + ident)
            st.caption(f'Citations · {r["Citations"]}　 Références · {len(article["references"])}　 {ident}')
