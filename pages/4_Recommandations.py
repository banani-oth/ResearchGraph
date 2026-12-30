from html import escape

import plotly.graph_objects as go
import streamlit as st

from algorithms.recommendation import recommander
from services.dashboard_ui import choisir_chercheur, donnees, indicateurs, titre
from services.exports import telecharger
from services.interface import portrait


tables, (citations, graphe, _, _, _) = donnees()
titre("Recommandations")
st.caption("Trouvez vos prochains partenaires de recherche grâce à la similarité thématique (Jaccard), au réseau de co-auteurs et à la complémentarité géographique.")

# Compteur de publications & citations par chercheur
nb_pubs = {}
nb_cits = {}
for p in tables["publications"].values():
    c = citations.in_degree(p["id"]) if p["id"] in citations else 0
    for a in p["auteurs"]:
        nb_pubs[a["id"]] = nb_pubs.get(a["id"], 0) + 1
        nb_cits[a["id"]] = nb_cits.get(a["id"], 0) + c

auteur = choisir_chercheur(graphe, "recommandations")
profil_src = tables["chercheurs"][auteur]
inst_src = tables["institutions"][profil_src["institution_id"]]
themes_src = set(graphe.nodes[auteur]["themes"])
voisins_src = set(graphe.neighbors(auteur))

# Fiche du chercheur sélectionné
with st.container(border=True, key="carte_reco_source"):
    with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
        st.html(
            f'<div style="display:flex;align-items:center;gap:14px;min-width:0;flex:1">'
            f'{portrait(profil_src["nom"])}'
            f'<div style="min-width:0"><h3 style="margin:0">{escape(profil_src["nom"])}</h3>'
            f'<div style="font-size:13px;color:#506567;line-height:1.4;overflow-wrap:anywhere">{escape(inst_src["nom"])} · {escape(inst_src["pays"])} · {auteur}</div></div></div>',
            width="stretch",
        )
        st.page_link("pages/Chercheurs.py", label="Voir son profil", icon=":material/person:",
                     query_params={"id": auteur})
    st.html('<div class="keywords" style="margin-top:6px">'
            + "".join(f'<span>{escape(t)}</span>' for t in sorted(themes_src))
            + '</div>')
    st.caption(f'{nb_pubs.get(auteur, 0)} publications · {len(voisins_src)} co-auteurs actuels · {nb_cits.get(auteur, 0)} citations reçues')

# Barre de filtres intelligents
with st.container(horizontal=True, vertical_alignment="bottom", key="filtres_reco"):
    critere = st.selectbox(
        "Classement",
        ["Score combiné (Thèmes + Réseau)", "Similarité thématique (Jaccard)", "Co-auteurs en commun"],
        width=280,
    )
    geo = st.selectbox("Portée géographique", ["Tous les pays", "Même pays", "International"], width=190)
    seuil = st.slider("Seuil minimal", 0, 100, 0, step=10, format="%d %%")
    limite = st.selectbox("Afficher", [6, 12, 20], index=0, format_func=lambda n: f"Top {n}", width=120)

# Enrichissement des candidats avec co-auteurs en commun & score combiné
bruts = recommander(graphe, auteur, limite=max(1, graphe.number_of_nodes()))
enrichis = []
for c in bruts:
    cid = c["id"]
    prof_c = tables["chercheurs"][cid]
    inst_c = tables["institutions"][prof_c["institution_id"]]
    pays_c = inst_c["pays"]
    if geo == "Même pays" and pays_c != inst_src["pays"]:
        continue
    if geo == "International" and pays_c == inst_src["pays"]:
        continue
    communs_voisins = sorted(voisins_src & set(graphe.neighbors(cid)))
    score_reseau = len(communs_voisins) / max(1, len(voisins_src | set(graphe.neighbors(cid))))
    score_combine = round((0.60 * c["jaccard"] + 0.40 * min(1.0, score_reseau * 3.0)) * 100, 1)
    if critere.startswith("Similarité"):
        score_affiche = round(c["jaccard"] * 100, 1)
    elif critere.startswith("Co-auteurs"):
        score_affiche = round(min(1.0, len(communs_voisins) / max(1, len(voisins_src) or 1)) * 100, 1)
    else:
        score_affiche = score_combine
    if score_affiche < seuil:
        continue
    themes_c = set(graphe.nodes[cid]["themes"])
    enrichis.append({
        **c,
        "institution": inst_c["nom"],
        "ville": inst_c.get("ville", ""),
        "pays": pays_c,
        "pubs": nb_pubs.get(cid, 0),
        "cits": nb_cits.get(cid, 0),
        "relais": communs_voisins,
        "nouveaux_themes": sorted(themes_c - themes_src),
        "score_combine": score_combine,
        "score_affiche": score_affiche,
    })

if critere.startswith("Similarité"):
    enrichis.sort(key=lambda x: (-x["jaccard"], -len(x["relais"]), -x["cits"], x["id"]))
elif critere.startswith("Co-auteurs"):
    enrichis.sort(key=lambda x: (-len(x["relais"]), -x["jaccard"], -x["cits"], x["id"]))
else:
    enrichis.sort(key=lambda x: (-x["score_combine"], -x["jaccard"], -x["cits"], x["id"]))

selection = enrichis[:limite]

# KPIs de synthèse
indicateurs(
    ("group_add", "Partenaires trouvés", len(enrichis)),
    ("percent", "Score moyen", f"{(sum(x['score_affiche'] for x in selection)/len(selection)):.0f}%" if selection else "0%"),
    ("hub", "Co-auteurs relais max", max((len(x["relais"]) for x in selection), default=0)),
    ("public", "Pays représentés", len({x["pays"] for x in selection})),
)

if not selection:
    st.info("Aucun partenaire ne correspond à ces filtres. Essayez de réduire le seuil ou d’élargir la portée géographique.")
    st.stop()

# Graphique comparatif + Export
with st.container(horizontal=True, vertical_alignment="center"):
    st.subheader(f"Top {len(selection)} collaborations recommandées")
    lignes_export = [
        {
            "Rang": i,
            "ID": x["id"],
            "Nom": x["nom"],
            "Institution": x["institution"],
            "Pays": x["pays"],
            "Score (%)": x["score_affiche"],
            "Jaccard (%)": round(x["jaccard"] * 100, 1),
            "Co-auteurs en commun": len(x["relais"]),
            "Thèmes communs": ", ".join(x["themes_communs"]),
            "Publications": x["pubs"],
            "Citations": x["cits"],
        }
        for i, x in enumerate(selection, 1)
    ]
    telecharger(lignes_export, f"Recommandations · {profil_src['nom']}", "recommandations")

with st.expander("Comparer les scores en graphique", expanded=True):
    noms_chart = [x["nom"] for x in reversed(selection[:10])]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=noms_chart,
        x=[round(x["jaccard"] * 100, 1) for x in reversed(selection[:10])],
        name="Jaccard thématique (%)",
        orientation="h",
        marker_color="#106356",
    ))
    fig.add_trace(go.Bar(
        y=noms_chart,
        x=[len(x["relais"]) * 15 for x in reversed(selection[:10])],
        name="Poids réseau (co-auteurs relais)",
        orientation="h",
        marker_color="#53b3a2",
    ))
    fig.update_layout(
        barmode="stack",
        height=max(240, 32 * len(noms_chart) + 70),
        margin=dict(l=10, r=15, t=20, b=30),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        xaxis_title="Contribution au score",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, width="stretch")

# Grille de cartes riches (2 colonnes)
for debut in range(0, len(selection), 2):
    cols = st.columns(2, gap="medium")
    for col, (rang, c) in zip(cols, enumerate(selection[debut:debut + 2], debut + 1)):
        cid = c["id"]
        with col, st.container(border=True, key=f"carte_reco_{cid}"):
            with st.container(horizontal=True, vertical_alignment="center", gap="small"):
                st.html(
                    f'<div style="display:flex;align-items:center;gap:10px;min-width:0">'
                    f'<span style="font-weight:700;font-size:13px;padding:3px 8px;border-radius:99px;background:#e2f3eb;color:#106356">#{rang}</span>'
                    f'{portrait(c["nom"])}'
                    f'<div style="min-width:0"><div style="font-weight:650;font-size:16px">{escape(c["nom"])}</div>'
                    f'<small style="color:#506567">{escape(c["institution"])} · {escape(c["pays"])}</small></div></div>'
                )
                st.html(
                    f'<div style="margin-left:auto;text-align:right;white-space:nowrap">'
                    f'<b style="font-size:18px;color:#106356">{c["score_affiche"]:.0f}%</b><br>'
                    f'<small style="color:#506567">match</small></div>',
                    width="content",
                )
            st.progress(max(0.0, min(1.0, c["score_affiche"] / 100)))
            st.caption(f'{c["pubs"]} publications · {c["cits"]} citations · Jaccard {c["jaccard"]:.0%} ({len(c["themes_communs"])}/{c["total_themes"]} thèmes)')
            chips_communs = "".join(
                f'<span style="background:#d8f3ea;color:#085947">{escape(t)}</span>'
                for t in c["themes_communs"]
            )
            chips_nouveaux = "".join(
                f'<span style="background:#e7f0fb;color:#1c4d8c">+ {escape(t)}</span>'
                for t in c["nouveaux_themes"][:3]
            )
            st.html(f'<div class="keywords" style="margin:4px 0">{chips_communs}{chips_nouveaux}</div>')
            if c["relais"]:
                noms_relais = ", ".join(graphe.nodes[r]["nom"] for r in c["relais"][:3])
                suite = f" +{len(c['relais']) - 3}" if len(c["relais"]) > 3 else ""
                st.caption(f"Pont réseau ({len(c['relais'])}) · {noms_relais}{suite}")
            else:
                st.caption("Nouvelle connexion inter-groupes (aucun co-auteur relais).")
            with st.container(horizontal=True, vertical_alignment="center"):
                st.page_link("pages/Chercheurs.py", label="Voir le profil", icon=":material/person:",
                             query_params={"id": cid})
                st.page_link("pages/7_Exploration.py", label="Explorer le lien", icon=":material/hub:")
