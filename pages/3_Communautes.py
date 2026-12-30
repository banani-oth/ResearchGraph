import streamlit as st

from services.dashboard_ui import donnees, indicateurs, titre, tracer


_, (_, collaborations, groupes, modularite, _) = donnees()
titre("Communautés")
indicateurs(
    ("hub", "Communautés", len(groupes)),
    ("group", "Chercheurs", len(collaborations)),
    ("handshake", "Binômes", collaborations.number_of_edges()),
    ("scatter_plot", "Modularité", f"{modularite:.4f}".replace(".", ",") if modularite is not None else "—"),
)
st.write("Louvain regroupe les chercheurs selon leurs co-publications. Le poids d’un lien correspond au nombre d’articles communs.")
options = {"Toutes les communautés": list(collaborations)}
for groupe in groupes:
    theme = ", ".join(groupe["themes_dominants"]) or "Sans thématique"
    options[f"Groupe {groupe['communaute']} · {theme}"] = groupe["membres"]
selection = st.selectbox("Communauté", list(options), label_visibility="collapsed", required=True)
membres = options[selection]
with st.container(border=True, key="carte_communautes"):
    st.subheader(f"Réseau du groupe · {len(membres)} chercheurs")
    tracer(collaborations.subgraph(membres), groupes, 400)

st.subheader("Membres et thématiques")
lignes = [{"Groupe": g["communaute"], "ID": a, "Chercheur": collaborations.nodes[a]["nom"],
           "Co-auteurs": collaborations.degree(a),
           "Thématiques": ", ".join(sorted(collaborations.nodes[a]["themes"]))}
          for g in groupes for a in g["membres"] if a in membres]
st.caption("Sélectionnez une ligne pour ouvrir le profil et consulter les articles du chercheur.")
choix = st.dataframe(lignes, hide_index=True, selection_mode="single-row", on_select="rerun")
if choix.selection.rows and choix.selection.rows[0] < len(lignes):
    personne = lignes[choix.selection.rows[0]]
    st.page_link("pages/Chercheurs.py", label="Voir le profil de " + personne["Chercheur"],
                 icon=":material/person:", query_params={"id": personne["ID"]})
