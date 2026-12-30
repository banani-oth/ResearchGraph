import streamlit as st

from services.carte import afficher_carte
from services.dashboard_ui import donnees, filtres, indicateurs, tableau_articles, titre
from services.geographie import bilan_geographique


tables, (citations, *_) = donnees()
with st.container(horizontal=True, vertical_alignment="center", key="entete"):
    titre("Carte mondiale")
    articles = filtres(tables, "monde")
if not articles:
    st.info("Aucune publication pour cette année et cette thématique.")
    st.stop()

pays, paires, internationaux, incomplets = bilan_geographique(articles, tables)
indicateurs(
    ("public", "Pays représentés", len(pays)),
    ("group", "Chercheurs actifs", sum(v["chercheurs"] for v in pays.values())),
    ("article", "Publications", len(articles)),
    ("handshake", "Articles internationaux", internationaux),
)
if incomplets:
    st.warning(f"{incomplets} article(s) avec une affiliation inconnue. Seuls les pays identifiés sont comptés.")
if not pays:
    st.stop()

with st.container(border=True, key="carte_monde"):
    st.subheader("Réseau de collaborations")
    villes, liaisons, _, _ = bilan_geographique(articles, tables, niveau="ville")
    st.caption("Sélectionnez un pays ou une ville sur la carte. Retrouvez les articles de chaque partenariat dans « Publications communes » en bas de page.")
    afficher_carte(pays, paires, villes, liaisons)
    st.caption("La taille des points indique le nombre de publications et l’épaisseur des arcs le nombre "
               "d’articles communs. Les repères des villes indiquent leur centre. "
               "En mode Villes, les 12 liens les plus fréquents sont affichés. Cliquez sur une ville pour voir tous ses liens.")

with st.container(border=True, key="carte_classement"):
    st.subheader("Activité par pays")
    st.caption("Le pays est celui de l’institution du chercheur. Un article compte une fois par pays représenté.")
    lignes = [{"Pays": nom, "Publications": valeurs["publications"], "Chercheurs": valeurs["chercheurs"],
               "Pays partenaires": sum(nom in paire for paire in paires)}
              for nom, valeurs in pays.items()]
    st.dataframe(lignes, hide_index=True, column_config={
        cle: st.column_config.ProgressColumn(cle, min_value=0, max_value=max(ligne[cle] for ligne in lignes),
                                              format="%d")
        for cle in ["Publications", "Chercheurs"]
    })

with st.container(border=True, key="carte_paires"):
    st.subheader("Publications communes")
    if not paires:
        st.info("Aucun article international pour cette sélection.")
    else:
        st.caption("Les partenariats sont classés par nombre d’articles communs. "
                   "Un article signé par trois pays apparaît dans trois partenariats.")
        def libelle(p):
            n = len(paires[p])
            return f"{p[0]} – {p[1]} · {n} article{'s' if n > 1 else ''}"

        paire = st.selectbox("Partenariat", list(paires), required=True, format_func=libelle)
        communs = [tables["publications"][i] for i in paires[paire]]
        communs.sort(key=lambda p: (-p["annee"], p["id"]))
        st.caption("Sélectionnez une publication pour consulter son résumé et ses citations.")
        tableau_articles(communs, citations)
