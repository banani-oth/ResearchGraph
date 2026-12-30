"""Recherche locale, citations et aide à la lecture. Aucun appel à une API distante."""
from collections import Counter
from io import BytesIO
from math import log
import re

from pypdf import PdfReader

from services.assistant import normaliser

STOP = set("""a au aux avec dans de des du en et la les le un une ce ces se ou je d l sur pour par
les quels quelles quel quelle montre moi donne liste trouve cherche rechercher recherche qui que
quels dont sont est ai articles article publication publications papiers papier plus top premiers
travaux the of on to and for what is are how can show me by from in
sont comment combien son sa ses cet cette ici entre explique presente
cites cite citees recentes recents dernieres derniers auteur auteurs chercheur chercheurs
chno chnou ch7al ach chkoun wach f fi mn dyal dial li lya liya 3tini wrini bghit 3la
had hadchi kifach kayn kaynin chrah chre7 kaygol kaygoul 3afak oula w document pdf texte
شنو في على من و ما هو هي هذا هاد شحال ديال اللي كيفاش المقال الملف""".split())
ALIAS = {"ia": "intelligence artificielle", "ai": "intelligence artificielle",
         "ml": "machine learning", "nlp": "traitement langage naturel", "iot": "internet objets",
         "cybersecurity": "cybersecurite", "robotics": "robotique",
         "s7a": "sante", "health": "sante", "الصحة": "sante", "المغرب": "maroc",
         "الذكاء": "intelligence", "الاصطناعي": "artificielle", "ta3lim": "education",
         "mghrib": "maroc", "lmghrib": "maroc", "lmaghrib": "maroc",
         "budget": "budget", "taman": "prix", "hadaf": "objectif", "natija": "resultat",
         "ch7al": "combien"}


def termes(texte):
    resultat = set()
    for brut in normaliser(texte).split():
        if brut in STOP and brut not in ALIAS:
            continue
        for m in ALIAS.get(brut, brut).split():
            if m in STOP or len(m) == 1 and not m.isnumeric():
                continue
            resultat.add(m.rstrip("s") if len(m) > 4 and not m.endswith(("ss", "is", "us")) else m)
    return resultat


def rechercher(articles, question, tables):
    """Contraintes lexicales, plage d'années et tri par citations en langage naturel."""
    if not question.strip():
        return sorted(articles, key=lambda p: (-p["annee"], p["id"]))
    q = normaliser(question)
    plage = re.search(r"\b(19\d\d|20\d\d) (?:a|et|w|jusqu a|to) (19\d\d|20\d\d)\b", q)
    borne = re.search(r"\b(avant|apres|depuis|9bel|men ba3d) (\d{4})\b", q)
    mots = termes(q.replace(plage[0], "") if plage else q.replace(borne[0], "") if borne else q)
    mots -= {"sujet", "autour", "portant", "concerne", "publie", "publiee", "annee", "domaine", "theme",
             "thematique", "classe", "classement", "kteb", "ktebhom", "nechro", "liste", "programme"}
    tri = bool(re.search(r"\b(cite\w*|citation\w*|tcitaw|kaytcitaw)\b", q))
    if tri:
        mots -= {"citation", "tcitaw", "kaytcitaw", "akter", "aktar", "kter"}
    n = re.search(r"\b(?:top|les|3tini) (\d{1,2})\b", q)
    if n:
        mots.discard(n[1])
    compte = Counter(r for p in tables["publications"].values() for r in p["references"]) if tri else {}
    resultats = []
    for p in articles:
        an = p["annee"]
        if plage and not int(plage[1]) <= an <= int(plage[2]):
            continue
        if borne:
            limite = int(borne[2])
            if not (an < limite if borne[1] in ("avant", "9bel") else an >= limite if borne[1] == "depuis" else an > limite):
                continue
        infos = [p["id"], str(an), p["titre"], *p["mots_cles"], tables["revues"][p["revue_id"]]["nom"]]
        for a in p["auteurs"]:
            inst = tables["institutions"][tables["chercheurs"][a["id"]]["institution_id"]]
            infos.extend([a["nom"], a["id"], inst["nom"], inst["ville"], inst["pays"]])
        if not mots or mots <= termes(" ".join(infos)):
            resultats.append(p)
    resultats.sort(key=lambda p: (-compte.get(p["id"], 0), -p["annee"], p["id"]))
    return resultats[:int(n[1])] if n else resultats


def similaires(p, publications, limite=5):
    refs = set(p["references"])
    scores = []
    for a in publications:
        if a["id"] == p["id"]:
            continue
        commun = set(a["mots_cles"]) & set(p["mots_cles"])
        direct = p["id"] in a["references"] or a["id"] in refs
        partages = len(refs & set(a["references"]))
        score = 4 * (a["thematique_id"] == p["thematique_id"]) + len(commun) + 3 * direct + min(partages, 3)
        if score:
            motifs = sorted(commun)
            if not motifs and a["thematique_id"] == p["thematique_id"]:
                motifs.append("Même thématique")
            if direct:
                motifs.append("citation directe")
            if partages:
                motifs.append(f"{partages} référence(s) en commun")
            scores.append((score, a, " · ".join(motifs)))
    return sorted(scores, key=lambda x: (-x[0], -x[1]["annee"], x[1]["id"]))[:limite]


def proposer(tables, themes, favoris, suivis, limite=12):
    pub = tables["publications"]
    preferences = Counter()
    refs, mots = set(), Counter()
    for k in favoris:
        if k in pub:
            preferences[pub[k]["thematique_id"]] += 1
            refs.update(pub[k]["references"])
            mots.update(pub[k]["mots_cles"][1:])
    citations = Counter(r for p in pub.values() for r in p["references"])
    scores = []
    for k, p in pub.items():
        if k in favoris:
            continue
        sujet = p["thematique_id"]
        raisons = []
        score = min(3, sum(mots[m] for m in p["mots_cles"][1:]))
        if score:
            raisons.append("Mots-clés de vos favoris")
        if sujet in themes:
            score += 7
            raisons.append(tables["thematiques"][sujet]["nom"])
        if sujet in preferences:
            score += min(5, preferences[sujet]+2)
            raisons.append("Thématique enregistrée")
        if any(a["id"] in suivis for a in p["auteurs"]):
            score += 6
            raisons.append("Chercheur suivi")
        if k in refs or set(p["references"]) & set(favoris):
            score += 4
            raisons.append("Lien de citation")
        if score or not (themes or preferences or any(c in tables["chercheurs"] for c in suivis)):
            scores.append((score, p, " · ".join(raisons) or "Les plus cités du catalogue"))
    return sorted(scores, key=lambda x: (-x[0], -citations[x[1]["id"]], x[1]["id"]))[:limite]


def extraire_pdf(blob):
    if not blob.startswith(b"%PDF-") or len(blob) > 10 * 1024**2:
        raise ValueError("Choisissez un fichier PDF de 10 Mo maximum.")
    try:
        reader = PdfReader(BytesIO(blob))
        if reader.is_encrypted or len(reader.pages) > 120:
            raise ValueError
        textes = []
        n = 0
        for page in reader.pages:
            texte = page.extract_text() or ""
            n += len(texte)
            if n > 700_000:
                raise ValueError
            textes.append(texte)
    except Exception as exc:
        raise ValueError("PDF illisible, protégé ou trop long. Utilisez un PDF texte non protégé de 120 pages maximum.") from exc
    if not any(t.strip() for t in textes):
        raise ValueError("Aucun texte détecté. Les documents scannés nécessitent une reconnaissance de texte (OCR).")
    return textes


def phrases(pages):
    for no, texte in enumerate(pages, 1):
        texte = re.sub(r"(\w)-\n(\w)", r"\1\2", texte)
        for phrase in re.split(r"(?<=[.!?؟])\s+|\n\s*\n", texte):
            phrase = " ".join(phrase.split())
            for i in range(0, len(phrase), 530):
                passage = phrase[i:i+530]
                if len(passage) >= 5:
                    yield no, passage


def passages(pages, question="", limite=3):
    """Phrases attestées et paginées, jamais de réponse générée hors du document."""
    items = [(n, p, termes(p)) for n, p in phrases(pages)]
    if not items:
        return []
    mots = termes(question)
    df = Counter(m for _, _, sac in items for m in sac)
    resume = not question.strip()
    if not resume and not mots:
        return []
    scores = []
    for i, (n, p, sac) in enumerate(items):
        if resume:
            score = sum(log(1 + df[m]) for m in sac) / max(1, len(sac))**.7
            score *= 1.4 if i == 0 or re.search(r"conclu|resultat|objectif|montr|finding", normaliser(p)) else 1
        else:
            intersection = sac & mots
            if not intersection or len(intersection) < len(mots)*.55:
                continue
            score = sum(1 + log((len(items)+1)/(1+df[m])) for m in intersection) / (1+len(sac)*.01)
        scores.append((score, i, n, p))
    retenus, vus = [], set()
    for _, i, n, p in sorted(scores, key=lambda x: (-x[0], x[1])):
        if p not in vus:
            retenus.append((i, n, p))
            vus.add(p)
        if len(retenus) == limite:
            break
    return [(n, p) for _, n, p in (sorted(retenus) if resume else retenus)]


def synthese(pages, darija=False):
    extraits = passages(pages)
    if not extraits:
        return "Ma l9itch texte kafi bach nlekhes." if darija else "Texte insuffisant pour un résumé."
    mots = Counter(m for _, s in phrases(pages) for m in sorted(termes(s)) if len(m) >= 4 and not m.isnumeric())
    cles = ", ".join(m for m, _ in mots.most_common(5))
    intro = ("Hadi kholasa b l3ibarat l’asliya." if darija else "Passages essentiels du texte original")
    if cles:
        intro = ("Lkelmat l’asasiya · " if darija else "Mots-clés · ") + cles + "\n" + intro
    return intro + "\n\n" + "\n\n".join(f"p. {n} · {p}" for n, p in extraits)


def bref(p, darija=False):
    cles = p.get("mots_cles", [])
    meta = p.get("meta", {})
    if meta.get("Objectif"):
        rubriques = [("Objectif", "Ach bghaw y3rfo"), ("Méthodes", "Kifach khdmo"),
                     ("Résultats", "Ach l9aw"), ("Conclusion", "Ach stantjo")]
        return "\n\n".join((ma if darija else fr) + " · " + next(
            (s for _, s in phrases([meta[fr]])), meta[fr]) for fr, ma in rubriques if meta.get(fr))
    if len(cles) == 3 and p["resume"].startswith("Cette étude compare plusieurs approches"):
        domaine, axe, secteur = cles
        if darija:
            return f"Had lba7t kay9aren bin toro9 mokhtalfa f {domaine}, b données dyal {secteur}. L’objectif howa ychouf lfar9 bin had toro9 f {axe}."
        return f"L’étude compare des méthodes en {domaine.lower()} à partir de données sur {secteur}. Elle évalue {axe}."
    return synthese([p.get("texte") or p["resume"]], darija)


def citation(titre, auteurs, annee, revue="", doi="", identifiant="", volume="", numero="", pages=""):
    champs = {"title": titre, "author": " and ".join(auteurs), "year": annee, "journal": revue,
              "volume": volume, "number": numero, "pages": pages, "doi": doi}
    def nettoyer(val):
        return str(val).replace("{", "").replace("}", "").replace("\\", "").replace("&", r"\&").replace("%", r"\%")
    entree = "article" if revue else "misc"
    bib = "@" + entree + "{rg" + identifiant[:12] + ",\n" + ",\n".join(
        "  " + k + " = {" + nettoyer(v) + "}" for k, v in champs.items() if v) + "\n}"
    source = ", ".join(str(v) for v in [revue, volume + ("(" + numero + ")" if numero else ""), pages] if v)
    texte = f"{', '.join(auteurs)} ({annee}). {titre}." + (f" {source}." if source else "")
    return texte + (" https://doi.org/" + doi if doi else ""), bib
