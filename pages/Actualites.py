"""Accueil des membres, sans publications fictives."""
from html import escape
import streamlit as st

from config.mongodb import db
from services.actions import moi
from services.communaute import avatar, bouton_theme, lien_auteur, liste_publications, par_auteur, pertinence
from services.interface import aller_espace
from services.libre_acces import index_ouvert
from services.social import PUBLIC, membres
from services.visuels import balise_image, photo_depot

uid = moi()
profil = db.utilisateurs.find_one({"_id":uid}, {**PUBLIC, "interets":1})
suivis = set(st.session_state.suivis)
papiers = list(index_ouvert().values())
comptes = membres(db)
nb = db.articles_fil.count_documents({"compte_id": uid})
abonnes = db.utilisateurs.count_documents({"suivis": uid})
centres = set(profil.get("interets", []))
interets = {d["nom"] for d in db.thematiques.find({"id":{"$in":list(centres)}}, {"nom":1})}
papiers.sort(key=lambda p: -pertinence(p,suivis,interets))
gauche, centre, droite = st.columns([1.04, 2.65, 1.33], gap="medium")
with gauche:
    with st.container(key="reseau_profil"):
        st.html(f'<div class="identite-profil">{avatar(profil["nom"],profil.get("photo"))}<b>{escape(profil["nom"])}</b>'
                f'<span>{escape(profil.get("specialite") or profil.get("universite") or "Membre de ResearchGraph")}</span></div>')
        if st.button("Voir mon profil", type="tertiary", width="stretch"):
            aller_espace("Mon profil")
        st.html(f'<div class="rg-stat">Publications <b>{nb}</b></div><div class="rg-stat">Abonnés <b>{abonnes}</b></div>'
                f'<div class="rg-stat">Abonnements <b>{len(suivis)}</b></div>')
    with st.container(key="reseau_menu"):
        if st.button("Ma bibliothèque",icon=":material/bookmarks:",type="tertiary"):
            aller_espace("Bibliothèque")
        if st.button("Mes articles",icon=":material/description:",type="tertiary"):
            st.session_state.ouvrir_fil="perso"
            st.switch_page("pages/6_Fil.py")
        st.page_link("pages/9_Lecture.py",label="Discuter avec un PDF",icon=":material/forum:")
        st.page_link("pages/0_Accueil.py",label="Tableau de bord",icon=":material/monitoring:")
with centre:
    with st.container(key="reseau_composer"):
        with st.container(horizontal=True,vertical_alignment="center",gap="small"):
            st.html(avatar(profil["nom"],profil.get("photo")),width="content")
            if st.button("Reprendre le brouillon" if "brouillon_nouveau" in st.session_state else "Partager une publication…",
                         width="stretch",key="partager_travail"):
                st.switch_page("pages/Depot.py")
        with st.container(horizontal=True,vertical_alignment="center",key="ajouts"):
            st.page_link("pages/Depot.py",label="Publier un article",icon=":material/post_add:")
            st.page_link("pages/Questions.py",label="Poser une question",icon=":material/help_outline:",
                         query_params={"poser":"oui"})
    vue = st.segmented_control("Actualités",["Pour vous","Abonnements","Communauté"],default="Pour vous",
                              required=True,label_visibility="collapsed",key="actualites")
    filtre = {"compte_id":{"$in":list(suivis)}} if vue == "Abonnements" else {}
    depots = list(db.articles_fil.find(filtre,{"compte_id":1,"titre":1,"resume":1,"date":1,"avec_pdf":1,"couverture":1,"theme":1,"meta.annee":1,"auteurs":1,"externe":1})
                  .sort("date",-1).limit(2 if vue=="Pour vous" else 20))
    noms_themes = {d["id"]: d["nom"] for d in db.thematiques.find({}, {"id": 1, "nom": 1})}
    for doc in depots:
        auteur = (doc.get("auteurs", "").split(",")[0].strip() if doc.get("externe")
                  else comptes.get(doc.get("compte_id"),{}).get("nom","Membre"))
        origine_txt = "Profil importé · OpenAlex" if doc.get("externe") else "Dépôt de membre"
        theme_id = doc.get("theme", "")
        annee_doc = doc.get("meta", {}).get("annee") or doc["date"].year
        src_img = photo_depot(doc.get("couverture"), theme_id, doc["_id"], noms_themes.get(theme_id, "Communauté"), annee_doc)
        with st.container(key="reseau_depot_"+doc["_id"]):
            with st.container(horizontal=True, vertical_alignment="top", gap="medium", key="corps_depot_"+doc["_id"]):
                with st.container(gap="small"):
                    st.html(f'<div class="rg-meta">{escape(auteur)} · {doc["date"]:%d/%m/%Y} · {origine_txt}</div>')
                    st.page_link("pages/6_Fil.py",label=doc["titre"],query_params={"article":doc["_id"]})
                    st.text(doc["resume"][:250] + ("…" if len(doc["resume"])>250 else ""))
                    st.page_link("pages/6_Fil.py",label="Lire et commenter",icon=":material/forum:",query_params={"article":doc["_id"]})
                st.html(balise_image(src_img, doc["titre"], "depot-cover"), width="content")
    if vue=="Communauté":
        papiers=[]
    elif vue=="Abonnements":
        papiers=[p for p in papiers if pertinence(p,suivis)>0]
    if not depots and not papiers:
        st.info("Suivez des auteurs ou des sujets pour retrouver leurs travaux ici." if vue=="Abonnements" else
                "Aucun dépôt pour le moment. Partagez un article avec la communauté.")
    limite = st.session_state.get("taille_accueil",5)
    liste_publications(papiers[:limite],"accueil")
    if len(papiers)>limite and st.button("Afficher plus de publications",width="stretch"):
        st.session_state.taille_accueil=limite+5
        st.rerun()
with droite:
    with st.container(key="reseau_auteurs"):
        st.subheader("Auteurs à suivre")
        from services.communaute import profils_externes
        vedettes = list(dict.fromkeys([*profils_externes().keys(), *[p["auteurs"][0] for p in papiers[1:5]]]))[:5]
        for i, nom in enumerate(vedettes or list(par_auteur())[:4]):
            lien_auteur(nom, "accueil_" + str(i))
        st.page_link("pages/Chercheurs.py",label="Voir tous les auteurs",icon=":material/arrow_forward:",icon_position="right")
    with st.container(key="reseau_themes"):
        st.subheader("Sujets à suivre")
        with st.container(horizontal=True,gap="small"):
            for i,mot in enumerate(dict.fromkeys([s[6:] for s in sorted(suivis) if isinstance(s,str) and s.startswith("theme:")]+
                    ["Graphes","Python","Intelligence artificielle","Bases de données","Visualisation"])):
                bouton_theme(mot,"suivi_theme_"+str(i))
    with st.container(key="reseau_questions"):
        st.subheader("Questions récentes")
        questions=list(db.questions.find({},{"titre":1}).sort("_id",-1).limit(3))
        for q in questions:
            st.page_link("pages/Questions.py",label=q["titre"],query_params={"question":str(q["_id"])})
        if not questions:
            st.caption("Posez une question de recherche aux membres du réseau.")
        st.page_link("pages/Questions.py",label="Toutes les questions",icon=":material/forum:")
