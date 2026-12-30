import plotly.express as px
import streamlit as st

from services.dashboard_ui import donnees, fiche_article, titre


_, (citations, _, _, _, classement) = donnees()
titre("Influence des publications")
st.caption("Comparez le nombre de citations à l’influence des articles qui citent chaque publication. Survolez une barre pour retrouver le titre.")
with st.container(border=True, key="carte_influence"):
    tri = st.radio("Classement", ["PageRank", "Citations reçues"], horizontal=True,
                   index=int(st.query_params.get("tri") == "citations"), label_visibility="collapsed")
    colonne = "pagerank" if tri == "PageRank" else "citations"
    tableau = classement.sort_values(["rang_" + colonne, "id"], ignore_index=True)
    st.subheader("Les 10 premières publications")
    fig = px.bar(tableau.head(10), x=colonne, y="id", orientation="h", text=colonne,
                 custom_data=["titre", "citations", "rang_pagerank"], color_discrete_sequence=["#3b4241"])
    fig.update_traces(texttemplate="%{text:.5f}" if colonne == "pagerank" else "%{text}",
                      marker_color=["#df9854"] + ["#156258"] * 9,
                      textposition="outside", cliponaxis=False,
                      hovertemplate="%{customdata[0]}<br>%{customdata[1]} citations · Rang PageRank %{customdata[2]}<extra></extra>")
    fig.update_layout(height=345, margin=dict(l=60, r=75, t=5, b=5), plot_bgcolor="white",
                      xaxis=dict(visible=False), yaxis=dict(title=None, autorange="reversed",
                                                           showticklabels=True, tickmode="linear", dtick=1),
                      bargap=.36, font=dict(color="#222625", family="DM, sans-serif"))
    st.plotly_chart(fig, config={"displayModeBar": False}, theme=None)
st.subheader("Comparaison des classements")
st.caption("Un gain positif indique une remontée avec PageRank. Sélectionnez une ligne pour voir l’article.")
lignes = tableau[["id", "titre", "citations", "rang_citations", "pagerank", "rang_pagerank", "gain"]].copy()
lignes.columns = ["ID", "Titre", "Citations", "Rang citations", "PageRank", "Rang PageRank", "Gain"]
choix = st.dataframe(lignes, hide_index=True, on_select="rerun", selection_mode="single-row",
                     column_config={"PageRank": st.column_config.NumberColumn(format="%.6f")})
if choix.selection.rows:
    fiche_article(lignes.iloc[choix.selection.rows[0]]["ID"], citations)
