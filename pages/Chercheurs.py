import networkx as nx
import streamlit as st
from services.actions import abonnement

from services.dashboard_ui import choisir_chercheur, donnees, indicateurs, tableau_articles, titre, tracer


from html import escape
from services.communaute import avatar, info_profil_externe, lien_auteur, liste_publications, par_auteur, personne, profils_externes
from services.dashboard_ui import normaliser

titre("Chercheurs")
auteurs = par_auteur()
externes = profils_externes()
nom = st.query_params.get("auteur")
if nom in auteurs:
    st.page_link("pages/Chercheurs.py",label="Tous les auteurs",icon=":material/arrow_back:")
    articles = auteurs[nom]
    fiche_ext = info_profil_externe(nom)
    with st.container(key="reseau_bio"):
        if fiche_ext:
            st.html(
                f'<div class="rg-bio">{avatar(nom)}<div>'
                f'<h2>{escape(nom)}</h2>'
                f'<div><b>{escape(fiche_ext["statut"])}</b></div>'
                f'<div class="rg-meta">{escape(" · ".join(fiche_ext["affiliations"]))} ({escape(fiche_ext["pays"])})</div>'
                f'</div></div>'
            )
            st.caption("Profil importé depuis OpenAlex et relié au profil ResearchGate fourni. Il ne représente pas un compte membre.")
            with st.container(horizontal=True, vertical_alignment="center"):
                abonnement(personne(nom), "suivre_profil")
                if fiche_ext.get("researchgate"):
                    st.link_button("ResearchGate", fiche_ext["researchgate"], icon=":material/open_in_new:")
                if fiche_ext.get("orcid"):
                    st.link_button("ORCID", fiche_ext["orcid"], icon=":material/badge:")
                if fiche_ext.get("openalex_id"):
                    st.link_button("OpenAlex", fiche_ext["openalex_id"], icon=":material/school:")
            indicateurs(
                ("article", "Publications", fiche_ext["works_count"]),
                ("format_quote", "Citations", fiche_ext["cited_by_count"]),
                ("leaderboard", "h-index", fiche_ext["h_index"]),
                ("trending_up", "i10-index", fiche_ext["i10_index"]),
            )
            if fiche_ext.get("topics"):
                st.html('<div class="keywords">' + "".join(f'<span>{escape(t)}</span>' for t in fiche_ext["topics"]) + '</div>')
        else:
            st.html(f'<div class="rg-bio">{avatar(nom)}<div><h2>{escape(nom)}</h2>Profil bibliographique · {len(articles)} publication(s) dans ResearchGraph</div></div>')
            st.caption("Ce profil provient des signatures des articles en libre accès ou importés. Il ne représente pas un compte vérifié.")
            abonnement(personne(nom),"suivre_profil")
            st.write(" · ".join(sorted({m for p in articles for m in p["mots_cles"]})))
    col, droite = st.columns([2,1])
    with col:
        st.subheader(f"Publications ({len(articles)})")
        liste_publications(articles, "profil")
    with droite, st.container(key="reseau_co"):
        st.subheader("Co-auteurs")
        autres = sorted({a for p in articles for a in p["auteurs"] if a!=nom})
        if not autres:
            st.caption("Aucun co-auteur dans cette sélection.")
        for i,a in enumerate(autres):
            lien_auteur(a,"co_"+str(i))
    st.stop()
mode = st.segmented_control("Annuaire",["Réseau (100 chercheurs)","Auteurs","Membres"],required=True,
                            default="Réseau (100 chercheurs)",label_visibility="collapsed")
if mode=="Membres":
    st.session_state.espace_cible = "Membres"
    st.switch_page("pages/8_Espace.py")
if mode=="Auteurs":
    recherche = normaliser(st.text_input("Rechercher un auteur ou un sujet",icon=":material/search:",placeholder="Nom, domaine ou mot-clé…"))
    ordre_auteurs = list(dict.fromkeys([*externes.keys(), *auteurs.keys()]))
    resultat = [a for a in ordre_auteurs if a in auteurs and recherche in normaliser(
        a + " " + " ".join(m for p in auteurs[a] for m in p["mots_cles"])
        + " " + " ".join(externes.get(a, {}).get("affiliations", []))
    )]
    st.caption(f"{len(resultat)} auteurs (accès libre et profils importés). Sélectionnez un nom pour consulter ses travaux.")
    limite = st.session_state.get("limite_auteurs",12)
    for i,nom in enumerate(resultat[:limite]):
        with st.container(key="reseau_fiche_"+str(i)):
            lien_auteur(nom, "fiche_"+str(i))
            if nom in externes:
                ex = externes[nom]
                st.caption(f'Profil ResearchGate / OpenAlex · {ex["works_count"]} pub. · {ex["cited_by_count"]} citations · h-index {ex["h_index"]} · ' + " · ".join(ex["affiliations"][:2]))
            else:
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
        st.caption(f"{institution['nom']} · {institution['ville']}, {institution['pays']} · {domaine}")
        with st.container(horizontal=True, vertical_alignment="center"):
            if profil.get("researchgate"):
                st.link_button("ResearchGate", profil["researchgate"], icon=":material/open_in_new:")
            if profil.get("orcid"):
                st.link_button("ORCID", profil["orcid"], icon=":material/badge:")
            if profil.get("openalex_id"):
                st.link_button("OpenAlex", profil["openalex_id"], icon=":material/school:")
    abonnement(auteur, "abonnement_" + auteur)
    st.page_link("pages/1_Publications.py", label="Voir ses articles", icon=":material/menu_book:",
                 query_params={"q": auteur})
voisins = collaborations[auteur]
indicateurs(
    ("article", "Publications", len(articles)),
    ("group", "Co-auteurs", len(voisins)),
    ("format_quote", "Citations OpenAlex" if profil.get("citations_oa") else "Citations reçues",
     profil.get("citations_oa") or sum(citations.in_degree(p["id"]) for p in articles)),
    ("leaderboard", "h-index" if profil.get("h_index") else "Thématiques",
     profil.get("h_index") or len(collaborations.nodes[auteur]["themes"])),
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
