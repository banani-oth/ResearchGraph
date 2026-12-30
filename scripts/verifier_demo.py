"""Contrôle hors ligne des cinq fichiers de démonstration, sans écriture."""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path


def verifier():
    dossier = Path(__file__).resolve().parents[1] / "data"
    tables = {}
    def controle(condition, message):
        if not condition:
            raise ValueError(message)

    for nom, n in {"publications": 1000, "chercheurs": 300, "institutions": 30,
                   "thematiques": 20, "revues": 40}.items():
        docs = json.loads((dossier / (nom + ".json")).read_text(encoding="utf-8-sig"))
        tables[nom] = {d["id"]: d for d in docs}
        controle(len(docs) == len(tables[nom]) == n, f"{nom} : nombre inattendu ou id en double")
    for c in tables["chercheurs"].values():
        controle(c["institution_id"] in tables["institutions"] and c["thematique_id"] in tables["thematiques"], c["id"])
    for r in tables["revues"].values():
        controle(r["thematique_id"] in tables["thematiques"], r["id"])
    publications = tables["publications"]
    annees, paires = Counter(), set()
    citations = signatures = 0
    for k, p in publications.items():
        annees[p["annee"]] += 1
        controle(tables["revues"][p["revue_id"]]["thematique_id"] == p["thematique_id"], k)
        auteurs = set()
        for a in p["auteurs"]:
            controle(tables["chercheurs"][a["id"]]["nom"] == a["nom"], k)
            auteurs.add(a["id"])
        controle(auteurs and len(auteurs) == len(p["auteurs"]), k)
        paires.update(combinations(sorted(auteurs), 2))
        signatures += len(auteurs)
        refs = p["references"]
        controle(len(set(refs)) == len(refs) and all(publications[r]["annee"] < p["annee"] for r in refs), k)
        citations += len(refs)
    controle(annees == {a: 100 for a in range(2016, 2026)}, "Distribution des années")
    controle(citations == 3000, "Nombre de citations inattendu")
    print(f"{sum(map(len, tables.values()))} documents, {signatures} signatures, {citations} citations, {len(paires)} binômes")
    print(f"{signatures + citations + 2 * len(publications) + len(tables['chercheurs'])} relations prévues dans un graphe vide")


if __name__ == "__main__":
    verifier()
