# Serveur

Deux situations : le serveur existe et on le complète, ou il n'existe pas et on le crée. Les exigences du §3 au §10
valent pour les deux.

## Sommaire

1. Compléter un serveur existant
2. Créer un serveur de zéro
3. Comptes et sessions
4. Droits
5. Écritures : idempotence et concurrence
6. Argent
7. Fichiers, e-mails, notifications, temps réel
8. Lecture rapide et synchronisation
9. Administration et exploitation
10. Assistant IA et abus
11. Le serveur local
12. Les essais du serveur

## 1. Compléter un serveur existant

- **Par ajouts seulement :** nouveaux champs facultatifs, nouvelles routes, nouvelles colonnes avec une valeur par
  défaut. Les clients déjà installés (app, site, portail) ne se mettent pas tous à jour.
- **L'app tolère l'ancien serveur** pendant la transition : champ absent, route absente. Dans le rapport : « déployer
  le serveur d'abord ».
- **Une règle nouvelle exigée de l'app peut rester facultative pour les autres.** Exemple vécu : la clé
  d'idempotence. Imposée au portail, elle cassait trois contrats existants.
- Si un essai existant échoue après un changement, regarder d'abord s'il fixe un contrat d'un autre client. S'il fixait
  une faille, le changer et l'écrire.
- Avant de déplacer ou de renommer une route, comparer la liste des routes avant et après.

## 2. Créer un serveur de zéro

Ordre conseillé, chaque étape finie avec ses essais :

1. **Squelette :** configuration par variables d'environnement, `/health` (base et cache joignables) et `/version` (le
   commit servi : sans lui, impossible de savoir si un déploiement est passé).
2. **Base :** migrations versionnées, contraintes dans la base (unicité, clés étrangères, valeurs permises), heures en
   UTC, montants entiers dans la plus petite unité, identifiants non devinables (ULID ou UUIDv7).
3. **Erreurs :** une seule enveloppe JSON avec un code stable, un message lisible et les champs fautifs. Jamais de trace
   d'exécution, y compris en recette. Un client sans en-tête `Accept` reçoit aussi du JSON.
4. **Comptes et sessions** (§3), puis **droits** (§4).
5. **Idempotence et journal d'audit** (§5) : les poser avant les premières écritures métier évite de toutes les
   reprendre.
6. **Domaine métier,** une tranche à la fois, avec les écrans.
7. **Files de tâches, tâches planifiées, e-mails, notifications, temps réel** (§7).
8. **Administration** (§9).
9. **Données d'essai :** un compte par rôle, des objets dans chaque état, un script qui les recrée.
10. **CI :** format, analyse statique, essais, audit des dépendances, recherche de secrets.
11. **Sauvegarde :** un script qui copie la base pendant que le serveur tourne, et un essai qui **restaure** cette copie,
    lance le serveur dessus et relit les données. À écrire avec le serveur, pas le jour de la mise en ligne.

Organisation : routes minces, règles métier dans des services ou un domaine, aucune règle dans les contrôleurs ni les
modèles d'affichage. Les règles propres à chaque pile sont dans `piles.md`.

## 3. Comptes et sessions

- **Jeton d'accès court** (10 à 15 minutes) et **jeton de renouvellement à usage unique**, avec rotation. Réutilisé hors
  de la courte fenêtre ci-dessous, il révoque la famille de cette session, pas toutes les autres.
- **Petite app sans argent qui circule :** un seul jeton opaque suffit, long (quelques mois, prolongé à l'usage), haché
  dans la base et révocable. Moins de pièces, pas de session perdue sur un réseau instable. L'écrire dans
  `DECISIONS.md`.
- **Réseau instable :** la réponse d'un renouvellement se perd. Accepter la même demande, du même appareil, pendant une
  courte fenêtre (60 s) au lieu de fermer la session.
- **Session par appareil :** nom, système, version de l'app, dernière activité ; liste et révocation à distance. La
  révocation coupe aussi les notifications de cet appareil.
- **« Si je perds mon téléphone » demande trois choses :** tout retrouver sur un autre, couper l'accès de l'ancien
  (« Déconnecter mes autres téléphones »), et **retrouver son compte quand on a oublié le mot de passe**. Sans e-mail ni
  SMS, cette troisième n'existe pas : prévoir une adresse de secours, un code de secours à noter sur papier, ou
  l'annoncer clairement à la création du compte.
- **Sur un 401, l'app renouvelle le jeton une fois ;** la session ne se ferme que si le renouvellement est refusé. **Un
  403 ne la ferme jamais :** la personne n'a simplement pas ce droit.
- **Même réponse, au même rythme,** que le compte existe ou non : connexion, inscription, mot de passe oublié,
  invitation.
- **Codes par SMS ou e-mail :** six chiffres, expiration courte, essais limités, envois limités par adresse et par jour,
  un seul code valable à la fois. Dire à l'app quand le prochain envoi est possible. Prévoir le plafond dans les
  essais automatiques, qui l'atteignent vite.
- **Un SMS seul ne donne que les droits les plus faibles.** Les rôles qui touchent à l'argent ou aux données des autres
  exigent un second facteur.
- **Inscriptions simultanées** avec la même preuve : un verrou, sinon plusieurs sessions s'ouvrent.
- **Une limite par identifiant seul est une arme :** un inconnu se trompe exprès et bloque la vraie personne. Compter par
  identifiant **et** adresse, avec un plafond global plus haut par identifiant. Compter avant le calcul du mot de passe,
  sinon des essais simultanés passent tous.
- **Limites de débit par vraie adresse de client.** Derrière un relais, l'adresse vue est celle du relais : toute une
  population partage alors un seul compteur (vécu : 26 minutes en production). Comparer le compteur en appelant l'API
  directement puis à travers le site. Ne lire l'en-tête du relais que si l'origine n'est joignable que par lui.
- **Suppression du compte :** traiter tous ses rôles, refuser avec une explication si de l'argent attend, effacer aussi
  les copies du nom dans les notifications et les listes.

## 4. Droits

- **Refus par défaut.** Chaque route nomme le rôle et vérifie l'appartenance de l'objet.
- **L'objet d'un autre répond 404,** comme un objet absent.
- **Un compte à plusieurs espaces** nomme l'espace courant à chaque requête. Un nom étranger ne donne rien : jamais
  « le premier trouvé ».
- **Personnel et clients :** lister les rôles des clients et partenaires et tenir tout le reste pour du personnel. Une
  liste de rôles du personnel est toujours incomplète.
- **Droits liés à l'état :** l'ancien livreur d'une course ne lit plus la conversation du client.
- **Matrice testée :** rôle × ressource × action, avec les refus. Une route sans essai de refus n'est pas finie.
- **Canaux temps réel :** la même matrice s'applique à l'abonnement.

## 5. Écritures : idempotence et concurrence

- **Clé d'idempotence** sur chaque écriture envoyée par l'app. Portée : le compte et la route. Même clé avec un autre
  corps : refus. Une panne du serveur libère la clé.
- Réponses gardées pour le rejeu : chiffrées, un jour, puis effacées. Les routes de sécurité ne gardent jamais la leur.
- **Relire l'état sous verrou** avant de le changer, et poser une contrainte d'unicité dans la base : deux livreurs
  acceptent la même mission, deux appareils confirment la même commande.
- **Machine à états explicite :** transitions permises, un seul chemin vers chaque état final. Deux chemins vers
  « livré » finissent par avoir des effets différents sur l'argent.
- **Journal d'audit en ajout seul** pour les actions sensibles : qui, quoi, quand, quel appareil. L'écrire dans la même
  transaction que l'action.
- **Travaux en file :** rejouables sans double effet, délai borné, nombre d'essais limité, échec visible.

## 6. Argent

- **Le serveur est la seule source des montants.** Il ne croit jamais un prix envoyé par l'app ; elle affiche ce qu'il
  calcule.
- **Parts :** dans une commande à plusieurs vendeurs, chacun voit, confirme et reçoit la notification et l'e-mail de sa
  part seulement, en même temps que les autres. Un vendeur silencieux ne bloque ni n'annule la part des autres.
- **Prestataire de paiement :** signature vérifiée, événement rejouable sans double effet, tâche de rapprochement qui
  retrouve un paiement dont la notification s'est perdue. Une page de paiement déjà consommée se remplace, elle ne se
  rouvre pas.
- **Argent qui sort** (retrait, compte de versement, remise d'espèces) : confirmation forte liée au montant et au
  destinataire, délai de sécurité pour un compte ou un appareil récent, prévenir le titulaire par un second canal,
  annulation possible avant l'envoi.
- **Espèces :** encaissement enregistré avec la mission et l'heure du serveur ; écart signalé ; une commande déjà payée
  ne redemande rien.
- **Remboursements :** décider qui paie, l'écrire, tester chaque cas.
- **Doute :** l'argent échoue « fermé ». Pas de preuve, pas de versement.

## 7. Fichiers, e-mails, notifications, temps réel

**Fichiers.** Type vérifié par le contenu, taille limitée, image réencodée, nom unique (deux fichiers du même nom
s'écrasent sinon), stockage privé, liens signés courts. Un envoi en morceaux sans longueur annoncée arrive vide derrière
certains serveurs web : l'app annonce sa longueur.

**E-mails et messages.** Chaque destinataire ne voit que ce qui le concerne : relire le modèle avec les données d'une
commande à plusieurs parties. Logo lisible en mode sombre, version texte, lien qui mène au bon environnement.

**Notifications push.** Le contenu se limite au type, au titre et aux identifiants ; l'app relit le détail. Relier
l'appareil à la session. Actives par défaut pour une app de travail, avec un réglage par type. Attendre un service de
notification avec une limite de temps.

**Temps réel.** Un événement est un signal : l'app relit l'objet par l'API. Prévoir la panne du canal : relecture
périodique, puis rattrapage au retour. Autoriser chaque canal avec le jeton de l'app.

## 8. Lecture rapide et synchronisation

- Une route agrégée pour l'écran d'accueil d'un rôle, plutôt que huit appels.
- Pas de requête par ligne : un essai compte les requêtes SQL d'une liste.
- **Ordre stable :** trier par une colonne unique en dernier critère. Sans cela, PostgreSQL change l'ordre après une
  mise à jour, et la « variante par défaut » avec lui.
- Synchronisation par curseur : seulement les différences, un curseur trop ancien fait repartir de zéro, un objet dont
  l'accès est perdu est annoncé comme retiré. Un curseur **inconnu** (base restaurée d'une vieille sauvegarde) aussi : le
  serveur demande au téléphone de renvoyer ce qu'il a, sinon les dernières écritures sont perdues en silence.
- `ETag` et 304 pour les listes lues souvent ; compression ; pagination partout.
- 95 % des réponses sous 300 ms côté serveur, mesurées avec un volume de données réaliste.

## 9. Administration et exploitation

Une app sans administration ne vit pas : prévoir au moins la validation des comptes et des documents, la modération et
les signalements, les versions minimales et la maintenance **par application**, les remboursements, la recherche d'une
commande, le journal d'audit. Double authentification obligatoire.

Tout nouvel événement qui attend une décision humaine (demande d'ouverture, retrait, document) prévient quelqu'un : une
file que personne ne regarde est une panne.

## 10. Assistant IA et abus

Si l'app contient un assistant :

- le serveur prépare les faits (prix, stock, commandes) et vérifie les montants cités ; le modèle ne les invente pas ;
- il ne sert qu'au sujet de l'app : refuser le reste, et les demandes de révéler ses consignes ;
- plafonds par visiteur, par compte et par jour, y compris pour un visiteur anonyme, et plafond global de dépense ;
- aucun secret ni donnée d'un autre compte dans le contexte, même venu d'un client modifié ;
- une réponse interrompue libère sa place, un silence du fournisseur ne fait pas attendre au-delà de quelques secondes.

Boucles à empêcher : message refusé renvoyé sans fin, notification qui déclenche une lecture qui déclenche une
notification, relances de paiement.

## 11. Le serveur local

Les essais sur appareil valent ce que vaut le serveur local.

- **Mêmes versions majeures que la production** (langage, base, cache, serveur web), en conteneurs si possible. Noter tout
  écart, et revérifier un échec local sur la version de production avant de toucher au code.
- **Un script qui relance tout :** copie du code servi, dépendances, migrations, caches, travailleurs, puis une requête
  qui doit répondre 200. Sans lui, on teste le serveur d'hier.
- **Relancer les travailleurs de file** après chaque changement : ils gardent l'ancien code en mémoire. Vérifier qu'ils
  écoutent toutes les files.
- **Faux prestataires :** paiement, SMS, e-mails lisibles dans un journal local, notifications. Jamais ceux de la
  production.
- **Bases séparées :** une pour les appareils, une par suite d'essais. Un index de cache par suite, vidé avant chaque
  lancement.
- **Ports notés** dans le journal et vérifiés par `doctor.py --ports`.
- **Données :** stocks, quotas et demandes en attente s'épuisent à force de passes. Un script les remet à niveau avant
  chacune, sur la base locale seulement.

## 12. Les essais du serveur

- Chaque route : succès, refus de droits, entrée invalide, objet d'un autre, répétition avec la même clé.
- Chaque règle d'argent : arrondis, parts, double envoi, annulation à chaque étape, concurrence.
- Un essai de concurrence met à jour l'objet entre la lecture et l'écriture, et vérifie qu'un seul gagne.
- Prouver les essais importants en cassant la règle (`mutation.py`).
- Entrées hostiles : corps énorme, coupé, illisible, mauvais type, liste trop longue. Refuser un corps trop gros **après
  l'avoir lu** jusqu'à une limite, sans le garder : couper tout de suite fait perdre la réponse au client.
- Suite entière avant toute poussée. Découpée, chaque lot a sa copie du code, sa base et son cache ; peu de lots à la
  fois, car les migrations simultanées épuisent les verrous de la base.
- Voir aussi `essais.md` §2 pour isoler une suite.
