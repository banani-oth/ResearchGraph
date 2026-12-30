"""Articles partagés et commentaires, séparés du corpus de recherche."""

from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import re
from uuid import uuid4

from PIL import Image, ImageOps
from pymongo.errors import DuplicateKeyError


def vignette(donnees):
    if len(donnees) > 4 * 1024**2:
        raise ValueError("La couverture dépasse 4 Mo.")
    try:
        with Image.open(BytesIO(donnees), formats=["JPEG", "PNG", "WEBP"]) as image:
            if image.width * image.height > 16_000_000:
                raise ValueError("La couverture dépasse 16 mégapixels.")
            image.thumbnail((600, 600))
            sortie = BytesIO()
            ImageOps.exif_transpose(image).convert("RGB").save(sortie, "WEBP", quality=86)
            return sortie.getvalue()
    except (OSError, Image.DecompressionBombError, SyntaxError) as exc:
        raise ValueError("Couverture illisible. Choisissez une image JPG, PNG ou WebP.") from exc


RUBRIQUES = ("Objectif", "Méthodes", "Résultats", "Conclusion")


def preparer_depot(d):
    """Valider les données avant l’aperçu sans rien écrire en base."""
    meta = dict(d["meta"])
    resume = d["resume"].strip()
    if d["structure"]:
        if not all(meta.get(k, "").strip() for k in RUBRIQUES):
            raise ValueError("Complétez les quatre parties du résumé structuré.")
        resume = "\n\n".join(f"{k} — {meta[k].strip()}" for k in RUBRIQUES)
    else:
        for k in RUBRIQUES:
            meta.pop(k, None)
    if meta["type"] == "Article publié en revue" and not meta.get("revue", "").strip():
        raise ValueError("Indiquez la revue de publication à la première étape.")
    return _document(d["titre"], d["auteurs"], d["theme"], resume, d["texte"],
                     d.get("pdf"), d.get("image"), meta)


def correspond(article, terme, themes):
    from unicodedata import normalize, combining
    def normaliser(valeur):
        return "".join(c for c in normalize("NFD", valeur.casefold()) if not combining(c))
    meta = article.get("meta", {})
    champs = [article["titre"], article["auteurs"], article["resume"], themes.get(article["theme"], ""),
              *(meta.get(k, "") for k in ("mots", "revue", "doi", "affiliations"))]
    texte = normaliser(" ".join(champs))
    return all(mot in texte for mot in normaliser(terme).split())


def _document(titre, auteurs, theme, resume, texte, pdf, image, metadata):
    titre, auteurs, resume, texte = (s.strip() for s in (titre, auteurs, resume, texte))
    if not all([titre, auteurs, theme, resume]):
        raise ValueError("Renseignez le titre, les auteurs, la thématique et le résumé.")
    if not texte and not pdf:
        raise ValueError("Ajoutez un PDF ou collez le texte de l’article.")
    meta = {k: str(v).strip() for k, v in (metadata or {}).items() if v and k in {
        "type", "affiliations", "mots", "langue", "revue", "volume", "numero", "pages",
        "references", "doi", "annee", "donnees", "licence", "Objectif", "Méthodes", "Résultats", "Conclusion"}}
    if meta.get("doi"):
        doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", meta["doi"], flags=re.I)
        if not re.fullmatch(r"10\.\d{4,9}/[^\s<>]+", doi):
            raise ValueError("Format DOI invalide. Exemple : 10.1234/article. Laissez le champ vide sans DOI.")
        meta["doi"] = doi
    if pdf is not None:
        if len(pdf) > 10 * 1024**2:
            raise ValueError("Le PDF dépasse 10 Mo.")
        if not pdf.startswith(b"%PDF-") or b"%%EOF" not in pdf[-1024:]:
            raise ValueError("Le fichier ne semble pas être un PDF complet.")
    return {"empreinte": sha256(pdf or texte.encode()).hexdigest(),
           "titre": titre, "auteurs": auteurs, "theme": theme,
           "resume": resume, "texte": texte, "pdf": pdf, "avec_pdf": bool(pdf), "meta": meta,
           "couverture": vignette(image) if image else None}


def _unicite(base, doc):
    # Les anciens articles avaient l'empreinte dans leur clé primaire.
    base.articles_fil.create_index("empreinte", unique=True, sparse=True)
    ancien = "F" + doc["empreinte"]
    if base.articles_fil.find_one({"_id": ancien, "empreinte": {"$exists": False}}, {"_id": 1}) is not None:
        raise ValueError("Ce PDF ou ce texte est déjà dans le fil.")


def publier(base, titre, auteurs, theme, resume, texte="", pdf=None, image=None, *, compte_id=None, metadata=None):
    doc = _document(titre, auteurs, theme, resume, texte, pdf, image, metadata)
    identifiant = "F" + uuid4().hex
    doc.update(_id=identifiant, compte_id=compte_id, date=datetime.now(timezone.utc), version=1)
    try:
        _unicite(base, doc)
        base.articles_fil.insert_one(doc)
    except DuplicateKeyError as exc:
        raise ValueError("Ce PDF ou ce texte est déjà dans le fil.") from exc
    return identifiant


def _filtre(identifiant, compte_id, version):
    if not compte_id or not isinstance(identifiant, str) or not identifiant.startswith("F"):
        raise ValueError("Dépôt inaccessible.")
    return {"_id": identifiant, "compte_id": compte_id,
            "version": version if version else {"$exists": False}}


def modifier(base, identifiant, version, titre, auteurs, theme, resume, texte="", pdf=None, image=None,
             *, compte_id, metadata=None, retirer_pdf=False, retirer_image=False):
    filtre = _filtre(identifiant, compte_id, version)
    ancien = base.articles_fil.find_one(filtre, {"pdf": 1, "couverture": 1})
    if not ancien:
        raise ValueError("Ce dépôt est inaccessible ou a changé. Rouvrez la fiche.")
    if pdf is None and not retirer_pdf:
        pdf = ancien.get("pdf")
    doc = _document(titre, auteurs, theme, resume, texte, pdf, image, metadata)
    if image is None and not retirer_image:
        doc["couverture"] = ancien.get("couverture")
    doc["modifie_le"] = datetime.now(timezone.utc)
    try:
        if "F" + doc["empreinte"] != identifiant:
            _unicite(base, doc)
        resultat = base.articles_fil.update_one(filtre, {"$set": doc, "$inc": {"version": 1}})
    except DuplicateKeyError as exc:
        raise ValueError("Ce PDF ou ce texte est déjà dans le fil.") from exc
    if not resultat.matched_count:
        raise ValueError("Ce dépôt a changé. Rouvrez la fiche.")


def supprimer(base, identifiant, compte_id, version):
    resultat = base.articles_fil.delete_one(_filtre(identifiant, compte_id, version))
    if not resultat.deleted_count:
        raise ValueError("Ce dépôt est inaccessible ou a changé. Rouvrez la fiche.")
    base.commentaires_fil.delete_many({"article": identifiant})
    base.reactions.delete_one({"_id": identifiant})
    base.utilisateurs.update_many({"favoris": identifiant}, {"$pull": {"favoris": identifiant}})
    base.utilisateurs.update_many({"dossiers.ids": identifiant}, {"$pull": {"dossiers.$[].ids": identifiant}})


def supprimer_admin(base, identifiant, role_acteur):
    from services.roles import peut_moderer
    if not peut_moderer(role_acteur):
        raise PermissionError("Action réservée aux administrateurs.")
    if not isinstance(identifiant, str) or not identifiant.startswith("F"):
        raise ValueError("Dépôt inaccessible.")
    resultat = base.articles_fil.delete_one({"_id": identifiant})
    if not resultat.deleted_count:
        raise ValueError("Article introuvable.")
    base.commentaires_fil.delete_many({"article": identifiant})
    base.reactions.delete_one({"_id": identifiant})
    base.utilisateurs.update_many({"favoris": identifiant}, {"$pull": {"favoris": identifiant}})
    base.utilisateurs.update_many({"dossiers.ids": identifiant}, {"$pull": {"dossiers.$[].ids": identifiant}})


def supprimer_commentaire(base, commentaire_id, compte_id, role_acteur):
    from services.roles import peut_moderer
    filtre = {"_id": commentaire_id} if peut_moderer(role_acteur) else {"_id": commentaire_id, "compte_id": compte_id}
    res = base.commentaires_fil.delete_one(filtre)
    if not res.deleted_count:
        raise ValueError("Commentaire introuvable ou non autorisé.")


def commenter(base, article, nom, message, *, compte_id=None):
    if not nom.strip() or not message.strip():
        raise ValueError("Indiquez votre nom et votre commentaire.")
    base.commentaires_fil.insert_one({"article": article, "nom": nom.strip(), "compte_id": compte_id,
                                     "message": message.strip(), "date": datetime.now(timezone.utc)})


def selection_catalogue(tables):
    """Alterner les thématiques au sein de chaque année, des plus récentes aux plus anciennes."""
    ordre = ["T001", "T008", "T020", "T006"]
    rang = {t: i for i, t in enumerate(ordre)}
    compteurs = {}
    articles = []
    for p in sorted(tables["publications"].values(), key=lambda p: p["id"]):
        theme = p["thematique_id"]
        cle = p["annee"], theme
        position = compteurs.get(cle, 0)
        compteurs[cle] = position + 1
        articles.append({"_id": p["id"], "titre": p["titre"], "theme": theme,
                         "auteurs": ", ".join(a["nom"] for a in p["auteurs"]),
                         "resume": p["resume"], "annee": p["annee"],
                         "ordre": (-p["annee"], position, rang.get(theme, 10), theme)})
    return sorted(articles, key=lambda p: p["ordre"])
