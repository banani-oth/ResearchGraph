import networkx as nx
import streamlit as st
from services.actions import abonnement

from services.dashboard_ui import choisir_chercheur, donnees, indicateurs, tableau_articles, titre, tracer


from html import escape
from services.communaute import avatar, par_auteur, personne, liste_publications, lien_auteur
from services.dashboard_ui import normaliser

titre("Chercheurs")
auteurs = par_auteur()
nom = st.query_params.get("auteur")
if nom in auteurs:
    st.page_link("pages/Chercheurs.py",label="Tous les auteurs",icon=":material/arrow_back:")
    articles = auteurs[nom]
    with st.container(key="reseau_bio"):
        st.html(f'<div class="rg-bio">{avatar(nom)}<div><h2>{escape(nom)}</h2>Profil bibliographique · {len(articles)} publication(s) dans ResearchGraph</div></div>')
        st.caption("Ce profil provient des signatures des articles en libre accès. Il ne représente pas un compte vérifié.")
        abonnement(personne(nom),"suivre_profil")
        st.write(" · ".join(sorted({m for p in articles for m in p["mots_cles"]})))
    col, droite = st.columns([2,1])
    with col:
        st.subheader("Publications")
        liste_publications(articles, "profil")
    with droite, st.container(key="reseau_co"):
        st.subheader("Co-auteurs")
        autres = sorted({a for p in articles for a in p["auteurs"] if a!=nom})
        if not autres:
            st.caption("Aucun co-auteur dans cette sélection.")
        for i,a in enumerate(autres):
            lien_auteur(a,"co_"+str(i))
    st.stop()
mode = st.segmented_control("Annuaire",["Auteurs","Membres","Démonstration"],required=True,
                            default="Démonstration" if "id" in st.query_params else "Auteurs",label_visibility="collapsed")
if mode=="Membres":
    st.session_state.espace_cible = "Membres"
    st.switch_page("pages/8_Espace.py")
if mode=="Auteurs":
    recherche = normaliser(st.text_input("Rechercher un auteur ou un sujet",icon=":material/search:",placeholder="Nom, domaine ou mot-clé…"))
    resultat = [a for a in auteurs if recherche in normaliser(a+" "+" ".join(m for p in auteurs[a] for m in p["mots_cles"]))]
    st.caption(f"{len(resultat)} auteurs du catalogue en accès libre. Sélectionnez un nom pour consulter ses travaux.")
    limite = st.session_state.get("limite_auteurs",12)
    for i,nom in enumerate(resultat[:limite]):
        with st.container(key="reseau_fiche_"+str(i)):
            lien_auteur(nom, "fiche_"+str(i))
            st.caption(" · ".join(auteurs[nom][0]["mots_cles"]))
    if len(resultat)>limite and st.button("Plus d’auteurs"):
        st.session_state.limite_auteurs=limite+12
        st.rerun()
    st.stop()

tables, (citations, collaborations, groupes, _, _) = donnees()
auteur = choisir_chercheur(collaborations, "profil")
profil = tables["chercheurs"][auteur]
institution = tables["institutions"][profil["institution_id"]]
domaine = tables["thematiques"][profil["thematique_id"]]["nom"]
articles = [p for p in tables["publications"].values() if any(a["id"] == auteur for a in p["auteurs"])]
articles.sort(key=lambda p: (-p["annee"], p["id"]))
with st.container(horizontal=True, vertical_alignment="center", key="carte_annuaire"):
    with st.container():
        st.subheader(profil["nom"])
        st.caption(f"{institution['nom']} · {institution['pays']} · {domaine}")
    abonnement(auteur, "abonnement_" + auteur)
    st.page_link("pages/1_Publications.py", label="Voir ses articles", icon=":material/menu_book:",
                 query_params={"q": auteur})
voisins = collaborations[auteur]
indicateurs(
    ("article", "Publications", len(articles)),
    ("group", "Co-auteurs", len(voisins)),
    ("format_quote", "Citations reçues", sum(citations.in_degree(p["id"]) for p in articles)),
    ("category", "Thématiques", len(collaborations.nodes[auteur]["themes"])),
)
gauche, droite = st.columns([1.5, 1], gap="medium")
with gauche, st.container(border=True, key="carte_personnelle"):
    st.subheader("Réseau personnel")
    tracer(nx.ego_graph(collaborations, auteur), groupes, 280, focus=auteur)
with droite, st.container(border=True, key="carte_coauteurs"):
    st.subheader("Co-auteurs")
    lignes = [{"Nom": collaborations.nodes[b]["nom"], "Articles communs": infos["weight"]}
              for b, infos in voisins.items()]
    if lignes:
        st.dataframe(sorted(lignes, key=lambda v: -v["Articles communs"]), hide_index=True, height=250)
    else:
        st.caption("Aucun co-auteur dans le corpus.")
    st.page_link("pages/4_Recommandations.py", label="Voir les recommandations",
                 icon=":material/auto_awesome:", query_params={"id": auteur})
st.subheader("Publications du chercheur")
tableau_articles(articles, citations)
