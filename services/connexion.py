"""Formulaires et gestion de la session ResearchGraph."""

import streamlit as st
from pymongo.errors import PyMongoError

from config.mongodb import db
from services.comptes import ErreurCompte, connecter, inscrire, modifier_favori
from services.dashboard_ui import ASSETS


MESSAGES = {
    "nom": ("Indiquez un nom de 2 à 60 caractères.", "Kteb smiytek bin 2 w 60 7arf."),
    "email": ("Saisissez une adresse e-mail valide.", "Kteb adresse e-mail s7i7a."),
    "longueur": ("Choisissez un mot de passe de 12 à 128 caractères.",
                 "Khtar mot de passe bin 12 w 128 7arf."),
    "confirmation": ("Les mots de passe sont différents.", "Les mots de passe machi b7al b7al."),
    "existe": ("Cette adresse est déjà utilisée. Choisissez Se connecter.",
               "Had l’adresse deja msjla. Khtar Dkhol."),
    "identifiants": ("E-mail ou mot de passe incorrect.", "L’e-mail wla mot de passe ghalet."),
    "attente": ("Trop de tentatives. Réessayez dans 5 minutes.", "3awd jarrab mn hna l 5 d9aye9."),
    "base": ("MongoDB est indisponible. Vérifiez la connexion puis réessayez.",
             "Ma 9dernach nconnectiw m3a MongoDB. 3awd jarrab mn b3d."),
}


def deconnecter():
    st.session_state.clear()
    st.query_params.clear()


def basculer(cle):
    st.session_state[cle] = not st.session_state.get(cle, False)


def formulaire():
    st.html(ASSETS / "connexion.css")
    darija = st.session_state.get("darija", False)
    creation = st.session_state.get("creation", False)

    def t(fr, ma):
        return ma if darija else fr

    gauche, droite = st.columns([1, 1.03], gap=None, vertical_alignment="center")
    with gauche:
        st.html(f"""
          <section class="couverture-login">
            <div class="brand"><span class="symbol" aria-hidden="true">hub</span>ResearchGraph</div>
            <div class="accroche">
                <h2>{t("La recherche<br>en réseau.", "Lba7t l3ilmi,<br>bin ydik.")}</h2>
                <p>{t("Explorez les publications et découvrez les liens entre chercheurs.",
                      "9elleb 3la les articles w chouf kifach kaytkhdmo les chercheurs m3a b3diyathom.")}</p>
            </div>
          </section>""")
    with droite, st.container(key="auth"):
        with st.container(horizontal=True, vertical_alignment="center", key="haut_auth"):
            st.html('<div class="mini-logo"><span class="symbol">hub</span>ResearchGraph</div>')
            st.button(t("Darija", "Français"), icon=":material/language:", on_click=basculer, args=("darija",))
        libelle = t("Créer un compte", "Sawb compte") if creation else t("Connexion", "Dkhol l compte dyalk")
        st.html(f'<h1 class="title">{libelle}</h1>')
        with st.form("inscription" if creation else "connexion", border=False):
            if creation:
                nom = st.text_input(t("Nom affiché", "Smiytek"), max_chars=60, autocomplete="name",
                                    icon=":material/person:")
                role_choisi = st.selectbox(
                    t("Rôle du compte", "Rôle dyal lcompte"),
                    ["chercheur", "etudiant"],
                    format_func=lambda r: (t("Chercheur (publier & analyser)", "Chercheur (ncher & analyser)")
                                           if r == "chercheur" else t("Étudiant (lire, commenter & explorer)", "Étudiant (qra & commenti)")),
                )
            email = st.text_input("E-mail", autocomplete="username", placeholder="nom@exemple.com",
                                  max_chars=254, icon=":material/mail:")
            secret = st.text_input("Mot de passe", type="password", icon=":material/lock:",
                                   autocomplete="new-password" if creation else "current-password",
                                   max_chars=128, placeholder=t("12 caractères minimum", "12 7arf 3la l’a9al")
                                   if creation else "")
            if creation:
                confirmation = st.text_input(t("Confirmer le mot de passe", "3awed mot de passe"),
                                             type="password", icon=":material/lock:", max_chars=128,
                                             autocomplete="new-password")
            action = t("Créer mon compte", "Sawb compte dyali") if creation else t("Se connecter", "Dkhol")
            valider = st.form_submit_button(action, width="stretch", type="primary",
                                             icon=":material/arrow_forward:", icon_position="right")
        if valider:
            try:
                profil = (inscrire(db, nom, email, secret, confirmation, role=role_choisi)
                          if creation else connecter(db, email, secret))
            except (ErreurCompte, PyMongoError) as exc:
                cle = str(exc) if isinstance(exc, ErreurCompte) else "base"
                st.error(MESSAGES[cle][int(darija)])
            else:
                st.session_state.clear()
                st.session_state.favoris_fil = profil.pop("favoris")
                st.session_state.compte_actif = profil
                st.session_state.prenom_local = profil["nom"].split()[0]
                st.session_state.langue_bot = "Darija" if darija else "Auto"
                st.rerun()
        with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="center",
                          key="changer_auth"):
            texte = t("Déjà inscrit ?", "3ndek compte ?") if creation else t("Pas encore de compte ?", "Ma 3ndekch compte ?")
            st.html(f"<span>{texte}</span>", width="content")
            st.button(t("Se connecter", "Dkhol") if creation else t("Créer un compte", "Sawb compte"),
                      type="tertiary", on_click=basculer, args=("creation",))


def enregistrer_favori(identifiant):
    favoris = st.session_state.favoris_fil
    try:
        modifier_favori(db, st.session_state.compte_actif["id"], identifiant, identifiant not in favoris)
    except (PyMongoError, ErreurCompte):
        st.toast("Impossible de mettre à jour vos favoris.", icon=":material/error:")
        return
    favoris.symmetric_difference_update([identifiant])
