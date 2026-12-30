"""Configure le rôle admin sur le compte principal et y associe 4 articles complets."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256

from config.mongodb import db

EMAIL_ADMIN = "admin@gmail.com"

ARTICLES = [
    {
        "_id": "Fadmin_graphes_collab_2026",
        "titre": "Analyse des réseaux de co-publication universitaire avec Neo4j et MongoDB",
        "theme": "T001",
        "revue": "Revue Marocaine d’Informatique & Graphes",
        "mots": "graphes, Neo4j, MongoDB, PageRank, Louvain, collaborations",
        "type": "Article publié en revue",
        "affiliations": "Laboratoire Intelligence Artificielle & Systèmes Distribués, Maroc",
        "Objectif": "Étudier la complémentarité entre une base documentaire (MongoDB) et une base orientée graphe (Neo4j) pour analyser les collaborations scientifiques et détecter les chercheurs les plus influents.",
        "Méthodes": "Synchronisation idempotente des publications et signatures depuis MongoDB vers Neo4j, puis exécution des algorithmes PageRank et Louvain sur la projection pondérée des co-auteurs.",
        "Résultats": "Les requêtes multi-sauts (plus court chemin et voisins à distance k) sont nettement plus lisibles et rapides en Cypher qu’en jointures relationnelles, tout en conservant la souplesse documentaire de MongoDB.",
        "Conclusion": "Une architecture polyglotte MongoDB + Neo4j constitue un socle efficace pour les plateformes bibliométriques modernes et les systèmes de recommandation scientifique.",
        "texte": (
            "1. Introduction\n"
            "Les réseaux scientifiques évoluent rapidement : chaque publication relie des chercheurs, des institutions, des revues et des thématiques. "
            "Ce travail montre comment combiner MongoDB (stockage riche des articles, résumés, PDF et profils membres) et Neo4j (exploration relationnelle des citations et co-publications).\n\n"
            "2. Architecture proposée\n"
            "MongoDB fait office de source de vérité pour les comptes, les dépôts et les métadonnées. Une projection synchronisée vers Neo4j permet d’exécuter "
            "des traversées de graphe complexes : plus court chemin entre deux chercheurs, communautés de Louvain et centralité PageRank.\n\n"
            "3. Bilan\n"
            "L’approche hybride facilite à la fois la recherche plein texte et l’analyse structurelle du réseau de recherche."
        ),
        "jours_avant": 0,
    },
    {
        "_id": "Fadmin_ia_education_2025",
        "titre": "Prédiction de la réussite académique par apprentissage automatique explicable",
        "theme": "T002",
        "revue": "Journal of Educational Data Mining & AI",
        "mots": "machine learning, éducation, XAI, SHAP, orientation, prédiction",
        "type": "Prépublication",
        "affiliations": "ResearchGraph Lab · Université Marocaine",
        "Objectif": "Évaluer la performance de modèles de classification (Random Forest, XGBoost, MLP) pour anticiper le risque d’échec étudiant tout en expliquant chaque prédiction aux enseignants.",
        "Méthodes": "Prétraitement de données pédagogiques longitudinales, validation croisée stratifiée et interprétation locale des variables via les valeurs SHAP.",
        "Résultats": "Les modèles d’ensemble atteignent un F1-score supérieur à 0,86 sur le jeu de validation et identifient clairement l’assiduité et le contrôle continu comme facteurs dominants.",
        "Conclusion": "L’IA explicable renforce la confiance des équipes pédagogiques et permet un accompagnement ciblé dès les premières semaines du semestre.",
        "texte": (
            "1. Contexte\n"
            "Dans l’enseignement supérieur, détecter tôt les étudiants en difficulté permet d’adapter le tutorat et d’améliorer les taux de réussite.\n\n"
            "2. Méthodologie\n"
            "Trois familles d’algorithmes sont comparées dans un protocole reproductible. Chaque prédiction individuelle est accompagnée d’un graphique d’explication locale.\n\n"
            "3. Perspectives\n"
            "L’intégration dans un tableau de bord universitaire anonymisé favorise un suivi éthique et respectueux de la vie privée."
        ),
        "jours_avant": 2,
    },
    {
        "_id": "Fadmin_polyglotte_db_2025",
        "titre": "Comparaison pratique des modèles relationnels et NoSQL pour la gestion documentaire",
        "theme": "T012",
        "revue": "Conférence Francophone sur les Systèmes d’Information",
        "mots": "bases de données, NoSQL, MongoDB, SQL, indexation, performance",
        "type": "Communication",
        "affiliations": "ResearchGraph · Équipe Données & Graphes",
        "Objectif": "Comparer le comportement des index, des agrégations et des schémas flexibles entre SQL et MongoDB sur un catalogue de publications scientifiques.",
        "Méthodes": "Benchmarks reproductibles portant sur 1 000 publications, 300 chercheurs et 3 000 liens de citation, avec mesure des plans d’exécution et des temps moyens.",
        "Résultats": "L’indexation composite sur (thematique_id, annee) réduit fortement la latence de filtrage combiné. MongoDB excelle sur les documents imbriqués à schéma évolutif.",
        "Conclusion": "Le choix du SGBD dépend avant tout des motifs d’accès : intégrité transactionnelle forte côté SQL, agilité documentaire côté MongoDB, parcours profonds côté graphe.",
        "texte": (
            "1. Problématique\n"
            "Les applications scientifiques manipulent des données hétérogènes : notices bibliographiques, fichiers PDF, commentaires et graphes de relations.\n\n"
            "2. Résultats clés\n"
            "Les tests d’indexation confirment l’importance de concevoir les index à partir des filtres réels de l’interface utilisateur."
        ),
        "jours_avant": 5,
    },
    {
        "_id": "Fadmin_securite_rbac_2026",
        "titre": "Contrôle d’accès basé sur les rôles (RBAC) pour les plateformes collaboratives de recherche",
        "theme": "T005",
        "revue": "Cahiers de Cybersécurité Appliquée",
        "mots": "cybersécurité, RBAC, authentification, scrypt, modération, droits",
        "type": "Manuscrit",
        "affiliations": "ResearchGraph Security Working Group",
        "Objectif": "Concevoir un modèle RBAC léger et vérifiable séparant les permissions des administrateurs, chercheurs et étudiants dans un réseau scientifique.",
        "Méthodes": "Hachage scrypt des mots de passe avec sel aléatoire, verrouillage temporaire anti-bruteforce, contrôle optimiste par version sur les articles et journalisation des actions de modération.",
        "Résultats": "La séparation stricte des droits empêche toute élévation de privilège à l’inscription et protège les articles contre les modifications concurrentes ou non autorisées.",
        "Conclusion": "Un modèle RBAC centralisé dans une couche métier dédiée garantit une gouvernance claire et facilement auditable.",
        "texte": (
            "1. Introduction\n"
            "Un réseau de recherche ouvert doit équilibrer partage scientifique et protection des comptes, des dépôts et des discussions.\n\n"
            "2. Principes retenus\n"
            "Moindre privilège, séparation entre données publiques et privées, validation serveur systématique à chaque écriture MongoDB."
        ),
        "jours_avant": 9,
    },
]


def main():
    user = db.utilisateurs.find_one({"email": EMAIL_ADMIN})
    if not user:
        user = db.utilisateurs.find_one({}, sort=[("creation", 1)])
    if not user:
        raise SystemExit("Aucun compte utilisateur trouvé dans MongoDB.")

    db.utilisateurs.update_one({"_id": user["_id"]}, {"$set": {"role": "admin"}})
    uid = user["_id"]
    auteur_nom = user["nom"]
    maintenant = datetime.now(timezone.utc)
    db.articles_fil.create_index("empreinte", unique=True, sparse=True)

    for art in ARTICLES:
        resume = "\n\n".join(f"{k} — {art[k]}" for k in ("Objectif", "Méthodes", "Résultats", "Conclusion"))
        doc = {
            "_id": art["_id"],
            "compte_id": uid,
            "empreinte": sha256(art["_id"].encode("utf-8")).hexdigest(),
            "titre": art["titre"],
            "auteurs": auteur_nom,
            "theme": art["theme"],
            "resume": resume,
            "texte": art["texte"],
            "pdf": None,
            "avec_pdf": False,
            "couverture": None,
            "date": maintenant - timedelta(days=art["jours_avant"]),
            "version": 1,
            "meta": {
                "type": art["type"],
                "revue": art["revue"],
                "mots": art["mots"],
                "langue": "Français",
                "annee": str((maintenant - timedelta(days=art["jours_avant"])).year),
                "affiliations": art["affiliations"],
                "Objectif": art["Objectif"],
                "Méthodes": art["Méthodes"],
                "Résultats": art["Résultats"],
                "Conclusion": art["Conclusion"],
            },
        }
        db.articles_fil.replace_one({"_id": doc["_id"]}, doc, upsert=True)

    print(f"Compte '{user['email']}' ({auteur_nom}) -> role='admin'")
    print(f"Articles liés au compte : {db.articles_fil.count_documents({'compte_id': uid})}")


if __name__ == "__main__":
    main()
