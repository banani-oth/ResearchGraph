"""Comptes du site, distincts des profils de chercheurs du catalogue."""

from datetime import datetime, timedelta, timezone
from hashlib import scrypt
from hmac import compare_digest
import re
from secrets import token_bytes

from pymongo.errors import DuplicateKeyError

from services.roles import ROLES_INSCRIPTION, normaliser_role


class ErreurCompte(ValueError):
    """Code d'erreur traduit par l'interface."""


def _empreinte(mot_de_passe, sel):
    return scrypt(mot_de_passe.encode("utf-8"), salt=sel, n=32768, r=8, p=3,
                  maxmem=64 * 1024**2, dklen=32)


def _profil(document):
    # Seuls les champs utiles à la session sortent du service.
    return {"id": document["_id"], "nom": document["nom"], "email": document["email"],
            "role": normaliser_role(document.get("role")),
            "favoris": set(document.get("favoris", []))}


def inscrire(base, nom, email, mot_de_passe, confirmation, role="chercheur"):
    nom = " ".join(nom.split())
    email = email.strip().casefold()
    role_valide = str(role or "chercheur").strip().casefold()
    if role_valide not in ROLES_INSCRIPTION:
        role_valide = "chercheur"
    if not 2 <= len(nom) <= 60:
        raise ErreurCompte("nom")
    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+", email):
        raise ErreurCompte("email")
    if not 12 <= len(mot_de_passe) <= 128 or not mot_de_passe.strip():
        raise ErreurCompte("longueur")
    if mot_de_passe != confirmation:
        raise ErreurCompte("confirmation")
    base.utilisateurs.create_index("email", unique=True)
    sel = token_bytes(16)
    document = {"nom": nom, "email": email, "role": role_valide, "sel": sel,
                "empreinte": _empreinte(mot_de_passe, sel),
                "creation": datetime.now(timezone.utc), "favoris": []}
    try:
        resultat = base.utilisateurs.insert_one(document)
    except DuplicateKeyError as exc:
        raise ErreurCompte("existe") from exc
    return _profil({**document, "_id": resultat.inserted_id})


def connecter(base, email, mot_de_passe):
    email = email.strip().casefold()
    if not email or not 1 <= len(mot_de_passe) <= 128:
        raise ErreurCompte("identifiants")
    doc = base.utilisateurs.find_one({"email": email})
    maintenant = datetime.now(timezone.utc)
    # MongoDB renvoie les dates en UTC sans fuseau par défaut.
    if doc and doc.get("bloque_jusqua") and doc["bloque_jusqua"].replace(tzinfo=timezone.utc) > maintenant:
        raise ErreurCompte("attente")
    sel = doc["sel"] if doc else token_bytes(16)
    resultat = _empreinte(mot_de_passe, sel)
    if not doc or not compare_digest(resultat, doc["empreinte"]):
        if doc:
            base.utilisateurs.update_one({"_id": doc["_id"]}, {"$inc": {"echecs": 1}})
            verrou = base.utilisateurs.update_one(
                {"_id": doc["_id"], "echecs": {"$gte": 5}},
                {"$set": {"bloque_jusqua": maintenant + timedelta(minutes=5), "echecs": 0}})
            if verrou.modified_count:
                raise ErreurCompte("attente")
        raise ErreurCompte("identifiants")
    base.utilisateurs.update_one({"_id": doc["_id"]}, {"$unset": {"echecs": "", "bloque_jusqua": ""}})
    return _profil(doc)


def modifier_favori(base, compte_id, identifiant, ajouter):
    operateur = "$addToSet" if ajouter else "$pull"
    resultat = base.utilisateurs.update_one({"_id": compte_id}, {operateur: {"favoris": identifiant}})
    if not resultat.matched_count:
        raise ErreurCompte("identifiants")
    if not ajouter:
        base.utilisateurs.update_many({"_id": compte_id, "dossiers": {"$exists": True}},
                                      {"$pull": {"dossiers.$[].ids": identifiant}})
