"""Importation idempotente des profils externes (OpenAlex / ResearchGate) dans MongoDB."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

from config.mongodb import db

DATA = Path(__file__).resolve().parents[1] / "data" / "profils_externes.json"


def _parse_date(date_iso, annee):
    try:
        dt = datetime.fromisoformat(str(date_iso))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return datetime(int(annee), 1, 1, tzinfo=timezone.utc)


def importer():
    payload = json.loads(DATA.read_text(encoding="utf-8"))
    profils = payload.get("profils", [])
    publications = payload.get("publications", [])
    affiliations_map = {p["nom"]: ", ".join(p["affiliations"]) for p in profils}

    for profil in profils:
        db.profils_externes.replace_one({"_id": profil["id"]}, {"_id": profil["id"], **profil}, upsert=True)

    db.articles_fil.create_index("empreinte", unique=True, sparse=True)
    for pub in publications:
        auteur_principal = next((nom for nom in pub["auteurs"] if nom in affiliations_map), "")
        doc = {
            "_id": pub["id"],
            "compte_id": None,
            "externe": True,
            "empreinte": sha256(pub["openalex_id"].encode("utf-8")).hexdigest(),
            "titre": pub["titre"],
            "auteurs": ", ".join(pub["auteurs"]),
            "theme": pub["theme_id"],
            "resume": pub["resume"],
            "texte": (
                f"{pub['resume']}\n\n"
                f"Source : {pub['revue']} ({pub['annee']})\n"
                f"Citations indexées (OpenAlex) : {pub['citations']}\n"
                + (f"DOI : https://doi.org/{pub['doi']}\n" if pub.get("doi") else "")
                + (f"Lien libre accès : {pub['oa_url']}\n" if pub.get("oa_url") else "")
            ).strip(),
            "pdf": None,
            "avec_pdf": False,
            "couverture": None,
            "date": _parse_date(pub["date_iso"], pub["annee"]),
            "version": 1,
            "meta": {
                "type": pub["type"],
                "revue": pub["revue"],
                "annee": str(pub["annee"]),
                "doi": pub["doi"],
                "mots": ", ".join(pub["mots_cles"]),
                "langue": pub["langue"],
                "affiliations": affiliations_map.get(auteur_principal, ""),
                "source_url": pub["source"],
                "oa_url": pub["oa_url"],
                "citations": str(pub["citations"]),
                "openalex_id": pub["openalex_id"],
                "is_oa": "Oui" if pub.get("is_oa") else "Non",
            },
        }
        db.articles_fil.replace_one({"_id": doc["_id"]}, doc, upsert=True)

    print(f"profils_externes : {len(profils)} profil(s) importé(s)")
    print(f"articles_fil : {len(publications)} publication(s) importée(s)")


if __name__ == "__main__":
    importer()
