"""Opérations sociales. Les clés de compte proviennent de la session authentifiée."""
from datetime import datetime, timezone
from bson import ObjectId

PUBLIC = {"nom": 1, "bio": 1, "universite": 1, "specialite": 1, "photo": 1, "role": 1}


def maintenant():
    return datetime.now(timezone.utc)


def membres(base):
    # Pas de mots de passe, d'e-mails, de préférences ni d'historique dans l'annuaire.
    return {p["_id"]: p for p in base.utilisateurs.find({}, {"nom": 1, "specialite": 1, "universite": 1, "role": 1})}


def suivre(base, moi, cible, actif):
    if moi == cible:
        raise ValueError("Vous ne pouvez pas vous suivre.")
    if isinstance(cible, ObjectId) and not base.utilisateurs.find_one({"_id": cible}, {"_id": 1}):
        raise ValueError("Ce membre est introuvable.")
    op = "$addToSet" if actif else "$pull"
    base.utilisateurs.update_one({"_id": moi}, {op: {"suivis": cible}})


def aimer(base, moi, article, actif):
    op = "$addToSet" if actif else "$pull"
    base.reactions.update_one({"_id": article}, {op: {"membres": moi}}, upsert=actif)


def envoyer(base, moi, destinataire, contenu):
    if not isinstance(destinataire, ObjectId) or moi == destinataire or not base.utilisateurs.find_one(
            {"_id": destinataire}, {"_id": 1}):
        raise ValueError("Choisissez un autre membre.")
    if not 1 <= len(contenu.strip()) <= 2000:
        raise ValueError("Le message doit contenir entre 1 et 2 000 caractères.")
    base.messages.insert_one({"de": moi, "a": destinataire, "texte": contenu.strip(),
                              "date": maintenant(), "lu": False})


def conversation(base, moi, autre, limite=50):
    # Les deux sens du même échange, toujours bornés au compte courant.
    filtre = {"$or": [{"de": moi, "a": autre}, {"de": autre, "a": moi}]}
    messages = list(base.messages.find(filtre).sort("_id", -1).limit(limite))
    non_lus = [m["_id"] for m in messages if m["a"] == moi and not m.get("lu")]
    if non_lus:
        base.messages.update_many({"a": moi, "_id": {"$in": non_lus}}, {"$set": {"lu": True}})
    return messages[::-1]


def notifications(base, moi, suivis, depuis):
    # Lecture des événements du fil sans recopier les documents ni les pièces jointes.
    ecrits = {a["_id"]: a["titre"] for a in base.articles_fil.find({"compte_id": moi}, {"titre": 1})}
    nouvelles = []
    filtre = {"compte_id": {"$in": [k for k in suivis if isinstance(k, ObjectId)]}}
    for a in base.articles_fil.find(filtre, {"titre": 1, "date": 1, "compte_id": 1}).sort("date", -1).limit(50):
        nouvelles.append((a["date"], a["compte_id"], "a partagé", a["titre"], a["_id"]))
    if ecrits:
        filtre = {"article": {"$in": list(ecrits)}, "compte_id": {"$ne": moi}}
        for m in base.commentaires_fil.find(filtre).sort("date", -1).limit(50):
            nouvelles.append((m["date"], m.get("compte_id"), "a commenté", ecrits[m["article"]], m["article"]))
    return [(date, auteur, action, titre, identifiant, not depuis or date > depuis)
            for date, auteur, action, titre, identifiant in sorted(nouvelles, key=lambda n: n[0], reverse=True)[:50]]


def distinctions(base, compte):
    articles = list(base.articles_fil.find({"compte_id": compte}, {"_id": 1}))
    ids = [p["_id"] for p in articles]
    likes = sum(len(set(r["membres"]) - {compte}) for r in base.reactions.find({"_id": {"$in": ids}}))
    contributions = base.commentaires_fil.count_documents({"compte_id": compte}) + len(ids)
    badges = []
    if len(ids) >= 5:
        badges.append("Top chercheur")
    if likes >= 3:
        badges.append("Auteur populaire")
    if contributions >= 3:
        badges.append("Contributeur actif")
    return badges, likes


def creer_dossier(base, moi, nom):
    nom = " ".join(nom.split())
    if not 1 <= len(nom) <= 45:
        raise ValueError("Saisissez un nom de dossier de 1 à 45 caractères.")
    r = base.utilisateurs.update_one({"_id": moi, "dossiers.nom": {"$ne": nom}},
                                     {"$push": {"dossiers": {"nom": nom, "ids": []}}})
    if not r.modified_count:
        raise ValueError("Ce nom existe déjà.")


def ranger(base, moi, nom, ids):
    if nom:
        base.utilisateurs.update_one({"_id": moi, "dossiers.nom": nom},
                                     {"$addToSet": {"dossiers.$.ids": {"$each": list(ids)},
                                                    "favoris": {"$each": list(ids)}}})


def trier_dossier(base, moi, nom, ids):
    # La suppression d'un classement ne retire jamais l'article des favoris.
    base.utilisateurs.update_one({"_id": moi, "dossiers.nom": nom},
                                 {"$pull": {"dossiers.$.ids": {"$in": list(ids)}}})
