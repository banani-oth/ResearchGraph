"""Compter les publications par pays d’affiliation et par paire de pays."""

from collections import defaultdict
from itertools import combinations


def bilan_geographique(articles, tables, niveau="pays"):
    """Même décompte sans doublons pour un pays ou pour une ville dans son pays."""
    if niveau not in {"pays", "ville"}:
        raise ValueError("Niveau géographique inconnu")
    institutions = tables["institutions"]
    affiliations = {}
    for identifiant, chercheur in tables["chercheurs"].items():
        institution = institutions.get(chercheur.get("institution_id"), {})
        pays = (institution.get("pays") or "").strip()
        ville = (institution.get("ville") or "").strip()
        if pays and (niveau == "pays" or ville):
            affiliations[identifiant] = pays if niveau == "pays" else (ville, pays)
    auteurs = defaultdict(set)
    publications = defaultdict(int)
    partenariats = defaultdict(list)
    internationaux = 0
    incomplets = 0
    for article in articles:
        lieux = set()
        incomplet = False
        for auteur in article["auteurs"]:
            identifiant = auteur["id"]
            nom = affiliations.get(identifiant)
            if not nom:
                incomplet = True
                continue
            auteurs[nom].add(identifiant)
            lieux.add(nom)
        incomplets += int(incomplet)
        pays_distincts = lieux if niveau == "pays" else {p for _, p in lieux}
        internationaux += int(len(pays_distincts) > 1)
        for nom in lieux:
            publications[nom] += 1
        # Un article à trois pays donne trois paires, mais un seul article international.
        for paire in combinations(sorted(lieux), 2):
            partenariats[paire].append(article["id"])

    classement = {
        pays: {"publications": n, "chercheurs": len(auteurs[pays])}
        for pays, n in sorted(publications.items(), key=lambda item: (-item[1], item[0]))
    }
    paires = dict(sorted(partenariats.items(), key=lambda item: (-len(item[1]), item[0])))
    return classement, paires, internationaux, incomplets
