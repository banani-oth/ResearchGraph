"""Gestion des rôles et des permissions (RBAC) dans ResearchGraph."""
from html import escape

ROLES = ("admin", "chercheur", "etudiant")
ROLES_INSCRIPTION = ("chercheur", "etudiant")

LIBELLES = {
    "admin": "Administrateur",
    "chercheur": "Chercheur",
    "etudiant": "Étudiant",
}

DESCRIPTIONS = {
    "admin": "Accès complet : gestion des rôles, modération des articles et commentaires, publication.",
    "chercheur": "Peut publier, modifier et supprimer ses propres articles, commenter et échanger.",
    "etudiant": "Peut consulter, lire les PDF, commenter, poser des questions, sauvegarder et discuter.",
}

PERMISSIONS = {
    "admin": {
        "publier", "editer_tout", "supprimer_tout", "moderer_commentaires",
        "gerer_roles", "importer_profils", "commenter", "questions",
        "messages", "explorer",
    },
    "chercheur": {
        "publier", "editer_propre", "supprimer_propre", "commenter",
        "questions", "messages", "explorer",
    },
    "etudiant": {
        "commenter", "questions", "messages", "explorer",
    },
}


def normaliser_role(role):
    val = str(role or "").strip().casefold()
    return val if val in ROLES else "chercheur"


def libelle_role(role):
    return LIBELLES[normaliser_role(role)]


def a_permission(role, permission):
    return permission in PERMISSIONS[normaliser_role(role)]


def peut_publier(role):
    return a_permission(role, "publier")


def peut_gerer_roles(role):
    return a_permission(role, "gerer_roles")


def peut_moderer(role):
    return a_permission(role, "moderer_commentaires")


def peut_modifier_article(role, compte_id, article):
    if not article or "date" not in article or article.get("externe"):
        return False
    r = normaliser_role(role)
    if r == "admin":
        return bool(article.get("compte_id"))
    return r == "chercheur" and article.get("compte_id") == compte_id


def peut_supprimer_article(role, compte_id, article):
    if not article or "date" not in article:
        return False
    r = normaliser_role(role)
    if r == "admin":
        return True
    return r == "chercheur" and article.get("compte_id") == compte_id


def badge_role_html(role):
    r = normaliser_role(role)
    couleurs = {
        "admin": ("#ffe3dc", "#99261b"),
        "chercheur": ("#d8f3ea", "#085947"),
        "etudiant": ("#e2ebff", "#1c408c"),
    }
    bg, fg = couleurs[r]
    return (
        f'<span class="role-badge role-{r}" '
        f'style="display:inline-flex;align-items:center;padding:3px 10px;border-radius:99px;'
        f'font-size:12px;font-weight:650;background:{bg};color:{fg}">{escape(LIBELLES[r])}</span>'
    )


def changer_role(base, role_acteur, acteur_id, cible_id, nouveau_role):
    if not peut_gerer_roles(role_acteur):
        raise PermissionError("Action réservée aux administrateurs.")
    role_cible = str(nouveau_role or "").strip().casefold()
    if role_cible not in ROLES:
        raise ValueError("Rôle invalide. Choisissez : admin, chercheur ou etudiant.")
    if acteur_id == cible_id and role_cible != "admin":
        nb_admins = base.utilisateurs.count_documents({"role": "admin"})
        if nb_admins <= 1:
            raise ValueError("Impossible de retirer le rôle du dernier administrateur.")
    res = base.utilisateurs.update_one({"_id": cible_id}, {"$set": {"role": role_cible}})
    if not res.matched_count:
        raise ValueError("Membre introuvable.")
    return role_cible
