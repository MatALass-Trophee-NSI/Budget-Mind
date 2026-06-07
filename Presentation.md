**Budget Mind**

Nom du projet : Budget Mind

Membres de l’équipe : Nathan MUNTZINGER, Liam MEYER, Paul BARTHELME

Professeur de NSI : M.Bolin

Etablissement scolaire : Lycée Jean-Baptiste Schwilgué 


**Indication de lancement du projet :**

Pour le lancement du projet, il est nécessaire de télécharger l’ensemble des bibliothèques avec « Requirements.txt ». Ensuite, il faut obligatoirement lancer le site directement depuis le fichier « app.py » (main). Une adresse locale apparaît, il suffit d’exécuter cette adresse (soit C \+ clique gauche ou alors copier-coller) dans un navigateur afin de voir apparaître notre site Budget Mind.

**Information avant le téléchargement :**

Avant de télécharger, il est important de noter que nous utilisons un fichier « .env » pour sécuriser la clé API d’OpenRouter. Il se peut que cela soit signalé comme un risque potentiel, mais ne vous inquiétez pas, c’est en réalité essentielle pour protéger la clé.

**Présentation globale du projet :**

L’idée de Budget Mind est née d’un constat relativement simple : beaucoup de personnes consultent leurs relevés bancaires, mais ont du mal à comprendre clairement où vont leur argent. Les opérations sont souvent nombreuses et peu lisibles. Il devient alors compliqué d’identifier ses habitudes de dépense, de repérer les postes les plus coûteux ou d’adopter une meilleure gestion financière globale.

Nous avons donc voulu créer un outil numérique capable de transformer des données bancaires brutes en informations compréhensibles et utiles.

**Notre problématique initiale :**

Comment concevoir une application en Python (Flask) accessible, permettant d’analyser automatiquement des relevés bancaires afin d’aider l’utilisateur à mieux comprendre son budget ?

**Rôle de chacun** **:**  
La répartition du travail s’est faite selon les compétences et les centres d’intérêt de chacun :

\- Nathan MUNTZINGER : gestion de la logique de traitement, import des fichiers, extraction des données, stockage ;  
\- Paul BARTHELME : création de l’interface utilisateur et amélioration de l’expérience d’utilisation ;  
\- Liam MEYER : organisation des opérations, stockage local, cohérence des informations ;

**Aide initiale :**

Nous ne sommes pas partis de zéro. Nous avons identifié un projet GitHub, « *bank-statement-analysis »*, réalisé par Guillaume Bournique datant de 2018, qui utilisait lui aussi Flask pour développer une application d’analyse de relevés bancaires. Ce projet nous a permis de découvrir l’outil « *pdfplumber »* ainsi que la structure nécessaire pour intégrer un système d’importation de fichiers. Cependant, ce dépôt étant relativement ancien et reposant sur une architecture dépassée, nous n’avons pu reprendre que la logique d’importation des fichiers PDF.

**Répartition des tâches**  
Nous avons avancé par étapes, avec une progression concrète :

1\. Définition du besoin ;  
2\. Recherche de solutions techniques ;  
3\. Réalisation d’un prototype fonctionnel ;  
4\. Amélioration de l’interface ;  
5\. Tests et corrections ;  
6\. Préparation du dossier et valorisation du projet.

Certaines tâches ont été menées en parallèle, notamment le développement de l’interface et les tests du traitement des données.

**Temps passé sur le projet**  
Le projet a représenté environ 50 heures de travail pour chacun, le tout réparti sur plusieurs semaines. De plus Paul a réalisé une formation de 6h sur Humble Bundle en CSS.   
Ce temps a été consacré à la conception, au développement, aux recherches techniques, ce qui nous a pris le plus de temps étant d’apprendre comment utiliser « Flask ».

**Présentation des étapes du projet**

**Étape 1 : définition de l’idée**  
Nous avons d’abord identifié un problème concret, à savoir la difficulté à lire et exploiter des relevés bancaires dans une logique de gestion budgétaire personnelle.

**Étape 2 : choix techniques**  
Nous avons choisi de développer une application web en Python avec Flask, afin d’obtenir une architecture simple, modulaire et adaptée à un projet de Terminale NSI.   
Pour le traitement des données, nous avons utilisé des bibliothèques comme pandas et « pdfplumber », ainsi qu’une base de données « SQLite » pour le stockage local.

**Étape 3 : import et extraction des données**  
Nous avons travaillé sur l’import de fichiers de différents types afin de récupérer les opérations financières.   
L’objectif était de transformer des données parfois peu lisibles en informations exploitables : date, libellé, montant, catégorie éventuelle.

**Étape 4 : catégorisation des dépenses**  
Nous avons ensuite mis en place une logique de classement automatique des opérations selon des catégories comme l’alimentation, le transport, l’énergie, les achats, les loisirs ou les abonnements.

**Étape 5 : interface utilisateur**  
Nous avons conçu une interface web permettant de consulter les données importées, de visualiser les opérations et d’obtenir une lecture plus claire du budget.

**Étape 6 : amélioration et structuration**  
Enfin, nous avons amélioré la robustesse du projet, clarifié l’organisation du code, préparé la présentation du projet et réfléchi à ses prolongements possibles.

**4\. Validation de l’opérationnalité du projet et de son fonctionnement**

**État d’avancement du projet au moment du dépôt :**  
Au moment du dépôt, Budget Mind est un prototype fonctionnel avancé.   
L’application permet déjà de traiter des données financières, de les organiser et d’en proposer une lecture plus intelligible via une interface web.

Les fonctionnalités principales développées ou en cours de finalisation sont :

\- import de plus de types de fichiers ;  
\- stockage dans une base de données locale ;  
\- affichage dans une interface web ;

\- Que Budget Mind soit personnalisé à l’utilisateur en fonction de ses revenus mensuels  
\- Début de catégorisation automatique des dépenses.

Nous avons également vérifié que les cas simples fonctionnaient correctement avant de traiter des cas plus complexes.

**5\. Les difficultés rencontrées et solutions apportées **:

Nous avons rencontré plusieurs difficultés :

**1.Traitement des fichiers ayant une structure différente**  
Les fichiers d’entrée ne sont pas toujours structurés de la même manière.   
Nous avons donc mis en place un traitement progressif et une logique de nettoyage des données.

**2\. Extraction de texte depuis des relevés**  
L’extraction depuis certains formats est plus délicate que prévu.   
Pour répondre à ce problème, nous avons expérimenté des bibliothèques adaptées telles que « pdfplumber » et ajusté des méthodes de lecture.

**3\. Classement automatique imparfait**  
Certaines opérations restent ambiguës et difficiles à catégoriser automatiquement.   
Nous avons donc créé des règles simples de reconnaissance à partir de mots-clés, avec possibilité d’amélioration future.

**4\. Liaison entre interface, logique métier et base de données**  
La cohérence entre les différentes parties du projet a demandé une vraie rigueur.   
Nous avons donc mis en place une meilleure structuration du code, séparation plus claire des responsabilités et vérifications fréquentes.

**5\. Idées d’amélioration potentielle du projet**

Plusieurs évolutions sont envisagées :  
\-Que Budget Mind soit lié à la bourse de Paris et que l’IA donne des conseils en temps réel sur l’argent épargné   
\- Ajouter des	 graphiques et tableaux de bord plus avancés ;  
\- Amélioration de la catégorisation automatique ;  
\- Prise en charge de davantage de formats ;  
\- Ajouter un système de conseils personnalisés ;  
\- Comparer les dépenses d’un mois à l’autre ;  
\- Produire des recommandations budgétaires contextualisées.

**Utilisation de l’IA dans le développement du projet :**

Nous nous sommes appuyées sur l’IA, notamment ChatGPT, pour l’implémentation de la clé API « OpenRouter ». Elle nous a par exemple suggéré de créer un fichier « .env », une solution plus sécurisée pour gérer les informations sensibles. De son côté, l’IA Mistral nous a aidées à envisager la création de fonctions “brutes” capables de lire les données issues d’un fichier CSV ne respectant pas une structure classique (montant, relevé, libellé), ainsi qu’à réfléchir à certains choix liés aux couleurs et aux boutons présents dans l’interface. Par ailleurs, le logo situé en haut à gauche du site a été réalisé avec Gemini.

Cependant, notre utilisation de l’IA s’est toujours inscrite dans une logique d’apprentissage et d’accompagnement. Elle nous a permis de comprendre comment parvenir au résultat souhaité, mais nous n’avons jamais repris tel quel un code entièrement généré par une IA. Notre objectif était de construire notre projet nous-mêmes, en partant d’une base structurée comme un squelette de projet existant, puis en y ajoutant des fonctionnalités plus avancées grâce à des conseils ponctuels en algorithmique et à l’appui d’une IA mixte via « OpenRouter ».

**Nos compétences personnelles développées**  
Ce projet nous a permis de développer plusieurs compétences :

\-Programmation en Python ;  
\- Développement web avec Flask ;  
\- Manipulation et traitement de données ;  
\- Structuration d’une base de données ;  
\- Débogage et tests ;  
\- Organisation du travail en équipe ;  
\- Gestion d’un projet informatique dans la durée ;  
\- Capacité à transformer une idée en prototype concret.

Au-delà de l’aspect technique, ce projet nous a aussi appris à documenter notre travail, à expliquer nos choix et à adopter une démarche plus rigoureuse.
