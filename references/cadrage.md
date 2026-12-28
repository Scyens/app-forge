# Cadrage (phase 0)

But : savoir quoi construire, avec quoi, dans quel ordre, et ce qui bloquera, avant d'écrire du code. Une journée de
cadrage évite des écrans construits sur des routes qui n'existent pas.

## Sommaire

1. Lire et mesurer l'existant
2. Les questions, en un seul message
3. Choisir la pile
4. Le périmètre
5. Le contrat d'API
6. Les menaces et les blocages
7. Condition de sortie

## 1. Lire et mesurer l'existant

- **Ouvrir le chantier :** `chantier.py init --nom "…" --taille S|M|L`. La taille est provisoire : relancer avec une plus
  grande ajoute les documents manquants sans rien écraser ; corriger alors la ligne « Taille » du cahier.
- **Documents fournis :** les lire en entier. Copier les originaux dans un dossier durable hors du dépôt, et noter leur
  chemin dans le journal. Un cahier de la personne prime sur les défauts de ce skill ; compléter ce qu'il ne dit pas.
- **Dépôts :** lire `README`, `CLAUDE.md`, `AGENTS.md`, la configuration de CI, les variables d'exemple. Relever la
  branche qui déploie chaque dépôt : ce n'est pas toujours `main`.
- **Suites existantes :** les lancer avant tout changement et noter les échecs déjà présents. Sans cette référence, on
  s'attribue des échecs anciens, ou on en cache de nouveaux.
- **App existante :** mesurer son démarrage et sa taille (`vitesse.md`), capturer ses écrans principaux. C'est ce qui
  prouvera plus tard qu'elle n'a pas régressé.
- **Serveur existant :** dresser la liste des routes et les éprouver. Des routes répondent parfois un succès sans rien
  faire, d'autres une erreur 500 à tout le monde : le savoir avant de bâtir un écran dessus.
- **Machine :** `doctor.py --pile <app>,<serveur>`, avec les noms que donne `--help`. Une pile absente de la liste :
  prendre la plus proche, ou aucune.

## 2. Les questions, en un seul message

Cinq au plus. Donner pour chacune la réponse retenue si la personne ne répond pas, et ne pas poser celles dont la
réponse est déjà dans les documents. « Fais tout toi-même » ou « je ne suis pas là » veut dire : prendre les défauts tout
de suite, les écrire dans `DECISIONS.md` et continuer sans finir son tour.

| Question | Défaut |
|---|---|
| Qui utilise l'app, et quel est le geste principal de chaque rôle ? | déduit de la demande, écrit dans le cahier |
| Quelle pile pour l'app et pour le serveur, ou « choisis » ? | tableau du §3 |
| Qu'est-ce qui existe : dépôts, serveur, maquettes, logo, nom de domaine, comptes de stores ? | rien : tout est créé, comptes à la fin |
| Que puis-je faire sans redemander : télécharger des dépendances, employer d'autres agents ou modèles, avec quel budget ? | voir ci-dessous ; autres modèles et dépenses : non |
| Quels téléphones, quel pays, quel réseau, quelles langues et quelle monnaie ? | émulateurs, Android modeste et 3G, langue de la personne |

**Téléchargements sans réponse de la personne :** les dépendances du projet, prises par son gestionnaire de paquets dans
les dépôts officiels, si les règles de l'environnement le permettent. Rien de plus : ni SDK, ni image d'émulateur, ni outil
installé sur la machine, ni gros fichier. Si même cela est exclu, choisir la pile qui se construit avec ce qui est déjà en
cache, l'écrire comme une contrainte dans `DECISIONS.md`, et construire hors ligne.

Rappeler dans le même message que la production, les stores et les dépenses seront toujours redemandés.

## 3. Choisir la pile

Le choix de la personne l'emporte. S'il met le projet en danger, le dire une fois avec une recommandation, puis suivre
sa décision. Sans choix de sa part :

### App

| Situation | Choix | Raison |
|---|---|---|
| une app Android en Kotlin existe, iOS à ajouter | Kotlin Multiplatform et Compose Multiplatform | réutilise le code et l'équipe, app légère |
| nouvelle app, interface très dessinée, petite équipe | Flutter ou Compose Multiplatform | même rendu partout, une seule interface |
| équipe web en TypeScript | React Native avec Expo | types et compétences partagés avec le web |
| une seule plateforme, ou besoins système profonds (widgets, montre, Bluetooth) | natif | accès direct, pas de pont à maintenir |
| contenu surtout consultable, pas d'usage hors ligne | site installable (PWA) | une coque autour d'un site est refusée par Apple (règle 4.2) |

### Serveur

| Situation | Choix |
|---|---|
| un serveur existe | le garder et le compléter, sans changer de langage |
| beaucoup d'administration, d'e-mails, de files de tâches | Laravel ou Django |
| même équipe TypeScript que l'app | Node avec NestJS ou Fastify |
| calcul, données, modèles d'IA | Python avec FastAPI |
| très forte concurrence, paiements, petit binaire | Go |
| équipe Java ou Kotlin | Spring Boot ou Ktor |
| très petite app sans règle métier propre | service géré (Supabase, Firebase), à écarter dès qu'il y a de l'argent ou des droits complexes |

Base de données par défaut : PostgreSQL. Dépôt par défaut pour un projet neuf : un seul, avec `app/`, `serveur/` et
`docs/`, pour que le contrat et le code avancent dans le même commit.

**Versions :** ne pas les écrire de mémoire. Lire la documentation officielle, choisir des versions stables compatibles
entre elles (langage, outil de construction, SDK, Xcode), les figer dans un fichier de verrouillage et les noter dans
`DECISIONS.md` avec la date.

## 4. Le périmètre

`PERIMETRE.md` est une matrice, une ligne par action d'un rôle :

| Rôle | Action | Touchers, saisies | Hors ligne | Sensible | Route (existe, à adapter, manque) | Version | Vu sur Android / iOS |
|---|---|---|---|---|---|---|---|

`chantier.py verifie` lit les deux dernières colonnes : « v1 », « plus tard » ou « ailleurs », puis la preuve.

- Partir des actions, pas des écrans : une app mobile ne recopie pas un portail web. Les plus fréquentes au téléphone
  d'abord.
- Si un portail ou une autre app existe, elle fixe les règles métier, les textes et les validations.
- La personne valide la matrice. En attendant, avancer sur ce qui n'en dépend pas : serveur local, comptes, squelette.
  Avec une carte blanche, la valider soi-même et écrire pourquoi dans `DECISIONS.md`.
- Une fonction absente de la matrice ne s'ajoute pas en silence.

## 5. Le contrat d'API

`API.md`, ou une spécification OpenAPI, décrit chaque route utilisée : méthode, chemin, droits, corps, réponses, refus,
limites. Il s'écrit avant l'écran.

- Enregistrer de vraies réponses du serveur local comme exemples, et tester l'app contre elles. Des exemples inventés
  cachent les écarts de type, les champs absents et les dates au format inattendu.
- Garder à part la liste des champs que le serveur n'envoie jamais.
- Retirer des exemples tout jeton et toute donnée personnelle.

## 6. Les menaces et les blocages

- **Menaces :** pour chaque rôle, ce qu'il peut voler, falsifier ou lire, et la mesure prévue (`securite.md` §1). Les
  écrire avant les parcours : une protection ajoutée après coup oblige à refaire les écrans.
- **Blocages :** ouvrir `BLOCKERS.md` dès maintenant avec ce qui prend des jours : comptes développeur Apple et Google
  (la société de préférence), clé de notifications d'Apple, projet Firebase, prestataire de paiement, SMS et e-mails,
  nom de domaine, textes juridiques, comptes de démonstration, téléphones d'essai.

## 7. Condition de sortie

- `CAHIER.md` : mission, rôles, ordre des priorités, budgets, règles propres au projet, définition de « terminé ».
- Périmètre arrêté, pile choisie et justifiée, menaces et blocages écrits.
- Environnement relevé, suites existantes lancées, mesures de référence notées.
- La personne a reçu un résumé court : ce qui sera construit, dans quel ordre, ce qui dépend d'elle.
