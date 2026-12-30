"""Les coordonnées de connexion ne sont jamais incluses dans les profils publics."""
from base64 import b64encode
from html import escape
from io import BytesIO

import streamlit as st
from PIL import Image, ImageOps

from config.mongodb import db
from services.actions import abonnement, favori, moi
from services.dashboard_ui import titre
from services.data_service import catalogue
from services.exports import telecharger
from services.fil import vignette
from services.libre_acces import index_ouvert
from services.lecture import proposer
from services.social import (PUBLIC, conversation, creer_dossier, distinctions, envoyer, maintenant,
                             membres, notifications, ranger, trier_dossier)
from services.roles import (DESCRIPTIONS, LIBELLES, ROLES, badge_role_html, changer_role,
                            libelle_role, normaliser_role, peut_gerer_roles)
from services.fil import supprimer_admin

etat = st.session_state
uid = moi()
tables, _ = catalogue()
comptes = membres(db)
mon_compte = db.utilisateurs.find_one({"_id": uid}, {**PUBLIC, "suivis": 1, "interets": 1,
                                                     "dossiers": 1, "vu_le": 1, "favoris": 1})
if not mon_compte:
    etat.clear()
    st.rerun()
role_actif = normaliser_role(mon_compte.get("role"))
etat.compte_actif["role"] = role_actif
suivis = mon_compte.get("suivis", [])
favoris = mon_compte.get("favoris", [])
themes = tables["thematiques"]
noms = {k: p["nom"] for k, p in comptes.items()}
autres = sorted([k for k in comptes if k != uid], key=noms.get)
vues = ["Mon profil", "Membres", "Messages", "Notifications", "Bibliothèque", "Pour vous"]
if peut_gerer_roles(role_actif):
    vues.append("Administration")
demande = etat.pop("espace_cible", None)
if demande in vues:
    etat["section_espace"] = demande
titre("Mon espace")
vue = st.segmented_control("Mon espace", vues, default=None if "section_espace" in etat else vues[0],
                           key="section_espace", label_visibility="collapsed", required=True)


def choix_membre(label, cle):
    if not autres:
        st.info("Les autres membres apparaîtront ici après leur inscription. Les chercheurs du catalogue sont des profils de démonstration.")
        st.stop()
    cible = etat.pop("destinataire", None)
    options = {str(k): k for k in autres}
    if str(cible) in options:
        etat[cle] = str(cible)
    identifiant = st.selectbox(label, list(options), format_func=lambda k: f"{noms[options[k]]} · {k[-6:]}",
                               key=cle, required=True)
    return options[identifiant]


def profil(personne):
    p = db.utilisateurs.find_one({"_id": personne}, PUBLIC)
    badges, likes = distinctions(db, personne)
    nb = db.utilisateurs.count_documents({"suivis": personne})
    articles = list(db.articles_fil.find({"compte_id": personne}, {"titre": 1, "date": 1}).sort("date", -1))
    with st.container(key="carte_profil", border=True):
        photo = ('<img alt="" class="photo-membre" src="data:image/webp;base64,' +
                 b64encode(p["photo"]).decode() + '">' if p.get("photo") else
                 '<b class="photo-membre">' + escape(p["nom"][0].upper()) + '</b>')
        activite = " · ".join(escape(p[k]) for k in ("specialite", "universite") if p.get(k))
        st.html(f'<div class="profil-membre">{photo}<div><h3>{escape(p["nom"])} {badge_role_html(p.get("role"))}</h3>{activite}'
                f'<div class="mini-stats">{nb} abonné(s) · {len(articles)} publication(s) · {likes} mention(s) J’aime</div></div></div>')
        if p.get("bio"):
            st.text(p["bio"])
        if personne != uid:
            with st.container(horizontal=True):
                abonnement(personne, "suivre_membre_" + str(personne))
                if st.button("Message privé", icon=":material/mail:"):
                    etat.destinataire = personne
                    etat.espace_cible = "Messages"
                    st.rerun()
        if badges:
            st.html('<div class="badges">' + "".join(f"<span>{b}</span>" for b in badges) + "</div>")
        with st.expander("Comment obtenir les badges ?"):
            st.caption("Top chercheur · 5 articles partagés. Auteur populaire · 3 likes reçus des autres membres. Contributeur actif · 3 publications ou commentaires cumulés.")
        st.subheader("Articles partagés")
        if personne == uid:
            st.page_link("pages/Depot.py", label="Reprendre le brouillon" if "brouillon_nouveau" in etat
                         else "Publier un article", icon=":material/add:")
        if not articles:
            st.caption("Aucun article partagé pour le moment.")
        for art in articles:
            st.page_link("pages/6_Fil.py", label=art["date"].strftime("%d/%m/%Y") + " · " + art["titre"],
                         query_params={"article": art["_id"]}, icon=":material/article:")


if vue == vues[0]:
    gauche, droite = st.columns([1, 1.2])
    with gauche:
        profil(uid)
        with st.container(key="carte_suivis"):
            st.subheader("Abonnements")
            if not suivis:
                st.caption("Suivez des membres ou des chercheurs pour personnaliser votre fil.")
            for k in suivis:
                if isinstance(k,str) and k.startswith("auteur:"):
                    st.page_link("pages/Chercheurs.py",label=k[7:],query_params={"auteur":k[7:]})
                elif isinstance(k,str) and k.startswith("theme:"):
                    st.page_link("pages/1_Publications.py",label=k[6:],query_params={"source":"libre","recherche_oa":k[6:]})
                elif k in tables["chercheurs"]:
                    st.page_link("pages/Chercheurs.py", label=tables["chercheurs"][k]["nom"], query_params={"id": k})
                elif k in noms and st.button(noms[k], key="ab_" + str(k)):
                    etat.espace_cible, etat.destinataire = "Membres", k
                    st.rerun()
    with droite, st.container(key="carte_modif"):
        st.subheader("Modifier mon profil")
        with st.form("edition_profil", border=False):
            nom = st.text_input("Nom affiché", mon_compte["nom"], max_chars=60)
            bio = st.text_area("Bio", mon_compte.get("bio", ""), max_chars=500)
            univ = st.text_input("Université ou institution", mon_compte.get("universite", ""), max_chars=120)
            specialite = st.text_input("Spécialité", mon_compte.get("specialite", ""), max_chars=100)
            photo = st.file_uploader("Photo du profil", type=["jpg", "jpeg", "png", "webp"], max_upload_size=4)
            enlever = st.checkbox("Retirer ma photo") if mon_compte.get("photo") else False
            interets = st.multiselect("Centres d’intérêt pour mes recommandations", list(themes),
                                      default=mon_compte.get("interets", []), format_func=lambda k: themes[k]["nom"],
                                      placeholder="Choisir des thèmes…")
            st.caption("Votre nom, photo, bio, établissement, spécialité et vos articles sont visibles par les membres. Vos centres d’intérêt restent privés.")
            valider = st.form_submit_button("Enregistrer le profil", type="primary")
        if valider:
            try:
                if len(nom.strip()) < 2:
                    raise ValueError("Indiquez un nom d’au moins deux caractères.")
                maj = {"nom": nom.strip(), "bio": bio.strip(), "universite": univ.strip(),
                       "specialite": specialite.strip(), "interets": interets}
                if photo:
                    image = Image.open(BytesIO(vignette(photo.getvalue())))
                    tampon = BytesIO()
                    ImageOps.fit(image, (240,240)).save(tampon, "WEBP", quality=85)
                    maj["photo"] = tampon.getvalue()
                elif enlever:
                    maj["photo"] = None
                db.utilisateurs.update_one({"_id": uid}, {"$set": maj})
                etat.compte_actif["nom"] = nom.strip()
                etat.prenom_local = nom.split()[0]
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
elif vue == vues[1]:
    profil(choix_membre("Consulter le profil d’un membre", "profil_public"))
elif vue == vues[2]:
    with st.container(key="carte_messages"):
        non_lus = db.messages.distinct("de", {"a": uid, "lu": False})
        if non_lus:
            st.caption("Messages non lus de " + ", ".join(noms.get(k, "Membre") for k in non_lus))
        autre = choix_membre("Discussion privée avec", "contact")
        @st.fragment(run_every=8)
        def fil_prive():
            limite = etat.setdefault("limite_msg", 50)
            echange = conversation(db, uid, autre, limite)
            if len(echange) == limite and st.button("Voir les messages précédents"):
                etat.limite_msg += 50
                st.rerun(scope="fragment")
            with st.container(height=325, autoscroll=True, border=False):
                if not echange:
                    st.caption("Aucun message dans cette conversation.")
                for m in echange:
                    style = "demande" if m["de"] == uid else "reponse"
                    date = m["date"].strftime("%d/%m · %H:%M UTC")
                    st.html(f'<div class="bulle {style}">{escape(m["texte"])}<br><small>{date}</small></div>')
            texte = st.chat_input("Votre message…", max_chars=2000, key="msg_" + str(autre))
            if texte and texte.strip():
                envoyer(db, uid, autre, texte)
                st.rerun(scope="fragment")
        fil_prive()
elif vue == vues[3]:
    with st.container(key="carte_notifications"):
        date_lecture = maintenant()
        events = notifications(db, uid, suivis, mon_compte.get("vu_le"))
        if st.button("Tout marquer comme lu", disabled=not any(e[-1] for e in events)):
            db.utilisateurs.update_one({"_id": uid}, {"$set": {"vu_le": date_lecture}})
            st.rerun()
        if not events:
            st.caption("Les publications des membres suivis et les commentaires sur vos articles apparaîtront ici.")
        for date, auteur, action, libelle, art_id, nouveau in events:
            st.text(("●  " if nouveau else "") + noms.get(auteur, "Un membre") + " " + action + " · " + date.strftime("%d/%m/%Y %H:%M UTC"))
            st.page_link("pages/6_Fil.py", label=libelle, query_params={"article": art_id})
elif vue == vues[4]:
    with st.container(key="carte_bibliotheque"):
        dossiers = {d["nom"]: d["ids"] for d in mon_compte.get("dossiers", [])}
        with st.form("creer_dossier", clear_on_submit=True, border=False):
            nom = st.text_input("Nouveau dossier", max_chars=45, placeholder="Ex. Mémoire de fin d’études")
            if st.form_submit_button("Créer le dossier", icon=":material/create_new_folder:"):
                try:
                    creer_dossier(db, uid, nom)
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
        titres = {p["id"]: p["titre"] for p in tables["publications"].values() if p["id"] in favoris}
        titres.update({k: p["titre"] for k, p in index_ouvert().items() if k in favoris})
        titres.update({a["_id"]: a["titre"] for a in db.articles_fil.find({"_id": {"$in": favoris}}, {"titre": 1})})
        dossier = st.selectbox("Afficher", [None, *dossiers], format_func=lambda k: k or "Tous les favoris")
        ids = [k for k in (dossiers[dossier] if dossier else favoris) if k in titres]
        if titres and dossiers:
            a_ranger = st.multiselect("Choisir les articles à classer", list(titres), format_func=titres.get,
                                      placeholder="Choisir des articles…")
            destination = st.selectbox("Dossier de destination", list(dossiers))
            if st.button("Ajouter au dossier", disabled=not a_ranger, type="primary"):
                ranger(db, uid, destination, a_ranger)
                st.rerun()
            if dossier and st.button("Enlever la sélection du dossier", disabled=not a_ranger):
                trier_dossier(db, uid, dossier, a_ranger)
                st.rerun()
        if not ids:
            st.caption("Aucun article ici. Enregistrez des publications dans le fil ou le catalogue.")
        telecharger([{"Identifiant": k[:12], "Titre": titres[k]} for k in ids], dossier or "Favoris", "bibliotheque")
        for k in ids:
            with st.container(horizontal=True, vertical_alignment="center"):
                st.page_link("pages/6_Fil.py" if k.startswith("F") else "pages/1_Publications.py",
                             label=titres[k], query_params={"article": k}, width="stretch")
                favori(k, "bib_" + k)
elif vue == "Administration" and peut_gerer_roles(role_actif):
    with st.container(key="carte_admin", border=True):
        st.subheader("Gestion des rôles & Modération")
        st.caption("Attribuez les rôles (Administrateur, Chercheur, Étudiant) et modérez les articles du fil.")
        tous_users = list(db.utilisateurs.find({}, {"nom": 1, "email": 1, "role": 1, "creation": 1}).sort("creation", -1))
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Admins", sum(1 for u in tous_users if normaliser_role(u.get("role")) == "admin"))
        c2.metric("Chercheurs", sum(1 for u in tous_users if normaliser_role(u.get("role")) == "chercheur"))
        c3.metric("Étudiants", sum(1 for u in tous_users if normaliser_role(u.get("role")) == "etudiant"))
        c4.metric("Articles fil", db.articles_fil.count_documents({}))
        with st.expander("Permissions par rôle"):
            for r in ROLES:
                st.markdown(f"**{LIBELLES[r]}** (`{r}`) — {DESCRIPTIONS[r]}")
        st.subheader("Membres inscrits")
        for u in tous_users:
            r_actuel = normaliser_role(u.get("role"))
            u_id = u["_id"]
            with st.container(horizontal=True, vertical_alignment="center", border=True, key=f"adm_u_{u_id}"):
                st.html(f'<div style="flex:1"><b>{escape(u["nom"])}</b> · <small>{escape(u["email"])}</small><br>{badge_role_html(r_actuel)}</div>')
                nouveau = st.selectbox("Rôle", list(ROLES), index=ROLES.index(r_actuel),
                                       format_func=libelle_role, key=f"role_sel_{u_id}",
                                       label_visibility="collapsed", width=180)
                if st.button("Appliquer", key=f"role_btn_{u_id}", type="primary", disabled=(nouveau == r_actuel)):
                    try:
                        changer_role(db, role_actif, uid, u_id, nouveau)
                        st.toast(f"Rôle mis à jour : {u['nom']} → {libelle_role(nouveau)}")
                        st.rerun()
                    except (ValueError, PermissionError) as exc:
                        st.error(str(exc))
        st.subheader("Modération des articles du fil")
        recents_fil = list(db.articles_fil.find({}, {"titre": 1, "auteurs": 1, "date": 1, "externe": 1, "compte_id": 1}).sort("date", -1).limit(20))
        for art in recents_fil:
            tag_src = "OpenAlex" if art.get("externe") else noms.get(art.get("compte_id"), "Membre")
            with st.container(horizontal=True, vertical_alignment="center", key=f"adm_a_{art['_id']}"):
                st.page_link("pages/6_Fil.py", label=f"{art['titre']} ({tag_src})",
                             query_params={"article": art["_id"]}, width="stretch")
                if st.button("Supprimer", key=f"adm_del_{art['_id']}", icon=":material/delete:"):
                    try:
                        supprimer_admin(db, art["_id"], role_actif)
                        st.toast("Article supprimé.")
                        st.rerun()
                    except (ValueError, PermissionError) as exc:
                        st.error(str(exc))
else:
    with st.container(key="carte_pour_vous"):
        st.subheader("Articles recommandés")
        choix = st.multiselect("Mes thèmes", list(themes), default=mon_compte.get("interets", []),
                               format_func=lambda k: themes[k]["nom"], placeholder="Choisir des thèmes…")
        if st.button("Enregistrer mes intérêts"):
            db.utilisateurs.update_one({"_id": uid}, {"$set": {"interets": choix}})
            st.toast("Intérêts enregistrés")
        st.caption("La sélection utilise vos thèmes, abonnements et favoris. Sans préférences, elle affiche les articles les plus cités.")
        for _, p, raisons in proposer(tables, choix, favoris, suivis):
            with st.container(horizontal=True, vertical_alignment="center"):
                st.page_link("pages/1_Publications.py", label=p["titre"], query_params={"article": p["id"]},
                             width="stretch", icon=":material/article:")
                favori(p["id"], "reco_" + p["id"])
            st.caption(str(p["annee"]) + " · " + raisons)
