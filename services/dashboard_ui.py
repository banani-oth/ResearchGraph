"""Éléments communs du tableau de bord Streamlit."""

from html import escape
from pathlib import Path
import unicodedata

import streamlit as st

from services.data_service import analyser, catalogue


ASSETS = Path(__file__).resolve().parents[1] / "assets"
network = st.components.v2.component(
    "collaboration_network",
    html="""
    <div class="network">
      <canvas aria-label="Réseau des co-auteurs. Sélectionnez un point pour isoler ses collaborations."></canvas>
      <button class="expand" title="Plein écran" aria-label="Plein écran">⛶</button>
      <div class="controls">
          <button class="plus" aria-label="Zoom avant" title="Zoom avant">+</button>
          <button class="minus" aria-label="Zoom arrière" title="Zoom arrière">−</button>
          <button class="reset" aria-label="Recentrer" title="Recentrer">↺</button>
      </div>
      <div class="info" hidden></div>
    </div>""",
    css="""
    .network { position:relative; height:310px; background:white; overflow:hidden; }
    .network:fullscreen { height:100vh !important; }
    canvas { display:block; width:100%; height:100%; touch-action:none; cursor:grab; }
    button { background:white; border:1px solid #dbe3ed; color:#152a45; border-radius:7px;
             font:20px Arial; width:32px; height:32px; cursor:pointer; padding:0; }
    button:hover { color:#252827; background:#e4ff67; }
    .controls { position:absolute; left:0; top:10px; display:grid; gap:5px; }
    .expand { position:absolute; right:0; top:10px; }
    .info { position:absolute; bottom:4px; left:50%; transform:translateX(-50%);
            background:#11243d; padding:7px 12px; border-radius:7px; color:white;
            font:13px "Segoe UI", sans-serif; white-space:nowrap; pointer-events:none; }
    """,
    js=(ASSETS / "network.js").read_text(encoding="utf-8"),
)


def tracer(graphe, groupes, hauteur=310, focus=None):
    if not graphe:
        st.info("Aucun chercheur pour cette sélection.")
        return
    groupes_par_id = {a: g["communaute"] for g in groupes for a in g["membres"]}
    nodes = [
        {"id": a, "name": graphe.nodes[a]["nom"], "group": groupes_par_id.get(a, 0),
         "weight": poids}
        for a, poids in graphe.degree(weight="weight")
    ]
    edges = list(graphe.edges(data="weight"))
    network(data={"nodes": nodes, "edges": edges, "focus": focus, "height": hauteur}, height=hauteur)
    st.caption("Chaque lien représente une co-publication. Cliquez sur un chercheur pour isoler ses liens.")


def donnees():
    tables, _ = catalogue()
    return tables, analyser(st.session_state.aura)


def titre(texte):
    sections = {
        "Fil scientifique": "Communauté", "Publier un article": "Espace auteur",
        "Modifier mon article": "Espace auteur", "Publications scientifiques": "Catalogue",
        "Chercheurs": "Annuaire", "Carte mondiale": "Collaborations",
        "Influence des publications": "Analyse des citations", "Communautés": "Réseaux de recherche",
        "Recommandations": "Collaborations possibles", "Explorer la recherche": "Analyse du réseau",
        "Mon espace": "Compte personnel", "Discuter avec un PDF": "Atelier de lecture",
    }
    section = sections.get(texte, "Tableau de bord")
    st.html(f'<div class="surtitle">{section}</div><h1 class="title">{escape(texte)}</h1>')


def indicateurs(*valeurs):
    cartes = []
    for icone, libelle, valeur in valeurs:
        nombre = f"{valeur:,}".replace(",", " ") if isinstance(valeur, int) else str(valeur)
        cartes.append(f"""
        <div class="metric">
            <span class="symbol">{icone}</span>
            <div><span>{escape(libelle)}</span><strong>{escape(nombre)}</strong></div>
        </div>""")
    st.html('<div class="metrics">' + "".join(cartes) + '</div>')


def filtres(tables, page):
    annees = sorted({p["annee"] for p in tables["publications"].values()}, reverse=True)
    themes = tables["thematiques"]
    annee = st.selectbox(
        "Année", [None, *annees], key=page + "_annee", label_visibility="collapsed",
        icon=":material/calendar_month:", placeholder="Toutes les années",
        format_func=lambda a: str(a) if a else f"{annees[-1]} – {annees[0]}",
    )
    theme = st.selectbox(
        "Thématique", [None, *sorted(themes, key=lambda t: themes[t]["nom"])],
        key=page + "_theme", label_visibility="collapsed", placeholder="Toutes les thématiques",
        icon=":material/category:",
        format_func=lambda t: themes[t]["nom"] if t else "Toutes les thématiques",
    )
    return [p for p in tables["publications"].values()
            if (not annee or p["annee"] == annee)
            and (not theme or p["thematique_id"] == theme)]


def normaliser(texte):
    return "".join(c for c in unicodedata.normalize("NFD", texte.casefold())
                   if not unicodedata.combining(c))


def choisir_chercheur(graphe, cle):
    choix = sorted(graphe, key=lambda a: graphe.nodes[a]["nom"])
    if not choix:
        st.info("Aucun chercheur disponible.")
        st.stop()
    identifiant = st.query_params.get("id", "C001")
    if identifiant in choix and st.session_state.get(cle + "_cible") != identifiant:
        st.session_state.pop(cle, None)
        st.session_state[cle + "_cible"] = identifiant
    return st.selectbox("Chercheur", choix, index=choix.index(identifiant) if identifiant in choix else 0,
                        format_func=lambda a: f"{graphe.nodes[a]['nom']} · {a}", key=cle,
                        icon=":material/person_search:", required=True)


def tableau_articles(articles, citations):
    lignes = [{"ID": p["id"], "Publication": p["titre"], "Année": p["annee"],
               "Citations": citations.in_degree(p["id"]) if p["id"] in citations else 0}
              for p in articles]
    if not lignes:
        st.info("Aucune publication trouvée. Essayez un autre filtre.")
        return
    st.caption("Sélectionnez une ligne pour lire la fiche et explorer ses références.")
    selection = st.dataframe(lignes, hide_index=True, on_select="rerun",
                             selection_mode="single-row", height=min(392, 38 + 35 * len(lignes)),
                             column_config={"Publication": st.column_config.TextColumn(width="large"),
                                            "Année": st.column_config.NumberColumn(format="%d")})
    if selection.selection.rows and selection.selection.rows[0] < len(lignes):
        identifiant = lignes[selection.selection.rows[0]]["ID"]
        fiche_article(identifiant, citations)


def fiche_article(identifiant, citations):
    from services.actions import citer, favori, reaction
    from services.lecture import bref, similaires
    tables, _ = catalogue()
    article = tables["publications"].get(identifiant)
    if not article:
        st.info("Cette publication ne figure pas dans le catalogue local.")
        return
    with st.container(border=True, key="carte_article"):
        revue = tables["revues"][article["revue_id"]]["nom"]
        st.caption(f"Catalogue de démonstration · {identifiant} · {article['annee']} · {revue}")
        st.caption("Cette notice fictive sert à l’analyse du graphe. Elle ne correspond pas à un article publié.")
        if identifiant == "P0046":
            st.page_link("pages/1_Publications.py", label="Lire une étude réelle sur la robustesse en imagerie médicale · PLOS Digital Health",
                         query_params={"article": "OA-pdig.0001797"}, icon=":material/menu_book:")
        else:
            st.page_link("pages/1_Publications.py", label="Parcourir les articles réels en texte intégral",
                         query_params={"source": "libre"}, icon=":material/menu_book:")
        st.html(f'<div class="paper-title">{escape(article["titre"])}</div>')
        entrants = sorted(citations.predecessors(identifiant)) if identifiant in citations else []
        sujet = tables["thematiques"][article["thematique_id"]]["nom"]
        st.html(f'<div class="byline">{escape(sujet)} · {len(entrants)} citations · {len(article["references"])} références</div>')
        with st.container(horizontal=True, vertical_alignment="center"):
            favori(identifiant, "fiche_" + identifiant)
            reaction(identifiant, "fiche_" + identifiant)
        st.subheader("Auteurs et affiliations")
        for a in article["auteurs"]:
            c = tables["chercheurs"][a["id"]]
            org = tables["institutions"][c["institution_id"]]
            st.page_link("pages/Chercheurs.py", label=f"{a['nom']} · {org['nom']} ({org['pays']})",
                         icon=":material/person:", query_params={"id": a["id"]})
        st.subheader("Résumé")
        st.html(f'<p class="abstract">{escape(article["resume"])}</p>')
        st.html('<div class="keywords">' + ''.join(f"<span>{escape(m)}</span>" for m in article["mots_cles"]) + '</div>')
        with st.expander("Résumé automatique"):
            langue = st.radio("Langue", ["Français", "Darija"], key="bref_" + identifiant, horizontal=True)
            st.text(bref(article, langue == "Darija"))
        citer(identifiant, article["titre"], [a["nom"] for a in article["auteurs"]], article["annee"], revue)
        for libelle, ids in [("Références", article["references"]), ("Cité par", entrants)]:
            with st.expander(f"{libelle} ({len(ids)})"):
                if not ids:
                    st.caption("Aucun article dans ce corpus.")
                for ref in ids:
                    st.page_link("pages/1_Publications.py", label=f"{ref} · " + tables["publications"].get(ref, {}).get("titre", "Hors catalogue"),
                                 query_params={"article": ref})
        st.subheader("Articles similaires")
        for _, p, raisons in similaires(article, tables["publications"].values(), 4):
            st.page_link("pages/1_Publications.py", label=p["id"] + " · " + p["titre"],
                         query_params={"article": p["id"]})
            st.caption(raisons)
