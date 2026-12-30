"""Contrôle hors ligne des cinq fichiers du catalogue réel OpenAlex, sans écriture."""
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

    for nom in ("publications", "chercheurs", "institutions", "thematiques", "revues"):
        docs = json.loads((dossier / (nom + ".json")).read_text(encoding="utf-8-sig"))
        tables[nom] = {d["id"]: d for d in docs}
        controle(docs and len(docs) == len(tables[nom]), f"{nom} : vide ou id en double")
    controle(len(tables["chercheurs"]) == 100, f"Attendu 100 chercheurs réels, trouvé {len(tables['chercheurs'])}")
    for c in tables["chercheurs"].values():
        controle(c["institution_id"] in tables["institutions"] and c["thematique_id"] in tables["thematiques"], c["id"])
    for r in tables["revues"].values():
        controle(r["thematique_id"] in tables["thematiques"], r["id"])
    publications = tables["publications"]
    annees, paires = Counter(), set()
    citations = signatures = 0
    for k, p in publications.items():
        annees[p["annee"]] += 1
        controle(p["revue_id"] in tables["revues"] and p["thematique_id"] in tables["thematiques"], k)
        auteurs = set()
        for a in p["auteurs"]:
            controle(tables["chercheurs"][a["id"]]["nom"] == a["nom"], k)
            auteurs.add(a["id"])
        controle(auteurs and len(auteurs) == len(p["auteurs"]), k)
        paires.update(combinations(sorted(auteurs), 2))
        signatures += len(auteurs)
        refs = p["references"]
        controle(len(set(refs)) == len(refs) and all(r in publications and publications[r]["annee"] < p["annee"] for r in refs), k)
        citations += len(refs)
    print(f"{sum(map(len, tables.values()))} documents ({len(tables['chercheurs'])} chercheurs, {len(publications)} publications), {signatures} signatures, {citations} citations internes réelles, {len(paires)} binômes")
    print(f"{signatures + citations + 2 * len(publications) + len(tables['chercheurs'])} relations prévues dans un graphe vide")


if __name__ == "__main__":
    verifier()
