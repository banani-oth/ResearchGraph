import streamlit as st
from services.dashboard_ui import donnees, normaliser, titre
from services.reseau import chemin, chronologie, classement, graphe_lecture, predire
from services.scene import scene
from services.exports import telecharger

tables, (citations, graphe, *_) = donnees()
publications = list(tables["publications"].values())
titre("Explorer la recherche")
vues = ["Graphe 3D", "Chemin le plus court", "Chronologie", "Comparaison", "Classements", "Prédictions"]
vue = st.segmented_control("Analyse", vues, default=vues[0], required=True,
                           label_visibility="collapsed", key="outil_reseau")
tous_auteurs = sorted(graphe, key=lambda k: graphe.nodes[k]["nom"])
filtre_chercheur = normaliser(st.text_input(
    "Rechercher un chercheur",
    placeholder="Filtrer par nom ou ID (ex. C001, Tarik Ahajjam, Farhaoui)…",
    icon=":material/person_search:",
    key="filtre_chercheur_explo",
    label_visibility="collapsed",
).strip())
mots_filtre = filtre_chercheur.split()
correspondants = [
    k for k in tous_auteurs
    if not mots_filtre or all(m in normaliser(graphe.nodes[k]["nom"] + " " + k) for m in mots_filtre)
]
auteurs = correspondants or tous_auteurs
if filtre_chercheur:
    if correspondants:
        resume_match = ", ".join(f"{graphe.nodes[k]['nom']} ({k})" for k in correspondants[:6])
        if len(correspondants) > 6:
            resume_match += f" +{len(correspondants) - 6}"
        st.caption(f"{len(correspondants)} chercheur(s) trouvé(s) : {resume_match}")
    else:
        st.caption(f"Aucun chercheur trouvé pour « {st.session_state.filtre_chercheur_explo} » — affichage de la liste complète.")


def choisir(label, cle, debut):
    options = auteurs
    if st.session_state.get(cle) not in options:
        st.session_state[cle] = debut if debut in options else options[0]
    return st.selectbox(label, options, format_func=lambda k: graphe.nodes[k]["nom"] + " · " + k,
                        index=None, key=cle, required=True)


@st.cache_data(show_spinner=False, max_entries=2)
def evolution(_tables, _graphe, serie, distant):
    return chronologie(_tables, _graphe)


with st.container(key="carte_exploration", border=True):
    if vue == vues[0]:
        a, b = st.columns([2, 1])
        with a:
            centre = choisir("Centrer sur un chercheur", "centre_3d", "C001")
        with b:
            limite = st.slider("Articles récents du chercheur", 1, 25, 12)
        donnees_scene = graphe_lecture(tables, citations, centre, limite)
        scene(data=donnees_scene, height=482, key="graphe_spatial")
        st.caption("Faites glisser pour tourner, utilisez la molette pour zoomer et cliquez sur un nœud pour isoler ses liens. Les flèches relient les auteurs à leurs articles et les articles à leurs références.")
        with st.expander("Consulter les relations sous forme de liste"):
            noms = {n[0]: n[1] for n in donnees_scene["nodes"]}
            st.dataframe([{"Source": noms[a], "Lien": lien, "Cible": noms[b]}
                          for a, b, lien in donnees_scene["edges"]], hide_index=True)
    elif vue == vues[1]:
        a, b = st.columns(2)
        with a:
            x = choisir("Départ", "debut_chemin", "C001")
        with b:
            y = choisir("Arrivée", "fin_chemin", "C002")
        route, liens = chemin(graphe, x, y, publications)
        if not route:
            st.info("Aucun chemin de co-publication ne relie ces deux chercheurs.")
        else:
            st.subheader(f"{len(liens)} lien(s) de co-publication")
            st.write(" → ".join(graphe.nodes[k]["nom"] for k in route))
            for a, b, communs in liens:
                st.caption(f"{graphe.nodes[a]['nom']} et {graphe.nodes[b]['nom']} · {len(communs)} article(s) en commun")
                if communs:
                    p = communs[0]
                    st.page_link("pages/1_Publications.py", label=p["id"] + " · " + p["titre"],
                                 query_params={"article": p["id"]}, icon=":material/article:")
    elif vue == vues[2]:
        annees_pub = sorted({p["annee"] for p in publications})
        debut_an, fin_an = (annees_pub[0], annees_pub[-1]) if annees_pub else (2016, 2026)
        st.subheader(f"Collaborations cumulées de {debut_an} à {fin_an}")
        if filtre_chercheur and correspondants:
            noeuds_ego = set(correspondants)
            for k in correspondants:
                noeuds_ego.update(graphe.neighbors(k))
            graphe_chrono = graphe.subgraph(noeuds_ego).copy()
            pubs_chrono = [
                {**p, "auteurs": [a for a in p["auteurs"] if a["id"] in noeuds_ego]}
                for p in publications
            ]
            pubs_chrono = [p for p in pubs_chrono if p["auteurs"]]
            tables_chrono = {**tables, "publications": {p["id"]: p for p in pubs_chrono}}
            st.caption(f"Sous-réseau filtré : {len(correspondants)} chercheur(s) + leurs co-auteurs ({len(noeuds_ego)} nœuds).")
            scene(data=chronologie(tables_chrono, graphe_chrono), height=482, key="chronologie_filtree")
        else:
            serie = [(p["id"], p["annee"], [a["id"] for a in p["auteurs"]]) for p in publications]
            scene(data=evolution(tables, graphe, serie, st.session_state.aura), height=482, key="chronologie")
        st.caption("Lancez la lecture ou déplacez le curseur. Un lien apparaît à la première co-publication et s’épaissit à chaque article commun.")
    elif vue in vues[3:5]:
        comparaison = vue == vues[3]
        a, b = st.columns(2)
        with a:
            type_objet = st.selectbox("Comparer" if comparaison else "Classement",
                                     ["Chercheurs", "Institutions"] + ([] if comparaison else ["Pays"]))
        with b:
            annee = st.selectbox("Période", [None, *sorted({p["annee"] for p in publications}, reverse=True)],
                                 format_func=lambda a: str(a) if a else "Toutes les années")
        lignes = classement(tables, citations, type_objet, annee)
        if len(lignes) < 2:
            st.info("Élargissez la période pour disposer de plus de résultats.")
            st.stop()
        indicateurs = list(lignes[0])[2:]
        if comparaison:
            objets = {r["ID"]: r for r in lignes}
            def lib(k):
                return objets[k]["Nom"] + " · " + k
            a, b = st.columns(2)
            with a:
                x = st.selectbox("Premier profil", list(objets), format_func=lib)
            with b:
                y = st.selectbox("Deuxième profil", [k for k in objets if k != x], format_func=lib)
            valeurs = [{"Indicateur": c, lib(x): objets[x][c], lib(y): objets[y][c]} for c in indicateurs]
            st.bar_chart(valeurs, x="Indicateur", y=[lib(x), lib(y)], stack=False,
                         color=["#116b60", "#d68a45"], height=260)
            st.dataframe(valeurs, hide_index=True)
        else:
            c, d = st.columns(2)
            with c:
                mesure = st.selectbox("Trier par", indicateurs)
            with d:
                maximum = st.selectbox("Taille du classement", [10, 20, 50, len(lignes)] if len(lignes)>50 else [len(lignes)])
            lignes_filtrees = (
                [r for r in lignes if r["ID"] in correspondants]
                if (type_objet == "Chercheurs" and filtre_chercheur and correspondants)
                else lignes
            )
            valeurs = sorted(lignes_filtrees, key=lambda r: (-r[mesure], r["Nom"]))[:maximum]
            valeurs = [{"Rang": i, **r} for i, r in enumerate(valeurs, 1)]
            st.dataframe(valeurs, hide_index=True)
        st.caption("Chaque article compte une seule fois par entité. Partenaires compte les collaborateurs distincts. L’indice h correspond au plus grand nombre h d’articles cités au moins h fois chacun.")
        telecharger(valeurs, f"{vue} · {type_objet} · {annee or 'Toutes les années'}", "analyse")
    else:
        x = choisir("Proposer des collaborations pour", "cible_prediction", "C001")
        lignes = predire(graphe, x)
        st.caption("Score indicatif sur 100, calculé à partir des thèmes communs (55 %) et du réseau de co-auteurs (45 %), avec l’indice de Jaccard. Les collaborations existantes sont exclues. Le score ne mesure pas une probabilité.")
        if lignes:
            st.dataframe(lignes, hide_index=True)
            telecharger(lignes, "Collaborations possibles · " + graphe.nodes[x]["nom"], "predictions")
        else:
            st.info("Aucun nouveau partenaire avec un thème ou un co-auteur en commun.")
st.caption("Source du graphe · " + ("Neo4j" if st.session_state.aura else "Projection locale du catalogue"))
