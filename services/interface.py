"""Habillage et navigation communs aux pages de ResearchGraph."""

from base64 import b64encode
from html import escape
from itertools import combinations
import json

import networkx as nx

import streamlit as st
from pymongo.errors import PyMongoError
from config.mongodb import db
from services.lecture import rechercher
from services.fil import correspond
from services.libre_acces import rechercher_ouverts
from services.social import notifications

from services.dashboard_ui import ASSETS, normaliser
from services.data_service import actualiser
from services.connexion import deconnecter
from services.chat_ui import discussion
from services.theme import THEME_DEFAUT_CLAIR, THEME_DEFAUT_SOMBRE, generer_css_theme, normaliser_theme


@st.cache_data(show_spinner=False)
def ressources():
    def url(nom, mime="image/webp"):
        contenu = b64encode((ASSETS / nom).read_bytes()).decode()
        return f"url(data:{mime};base64,{contenu})"

    # Dessin du sous-graphe de co-signature du catalogue de démonstration.
    corpus = json.loads((ASSETS.parent / "data/publications.json").read_text(encoding="utf-8-sig"))
    graphe = nx.Graph()
    for p in corpus:
        graphe.add_edges_from(combinations((a["id"] for a in p["auteurs"]), 2))
    g = nx.Graph()
    g.add_nodes_from(sorted(graphe)[:115])
    g.add_edges_from(sorted(graphe.subgraph(list(g)).edges))
    pos = nx.spring_layout(g, seed=28, iterations=65, scale=155, center=(185, 163))
    lignes = "".join(f'<path d="M{x:.1f} {y:.1f}L{u:.1f} {v:.1f}"/>'
                     for i, j in g.edges for (x,y),(u,v) in [(pos[i],pos[j])])
    points = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{1+g.degree(i)*.31:.1f}" '
                     f'fill="{"#fcd397" if g.degree(i)>8 else "#a0f6d4"}"/>'
                     for i, (x,y) in pos.items())
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 370 330">'
           f'<g fill="none" stroke="#8df8d2" stroke-width=".72" opacity=".36">{lignes}</g>{points}</svg>')
    graphe_url = b64encode(svg.encode()).decode()
    return f"""<style>
        @font-face {{font-family:DM; font-style:normal; font-weight:100 1000;
            font-display:swap; src:{url("dm-sans/dm-sans-latin-wght-normal.woff2", "font/woff2")} format("woff2");}}
        :root {{--reseau:url(data:image/svg+xml;base64,{graphe_url}); --portraits:{url("portraits.webp")};}}
        </style>"""


@st.cache_data(show_spinner=False)
def _lire_css_base(nom: str) -> str:
    return (ASSETS / nom).read_text(encoding="utf-8")


def appliquer_style():
    st.html(ressources())
    theme_cfg = st.session_state.get("theme_config")
    est_sombre = bool(st.session_state.get("theme_sombre"))
    if isinstance(theme_cfg, dict):
        est_sombre = theme_cfg.get("mode") == "sombre"
    blocs = [
        _lire_css_base("style.css"),
        _lire_css_base("revue.css"),
        _lire_css_base("communaute.css"),
    ]
    if est_sombre:
        blocs.append(_lire_css_base("sombre.css"))
    if isinstance(theme_cfg, dict):
        css_theme = generer_css_theme(theme_cfg, sombre_fallback=est_sombre)
        css_theme = css_theme.removeprefix("<style>").removesuffix("</style>").strip()
        blocs.append(css_theme)
    st.html("<style>\n" + "\n".join(blocs) + "\n</style>")


def portrait(nom):
    # Avatar propre à initiales (évite les photos aléatoires incohérentes sur les profils réels).
    parts = [p for p in str(nom).split() if p]
    initiales = "".join(p[0] for p in (parts[:1] + parts[-1:] if len(parts) > 1 else parts[:1])).upper() or "?"
    palettes = [
        ("#d0efeb", "#0e504b"),
        ("#dce9fe", "#1e4282"),
        ("#e8e4fa", "#503678"),
        ("#ffe6d1", "#7c371f"),
        ("#d8f3df", "#165734"),
    ]
    bg, fg = palettes[sum(ord(c) for c in str(nom)) % len(palettes)]
    return (
        f'<span class="portrait portrait-initiales" role="img" aria-label="{escape(nom)}" title="{escape(nom)}" '
        f'style="background:{bg}!important;color:{fg};display:inline-grid;place-items:center;'
        f'font:700 12px/1 var(--font);letter-spacing:-.02em;border-radius:50%;flex:none">'
        f'{escape(initiales)}</span>'
    )


@st.dialog("Rechercher dans ResearchGraph", width="medium")
def recherche(tables):
    terme = normaliser(st.text_input("Rechercher", icon=":material/search:",
                                     placeholder="Titre, auteur, identifiant, DOI ou mot-clé…",
                                     label_visibility="collapsed").strip())
    if not terme:
        st.caption("Saisissez votre recherche puis appuyez sur Entrée.")
        return
    from services.communaute import par_auteur
    auteurs_oa = [nom for nom in par_auteur() if terme in normaliser(nom)]
    if auteurs_oa:
        st.caption("Auteurs en accès libre")
        for nom in auteurs_oa[:4]:
            st.page_link("pages/Chercheurs.py", label=nom, icon=":material/person:",
                         query_params={"auteur": nom})
    personnes = [c for c in tables["chercheurs"].values()
                 if terme in normaliser(c["id"] + " " + c["nom"])]
    articles = rechercher(tables["publications"].values(), terme, tables)
    themes = {k: t["nom"] for k, t in tables["thematiques"].items()}
    depots = []
    try:
        notices = db.articles_fil.find({}, {"titre": 1, "auteurs": 1, "theme": 1, "resume": 1,
                                          "meta.mots": 1, "meta.revue": 1, "meta.doi": 1,
                                          "meta.affiliations": 1}).sort("date", -1)
        depots = [a for a in notices if correspond(a, terme, themes)]
    except PyMongoError:
        st.caption("Les dépôts des membres sont momentanément indisponibles.")
    ouverts = rechercher_ouverts(terme)
    if ouverts:
        st.caption(f"Accès libre · {len(ouverts)}")
        for a in ouverts[:4]:
            st.page_link("pages/1_Publications.py", label=a["titre"], icon=":material/picture_as_pdf:",
                         query_params={"article": a["id"]})
        if len(ouverts) > 4:
            st.page_link("pages/1_Publications.py", label="Tous les articles en accès libre",
                         query_params={"source": "libre", "recherche_oa": terme})
    if not (personnes or articles or depots or ouverts):
        st.info("Aucun résultat. Essayez un autre nom ou un terme plus court.")
    if depots:
        st.caption(f"Dépôts des membres · {len(depots)}")
        for a in depots[:4]:
            st.page_link("pages/6_Fil.py", label=a["titre"], icon=":material/description:",
                         query_params={"article": a["_id"]})
    if personnes:
        st.caption(f"Chercheurs de démonstration · {len(personnes)}")
        for c in personnes[:4]:
            st.page_link("pages/Chercheurs.py", label=c["nom"], icon=":material/person:",
                         query_params={"id": c["id"]})
    if articles:
        st.caption(f"Démonstration · {len(articles)}")
        for p in articles[:5]:
            st.page_link("pages/1_Publications.py", label=p["titre"], icon=":material/article:",
                         query_params={"article": p["id"]})
        st.page_link("pages/1_Publications.py", label="Voir les résultats", icon=":material/search:",
                     query_params={"q": terme})


def aller_espace(vue):
    st.session_state.espace_cible = vue
    st.switch_page("pages/8_Espace.py")


def changer_theme():
    sombre = bool(st.session_state.bouton_theme)
    actuel = normaliser_theme(st.session_state.get("theme_config"), sombre_fallback=not sombre)
    nouveau_mode = "sombre" if sombre else "clair"
    # Si la palette actuelle est celle d'un thème par défaut opposé, basculer proprement
    if actuel.get("mode") != nouveau_mode:
        base = THEME_DEFAUT_SOMBRE if sombre else THEME_DEFAUT_CLAIR
        maj_theme = dict(base)
    else:
        maj_theme = {**actuel, "mode": nouveau_mode}
    st.session_state.theme_sombre = sombre
    st.session_state.theme_config = maj_theme
    st.session_state.pop("theme_non_enregistre", None)
    if "theme_brouillon" in st.session_state:
        st.session_state.theme_brouillon = dict(maj_theme)
    try:
        db.utilisateurs.update_one(
            {"_id": st.session_state.compte_actif["id"]},
            {"$set": {"sombre": sombre, "theme_config": maj_theme}},
        )
    except PyMongoError:
        pass


def navigation(page, principales, analyses, tables, statut):
    actif = page.url_path
    analyse = actif in {p.url_path for p in analyses}
    with st.container(horizontal=True, vertical_alignment="center", gap=None, key="navigation"):
        with st.container(horizontal=True, width="content", vertical_alignment="center", key="identite"):
            st.page_link("pages/Actualites.py", label="ResearchGraph", width="content")
        with st.container(horizontal=True, width="content", gap=None, key="onglets"):
            for i, lien in enumerate(principales):
                cle = "selection" if lien.url_path == actif or (actif in ("fil", "depot") and lien.url_path == "publications") else f"onglet_{i}"
                with st.container(width="content", key=cle):
                    st.page_link(lien, width="content")
            with st.popover("Analyses", key=f"analyse_active_{actif}" if analyse else "analyses"):
                for lien, icone in zip(analyses, ["monitoring", "view_in_ar", "public", "leaderboard", "hub", "group_add"]):
                    st.page_link(lien, icon=f":material/{icone}:", width="stretch")
                st.page_link("pages/9_Lecture.py", icon=":material/picture_as_pdf:", width="stretch")
        with st.container(horizontal=True, vertical_alignment="center", width="content", key="raccourcis"):
            if st.button("Rechercher…", icon=":material/search:", key="loupe", help="Articles, auteurs, DOI et mots-clés"):
                recherche(tables)
            if st.button("Messages", key="nav_messages", icon=":material/mail:", help="Messages"):
                aller_espace("Messages")
            if st.button("Notifications", key="nav_alertes", icon=":material/notifications:", help="Notifications"):
                aller_espace("Notifications")
            if st.button("Assistant", icon=":material/auto_awesome:", key="assistant", help="Assistant · Darija / Français"):
                discussion(tables)
            if st.button("Bibliothèque", icon=":material/bookmarks:", key="bibliotheque", help="Bibliothèque et dossiers"):
                aller_espace("Bibliothèque")
            with st.popover("Mon espace", key="compte", help="Mon espace et sources"):
                from services.roles import badge_role_html, peut_gerer_roles, peut_publier
                profil = st.session_state.compte_actif
                role_actif = profil.get("role", "chercheur")
                st.html(f'<h3>{escape(profil["nom"])}</h3><small>{escape(profil["email"])}</small><div style="margin:4px 0 6px">{badge_role_html(role_actif)}</div>')
                try:
                    messages = db.messages.count_documents({"a": profil["id"], "lu": False})
                    alertes = sum(e[-1] for e in notifications(db, profil["id"], st.session_state.suivis, st.session_state.vu_le))
                except PyMongoError:
                    messages, alertes = 0, 0
                if messages or alertes:
                    st.html('<style>.stApp .st-key-compte button[kind]{box-shadow:0 0 0 3px #ff8665}</style>')
                menu_espace = [("Mon profil", "account_circle", 0), ("Membres", "group", 0),
                               ("Messages", "mail", messages), ("Notifications", "notifications", alertes),
                               ("Bibliothèque", "bookmarks", 0), ("Pour vous", "auto_awesome", 0)]
                if peut_gerer_roles(role_actif):
                    menu_espace.append(("Administration", "admin_panel_settings", 0))
                for nom, icone, nb in menu_espace:
                    if st.button(nom + (f" · {nb}" if nb else ""), key="compte_" + icone,
                                 type="tertiary", icon=f":material/{icone}:"):
                        aller_espace(nom)
                if st.button("Mes articles", icon=":material/article:", type="tertiary", key="compte_articles"):
                    st.session_state.ouvrir_fil = "perso"
                    st.switch_page("pages/6_Fil.py")
                if st.button("Paramètres & thème", icon=":material/palette:", type="tertiary", key="compte_parametres"):
                    st.switch_page("pages/Parametres.py")
                st.toggle("Mode sombre", value=st.session_state.theme_sombre, key="bouton_theme", on_change=changer_theme)
                st.button("Se déconnecter", icon=":material/logout:", on_click=deconnecter,
                          type="primary", width="stretch")
                statut()
                st.button("Actualiser les données", icon=":material/refresh:", on_click=actualiser)
            if peut_publier(role_actif):
                if st.button("Ajouter", key="nav_nouveau", icon=":material/add:", type="primary", help="Publier un article"):
                    st.switch_page("pages/Depot.py")
            with st.popover("Menu", icon=":material/menu:", key=f"menu_mobile_{actif}"):
                for lien in principales + analyses:
                    st.page_link(lien, width="stretch")
                st.page_link("pages/6_Fil.py", width="stretch")
                st.page_link("pages/Depot.py", width="stretch")
                if st.button("Ouvrir l’assistant", key="mobile_ia"):
                    discussion(tables)
                st.page_link("pages/8_Espace.py", width="stretch")
                st.page_link("pages/Parametres.py", width="stretch")
                st.page_link("pages/9_Lecture.py", width="stretch")
