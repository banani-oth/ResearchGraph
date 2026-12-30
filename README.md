# ResearchGraph

ResearchGraph est un réseau de recherche pour lire des articles en accès libre, suivre des auteurs et des sujets, publier des travaux et échanger des questions. Les analyses du réseau s’appuient sur un catalogue de démonstration distinct.

### Repères pour la première visite

- **Accueil** regroupe les travaux suggérés, les abonnements, les dépôts récents et les questions. Les profils bibliographiques proviennent des signatures des articles. Les comptes membres sont créés dans cette installation.
- **Publications → Accès libre** contient 21 articles en anglais, soit 163 pages. Les PDF originaux sont fournis dans `data/libre_acces/`. Leur index indique pour chacun le titre, les auteurs, le DOI, la source, la licence, les mots-clés ajoutés et l’empreinte du fichier. Les vignettes sont des rendus de leur première page. Aucun téléchargement supplémentaire n’est nécessaire pour la lecture.
- **Mots-clés** accepte plusieurs valeurs. Avec « Graphes » et « Visualisation », on obtient deux articles en exigeant les deux mots et cinq en acceptant au moins un mot. Combinez le filtre avec le titre, le DOI, l’auteur, l’année ou la source.
- **Questions** permet de poser une question générale ou de partir d’une fiche article. Les questions et leurs réponses sont visibles des membres et stockées dans la collection MongoDB `questions`. **Discuter avec ce PDF** ouvre une lecture privée indépendante.
- **Ajouter → Publier dans le fil** crée un dépôt. Pour le consulter, le corriger ou le supprimer, utilisez **Mes articles**. Les interactions avec les articles ouverts sont stockées localement. Aucune action n’est publiée sur ResearchGate.
- **Analyses** donne accès au tableau de bord, à la carte et au graphe. Les 1 000 notices fictives restent accessibles sous **Démonstration**. Elles servent aux calculs de citations et ne sont pas des sources à citer.

Les 15 articles du [Journal of Open Source Software](https://joss.theoj.org/), cinq publications de l’[ACL Anthology](https://aclanthology.org/faq/) et un article de [PLOS Digital Health](https://journals.plos.org/digitalhealth/article?id=10.1371/journal.pdig.0001797) conservent leurs auteurs, leur DOI et leur attribution [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Les métadonnées bibliographiques proviennent de Crossref. Les fichiers PDF sont inchangés.

## Lancer la démonstration sous Windows

Prérequis pour le parcours complet dans l’interface : Python 3.12, PowerShell et MongoDB Community en service sur `localhost:27017` avec accès local sans authentification. Une connexion Internet sert à installer les bibliothèques. Pour montrer les requêtes Cypher sur le serveur, préparez aussi Neo4j comme indiqué plus bas.

Décompressez le projet. Ouvrez PowerShell dans le dossier qui contient `app.py`. Exécutez ces lignes dans la même fenêtre, en vérifiant que chaque commande réussit.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:RESEARCHGRAPH_DB = "research_demo"
.\.venv\Scripts\python.exe -m scripts.verifier_demo
.\.venv\Scripts\python.exe -m config.mongodb
.\.venv\Scripts\python.exe -m scripts.import_mongodb
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1 --server.port=8501
```

Ouvrez [l’application](http://127.0.0.1:8501). Créez un compte de démonstration avec un nom, un e-mail et un mot de passe d’au moins 12 caractères. Si le port est occupé, remplacez 8501 par 8502 dans la commande et dans l’adresse. Arrêtez le serveur avec Ctrl+C.

**Pour relancer** dans une nouvelle fenêtre PowerShell, redéfinissez `$env:RESEARCHGRAPH_DB = "research_demo"` puis relancez la commande Streamlit. Sans cette variable, le projet utilise `research_db`. Les scripts JavaScript du dossier `mongodb/` ciblent la base historique. Ils ne font pas partie du démarrage de la démo.

### Vérifier le catalogue

Les cinq fichiers de `data/` sont fournis. Sur une base vide, l’import donne 30 institutions, 20 thématiques, 40 revues, 300 chercheurs et 1 000 publications, soit **1 390 documents** hors comptes et fil. Le vérificateur contrôle les fichiers avant import, notamment les identifiants et la chronologie des 3 000 citations. L’import met à jour les documents de même `id` et conserve les autres. Choisissez un nom de base inédit pour retrouver les chiffres exacts sans supprimer vos données.

Pour lancer les tests automatisés depuis la racine du projet, exécutez la commande suivante.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

### Connecter Neo4j Desktop ou AuraDB

Utilisez une instance dédiée au même catalogue. Créez un fichier `.env` à côté de `app.py`. Remplacez les valeurs d’exemple par celles de votre instance. Gardez ce fichier privé.

```dotenv
NEO4J_URI=neo4j://127.0.0.1:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=mot_de_passe_a_remplacer
NEO4J_DATABASE=neo4j
```

Pour AuraDB, utilisez l’adresse `neo4j+s://<identifiant>.databases.neo4j.io` fournie avec la base. Vérifiez la cible avant la synchronisation. Dans le même environnement que l’import MongoDB, lancez la première commande puis la seconde si la connexion réussit.

```powershell
.\.venv\Scripts\python.exe -m config.neo4j
.\.venv\Scripts\python.exe -m scripts.sync_neo4j
```

Le script lit les cinq collections, applique des contraintes et utilise `MERGE` pour retrouver ou créer les nœuds et relations. Il conserve les anciens éléments absents de la source. La synchronisation est manuelle. Les comptes, dépôts et messages restent dans MongoDB. Redémarrez l’application après modification de `.env`. Après une synchronisation, actualisez les données dans le menu du compte et vérifiez la source affichée.

Pour contrôler une base Neo4j dédiée initialement vide, lancez séparément ces requêtes dans Query.

```cypher
MATCH (n) RETURN count(n) AS noeuds
```
```cypher
MATCH ()-[r]->() RETURN type(r) AS relation, count(*) AS total ORDER BY total DESC
```

Le catalogue donne 1 390 nœuds et 8 555 relations attendues, dont 3 255 signatures, 3 000 citations, 300 affiliations, 1 000 liens vers les revues et 1 000 vers les thèmes. Si Neo4j est indisponible, NetworkX reconstruit localement le graphe depuis le catalogue. Précisez la source au jury. Les fichiers JSON permettent la consultation de secours du catalogue. Les comptes et le CRUD nécessitent MongoDB.

## Répéter la soutenance à deux

| Temps | Intervenant | Action |
| --- | --- | --- |
| 00:00–04:30 | 1 | Poser la question métier, présenter l’architecture et lire un document MongoDB. |
| 04:30–07:30 | 1 | Montrer les quatre opérations sur un dépôt personnel. |
| 07:30–10:45 | 2 | Expliquer le modèle Neo4j, la synchronisation et une requête Cypher. |
| 10:45–13:00 | 2 | Dans **Analyses → Explorer le réseau**, montrer le graphe puis **Chemin le plus court** entre C001 et C002. |
| 13:00–15:00 | 2 | Comparer avec SQL, préciser les limites et conclure. |

### Scénario CRUD

1. Depuis **Publier un article**, saisissez « Les collaborations scientifiques en intelligence artificielle », votre nom et le thème « Intelligence artificielle ». Cliquez sur **Continuer vers le contenu**. Laissez le format **Libre**, collez les deux textes ci-dessous et cliquez sur **Vérifier mon article**. Relisez l’aperçu privé avant de choisir **Publier dans le fil**.
2. Dans **Mes articles**, cliquez sur **Lire l’article** et vérifiez le contenu.
3. Ouvrez **Modifier mon article**, ajoutez « (2016–2025) » au titre, puis passez par **Continuer vers le contenu** et **Vérifier mon article**. Cliquez sur **Enregistrer les modifications**. Rouvrez la fiche pour montrer le résultat.
4. Sur cette fiche de test, choisissez **Supprimer mon article**, cochez la confirmation puis **Supprimer définitivement**. Vérifiez la disparition de la fiche dans **Mes articles**.

**Résumé à copier**

> Nous étudions les collaborations entre les chercheurs du catalogue de 2016 à 2025.

**Texte intégral à copier**

> Deux chercheurs sont co-auteurs lorsqu’ils signent un même article. Nous comptons une seule fois chaque paire de chercheurs.

Avant la séance, ouvrez aussi [les huit captures de secours](docs/secours/index.html) dans un navigateur après extraction de l’archive. Elles fonctionnent hors ligne. Le [guide des fonctionnalités](docs/guide-researchgraph.md) détaille les autres parcours.

### Questions à préparer tous les deux

- **Qui a le droit de corriger un article ?** La mise à jour vérifie le compte propriétaire et la version de la fiche. Une deuxième session ne peut pas écraser une modification plus récente avec une ancienne version.
- **Pourquoi trois collaborations entre C001 et C002 ?** Dans la projection des coauteurs, chaque arête représente au moins une publication commune. Le plus court chemin du jeu fourni traverse trois arêtes, donc deux chercheurs intermédiaires.
- **Une base SQL conviendrait-elle ?** Oui. Une table de signatures relierait auteurs et articles. Pour explorer un nombre variable de collaborations, il faudrait gérer les jointures successives, la récursion et les cycles. Cypher exprime directement les motifs de relations.
- **Quel est le coût de deux bases ?** La projection du catalogue est dupliquée et peut prendre du retard. Un contrôle des identifiants et des totaux après synchronisation permet de détecter des écarts.
