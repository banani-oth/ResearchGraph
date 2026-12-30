import streamlit as st
from pymongo.errors import PyMongoError
from config.mongodb import db

st.set_page_config(page_title="ResearchGraph", page_icon=":material/hub:", layout="wide")

from services.data_service import catalogue, lecture_aura
from services.connexion import formulaire
from services.interface import appliquer_style, navigation
from services.theme import normaliser_theme

accueil = st.Page("pages/Actualites.py", title="Accueil", default=True)
dashboard = st.Page("pages/0_Accueil.py", title="Tableau de bord", url_path="statistiques")
questions = st.Page("pages/Questions.py", title="Questions", url_path="questions")
fil = st.Page("pages/6_Fil.py", title="Mes articles", url_path="fil")
publications = st.Page("pages/1_Publications.py", title="Publications", url_path="publications")
chercheurs = st.Page("pages/Chercheurs.py", title="Chercheurs", url_path="chercheurs")
carte = st.Page("pages/5_Carte.py", title="Carte mondiale", url_path="carte")
influence = st.Page("pages/2_Influence.py", title="Influence", url_path="influence")
communautes = st.Page("pages/3_Communautes.py", title="Communautés", url_path="communautes")
recommandations = st.Page("pages/4_Recommandations.py", title="Recommandations",
                          url_path="recommandations")
exploration = st.Page("pages/7_Exploration.py", title="Explorer le réseau", url_path="exploration")
espace = st.Page("pages/8_Espace.py", title="Mon espace", url_path="espace")
parametres = st.Page("pages/Parametres.py", title="Paramètres", url_path="parametres")
lecture_pdf = st.Page("pages/9_Lecture.py", title="Discuter avec un PDF", url_path="lecture-pdf")
depot = st.Page("pages/Depot.py", title="Publier un article", url_path="depot")
principales = [accueil, publications, chercheurs, questions]
analyses = [dashboard, exploration, carte, influence, communautes, recommandations]
page = st.navigation(principales + analyses + [fil, espace, parametres, lecture_pdf, depot], position="hidden")
if not st.session_state.get("compte_actif"):
    appliquer_style()
    formulaire()
    st.stop()

try:
    from services.roles import normaliser_role
    compte = db.utilisateurs.find_one({"_id": st.session_state.compte_actif["id"]},
                                      {"suivis": 1, "favoris": 1, "sombre": 1, "theme_config": 1,
                                       "vu_le": 1, "role": 1})
    if not compte:
        st.session_state.clear()
        st.rerun()
    st.session_state.compte_actif["role"] = normaliser_role(compte.get("role"))
    st.session_state.suivis = compte.get("suivis", [])
    st.session_state.favoris_fil = set(compte.get("favoris", []))
    sombre_db = bool(compte.get("sombre", False))
    if not st.session_state.get("theme_non_enregistre"):
        if "theme_config" in compte and isinstance(compte.get("theme_config"), dict):
            theme_charge = normaliser_theme(compte.get("theme_config"), sombre_fallback=sombre_db)
            st.session_state.theme_config = theme_charge
            st.session_state.theme_sombre = theme_charge["mode"] == "sombre"
        else:
            st.session_state.theme_sombre = sombre_db
            st.session_state.theme_config = normaliser_theme(None, sombre_fallback=sombre_db)
    elif "theme_config" in st.session_state:
        st.session_state.theme_sombre = st.session_state.theme_config.get("mode") == "sombre"
    st.session_state.vu_le = compte.get("vu_le")
except PyMongoError:
    appliquer_style()
    st.warning("Connexion à MongoDB interrompue. Vérifiez le service local pour reprendre votre session.")
    if st.button("Réessayer"):
        st.rerun()
    st.stop()
appliquer_style()
tables, source = catalogue()

# Le fil reste indépendant de la connexion distante, y compris pendant la rédaction.
lecture = None if page.url_path in (fil.url_path, depot.url_path) else lecture_aura()
st.session_state.aura = False
if lecture and lecture.done() and not lecture.exception():
    graphe_articles, graphe_auteurs = lecture.result()
    st.session_state.aura = (set(graphe_articles) == set(tables["publications"])
                             and set(graphe_auteurs) == set(tables["chercheurs"]))


@st.fragment(run_every=3 if lecture and not lecture.done() else None)
def statut():
    st.caption(f"Catalogue · {source}")
    if lecture is None:
        return
    if not lecture.done():
        st.caption("Connexion à Neo4j… · Analyse locale")
    elif lecture.exception():
        st.caption("Neo4j indisponible · Analyse locale")
    elif st.session_state.aura:
        st.caption("Neo4j connecté")
    elif set(lecture.result()[0]) != set(tables["publications"]) or set(lecture.result()[1]) != set(tables["chercheurs"]):
        st.caption("Neo4j à synchroniser · Analyse locale")
    else:
        # Éviter de fermer un dialogue lorsque le chargement en arrière-plan termine.
        st.caption("Neo4j prêt · Sélectionnez une page pour utiliser le graphe.")


navigation(page, principales, analyses, tables, statut)
if not tables["publications"] and page.url_path != fil.url_path:
    st.warning("Le catalogue est vide. Lancez l’import MongoDB pour afficher le tableau de bord.")
    st.stop()
try:
    page.run()
except PyMongoError:
    st.error("MongoDB est indisponible. Vérifiez votre connexion avant de réessayer.")
