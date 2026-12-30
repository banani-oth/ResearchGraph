"""Rédaction privée pendant la session, puis publication explicite dans le fil."""
from datetime import datetime
from html import escape

import streamlit as st
from pymongo.errors import PyMongoError

from config.mongodb import db
from services.dashboard_ui import titre
from services.data_service import catalogue
from services.fil import RUBRIQUES, modifier, preparer_depot, publier
from services.roles import libelle_role, peut_gerer_roles, peut_publier

etat = st.session_state
tables, source = catalogue()
themes = {k: v["nom"] for k, v in tables["thematiques"].items()}
uid = etat.compte_actif["id"]
role_actif = etat.compte_actif.get("role", "chercheur")
ident = st.query_params.get("modifier")
modif = bool(ident)
cle = "brouillon_" + (ident or "nouveau")
annee = datetime.now().year
if not peut_publier(role_actif):
    st.warning(f"Votre rôle actuel ({libelle_role(role_actif)}) permet de lire, commenter, poser des questions et gérer vos favoris. Demandez à un administrateur le rôle Chercheur pour publier des articles.")
    st.page_link("pages/6_Fil.py", label="Retour au fil", icon=":material/arrow_back:")
    st.stop()
if source != "MongoDB":
    st.warning("Le dépôt nécessite une connexion au catalogue MongoDB.")
    st.page_link("pages/6_Fil.py", label="Retour au fil")
    st.stop()

if cle not in etat:
    filtre_edit = {"_id": ident} if (modif and peut_gerer_roles(role_actif)) else {"_id": ident, "compte_id": uid}
    a = db.articles_fil.find_one(filtre_edit) if modif else {}
    if a is None or (modif and not a.get("compte_id")):
        st.warning("Cet article est introuvable, externe ou appartient à un autre compte.")
        st.page_link("pages/6_Fil.py", label="Retour au fil")
        st.stop()
    meta = a.get("meta", {}).copy()
    etat[cle] = dict(etape=1, titre=a.get("titre", ""), auteurs=a.get("auteurs", etat.compte_actif["nom"]),
                     theme=a.get("theme"), resume=a.get("resume", ""), texte=a.get("texte", ""),
                     structure=bool(meta.get("Objectif")), meta=meta, version=a.get("version"),
                     proprietaire_id=a.get("compte_id", uid),
                     pdf=a.get("pdf"), image=a.get("couverture"), generation=0)
d = etat[cle]
m = d["meta"]
etape = d["etape"]
prefix = f"{cle}_{etat.get('form_fil', 0)}_"


def champ(label, champ, cible, limite, exemple="", hauteur=None):
    options = {"height": hauteur} if hauteur else {}
    widget = st.text_area if hauteur else st.text_input
    cible[champ] = widget(label, value=cible.get(champ, ""), key=prefix+champ, max_chars=limite,
                          placeholder=exemple, **options)


def choix(label, champ, options):
    valeur = m.get(champ)
    m[champ] = st.selectbox(label, options, index=options.index(valeur) if valeur in options else 0,
                            key=prefix+champ)


def fichier(champ, label, types, taille):
    key = f"{prefix}{champ}_{d['generation']}"
    if d.get(champ):
        nom = d.get(champ+"_nom", "PDF actuel" if champ == "pdf" else "Couverture actuelle")
        st.text(f"{nom}  ·  {len(d[champ])/1024:.0f} Ko")
        if st.button("Retirer le PDF" if champ == "pdf" else "Retirer la couverture", key=key+"_retirer"):
            d[champ] = None
            d["generation"] += 1
            st.rerun()
    else:
        upload = st.file_uploader(label, type=types, max_upload_size=taille, key=key)
        if upload:
            d[champ], d[champ+"_nom"] = upload.getvalue(), upload.name
            st.rerun()


def avancer(n):
    d["etape"] = n
    st.rerun()


def retour(message=None):
    del etat[cle]
    etat.form_fil = etat.get("form_fil", 0) + 1
    if message:
        etat.fil_publie = message
        etat.ouvrir_fil = "perso"
    st.switch_page("pages/6_Fil.py")


with st.container(horizontal=True, vertical_alignment="center", key="haut_depot"):
    titre("Modifier mon article" if modif else "Publier un article")
    st.page_link("pages/6_Fil.py", label="Retour au fil", icon=":material/arrow_back:")

etapes = ["Informations", "Contenu", "Vérification"]
st.html('<ol class="parcours">' + "".join(
    f'<li class="{"ici" if i == etape else "fait" if i < etape else ""}"><b>{i}</b>{label}</li>'
    for i, label in enumerate(etapes, 1)) + "</ol>")

principal, aide = st.columns([2.3, 1], gap="medium")
with principal, st.container(key="carte_depot"):
    if etape == 1:
        st.subheader("Identifier l’article")
        st.caption("Les champs marqués d’un astérisque sont obligatoires.")
        champ("Titre de l’article *", "titre", d, 200, "Donnez un titre précis à votre recherche")
        champ("Auteurs *", "auteurs", d, 350, "Prénom Nom, Prénom Nom")
        options = sorted(themes, key=themes.get)
        d["theme"] = st.selectbox("Thématique *", options, format_func=themes.get,
                                  index=options.index(d["theme"]) if d["theme"] in options else None,
                                  placeholder="Choisir une discipline", key=prefix+"theme")
        choix("Nature du dépôt", "type", ["Manuscrit", "Prépublication", "Article publié en revue", "Communication"])
        revue = m["type"] == "Article publié en revue"
        if revue:
            champ("Revue *", "revue", m, 200)
        with st.expander("Affiliations, langue et année"):
            champ("Affiliations", "affiliations", m, 1200, "Auteur, laboratoire, université, pays", 90)
            choix("Langue du document", "langue", ["Français", "Anglais", "Arabe", "Autre"])
            m["annee"] = st.number_input("Année du document", 1500, annee, int(m.get("annee", annee)), key=prefix+"annee")
        with st.expander("Informations bibliographiques et DOI"):
            if not revue:
                champ("Revue ou conférence", "revue", m, 200)
            champ("DOI existant", "doi", m, 250, "10.1234/article")
            for nom, k, taille in [("Volume", "volume", 20), ("Numéro", "numero", 20), ("Pages ou numéro d’article", "pages", 30)]:
                champ(nom, k, m, taille)
        if st.button("Continuer vers le contenu", type="primary", icon=":material/arrow_forward:", icon_position="right"):
            manquants = [nom for nom, v in [("titre", d["titre"].strip()), ("auteurs", d["auteurs"].strip()),
                         ("thématique", d["theme"]), ("revue", not revue or m["revue"].strip())] if not v]
            if manquants:
                st.error("Complétez les champs suivants — " + ", ".join(manquants) + ".")
            else:
                avancer(2)
    elif etape == 2:
        st.subheader("Présenter la recherche")
        d["structure"] = st.segmented_control("Format du résumé", ["Libre", "Structuré"], required=True,
                                  default="Structuré" if d["structure"] else "Libre", key=prefix+"format") == "Structuré"
        if d["structure"]:
            for k, exemple in zip(RUBRIQUES, ["Question étudiée", "Données et méthode", "Principaux résultats", "Interprétation et limites"]):
                champ(k+" *", k, m, 1000, exemple, 90)
        else:
            champ("Résumé *", "resume", d, 4000, "Objectif, méthode, résultats et conclusion…", 135)
        champ("Mots-clés", "mots", m, 300, "Ex. réseaux, collaborations, bibliométrie")
        st.subheader("Photo de couverture")
        st.caption("Ajoutez une image représentative (JPG, PNG ou WebP · 4 Mo max). Sans image, une couverture thématique est générée automatiquement.")
        fichier("image", "Photo de couverture · 4 Mo maximum", ["png", "jpg", "jpeg", "webp"], 4)
        if d.get("image"):
            st.image(d["image"], width=220)
        st.subheader("Document intégral")
        st.caption("Joignez un PDF ou collez le texte de l’article. Un seul des deux suffit.")
        fichier("pdf", "Article PDF · 10 Mo maximum", ["pdf"], 10)
        champ("Texte intégral", "texte", d, 100000, "Collez le texte ici si vous n’avez pas de PDF.", 120)
        with st.expander("Références et conditions de diffusion"):
            champ("Références bibliographiques", "references", m, 12000, hauteur=130)
            champ("Disponibilité des données", "donnees", m, 800, hauteur=90)
            champ("Licence de diffusion", "licence", m, 120)
        with st.container(horizontal=True):
            if st.button("Informations", icon=":material/arrow_back:"):
                avancer(1)
            suite = st.button("Vérifier mon article", type="primary", icon=":material/visibility:")
        if suite:
            try:
                preparer_depot(d)
            except ValueError as erreur:
                st.error(str(erreur))
            else:
                avancer(3)
    else:
        doc = preparer_depot(d)
        meta = doc["meta"]
        st.caption("Aperçu privé • " + meta["type"] + " · " + meta["annee"] + " · " + themes[d["theme"]])
        st.html(f'<div class="paper-title">{escape(doc["titre"])}</div><div class="byline">{escape(doc["auteurs"])}</div>')
        if doc["couverture"]:
            st.image(doc["couverture"], width=220)
        for champ_meta in ("affiliations", "revue", "doi", "mots"):
            if meta.get(champ_meta):
                st.text(meta[champ_meta])
        st.subheader("Résumé")
        st.text(doc["resume"])
        if d["pdf"]:
            st.download_button("Vérifier le PDF joint", d["pdf"], file_name="article.pdf", mime="application/pdf", on_click="ignore")
        if d["texte"]:
            with st.expander("Texte intégral"):
                st.text(d["texte"])
        with st.expander("Détails bibliographiques et diffusion"):
            for k, label in [("langue","Langue"),("volume","Volume"),("numero","Numéro"),("pages","Pages"),
                             ("references","Références"),("donnees","Données"),("licence","Licence")]:
                if meta.get(k):
                    st.text(label + " · " + meta[k])
        st.caption("Cette version sera visible par les membres de ResearchGraph. Vérifiez que vous avez le droit de la diffuser.")
        with st.container(horizontal=True):
            if st.button("Corriger la fiche"):
                avancer(1)
            if st.button("Revoir le contenu"):
                avancer(2)
            envoyer = st.button("Enregistrer les modifications" if modif else "Publier dans le fil",
                                type="primary", icon=":material/check:")
        if envoyer:
            valeurs = (doc["titre"], doc["auteurs"], d["theme"], doc["resume"], d["texte"], d["pdf"], d["image"])
            try:
                if modif:
                    cible_owner = d.get("proprietaire_id", uid) if peut_gerer_roles(role_actif) else uid
                    modifier(db, ident, d["version"], *valeurs, compte_id=cible_owner, metadata=meta,
                             retirer_pdf=not d["pdf"], retirer_image=not d["image"])
                else:
                    publier(db, *valeurs, compte_id=uid, metadata=meta)
            except (ValueError, PyMongoError) as exc:
                st.error(str(exc) if isinstance(exc, ValueError) else "Vérifiez votre connexion puis réessayez.")
            else:
                retour("Article modifié." if modif else "Votre article est publié.")

with aide, st.container(key="carte_conseil"):
    st.caption(f"ÉTAPE {etape} SUR 3")
    st.subheader(["Une fiche facile à retrouver", "Un résumé utile", "Dernière relecture"][etape-1])
    st.write(["Séparez les auteurs par des virgules, dans l’ordre de signature. Pour un article déjà publié, ajoutez la revue et le DOI s’il existe.",
              "Commencez par la question de recherche. Décrivez la méthode, puis les résultats et leurs limites.",
              "Vérifiez l’ordre des auteurs et les fichiers. Le dépôt dans le fil ne vaut pas évaluation par les pairs."][etape-1])
    st.divider()
    st.caption("Brouillon privé dans cet onglet. Revenez au dépôt pour le reprendre avant de vous déconnecter ou de recharger la page.")
    with st.popover("Abandonner les modifications" if modif else "Abandonner le brouillon"):
        st.write("Les changements en cours seront perdus.")
        if st.button("Confirmer l’abandon"):
            retour()
