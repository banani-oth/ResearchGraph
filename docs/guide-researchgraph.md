# ResearchGraph · Guide de démonstration

L’application s’ouvre sur [ResearchGraph en local](http://127.0.0.1:8501/). Connectez-vous ou créez un compte. Sur un écran étroit, le bouton Menu donne accès aux pages. Le bouton de profil en haut à droite ouvre les préférences et indique la source des données.

## Trouver et lire un article

Sur **Accueil**, suivez un auteur ou un sujet, puis ouvrez **Abonnements**. Cliquez sur **Lire le texte intégral** pour retrouver le PDF et la fiche originale. **Questions sur cet article** permet de poser une question aux membres. Pour une consultation privée, utilisez **Discuter avec ce PDF**.

Dans **Publications → Accès libre**, sélectionnez « Graphes » et « Visualisation » dans **Mots-clés**. Alternez **Tous les mots** et **Au moins un**. La recherche accepte aussi un titre, un nom ou un DOI. Les profils des auteurs affichent les articles disponibles dans cette sélection locale.

Pour le catalogue fictif utilisé dans les analyses, suivez ce parcours.

1. Ouvrez **Publications → Démonstration** et saisissez « les articles les plus cités en IA depuis 2022 ». La recherche reconnaît des termes et abréviations, des années et le tri par citations. La recherche avancée permet de choisir une revue, une institution et un auteur.
2. Passez de **Articles** à **Tableau** pour comparer les résultats. PDF et Excel exportent toute la sélection, y compris les pages suivantes.
3. Ouvrez un titre. Les affiliations mènent aux chercheurs. **Références** indique les travaux que l’article cite. **Cité par** indique les travaux qui le citent. La rubrique **Articles similaires** utilise les thèmes, les mots-clés et les liens de citation.
4. Ouvrez **Comment citer cet article ?** pour copier la référence ou télécharger un fichier BibTeX. Les références du catalogue de démonstration sont fictives et ne doivent pas servir de sources scientifiques.
5. Choisissez **Ajouter aux favoris**. Ouvrez la bibliothèque, créez un dossier puis sélectionnez les titres à y ranger. Retirer un article d’un dossier conserve le favori. Retirer le favori enlève aussi ses classements.

## Partager des travaux

Ouvrez **Publier un article** depuis l’accueil, le catalogue, le profil ou le fil. La rédaction suit trois étapes.

1. **Informations** — indiquez les auteurs dans l’ordre de signature, le titre et la thématique. Choisissez la nature du dépôt. Pour un article déjà publié en revue, le titre de la revue est obligatoire.
2. **Contenu** — rédigez un résumé libre ou structuré en quatre parties (objectif, méthodes, résultats et conclusion). Ajoutez un PDF de 10 Mo maximum ou collez le texte intégral. Une couverture et les références sont facultatives.
3. **Vérification** — relisez la fiche et contrôlez le fichier joint. Pour modifier une information, revenez à l’étape correspondante. Cliquez sur **Publier dans le fil** quand la fiche est prête.

Le bouton **Reprendre le brouillon** retrouve la rédaction en cours dans la même session. Une déconnexion ou un rechargement peut l’effacer. Pour une correction en cours, rouvrez **Mes articles → Lire l’article → Modifier mon article**. Les fichiers restent joints sauf si vous les retirez.

La recherche générale retrouve les membres qui signent un dépôt via le titre de leur article, les auteurs, les mots-clés, le résumé ou le DOI. Les résultats séparent dépôts, chercheurs et catalogue. Dans un dépôt avec PDF, **Discuter avec ce PDF** ouvre la lecture sans second envoi. Les réponses dépendent de la présence de texte exploitable dans le fichier.

Les affiliations, la langue, les mots-clés, les références, la disponibilité des données, la licence et les informations de revue complètent la notice. Si le travail est déjà publié, indiquez la revue et le DOI existant. L’application contrôle le format du DOI, sans l’enregistrer auprès d’un organisme ni en vérifier l’attribution.

**Publier dans le fil** partage le document avec les membres de cette installation. L’auteur déclare le statut du travail. La plateforme n’effectue aucune évaluation par les pairs. Les dépôts restent séparés du catalogue utilisé pour les classements et le graphe.

## Explorer les collaborations

Dans **Analyses → Explorer le réseau**, essayez les six vues.

| Vue | Manipulation |
| --- | --- |
| Graphe 3D | Choisir un chercheur, tourner le graphe et sélectionner un nœud pour isoler ses liens. Une liste des relations est disponible sous la scène. |
| Chemin le plus court | Choisir deux chercheurs et ouvrir l’article commun qui justifie chaque étape. |
| Chronologie | Lancer la lecture de 2016 à 2025. Chaque paire de chercheurs compte une fois et chaque article commun augmente le poids du lien. |
| Comparaison | Choisir deux chercheurs ou institutions et une période. |
| Classements | Choisir chercheurs, institutions ou pays, puis trier par publications, citations, partenaires ou indice h. |
| Prédictions | Examiner des partenaires possibles parmi les chercheurs qui ne sont pas déjà co-auteurs. Le score combine la similarité de Jaccard des thèmes à 55 % et celle des réseaux de co-auteurs à 45 %. Il ne mesure pas une probabilité. |

Si AuraDB est indisponible, les analyses se poursuivent sur un graphe construit localement à partir du catalogue. Le menu du compte affiche l’état de la connexion. Pour retenter la connexion, utilisez **Actualiser les données**.

## Discuter avec un PDF

Dans **Analyses → Discuter avec un PDF**, choisissez un PDF avec du texte sélectionnable, non protégé, limité à 10 Mo et 120 pages. Demandez « Quel est le budget ? » ou « Ch7al budget ? » si le document aborde ce sujet. Vérifiez les extraits sur les pages indiquées. « Kholasa » ou « Résumé » affiche une synthèse. Retirer ou remplacer le fichier réinitialise la conversation.

Les outils de lecture travaillent localement. Ils sélectionnent des phrases du document et présentent les résultats en français ou en darija. Les extraits restent dans leur langue d’origine. Le lecteur ne réalise ni traduction intégrale ni reconnaissance de texte sur image. L’assistant général est limité aux fonctions et au catalogue de ResearchGraph.

## Utiliser son espace

- **Mon profil** permet de modifier photo, nom, bio, établissement, spécialité et centres d’intérêt. Les seuils des badges sont indiqués dans le profil.
- **Membres** permet de suivre un compte ou de lui écrire. **Messages** est réservé aux échanges entre comptes inscrits sur cette installation. Les 300 chercheurs du catalogue sont des profils de démonstration que vous pouvez suivre pour leurs travaux.
- **Notifications** regroupe les commentaires reçus sur vos publications et les articles des membres suivis.
- **Pour vous** recommande des articles en tenant compte des centres d’intérêt, des favoris et des chercheurs suivis.
- **Mode sombre** se trouve dans le menu du compte. Le réglage est conservé dans MongoDB.

Deux installations disposant chacune de leur propre MongoDB local ont des comptes, fils et messages distincts, même si elles consultent la même instance Neo4j.

## Sources d’inspiration

| Choix dans ResearchGraph | Pages consultées |
| --- | --- |
| Recherche d’articles et de revues | [PRSM – IMIST](https://prsm.imist.ma/) et [FAQ de recherche](https://prsm.imist.ma/page.html?slug=faq) |
| Résumé structuré proposé en option | [Consignes aux auteurs d’une revue hébergée par l’IMIST](https://revues.imist.ma/public/site/images/admin/A2S%20Instructions%20aux%20auteurs.pdf) |
| Dépôt et affiliations | [HAL](https://doc.hal.science/deposer/) et [Zenodo](https://help.zenodo.org/docs/deposit/describe-records/creators/) |
| Métadonnées et export bibliographique | [Crossref](https://www.crossref.org/documentation/principles-practices/best-practices/bibliographic/) et [exemple de notice arXiv](https://arxiv.org/abs/1706.03762) |
| Articles similaires et navigation entre citations | [PubMed](https://pubmed.ncbi.nlm.nih.gov/help/) et [PubMed Central](https://pmc.ncbi.nlm.nih.gov/tools/cites-citedby/) |
| Bibliothèque et recommandations | [Semantic Scholar](https://webflow.semanticscholar.org/faq/create-research-feeds) |
| Disponibilité des données | [PLOS ONE](https://journals.plos.org/plosone/s/data-availability) |

Ces sites ont servi à étudier les usages de publication. Aucun import automatique de leurs articles ni accès en ligne à leurs services n’est nécessaire pour utiliser ces fonctions.
