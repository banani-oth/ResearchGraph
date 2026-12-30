import streamlit as st

from algorithms.recommendation import recommander
from services.dashboard_ui import choisir_chercheur, donnees, titre


tables, (_, graphe, _, _, _) = donnees()
titre("Recommandations")
st.caption("Choisissez un chercheur pour trouver des partenaires qui partagent ses thématiques et n’ont encore rien publié avec lui dans ce catalogue.")
auteur = choisir_chercheur(graphe, "recommandations")
themes = sorted(graphe.nodes[auteur]["themes"])
st.caption("Thématiques du chercheur · " + (", ".join(themes) or "Aucune"))
resultats = recommander(graphe, auteur)
st.subheader("Collaborations possibles")
st.caption("Le score de Jaccard divise le nombre de thèmes communs par le nombre de thèmes distincts des deux profils.")
if not resultats:
    st.info("Aucun nouveau partenaire avec une thématique commune. Essayez un autre chercheur.")
for candidat in resultats:
    identifiant = candidat["id"]
    profil = tables["chercheurs"][identifiant]
    institution = tables["institutions"][profil["institution_id"]]["nom"]
    with st.container(border=True, key=f"carte_reco_{identifiant}"):
        nom, score = st.columns([1.5, 1], vertical_alignment="center")
        with nom:
            st.page_link("pages/Chercheurs.py", label=candidat["nom"], query_params={"id": identifiant},
                         icon=":material/person:")
            st.caption(f"{identifiant} · {institution}")
        with score:
            st.progress(candidat["jaccard"], text=f"Similarité · {candidat['jaccard']:.1%}")
        st.text(f"En commun ({len(candidat['themes_communs'])}/{candidat['total_themes']}) · "
                + ", ".join(candidat["themes_communs"]))
