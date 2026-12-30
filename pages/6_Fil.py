from base64 import b64encode
from collections import Counter
from html import escape
from urllib.parse import quote

import streamlit as st
from pymongo.errors import PyMongoError

from config.mongodb import db
from services.dashboard_ui import ASSETS, normaliser, titre
from services.data_service import catalogue
from services.fil import commenter, correspond, selection_catalogue, supprimer, supprimer_admin, supprimer_commentaire, vignette
from services.roles import peut_moderer, peut_modifier_article, peut_supprimer_article
from services.interface import portrait
from services.libre_acces import avec_mots
from services.publications_ui import mots_cles
from services.connexion import enregistrer_favori
from services.actions import reaction, citer, favori
from services.lecture import bref, extraire_pdf, synthese
from services.visuels import photo_depot, photo_theme


tables, source = catalogue()
st.html(ASSETS / "fil.css")
themes = {k: t["nom"] for k, t in tables["thematiques"].items()}
etat = st.session_state
etat.setdefault("favoris_fil", set())
etat.setdefault("taille_fil", 6)
etat.setdefault("form_fil", 0)


@st.cache_data(show_spinner=False)
def illustration(nom):
    return vignette((ASSETS / "fil" / (nom + ".png")).read_bytes())


def image_html(article, couverture=None):
    theme_id = article["theme"]
    theme_nom = themes.get(theme_id, "Recherche")
    annee = article.get("meta", {}).get("annee") or article.get("annee")
    if "date" in article:
        src = photo_depot(couverture, theme_id, article["_id"], theme_nom, annee)
    else:
        src = photo_theme(theme_id, article["_id"], theme_nom, annee)
    return f'<img alt="{escape(article["titre"])}" src="{src}">'


def avatar(nom):
    lettres = "".join(m[0] for m in nom.split()[:2]).upper()
    couleur = sum(map(ord, nom)) % 5
    return f'<span class="initiales av{couleur}">{escape(lettres)}</span>'


def afficher_date(a):
    return a["date"].strftime("%d/%m/%Y") if "date" in a else str(a["annee"])


def reinitialiser():
    etat.taille_fil = 6


@st.dialog("Article scientifique", width="large", on_dismiss="rerun")
def ouvrir(a, discussion):
    identifiant = a["_id"]
    meta = a.get("meta", {})
    doc = None
    if "date" in a:
        st.caption(meta.get("type", "Dépôt communautaire") + " · Informations déclarées par le déposant · " + meta.get("langue", ""))
    st.html(f'<div class="detail-fil"><small>{escape(themes.get(a["theme"], "Autre"))} · {afficher_date(a)}</small>'
            f'<h2>{escape(a["titre"])}</h2>{escape(a["auteurs"])}</div>')
    couv_detail = None
    if "date" in a and disponible:
        try:
            couv_doc = db.articles_fil.find_one({"_id": identifiant}, {"couverture": 1})
            couv_detail = couv_doc.get("couverture") if couv_doc else None
        except PyMongoError:
            couv_detail = None
    st.html(f'<div class="detail-fil-cover">{image_html(a, couv_detail)}</div>')
    if a.get("modifie_le"):
        st.caption("Mis à jour le " + a["modifie_le"].strftime("%d/%m/%Y à %H:%M UTC"))
    role_actif = etat.compte_actif.get("role", "chercheur")
    uid_actif = etat.compte_actif["id"]
    with st.container(horizontal=True, vertical_alignment="center", key="actions_lecture"):
        favori(identifiant, "detail_" + identifiant)
        reaction(identifiant, "detail_" + identifiant)
        if peut_modifier_article(role_actif, uid_actif, a):
            if st.button("Modifier mon article" if a.get("compte_id") == uid_actif else "Modifier (Admin)", icon=":material/edit:"):
                st.switch_page("pages/Depot.py", query_params={"modifier": identifiant})
    if peut_supprimer_article(role_actif, uid_actif, a):
        est_proprio = a.get("compte_id") == uid_actif
        with st.expander("Supprimer mon article" if est_proprio else "Supprimer cet article (Admin)", icon=":material/delete:"):
            st.warning("La suppression est définitive et retire aussi les commentaires, les mentions J’aime et les favoris associés.")
            confirmer = st.checkbox("Je confirme la suppression de cet article", key="confirmer_" + identifiant)
            if st.button("Supprimer définitivement", disabled=not confirmer, key="effacer_" + identifiant):
                try:
                    if est_proprio:
                        supprimer(db, identifiant, uid_actif, a.get("version"))
                    else:
                        supprimer_admin(db, identifiant, role_actif)
                except (ValueError, PermissionError) as erreur:
                    st.error(str(erreur))
                except PyMongoError:
                    st.error("Opération interrompue. Vérifiez l’état du dépôt avant de réessayer.")
                else:
                    etat.ouvrir_fil = "perso"
                    etat.pop("brouillon_" + identifiant, None)
                    etat.fil_publie = "Article supprimé."
                    etat.form_fil += 1
                    st.rerun()
    if meta.get("affiliations"):
        st.text(meta["affiliations"])
    if meta.get("revue"):
        st.text(" · ".join(x for x in [meta["revue"], meta.get("annee"), "Vol. " + meta["volume"] if meta.get("volume") else "", "N° " + meta["numero"] if meta.get("numero") else "", meta.get("pages")] if x))
    if meta.get("doi"):
        st.link_button("DOI · " + meta["doi"], "https://doi.org/" + quote(meta["doi"], safe="/"))
    if meta.get("oa_url"):
        st.link_button("Accéder au PDF (éditeur)", meta["oa_url"], icon=":material/open_in_new:")
    if meta.get("citations"):
        st.caption(f"Citations indexées (OpenAlex) : {meta['citations']}")
    if meta.get("mots"):
        st.text("Mots-clés · " + meta["mots"])
    with st.expander("Résumé et article", expanded=not discussion):
        if meta.get("Objectif"):
            for rubrique in ("Objectif", "Méthodes", "Résultats", "Conclusion"):
                st.markdown(f"**{rubrique}**")
                st.text(meta[rubrique])
        else:
            st.html(f'<p class="abstract">{escape(a["resume"])}</p>')
        if "date" in a:
            try:
                doc = db.articles_fil.find_one({"_id": identifiant}, {"texte": 1, "pdf": 1})
                if not doc:
                    st.warning("Cet article n’est plus disponible.")
                elif doc["texte"]:
                    st.subheader("Texte intégral")
                    st.html(f'<div class="abstract fulltext">{escape(doc["texte"])}</div>')
                if doc and doc["pdf"]:
                    st.page_link("pages/9_Lecture.py", label="Discuter avec ce PDF", icon=":material/forum:",
                                 query_params={"article": identifiant})
                    st.download_button("Télécharger le PDF", data=doc["pdf"], mime="application/pdf",
                                       file_name=f"article-{identifiant[1:11]}.pdf", on_click="ignore",
                                       icon=":material/download:")
            except PyMongoError:
                st.error("Le texte et le PDF sont temporairement indisponibles.")
        else:
            p = tables["publications"][identifiant]
            st.caption("Catalogue · " + identifiant)
            st.text(tables["revues"][p["revue_id"]]["nom"] + " · " + " / ".join(p["mots_cles"]))
    if "date" in a:
        citer(identifiant, a["titre"], a["auteurs"].split(", "), meta.get("annee", a["date"].year),
              meta.get("revue", ""), meta.get("doi", ""), meta.get("volume", ""),
              meta.get("numero", ""), meta.get("pages", ""))
        for champ, libelle in [("references", "Références"), ("donnees", "Disponibilité des données"), ("licence", "Licence")]:
            if meta.get(champ):
                with st.expander(libelle):
                    st.text(meta[champ])
    else:
        st.page_link("pages/1_Publications.py", label="Fiche, citations et articles similaires",
                     query_params={"article": identifiant})
    with st.expander("Résumé automatique"):
        ma = st.radio("Langue du résumé", ["Français", "Darija"], horizontal=True) == "Darija"
        if st.button("Générer le résumé"):
            try:
                if meta.get("Objectif"):
                    st.text(bref(a, ma))
                elif doc and doc.get("pdf"):
                    st.text(synthese(extraire_pdf(doc["pdf"]), ma))
                else:
                    st.text(bref({**a, **(doc or {})} if "date" in a else p, ma))
            except ValueError as exc:
                st.warning(str(exc))
    st.subheader("Discussion")
    if not disponible:
        st.info("La discussion nécessite MongoDB.")
        return
    with st.form("discussion_" + identifiant, clear_on_submit=True, enter_to_submit=False):
        nom = etat.compte_actif["nom"]
        st.text("Commenter en tant que " + nom)
        contenu = st.text_area("Commentaire", max_chars=1200, height=80)
        envoyer = st.form_submit_button("Commenter", type="primary")
    try:
        if envoyer:
            commenter(db, identifiant, nom, contenu, compte_id=etat.compte_actif["id"])
            st.success("Commentaire ajouté.")
        messages = list(db.commentaires_fil.find({"article": identifiant}).sort("date", -1))
        for m in messages:
            with st.container(horizontal=True, vertical_alignment="center"):
                st.html(f'<div class="commentaire" style="flex:1"><b>{escape(m["nom"])}</b> · {afficher_date(m)}'
                        f'<div>{escape(m["message"])}</div></div>')
                if peut_moderer(role_actif) or m.get("compte_id") == uid_actif:
                    if st.button("Supprimer", key=f"sup_com_{m['_id']}", icon=":material/delete:", type="tertiary"):
                        supprimer_commentaire(db, m["_id"], uid_actif, role_actif)
                        st.rerun()
    except ValueError as exc:
        st.error(str(exc))
    except PyMongoError:
        st.error("Impossible de joindre la discussion.")


def carte(a, couverture, nombre):
    identifiant = a["_id"]
    marque = identifiant in etat.favoris_fil
    theme = themes.get(a["theme"], "Autre")
    nom = a["titre"] if "date" in a else a["titre"].removeprefix(theme + " — ")
    auteur, *autres = a["auteurs"].split(", ")
    suite = f" +{len(autres)}" if autres else ""
    origine = (f"OpenAlex · {a['meta']['citations']} cit." if a.get("externe") and a.get("meta", {}).get("citations")
               else a.get("meta", {}).get("type", "Communauté") if "date" in a else "Catalogue")
    if a.get("avec_pdf"):
        origine += " · PDF"
    with st.container(key="post_" + identifiant, border=True):
        st.html(f"""
        <article class="post">
          {image_html(a, couverture)}
          <div class="corps">
            <div class="meta"><span>{escape(theme)}</span><small>{origine} · {afficher_date(a)}</small></div>
            <h2>{escape(nom)}</h2>
            <div class="resume">{escape(a["resume"])}</div>
            <div class="signature">{avatar(auteur) if "date" in a else portrait(auteur)}<b>{escape(auteur)}</b>{suite}</div>
          </div>
        </article>""")
        with st.container(horizontal=True, vertical_alignment="center", gap="small", key="outils_" + identifiant):
            reaction(identifiant, "fil_" + identifiant, votes.get(identifiant, []))
            if st.button("Lire l’article" if "date" in a else "Lire le résumé",
                         key="lire_" + identifiant, type="tertiary", icon=":material/menu_book:"):
                ouvrir(a, False)
            if st.button(f"Discussion ({nombre})", key="disc_" + identifiant, type="tertiary",
                         icon=":material/chat_bubble_outline:"):
                ouvrir(a, True)
            st.button("Enregistré" if marque else "Enregistrer", key="fav_" + identifiant, type="tertiary",
                      help="Mettre à jour vos favoris",
                      icon=":material/bookmark_added:" if marque else ":material/bookmark_border:",
                      on_click=enregistrer_favori, args=(identifiant,))


def decouvrir(corpus):
    citations = Counter(ref for a in tables["publications"].values() for ref in a["references"])
    if corpus:
        une = max(corpus, key=lambda a: citations[a["_id"]])
        with st.container(key="focus_fil", border=True):
            st.html(f"""<div class="focus">
              <h3>À la une</h3>{image_html(une)}
              <small>{citations[une["_id"]]} citations · {une["annee"]}</small>
              <h2>{escape(une["titre"])}</h2></div>""")
            if st.button("Découvrir", type="tertiary", icon=":material/arrow_forward:", icon_position="right"):
                ouvrir(une, False)
    actifs = Counter(a["id"] for p in tables["publications"].values() for a in p["auteurs"])
    with st.container(key="chercheurs_actifs"):
        st.subheader("Chercheurs actifs")
        for identifiant, n in actifs.most_common(5):
            nom = tables["chercheurs"][identifiant]["nom"]
            with st.container(horizontal=True, vertical_alignment="center", key="profil_rapide_" + identifiant):
                st.page_link("pages/Chercheurs.py", label=nom, query_params={"id": identifiant})
                st.html(f'<div class="auteur_compte">{n} art. {portrait(nom)}</div>')


action = etat.pop("ouvrir_fil", None)
if action in ("favoris", "perso"):
    etat.fil_tags = []
    etat.fil_recherche, etat.fil_theme = "", None
    etat[f"vue_fil_{etat.form_fil}"] = "Favoris" if action == "favoris" else "Mes articles"
    reinitialiser()
if message := etat.pop("fil_publie", None):
    etat.fil_recherche, etat.fil_theme = "", None
    reinitialiser()
    st.success(message)

corpus = selection_catalogue(tables)
partages = []
disponible = source == "MongoDB"
if disponible:
    try:
        partages = list(db.articles_fil.find({}, {"pdf": 0, "couverture": 0, "texte": 0}).sort("date", -1))
    except PyMongoError:
        disponible = False

with st.container(horizontal=True, vertical_alignment="center", key="haut_fil"):
    titre("Mes articles & Dépôts")
    if st.button("Reprendre le brouillon" if "brouillon_nouveau" in etat else "Publier un article", type="primary", icon=":material/add:", disabled=not disponible) or (
            action == "publier" and disponible):
        st.switch_page("pages/Depot.py")
if not disponible:
    st.warning("MongoDB est indisponible. Le catalogue local reste consultable en lecture seule.")

cible = st.query_params.get("article")
if cible:
    article_cible = next((p for p in partages if p["_id"] == cible), None)
    if article_cible:
        st.query_params.pop("article", None)
        ouvrir(article_cible, False)
    else:
        st.info("Cette publication n’est pas disponible dans le fil.")

with st.container(horizontal=True, key="recherche_fil"):
    recherche = st.text_input("Recherche", placeholder="Titre, auteur, DOI, mot-clé ou résumé…",
                              icon=":material/search:", label_visibility="collapsed",
                              key="fil_recherche", on_change=reinitialiser)
    theme = st.selectbox("Thématique", list(themes), format_func=themes.get, index=None,
                         placeholder="Toutes les thématiques", label_visibility="collapsed",
                         key="fil_theme", on_change=reinitialiser)

def mots_du_fil(a):
    if "date" not in a:
        return tables["publications"][a["_id"]]["mots_cles"]
    return [m.strip() for m in a.get("meta", {}).get("mots", "").replace(";", ",").split(",") if m.strip()]


tags, tous = mots_cles((mot for a in partages + corpus for mot in mots_du_fil(a)), "fil")
gauche, droite = st.columns([2.35, 1], gap="medium")
with gauche:
    vue = st.pills("Filtrer le fil", ["Tout", "Communauté", "Mes articles", "Catalogue", "Abonnements", "Favoris"],
                   default=None if f"vue_fil_{etat.form_fil}" in etat else "Tout",
                   key=f"vue_fil_{etat.form_fil}", on_change=reinitialiser, required=True, label_visibility="collapsed")
    articles = partages if vue == "Communauté" else corpus if vue == "Catalogue" else partages + corpus
    if vue == "Mes articles":
        articles = [a for a in partages if a.get("compte_id") == etat.compte_actif["id"]]
    if vue == "Abonnements":
        suivis = set(etat.get("suivis", []))
        articles = [a for a in articles if a.get("compte_id") in suivis or any(
            auteur["id"] in suivis for auteur in tables["publications"].get(a["_id"], {}).get("auteurs", []))]
    terme = normaliser(recherche.strip())
    selection = [a for a in articles if (not theme or theme == a["theme"])
                 and (vue != "Favoris" or a["_id"] in etat.favoris_fil)
                 and (not tags or avec_mots(mots_du_fil(a), tags, tous))
                 and (not terme or correspond(a, terme, themes) or terme in normaliser(" ".join(mots_du_fil(a))))]
    with st.container(horizontal=True, vertical_alignment="center", key="tri_fil"):
        st.caption(f"{len(selection):,} publication{'s' if len(selection) != 1 else ''}".replace(",", " "))
        tri = st.selectbox("Trier le fil", ["Membres en premier", "Année décroissante", "Titre A à Z"], width=225,
                           label_visibility="collapsed", on_change=reinitialiser)
    if tri == "Titre A à Z":
        selection.sort(key=lambda a: normaliser(a["titre"]))
    elif tri == "Année décroissante":
        selection.sort(key=lambda a: int(a.get("meta", {}).get("annee") or afficher_date(a)[-4:]), reverse=True)
    visibles = selection[:etat.taille_fil]
    if not visibles:
        if theme or terme or tags:
            st.info("Aucun article trouvé. Essayez une autre recherche ou thématique.")
        elif vue == "Abonnements":
            st.info("Suivez un chercheur ou un membre pour découvrir ses publications ici.")
        elif vue == "Mes articles":
            st.info("Aucun article partagé par votre compte. Vos prochains dépôts apparaîtront ici.")
        elif vue == "Favoris":
            st.info("Cliquez sur Enregistrer pour retrouver un article ici sur votre compte.")
        else:
            st.info("Aucun article partagé. Publiez le premier avec le bouton en haut de la page.")
    photos, compte, votes = {}, Counter(), {}
    if disponible and visibles:
        ids = [a["_id"] for a in visibles]
        try:
            filtre = {"_id": {"$in": ids}}
            votes = {r["_id"]: r["membres"] for r in db.reactions.find(filtre)}
            photos = {a["_id"]: a["couverture"] for a in db.articles_fil.find(filtre, {"couverture": 1})}
            compte.update(m["article"] for m in db.commentaires_fil.find({"article": {"$in": ids}}, {"article": 1}))
        except PyMongoError:
            st.warning("Couvertures et commentaires momentanément indisponibles.")
    for a in visibles:
        carte(a, photos.get(a["_id"]), compte[a["_id"]])
    if len(selection) > len(visibles):
        if st.button("Afficher plus d’articles", width="stretch"):
            etat.taille_fil += 6
            st.rerun()
with droite:
    decouvrir(corpus)
