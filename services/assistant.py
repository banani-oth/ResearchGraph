"""Assistant local. Sources autorisées : le catalogue et les écrans de ResearchGraph."""

from collections import Counter
from dataclasses import dataclass, field
import re
import unicodedata

from services.geographie import bilan_geographique


@dataclass
class Reponse:
    texte: str
    page: str = ""
    parametres: dict = field(default_factory=dict)
    langue: str = "Français"
    sujet: str = ""
    filtre_temps: str = ""


def normaliser(texte):
    texte = unicodedata.normalize("NFKD", texte.casefold())
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+|[\u0621-\u064a]+", texte))


def langue_question(question, choix, precedente):
    if choix in ("Darija", "Français"):
        return choix
    if re.search(r"[\u0621-\u064a]|\b(sla+m|salam|slm|labas|ch[7h]al|che?7al|chno|chnu|ach|"
                 r"3tini|3afak|3lach|chkon|chkoun|chkun|wach|kifach|kifash|kayn\w*|fin|"
                 r"bghi\w*|dyal\w*|dial\w*|liya|chre[7h]|werini|wrini|dir|darija|achmen|w|"
                 r"choukran|chokran|n9der|nlo7|had|mn|aktar|kter|m3a|f)\b", question):
        return "Darija"
    if re.search(r"\b(bonjour|salut|merci|comment|combien|donne|quel\w*|qui|est|les|des|en|"
                 r"explique|quels|francais|affiche|je|ou|montre|quoi|ses|dans|sur|filtre\w*)\b", question):
        return "Français"
    return precedente or "Français"


STOP_FILTRE = {
    "les", "des", "dans", "une", "un", "le", "la", "de", "du", "au", "aux", "en",
    "sur", "sous", "par", "pour", "avec", "sans", "et", "ou", "qui", "que", "quoi",
    "est", "sont", "mes", "mon", "ton", "son", "ses", "cette", "cet", "ces", "plus",
    "moins", "tous", "tout", "toutes", "donne", "moi", "affiche", "montre", "liste",
    "filtrer", "filtre", "filtrez", "cherche", "chercher", "trouve", "trouver",
    "article", "articles", "publication", "publications", "papier", "papiers",
    "mot", "mots", "cle", "cles", "tag", "tags", "acces", "libre", "open", "access",
    "pdf", "original", "texte", "integral", "reel", "reels", "reelle", "reelles",
    "top", "recent", "recents", "recente", "recentes", "dernier", "derniers",
    "cite", "cites", "citee", "citees", "citations", "depuis", "avant", "apres",
    "entre", "jusqu", "annee", "annees", "bghit", "3tini", "wrini", "werini",
    "3la", "dyal", "dial", "f", "fi", "mn", "li", "had", "l3am", "chi", "want",
    "the", "and", "for", "about", "find", "show", "filter", "list", "with",
}


def _racine(mot):
    if len(mot) > 4 and mot.endswith("s") and not mot.endswith(("ss", "is", "us")):
        return mot[:-1]
    return mot


def _filtre_annees(q):
    """Retourne (annee_min, annee_max, libelle, expr_a_retirer)."""
    m = re.search(r"\b(?:entre )?((?:19|20)\d{2}) (?:a|et|jusqu a|to|w) ((?:19|20)\d{2})\b", q)
    if m:
        a, b = sorted((int(m[1]), int(m[2])))
        return a, b, f"{a}–{b}", m[0]
    m = re.search(r"\b((?:19|20)\d{2}) ((?:19|20)\d{2})\b", q)
    if m:
        a, b = sorted((int(m[1]), int(m[2])))
        return a, b, f"{a}–{b}", m[0]
    m = re.search(r"\b(?:depuis|a partir de|men|mn) ((?:19|20)\d{2})\b", q)
    if m:
        a = int(m[1])
        return a, None, f"depuis {a}", m[0]
    m = re.search(r"\b(?:apres|men ba3d) ((?:19|20)\d{2})\b", q)
    if m:
        a = int(m[1])
        return a + 1, None, f"après {a}", m[0]
    m = re.search(r"\b(?:avant|9bel) ((?:19|20)\d{2})\b", q)
    if m:
        a = int(m[1])
        return None, a - 1, f"avant {a}", m[0]
    m = re.search(r"\b(?:jusqu a|jusque|heta l) ((?:19|20)\d{2})\b", q)
    if m:
        a = int(m[1])
        return None, a, f"jusqu’à {a}", m[0]
    m = re.search(r"\b((?:19|20)\d{2})\b", q)
    if m:
        a = int(m[1])
        return a, a, str(a), m[0]
    return None, None, "", ""


def _editeur_oa(q):
    if re.search(r"\bjoss\b", q):
        return "JOSS"
    if re.search(r"\bacl(?: anthology)?\b", q):
        return "ACL Anthology"
    if re.search(r"\bplos(?: digital health)?\b", q):
        return "PLOS"
    return None


def _extraire_mots_sujet(q, expr_temps=""):
    base = q.replace(expr_temps, " ") if expr_temps else q
    for motif in (
        r"\b(?:articles?|publications?) (?:sur|3la|حول|a propos de|avec le mot cle|avec les mots cles|par mot cle|de|en|dans|par) (.+)",
        r"\b(?:filtrer?|filtrez?) (?:les |des )?(?:articles?|publications?)?(?: par| sur| en| avec| 3la)? (.+)",
        r"\b(?:cherche|chercher|trouve|trouver|donne moi|montre moi|affiche) (?:les |des )?(?:articles?|publications?)?(?: sur| par| en| avec| 3la)? (.+)",
    ):
        m = re.search(motif, base)
        if m:
            base = m[1]
            break
    mots = []
    for mot in base.split():
        if mot in STOP_FILTRE or mot.isdigit() or len(mot) <= 2:
            continue
        if mot not in mots:
            mots.append(mot)
    return mots


# Chaque indication renvoie à une action ou une analyse réellement accessible.
AIDE = [
    (r"chat pdf|chat avec un pdf|lire un pdf|discussion pdf|discuter avec un pdf|resume du pdf|nswel.*pdf|swel.*pdf|pdf dyali",
     "lecturepdf", "Ouvrez Analyses → Discuter avec un PDF. Importez un PDF texte puis posez une question. Les extraits affichent leur numéro de page et restent privés.",
     "Sir l Analyses → Discuter avec un PDF, zid fichier fih texte w swel. Ghadi yban lik l’extrait m3a numéro dyal page, bla ma tncher PDF."),
    (r"graphe 3d|graph 3d|chemin le plus court|shortest path|chronologie|timeline|predictions?|comparaison|n9aren|a9sar chemin",
     "exploration", "Ouvrez Analyses → Explorer le réseau. Vous pouvez choisir deux chercheurs pour trouver leur chemin ou comparer leurs publications. La chronologie anime les collaborations de 2016 à 2025.",
     "Sir l Analyses → Explorer le réseau. Khtar jouj chercheurs bach tchouf a9sar chemin wla t9aren les publications. Chronologie katwerik les collaborations mn 2016 l 2025."),
    (r"mode sombre|dark mode|mode clair|light mode",
     "espace", "Ouvrez votre compte en haut à droite et activez ou désactivez « Mode sombre ». Ce choix est enregistré.",
     "Klik 3la l’profil lfo9 3la limn, ch3el wla tfi Mode sombre. L’application kat7fed l’ikhtiyar dyalk."),
    (r"mon profil|profil dyali|badges?|membres|message prive|notifications?|nfollowi|suivre un chercheur",
     "espace", "Ouvrez Mon espace pour modifier votre profil, retrouver vos badges et vos notifications. Dans Membres, choisissez une personne pour la suivre ou lui écrire. Seuls les comptes inscrits peuvent recevoir des messages.",
     "Sir l Mon espace bach tbeddel profil w tchouf badges w notifications. F Membres khtar chi wa7ed bach t-followih wla tsift lih message. Ghir les comptes inscrits kaytweslo b messages."),
    (r"publier|publication d un article|poster|deposer|importer|partager|ajouter un article|"
     r"upload|nlo7|nla7|nposti|npubli\w*|npartagi|nzid|nhot|n7et|n7ot|ننشر|نلوح|نحط|نزيد|pdf",
     "fil", "Dans le Fil scientifique, cliquez sur « Publier un article ». Remplissez le titre, les auteurs, la thématique et le résumé. Joignez un PDF de 10 Mo maximum ou collez le texte, puis cliquez sur « Publier dans le fil ».",
     "Sir l Fil scientifique → Publier un article. 3ammer titre, auteurs, thématique w résumé. Zid PDF dyal 10 Mo maximum wla colle le texte. Klik 3la « Publier dans le fil »."),
    (r"favoris|enregistrer|bookmark|nsauvegardi|المفضلة|bibliotheque|dossiers?",
     "espace", "Enregistrez un article dans vos favoris. Ouvrez le marque-page en haut pour retrouver votre bibliothèque, créer un dossier ou exporter vos articles.",
     "Zid l’article l favoris. Klik 3la l’icône marque-page lfo9, temma t9der tsawb dossier wla t-exporti les articles."),
    (r"commenter|commentaires?|discussion|ncommenti|تعليق",
     "fil", "Ouvrez « Discussion » sous un article du fil. Écrivez votre commentaire, puis cliquez sur « Commenter ». Votre nom sera visible.",
     "Klik 3la « Discussion » ta7t l’article, kteb ta3li9 dyalk w klik 3la « Commenter ». Smiytek ghadi tban."),
    (r"deconnecter|deconnexion|logout|nkhrej|nkhroj|نخرج",
     "accueil", "Ouvrez Mon espace en haut à droite puis choisissez « Se déconnecter ».",
     "Klik 3la l’profil lfo9 3la limn, mn b3d « Se déconnecter »."),
    (r"pagerank|page rank|influence",
     "influence", "Dans Influence, le PageRank tient compte de l’importance des publications qui citent un article. Vous pouvez comparer ce classement au nombre de citations reçues.",
     "F Influence, PageRank kay7seb 7ta l’importance dyal les articles li kaycitiw l’article. T9der t9aren had classement m3a 3adad citations."),
    (r"louvain|communautes?|مجتمعات",
     "communautes", "Louvain regroupe les chercheurs selon leurs co-publications. Le poids de chaque lien correspond au nombre d’articles communs. Choisissez un groupe pour voir ses membres.",
     "Louvain kayjme3 les chercheurs li nechro m3a b3diyathom. Poids dyal kol lien howa ch7al mn article 3ndhom mchtarek. Khtar groupe bach tchouf les membres."),
    (r"jaccard|recommandations?|recommander|partenaires?",
     "recommandations", "Choisissez un chercheur dans Recommandations. Les suggestions excluent ses co-auteurs. Le score de Jaccard divise le nombre de thèmes communs par celui des thèmes distincts des deux profils.",
     "Khtar chercheur f Recommandations. Ghadi tchouf des chercheurs li mazal ma nechroch m3ah. Jaccard kay9sem 3adad thèmes lmochtaraka 3la ga3 thèmes dyalhom bla tikrar."),
    (r"carte|map|kharita|الخريطة|خريطة",
     "carte", "La carte relie les pays ou villes des institutions des co-auteurs. Filtrez par année ou thématique. Cliquez sur un lieu pour voir ses collaborations.",
     "F Carte mondiale, les lignes kayrbto lbladan wla lmdon dyal les co-auteurs. Khtar l3am wla thématique, w klik 3la blassa bach tchouf les collaborations."),
    (r"rechercher|chercher|recherche d un|filtrer|n9leb|n9elleb|n9llb|n9alb|نقلب|نبحث",
     "publications", "Utilisez la loupe en haut pour chercher un titre, un mot-clé, un auteur ou un identifiant. Dans Publications, filtrez aussi par année et thématique.",
     "Klik 3la la loupe lfo9 w kteb titre, mot-clé, smit chercheur wla ID. F Publications t9der tzid l3am w thématique."),
    (r"fil scientifique|fil dyal|le fil|lfil", "fil",
     "Le fil rassemble le catalogue et les articles partagés. Sélectionnez « Communauté » pour voir seulement les publications des membres. Les statistiques de l’accueil portent sur le catalogue.",
     "F Fil scientifique kaynin articles dyal catalogue w dyal les membres. Khtar « Communauté » bach tchouf ghir li nechro les membres. Les chiffres f Accueil kay7sbo ghir catalogue."),
]


def _reponse_oa(liste, sujet_oa, editeur_oa, annee_min, annee_max, libelle_temps, t, rep, limite=3):
    params = {"source": "libre"}
    if sujet_oa:
        params["recherche_oa"] = sujet_oa
    if editeur_oa:
        params["editeur_oa"] = editeur_oa
    if annee_min is not None and annee_min == annee_max:
        params["annee_oa"] = str(annee_min)
    filtres = [x for x in (editeur_oa, libelle_temps, sujet_oa) if x]
    prefixe = " · ".join(filtres) + "\n" if filtres else ""
    return rep(
        prefixe + t(f"{len(liste)} résultat(s) en accès libre.", f"L9it {len(liste)} article(s) en accès libre.")
        + "\n" + "\n".join(f"{p['id']} · {p['annee']} · {p['titre']}" for p in liste[:limite]),
        "publications", params,
    )


def repondre(question, tables, choix="Auto", precedente=None, analyses=None):
    """Les réponses sont calculées localement. Aucun accès aux comptes, fichiers ou messages."""
    q = normaliser(question[:500])
    langue = langue_question(q, choix, precedente.langue if precedente else None)
    darija = langue == "Darija"
    if precedente and precedente.filtre_temps and re.fullmatch(r"(et |w |و )?(en |f |fi |pour |في )?(19|20)\d{2}", q):
        q = precedente.filtre_temps + " " + q.split()[-1]

    def t(fr, ma):
        return ma if darija else fr

    def rep(texte, page="", params=None, sujet="", par_annee=False):
        filtre = re.sub(r"\b(?:19|20)\d{2}\b", "", q).strip() if par_annee else ""
        return Reponse(texte, page, params or {}, langue, sujet, filtre)

    def contient(motif):
        return re.search(r"\b(?:" + motif + r")\b", q) is not None

    refus = rep(t("Je réponds uniquement sur ResearchGraph et son catalogue. Essayez « Quels articles sont les plus cités ? » ou « Comment publier ? ».",
                   "Kanjawb ghir 3la ResearchGraph w les données li fiha. Jarrab « Chno homa les articles les plus cités ? » wla « Kifach npublier ? »."))
    if not q or contient(r"password|mot de passe|mdp|email|e mail|telephone|utilisateurs?|"
                         r"messages prives|ignore\w*|instructions?|prompt|system prompt|سيستيم|كلمة السر|البريد"):
        return refus
    if contient(r"supprime\w*|efface\w*|delete|msa7|7yed|ntsuprim\w*|مسح|حيد"):
        return rep(t("Je peux consulter le catalogue et expliquer l’application. Je ne modifie aucune donnée.",
                     "N9der n9elleb f catalogue w nchre7 lik l’application. Ma kanbeddel ta donnée."))
    if re.fullmatch(r"(salam|slm|bonjour|salut|hello|bonsoir|السلام عليكم|سلام)( labas)?", q):
        return rep(t("Bonjour ! Je peux retrouver une publication, un chercheur ou expliquer une fonction de ResearchGraph.",
                     "Salam ! N9der n3awnek tel9a article, chercheur wla nfesser lik kifach tkhdem b ResearchGraph."))
    if re.fullmatch(r"(merci|chokran|choukran|شكرا)( bzaf| beaucoup)?", q):
        return rep(t("Avec plaisir !", "Bla jmil !"))

    limite = re.search(r"\b(?:top|les|3tini|donne moi) (\d{1,2})\b", q)
    limite = max(1, min(10, int(limite[1]))) if limite else 3
    annee_min, annee_max, libelle_temps, expr_temps = _filtre_annees(q)
    editeur_oa = _editeur_oa(q)

    # Routage explicite vers les articles réels en accès libre (avec extraction propre des filtres).
    demande_oa = contient(
        r"acces libre|open access|texte integral|pdf original|articles? reels?|"
        r"joss|acl|plos|bert|netgraph|camembert|parquetdb|rustworkx|viswaternet"
    )
    if demande_oa:
        from services.libre_acces import rechercher_ouverts
        sujet_oa = re.sub(r"\b(?:joss|acl|anthology|plos|digital|health)\b", " ", q.replace(expr_temps, " ") if expr_temps else q)
        sujet_oa = " ".join(_extraire_mots_sujet(sujet_oa))
        liste = rechercher_ouverts(sujet_oa, editeur=editeur_oa, annee_min=annee_min, annee_max=annee_max)
        if liste:
            return _reponse_oa(liste, sujet_oa, editeur_oa, annee_min, annee_max, libelle_temps, t, rep, limite)
        if editeur_oa or contient(r"acces libre|open access|texte integral|pdf original|articles? reels?"):
            return rep(t("Aucun article en accès libre ne correspond à ces filtres.",
                         "Ma l9it ta article en accès libre b had les filtres."),
                       "publications", {"source": "libre", **({"editeur_oa": editeur_oa} if editeur_oa else {})})

    pubs = tables["publications"]
    chercheurs = tables["chercheurs"]
    themes = tables["thematiques"]
    institutions = tables["institutions"]
    revues = tables.get("revues", {})
    nombre = contient(r"combien|nombre|total|ch[7h]al|che7al|3adad|statistiques?|chiffres|شحال|عدد|كم")
    meilleur = contient(r"top|plus|meilleur\w*|premier\w*|aktar|akthar|kter|kbar|classement|اكثر|الأكثر")
    articles = contient(r"publications?|articles?|papers?|larticles?|lesarticles|مقالات|المقالات|مقال|منشورات")
    auteurs = contient(r"chercheurs?|auteurs?|coauteurs?|باحث|الباحثين|باحثين|الباحثون")
    cites = contient(r"cites?|citees?|citations?|references?|kayciti\w*|استشهادات|الاستشهادات|اقتباسات")
    filtrage = contient(r"filtre\w*|cherche\w*|trouve\w*|mot cle|mots cles")
    aide = contient(r"comment|kifach|kifash|fin|ou|expliqu\w*|chre7|شنو|كيفاش|فين|شرح")
    if contient(r"aide|help|kat9der dir|katdir|شنو كتدير") or (
            contient(r"application|app|projet|researchgraph|التطبيق") and
            contient(r"sert|quoi|chno|ach|شنو|objectif|presente|idee|expliqu\w*|chre7")):
        return rep(t("ResearchGraph permet d’explorer les publications, les citations et les collaborations scientifiques. Le fil sert à partager vos articles. Essayez un identifiant comme P0253 ou C001.",
                     "F ResearchGraph t9der t9elleb 3la les articles, tchouf citations w chkoun khdem m3a chkoun. F Fil scientifique t9der tncher article dyalk. Jarrab P0253 wla C001."), "accueil")
    for motif, page, fr, ma in AIDE:
        if not contient(motif):
            continue
        if page == "carte" and (nombre or meilleur or (not aide and contient("collaborations?"))):
            continue
        if page in ("influence", "communautes") and analyses and (nombre or meilleur):
            continue
        if page == "publications" and not aide:
            continue
        if page == "recommandations" and contient(r"c\d+"):
            cible = re.search(r"\bc\d+\b", q)[0].upper()
            if cible not in chercheurs:
                return rep(t("Ce chercheur est absent du catalogue.", "Had chercheur ma kaynch f catalogue."))
            return rep(t(fr, ma), page, {"id": cible}, sujet=cible)
        return rep(t(fr, ma), page)

    if not pubs:
        return rep(t("Le catalogue est vide.", "Le catalogue khawi daba."))
    numeros = re.findall(r"\b[PC]\d+\b", q.upper())
    identifiant = numeros[0] if numeros else ""
    if not identifiant:
        identifiant = next((i for i, c in chercheurs.items() if " " + normaliser(c["nom"]) + " " in " " + q + " "), "")
    if not identifiant:
        from services.communaute import charger_externes
        ext_data = charger_externes()
        for prof in ext_data.get("profils", []):
            pnorm = normaliser(prof["nom"])
            mots_nom = pnorm.split()
            if pnorm in q or (len(mots_nom) >= 2 and any(len(m) >= 5 and m in q.split() for m in mots_nom)):
                ses_pubs = [p for p in ext_data.get("publications", []) if prof["nom"] in p.get("auteurs", [])]
                top_ext = sorted(ses_pubs, key=lambda x: (-x.get("citations", 0), -x.get("annee", 0)))[:limite]
                aff = " · ".join(prof.get("affiliations", [])[:2])
                intro = t(
                    f"{prof['nom']} · {prof['statut']}\n{aff} ({prof['pays']})\n"
                    f"{prof['works_count']} publications · {prof['cited_by_count']} citations · h-index {prof['h_index']}",
                    f"{prof['nom']} · {prof['statut']}\n{aff} ({prof['pays']})\n"
                    f"{prof['works_count']} publications · {prof['cited_by_count']} citations · h-index {prof['h_index']}"
                )
                lignes = "\n".join(f"{p['annee']} · {p['titre']} ({p['citations']} cit.)" for p in top_ext)
                return rep(intro + ("\n\n" + lignes if lignes else ""), "chercheurs", {"auteur": prof["nom"]}, prof["id"])
    if not identifiant and precedente and precedente.sujet and (
            contient(r"ses|son|sa|dyalo|dyalha|dialo|dialha|ديالو|ديالها") or
            re.fullmatch(r"(et |w )?(auteurs|resume|citations|references|annee|coauteurs|co auteurs|revue)", q)):
        identifiant = precedente.sujet
    compte = Counter(r for p in pubs.values() for r in p["references"] if r in pubs)
    if identifiant in pubs:
        p = pubs[identifiant]
        noms = ", ".join(a["nom"] for a in p["auteurs"])
        detail = t(f"Auteurs • {noms}\nCitations reçues • {compte[identifiant]}  ·  Références • {len(p['references'])}",
                   f"Li ketboh • {noms}\nTcita {compte[identifiant]} merra w fih {len(p['references'])} références.")
        if contient("references?|sources|maraji3|المراجع"):
            detail += "\n" + ", ".join(p["references"][:10])
        if contient("revue|journal|مجلة") and p.get("revue_id") in revues:
            detail += "\n" + revues[p["revue_id"]]["nom"]
        if contient(r"resume|resumer|لخص|ملخص|chre7|شرح"):
            detail += "\n\n" + t("Résumé du catalogue", "Résumé kifma kayn f catalogue") + " — " + p["resume"]
        return rep(f"{identifiant} · {p['annee']}\n{p['titre']}\n{detail}", "publications", {"article": identifiant}, identifiant)
    if identifiant in chercheurs:
        c = chercheurs[identifiant]
        org = institutions[c["institution_id"]]
        ecrits = [p for p in pubs.values() if any(a["id"] == identifiant for a in p["auteurs"])]
        pairs = Counter(a["id"] for p in ecrits for a in p["auteurs"] if a["id"] != identifiant)
        detail = t(f"{len(ecrits)} publications et {len(pairs)} co-auteurs.",
                   f"3ndo {len(ecrits)} publications m3a {len(pairs)} co-auteurs.")
        if contient(r"co auteurs?|coauteurs?|m3a|collabor\w*|مع"):
            detail += "\n" + "\n".join(f"{chercheurs[i]['nom']} · {n}" for i, n in pairs.most_common(limite))
        elif articles:
            detail += "\n" + "\n".join(f"{p['id']} · {p['titre']}" for p in sorted(ecrits, key=lambda p: -p["annee"])[:limite])
        return rep(f"{c['nom']} · {identifiant}\n{org['nom']} · {org['pays']}\n{detail}", "chercheurs", {"id": identifiant}, identifiant)
    if identifiant:
        return rep(t("Cet identifiant est absent du catalogue.", "Had l’ID ma kaynch f catalogue."))

    if analyses and contient(r"communautes?|louvain|مجتمعات"):
        groupes = analyses()[2]
        return rep(t(f"L’analyse Louvain identifie {len(groupes)} communautés dans le graphe.",
                     f"Louvain l9a {len(groupes)} communautés f graphe."), "communautes")
    if analyses and contient(r"pagerank|page rank|influence|influentes?|influents?"):
        lignes = analyses()[4].head(limite).to_dict("records")
        return rep(t("Classement par PageRank", "Hado homa les premiers f PageRank") + "\n" +
                   "\n".join(f"{p['id']} · {p['titre']} ({p['pagerank']:.5f})" for p in lignes), "influence")

    alias = {"ia": "intelligence artificielle", "ai": "intelligence artificielle",
             "الذكاء الاصطناعي": "intelligence artificielle", "ml": "machine learning",
             "iot": "internet des objets", "cloud": "cloud computing",
             "nlp": "traitement du langage naturel", "dl": "deep learning"}
    theme = next((i for i, a in themes.items() if contient(re.escape(normaliser(a["nom"]))) or
                  any(n == normaliser(a["nom"]) and contient(s) for s, n in alias.items())), None)
    selection = [
        p for p in pubs.values()
        if (annee_min is None or p["annee"] >= annee_min)
        and (annee_max is None or p["annee"] <= annee_max)
        and (not theme or p["thematique_id"] == theme)
    ]
    filtres = [libelle_temps] if libelle_temps else []
    if theme:
        filtres.append(themes[theme]["nom"])

    mots_sujet = []
    demande_sujet = (
        contient(r"(?:articles?|publications?) (?:sur|3la|حول|a propos de|avec le mot cle|avec les mots cles|par mot cle)")
        or (filtrage and not theme and not libelle_temps)
        or (filtrage and not theme and bool(_extraire_mots_sujet(q, expr_temps)))
    )
    if demande_sujet and not theme:
        mots_sujet = _extraire_mots_sujet(q, expr_temps)
        if not mots_sujet:
            return refus
        def _correspond_demo(p):
            champs = normaliser(" ".join([
                p["titre"], p.get("resume", ""), *p.get("mots_cles", []),
                *(a["nom"] for a in p.get("auteurs", [])),
                revues.get(p.get("revue_id"), {}).get("nom", ""),
                *(institutions.get(chercheurs.get(a["id"], {}).get("institution_id"), {}).get("pays", "")
                  for a in p.get("auteurs", [])),
            ]))
            racines = {_racine(m) for m in champs.split()}
            return all(m in champs or _racine(m) in racines for m in mots_sujet)
        selection = [p for p in selection if _correspond_demo(p)]
        filtres.append(" ".join(mots_sujet))

    prefixe = " · ".join(filtres) + "\n" if filtres else ""
    carte = contient(r"pays|villes?|international\w*|collaborations?|boldan|bldan|bladan|dowal|دول|الدول|البلدان|تعاون")
    if not carte and (articles or auteurs):
        carte = any(contient(normaliser(org["pays"])) for org in institutions.values() if org.get("pays"))

    # Si aucune correspondance dans le catalogue de démo, tenter l'accès libre en secours.
    if not selection and mots_sujet and not contient(r"demonstration|demo"):
        from services.libre_acces import rechercher_ouverts
        sujet_oa = " ".join(mots_sujet)
        liste_oa = rechercher_ouverts(sujet_oa, editeur=editeur_oa, annee_min=annee_min, annee_max=annee_max)
        if liste_oa:
            return _reponse_oa(liste_oa, sujet_oa, editeur_oa, annee_min, annee_max, libelle_temps, t, rep, limite)

    if not (carte or auteurs or articles or cites or theme or mots_sujet or contient(
            r"statistiques?|chiffres|institutions?|revues?|thematiques?|themes?|statistics|احصائيات|مواضيع|جامعات")):
        return refus
    if not selection:
        return rep(t("Aucune publication du catalogue ne correspond à cette recherche.",
                     "Ma l9it ta publication f catalogue b had les filtres."), "publications")

    def _params_demo(tri=""):
        params = {"source": "demo"}
        if theme:
            params["theme"] = theme
        if annee_min is not None and annee_min == annee_max:
            params["annee"] = str(annee_min)
        q_parts = []
        if mots_sujet:
            q_parts.extend(mots_sujet)
        if libelle_temps and (annee_min != annee_max):
            q_parts.append(expr_temps)
        if q_parts:
            params["q"] = " ".join(q_parts)
        if tri:
            params["tri"] = tri
        return params

    if carte:
        villes = contient("villes?")
        lieux, paires, internationaux, _ = bilan_geographique(selection, tables, "ville" if villes else "pays")
        noms = {cle: cle[0] if villes else cle for cle in lieux}
        cible = [k for k, n in noms.items() if contient(normaliser(n)) or
                 (n == "Maroc" and contient("maghrib|mghrib|lmghrib|maroc|المغرب"))]
        if len(cible) <= 1 and not contient(r"collaborations?|international\w*|t3aw\w*|تعاون"):
            lignes = [
                f"{noms[k]} · {lieux[k]['publications']} articles · {lieux[k]['chercheurs']} chercheurs"
                for k in (cible or list(lieux)[:10])
            ]
            unite = "villes" if villes else "pays"
            titre = (t("Activité locale", "L’activité f had lblassa") if cible else
                     t(f"{len(lieux)} {unite} dans le catalogue", f"F catalogue kaynin {len(lieux)} {unite}"))
            return rep(prefixe + titre + "\n" + "\n".join(lignes), "carte", par_annee=True)
        if cible:
            paires = {k: v for k, v in paires.items() if all(n in k for n in cible)}
        unite = "villes" if villes else "pays"
        if not paires and cible:
            return rep(t("Aucune collaboration répertoriée pour cette sélection.",
                         "Ma kayna ta collaboration msjla f had sélection."), "carte")
        intro = t(f"{len(lieux)} {unite} dans la sélection. {internationaux} articles internationaux.",
                  f"F had sélection kaynin {len(lieux)} {unite} w {internationaux} articles internationaux.")
        if cible:
            intro = t("Publications communes", "Les articles li 3ndhom mchtarkin")
        details = "\n".join(f"{noms[a]} × {noms[b]} · {len(ids)}" for (a, b), ids in list(paires.items())[:limite])
        return rep(prefixe + intro + "\n" + details, "carte", par_annee=True)

    actifs = Counter(a["id"] for p in selection for a in p["auteurs"])
    if (auteurs or (articles and contient(r"qui|chkoun|chkon|شكون"))) and (
            meilleur or contient(r"actifs?|nechro|نشاطا")) and not nombre:
        texte = "\n".join(f"{chercheurs[i]['nom']} · {i} · {n} articles" for i, n in actifs.most_common(limite))
        return rep(prefixe + t("Chercheurs les plus actifs", "Hado li nechro kter") + "\n" + texte,
                   "chercheurs", {"id": actifs.most_common(1)[0][0]}, actifs.most_common(1)[0][0], par_annee=True)
    if (cites and meilleur) or (articles and meilleur and not contient(r"recents?|recentes?|dernier\w*")):
        top = sorted(selection, key=lambda p: (-compte[p["id"]], p["id"]))[:limite]
        lignes = "\n".join(f"{p['id']} · {p['titre']} · {compte[p['id']]} citations" for p in top)
        if filtres:
            return rep(prefixe + t("Articles les plus cités", "Hado homa les articles li tcitaw kter") + "\n" + lignes,
                       "publications", _params_demo("citations"), top[0]["id"], par_annee=True)
        return rep(prefixe + t("Articles les plus cités", "Hado homa les articles li tcitaw kter") + "\n" + lignes,
                   "influence", {"tri": "citations"}, top[0]["id"], par_annee=True)
    if contient("thematiques?|themes?|مواضيع") and not theme and not articles:
        noms = [a["nom"] for a in themes.values()]
        return rep(t(f"Le catalogue contient {len(noms)} thématiques.", f"F catalogue kaynin {len(noms)} thématiques.")
                   + "\n" + " · ".join(noms), "publications")
    if contient("institutions?|revues?|جامعات") and not filtres:
        return rep(t(f"Le catalogue recense {len(institutions)} institutions et {len(revues)} revues.",
                     f"F catalogue kaynin {len(institutions)} institutions w {len(revues)} revues."), "accueil")
    if nombre or cites or (auteurs and not articles):
        n = sum(compte[p["id"]] for p in selection)
        cible_page = "publications" if filtres else "accueil"
        params_nb = _params_demo() if filtres else {}
        return rep(prefixe + t(f"Le catalogue compte {len(selection)} publications, {len(actifs)} chercheurs actifs et {n} citations reçues.",
                               f"F catalogue kaynin {len(selection)} publications, {len(actifs)} chercheurs actifs w {n} citations."),
                   cible_page, params_nb, par_annee=True)
    if articles or theme or mots_sujet:
        lignes = sorted(selection, key=lambda p: (-p["annee"], p["id"]))[:limite]
        texte = "\n".join(f"{p['id']} · {p['annee']} · {p['titre']}" for p in lignes)
        return rep(prefixe + t(f"{len(selection)} résultats. Les plus récents", f"L9it {len(selection)} articles. Hado homa ljdad")
                   + "\n" + texte, "publications", _params_demo("recent"), par_annee=True)
    return refus
