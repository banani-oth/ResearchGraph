"""Indicateurs de collaboration et vues calculées sur la projection du catalogue."""
from collections import Counter, defaultdict
from itertools import combinations

import networkx as nx


def classement(tables, citations, niveau, annee=None):
    chercheurs, instituts = tables["chercheurs"], tables["institutions"]
    noms, articles, auteurs, partenaires = {}, defaultdict(set), defaultdict(set), defaultdict(set)
    for p in tables["publications"].values():
        if annee and p["annee"] != annee:
            continue
        groupe = set()
        for a in p["auteurs"]:
            c = chercheurs[a["id"]]
            inst = instituts[c["institution_id"]]
            ident, nom = {"Chercheurs": (c["id"], c["nom"]),
                          "Institutions": (inst["id"], inst["nom"]),
                          "Pays": (inst["pays"], inst["pays"])}[niveau]
            noms[ident] = nom
            groupe.add(ident)
            articles[ident].add(p["id"])
            auteurs[ident].add(c["id"])
        for cle in groupe:
            partenaires[cle].update(groupe - {cle})
    lignes = []
    for i, nom in noms.items():
        scores = sorted((citations.in_degree(k) if k in citations else 0 for k in articles[i]), reverse=True)
        h = sum(v >= rang for rang, v in enumerate(scores, 1))
        ligne = {"ID": i, "Nom": nom, "Publications": len(scores), "Citations": sum(scores),
                 "Partenaires": len(partenaires[i]), "Indice h": h}
        if niveau != "Chercheurs":
            ligne["Chercheurs"] = len(auteurs[i])
        lignes.append(ligne)
    return lignes


def chemin(graphe, origine, destination, publications):
    if not nx.has_path(graphe, origine, destination):
        return [], []
    noeuds = nx.shortest_path(graphe, origine, destination)
    liens = []
    for debut, fin in zip(noeuds, noeuds[1:]):
        communs = [p for p in publications if {debut, fin} <= {a["id"] for a in p["auteurs"]}]
        liens.append((debut, fin, sorted(communs, key=lambda p: (-p["annee"], p["id"]))))
    return noeuds, liens


def predire(graphe, identifiant, limite=10):
    """Score de proximité structurelle, pas une probabilité calibrée."""
    def jaccard(a, b):
        return len(a & b) / len(a | b) if a or b else 0
    voisins = set(graphe[identifiant])
    themes = graphe.nodes[identifiant]["themes"]
    lignes = []
    for k in graphe:
        if k == identifiant or k in voisins:
            continue
        autres = set(graphe[k])
        communs = voisins & autres
        domaines = graphe.nodes[k]["themes"]
        score = .55 * jaccard(themes, domaines) + .45 * jaccard(voisins, autres)
        if score:
            lignes.append({"ID": k, "Chercheur": graphe.nodes[k]["nom"],
                           "Score / 100": round(100 * score, 2),
                           "Co-auteurs communs": len(communs),
                           "Thèmes communs": ", ".join(sorted(themes & domaines)) or "—"})
    return sorted(lignes, key=lambda r: (-r["Score / 100"], r["ID"]))[:limite]


def graphe_lecture(tables, citations, chercheur, limite=20):
    """Voisinage en trois dimensions, avec direction explicite des citations."""
    publications = tables["publications"]
    propres = sorted((p for p in publications.values() if any(a["id"] == chercheur for a in p["auteurs"])),
                     key=lambda p: (-p["annee"], p["id"]))[:limite]
    noms = {chercheur: tables["chercheurs"][chercheur]["nom"]}
    liens = []
    for p in propres:
        noms[p["id"]] = p["titre"]
        for a in p["auteurs"]:
            noms[a["id"]] = a["nom"]
            liens.append([a["id"], p["id"], "A écrit"])
    for p in propres:
        for ref in sorted(citations.successors(p["id"]) if p["id"] in citations else ()):
            if ref in publications:
                noms[ref] = publications[ref]["titre"]
                liens.append([p["id"], ref, "Cite"])
    graphe = nx.Graph()
    graphe.add_nodes_from(noms)
    graphe.add_edges_from((a, b) for a, b, _ in liens)
    pos = nx.spring_layout(graphe, dim=3, seed=42, iterations=65)
    noeuds = [[k, nom, *pos[k].tolist(), 0 if k == chercheur else 1 if k.startswith("C") else 2]
              for k, nom in noms.items()]
    return {"nodes": noeuds, "edges": liens}


def chronologie(tables, graphe):
    """Positions stables, poids cumulé calculé seulement avec les articles déjà parus."""
    pos = nx.spring_layout(graphe, dim=3, seed=8, iterations=35)
    noeuds = [[k, graphe.nodes[k]["nom"], *pos[k].tolist(), 1] for k in graphe]
    par_an = defaultdict(list)
    for p in tables["publications"].values():
        par_an[p["annee"]].append(sorted(a["id"] for a in p["auteurs"]))
    frames, actifs, poids, n = [], set(), Counter(), 0
    debut_an = min(par_an) if par_an else 2016
    fin_an = max(par_an) if par_an else 2026
    for annee in range(debut_an, fin_an + 1):
        for auteurs in par_an[annee]:
            n += 1
            actifs.update(auteurs)
            poids.update(combinations(auteurs, 2))
        frames.append({"year": annee, "count": n, "active": sorted(actifs),
                       "edges": [[a, b, w] for (a, b), w in poids.items()]})
    return {"nodes": noeuds, "frames": frames}
