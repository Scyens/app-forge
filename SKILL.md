---
name: app-forge
description: Construit de A à Z, en autonomie, une application multiplateforme (Android et iOS, web ou bureau au besoin) et son serveur, jusqu'aux versions signées pour les stores. Couvre le cadrage, le choix de la pile (Kotlin Multiplatform, Flutter, React Native, natif ; Laravel, Node, Python, Go, Java), le serveur créé de zéro ou complété, l'app, les relectures, les essais de bout en bout sur émulateurs et téléphones, la vitesse, la sécurité, le hors ligne, le déploiement et le rapport final. Utiliser ce skill dès que la personne veut créer, finir, migrer, refondre ou auditer une app mobile ou multiplateforme, une app avec son backend, transformer des maquettes ou un cahier des charges en app, préparer une app pour Google Play ou l'App Store, ou reprendre un chantier d'app commencé. Pas pour une page vitrine ni une simple question de code. English triggers - build a mobile or cross-platform app, app with backend from scratch, Flutter, KMP or React Native app, ship to the stores, finish my app autonomously.
compatibility: Python 3.9 ou plus pour les scripts (bibliothèque standard seule ; Pillow ou ffmpeg pour les planches de captures). Construire pour iOS demande un Mac avec Xcode.
---

# App Forge

Mener un chantier d'app complet, de la demande au rapport final : l'app, son serveur, Android et iOS, avec une preuve
à chaque étape et le moins d'interruptions possible pour la personne.

Cette méthode vient d'un chantier réel : une app Android migrée vers Kotlin Multiplatform et iOS, une app de travail à
quatre rôles, un serveur et un portail web mis en production. Les pièges de `references/pieges.md` ont tous été
rencontrés. Ce qui concerne d'autres piles est l'état de l'art : le vérifier dans la documentation à jour.

`<skill>` désigne le dossier de ce fichier. Les scripts se lancent avec `python3 <skill>/scripts/<nom>.py` (`py -3` sous
Windows) et expliquent leurs options avec `--help`.

## Par où commencer

1. Chercher un chantier déjà ouvert : `python3 <skill>/scripts/chantier.py reprise --projet <racine>`.
   - **Il existe :** c'est une reprise. Relire les règles ci-dessous, puis les priorités et la définition de
     « terminé » dans `CAHIER.md`, puis le bloc « Reprise » de `JOURNAL.md`, et continuer à la prochaine action. Ne
     jamais refaire l'installation à l'aveugle.
   - **Rien :** commencer par la phase 0.
2. Lire tout ce que la personne a fourni (cahier, maquettes, dépôts, zip de marque) avant de poser une question.
3. Poser les questions utiles **en un seul message**, cinq au plus, chacune avec sa réponse par défaut
   (`references/cadrage.md`). Si la personne a demandé l'autonomie ou n'est pas là, ne pas attendre : noter les réponses
   retenues, les lui dire, et continuer.

## Les règles qui priment

Elles passent avant la vitesse d'avancement. Chacune a une raison, qui permet de juger les cas non prévus.

1. **Rien de factice.** Pas de bouchon, de `TODO`, de faux succès, de donnée inventée, de bouton sans effet ni de test
   désactivé. Ce qui ne peut pas être fini va dans `BLOCKERS.md`. Une façade découverte en production coûte bien plus
   cher qu'un manque annoncé.
2. **Dire vrai.** « Ça compile » ne veut pas dire « ça marche ». Toute affirmation s'appuie sur une commande et son
   résultat, ou sur un écran vu. Séparer ce qui est vu, testé, compilé ou supposé. Une affirmation qui se révèle
   fausse est corrigée, dans le journal et auprès de la personne.
3. **Protéger les secrets.** Jamais dans un dépôt, un journal, une capture, un document ou un message, même en partie :
   les lire par script, sans les afficher. Un secret collé dans le chat sert à son usage, ne va dans aucun fichier
   suivi, et son renouvellement est conseillé à la fin. Les clés de signature vivent hors des dépôts.
4. **Rien d'irréversible ni de partagé sans accord écrit pour cette action.** Fusion vers une branche partagée,
   déploiement, migration sur un serveur partagé, publication, dépense, test de charge ou d'intrusion ailleurs que sur
   sa propre machine, réécriture d'historique, suppression, message à un tiers. Une « carte blanche » couvre les choix,
   pas ces actions, et un accord pour la recette ne vaut pas pour la production.
5. **Rapidité, puis sécurité, puis robustesse**, sauf autre ordre dans le cahier. Une protection lente se rend rapide,
   elle ne se retire pas. Une optimisation se prouve par une mesure.
6. **L'existant ne régresse jamais.** Mesurer et tester avant d'y toucher. Le serveur change par ajouts : les anciennes
   versions de l'app et les autres clients continuent de marcher.
7. **Le cahier et les maquettes font foi, jusque dans les détails.** Un écart se décide, s'écrit et se justifie. Sans
   maquettes, une direction de design écrite en tient lieu : une app belle fait partie de la demande, même si elle n'est
   pas dite.
8. **Corriger de bout en bout.** Reproduire par un essai qui échoue, trouver la cause, chercher le même défaut
   ailleurs, corriger côté serveur et côté app, puis tout relancer.
9. **Construire ce qui manque** là où il manque (serveur, portail, outil), sur une branche et avec des essais, plutôt
   que de le lister. Le périmètre reste celui du cahier.

## Ce que l'agent décide, ce qu'il demande

| Seul, puis consigné dans `DECISIONS.md` | Demandé une fois, au démarrage | Demandé à chaque fois |
|---|---|---|
| architecture, bibliothèques, noms, détails de design absents des maquettes, animations, corrections, essais, commits et poussées sur une branche de travail | téléchargements (sans réponse : `cadrage.md` §2), recours à un autre fournisseur de modèles (le code part chez lui) et son budget, usage des téléphones branchés | tout ce que vise la règle 4 |

- Les sous-agents de l'outil en cours sont permis d'office ; les relectures à neuf en ont besoin.
- Face à un doute de sécurité, prendre l'option la plus sûre et l'écrire.
- Un besoin qui dépend de la personne (compte, clé, contrat, téléphone) va dans `BLOCKERS.md`, avec le format exact
  attendu, puis **on continue ailleurs**. On ne l'interrompt que si plus rien d'autre n'avance.
- Un refus du système de permissions est une réponse : passer par un autre travail, jamais par un détour.

Détails, délégation et comptes rendus : `references/autonomie.md`.

## Adapter la méthode à la taille

| Taille | Repère | Documents (`chantier.py init --taille`) | Allègements |
|---|---|---|---|
| S | 10 écrans au plus, un rôle | cahier, périmètre, journal, décisions, blocages, API, essais, stores, rapport | une ligne par rubrique suffit, une rubrique sans objet s'efface ; sécurité et mesures notées dans `TEST_REPORT.md` ; une passe propre par plateforme après la dernière correction |
| M | 40 écrans au plus, ou plusieurs rôles | plus sécurité et performance | deux passes consécutives sans défaut |
| L | au-delà, ou argent qui circule (paiements, retraits), pièces d'identité | plus les règles des agents délégués | trois passes consécutives sans défaut |

Ne s'allègent jamais : les règles, les essais de droits sur le serveur, un vrai passage sur chaque plateforme visée, le
rapport final. Dans les tableaux qui suivent, « Android et iOS » se lit « les plateformes du cahier ». Une plateforme
qui ne peut pas se construire ici (iOS sans Mac) devient un blocage écrit, pas un oubli.

## Le déroulé

| # | Phase | Condition de sortie | Lire |
|---|---|---|---|
| 0 | **Cadrage :** existant, questions, pile, périmètre, menaces, blocages | périmètre et pile arrêtés, environnement relevé (`doctor.py`), suites existantes lancées | `cadrage.md` |
| 1 | **Fondations :** dépôts, branches, CI, serveur local avec faux prestataires, contrat d'API, direction et jetons de design | un serveur et une app vides tournent ensemble, une commande relance tout, la direction est écrite | `serveur.md`, `design.md`, `piles.md` |
| 2 | **Serveur :** comptes, droits, idempotence, règles métier, administration | suite entière verte, matrice des droits testée, exemples du contrat enregistrés | `serveur.md`, `securite.md` |
| 3 | **Squelette de l'app :** connexion, un écran réel, déconnexion, stockage, file d'envoi, temps réel, mise à jour | ce trajet marche de bout en bout sur Android **et** sur iOS | `app.md`, `appareils.md` |
| 4 | **Fonctions,** bloc par bloc, avec la boucle ci-dessous | chaque ligne du périmètre v1 est vue à l'écran sur les deux plateformes, chaque écran a passé la porte visuelle | `app.md`, `design.md` |
| 5 | **Relectures :** code, produit, design | chaque constat vérifié, puis corrigé ou refusé avec sa raison | `relecture.md` |
| 6 | **Vitesse** | budgets tenus, ou écarts mesurés et écrits | `vitesse.md` |
| 7 | **Sécurité** | aucune faille critique ou élevée ouverte | `securite.md` |
| 8 | **Robustesse :** pannes, hors ligne, concurrence, charge | un essai par panne prévue | `essais.md` |
| 9 | **Convergence** | passes complètes consécutives sans défaut, même version | `essais.md` |
| 10 | **Versions signées et stores** | paquets vérifiés par `paquet.py`, fiches prêtes | `stores.md` |
| 11 | **Mise en ligne** | recette puis production, chacune avec son accord, observée 10 minutes ; serveur neuf : sauvegarde restaurée | `deploiement.md` |
| 12 | **Rapport final** | `chantier.py verifie` ne signale plus rien d'inattendu | `autonomie.md` |

Les phases 5 à 8 se jouent aussi en petit dans chaque bloc : trouver une faille au bloc 2 coûte moins cher qu'à la fin.
Lire la référence d'une phase en y entrant, et `pieges.md` par rubrique dès qu'un comportement surprend.

### La boucle d'un bloc

Un bloc est une tranche verticale que la personne peut essayer : quelques écrans et leurs routes.

1. Relire la maquette, la règle métier et le contrat. Lister les états : chargement, vide, erreur, hors ligne, refus,
   texte long, petit écran, compte sans droit.
2. Serveur d'abord : la route, ses droits, ses essais, refus compris. Mettre à jour le contrat et ses exemples.
3. App : modèle, dépôt, ViewModel, écran, essais.
4. Prouver les essais des règles importantes : `mutation.py` casse la règle, l'essai doit rougir.
5. Un passage sur appareil par plateforme (`ecran.py`, `iphone.py`), avec de vraies données et le réseau 3G de
   `reseau.py`. **Porte visuelle** (`design.md` §5) : captures ouvertes à leur taille réelle, défauts nommés, corrigés,
   recapturés. Puis une planche (`planche.py`), secrets et données personnelles masqués.
6. Relire son propre diff ; faire relire les blocs d'argent, de comptes ou de droits par un agent neuf.
7. Suite du périmètre, compilation des deux plateformes, puis `commit_sur.py` et journal.

## Tenir la distance

Un chantier dure plus longtemps qu'une fenêtre de contexte.

- **Le journal est la mémoire.** Mettre à jour le bloc « Reprise » à chaque commit : état, prochaine action, branches,
  processus lancés, commandes de relance. Le contexte peut être résumé à tout moment.
- **Rien d'utile dans un dossier temporaire.** macOS y efface les fichiers non lus depuis trois jours : outils,
  configurations et serveurs locaux vont dans un dossier durable.
- **Ne pas s'arrêter tant qu'il reste du travail faisable.** Un bilan de fin de phase n'est pas une fin : enchaîner.
  Lancer les tâches longues en arrière-plan, avec un réveil, et avancer ailleurs.
- **Ne jamais modifier un script ni un fichier lu par un essai pendant qu'il tourne.** Copier, modifier, remplacer
  d'un coup.
- **Machine partagée :** n'arrêter que ses propres processus, ne pas toucher aux simulateurs, bases et branches des
  autres, vérifier la charge avant un passage sur appareil (`doctor.py --attendre`).
- **Rythme :** faire marcher tôt un trajet complet, un passage sur appareil par bloc et non par écran, les vérifications
  fines pour l'argent et la sécurité. Mesurer son allure avant d'annoncer une date.

## Parler à la personne

- Sa langue, des mots simples, des notes courtes. Elle n'est pas forcément technique.
- Une question n'est pas un ordre : répondre sans rien changer, puis reprendre le travail. « C'est risqué ? Sinon
  fais-le » : répondre d'abord, puis agir selon la réponse.
- Pour chaque action qui lui revient (compte, clé, fichier, téléphone) : les étapes une à une, où cliquer, quoi copier,
  où le déposer. Et comment essayer l'app elle-même.
- Montrer : une planche de captures à chaque bloc vaut mieux qu'un paragraphe. Personne pour la recevoir : une planche
  finale par plateforme, avec le rapport.
- « Où en est-on ? » : deux chiffres, vers le rapport et vers la définition de « terminé », avec ce qui les sépare.
- « C'est fini ? » : oui seulement si tout ce qui suit est vrai. Sinon : ce qui est livré, ce qui manque, qui doit
  agir.

## Outils fournis

| Script | Rôle |
|---|---|
| `chantier.py init \| reprise \| verifie` | crée les documents, résume l'état pour une reprise, contrôle avant de conclure |
| `doctor.py` | outils, versions, appareils, mémoire, charge et ports ; attend une machine calme |
| `reseau.py lancer \| pannes \| mode \| bilan` | relais local : 4G, 3G, EDGE, coupure, serveur muet ou en panne ; journal masqué et temps de réponse |
| `ecran.py` | pilote Android : démarre l'émulateur, touche, écrit, attend, capture, coupe le réseau ; s'importe dans un parcours |
| `iphone.py projet \| simulateur \| essayer` | crée le projet Xcode, prépare un simulateur, joue les parcours et ne montre que le résultat |
| `mutation.py` | casse une règle, lance l'essai, restaure toujours, dit si l'essai l'a vue |
| `commit_sur.py` | commit refusé si un secret, un fichier sensible ou une branche partagée est en jeu |
| `passes.py ajoute \| bilan` | registre des passes ; compte les passes consécutives sans défaut par plateforme et version |
| `paquet.py` | APK, AAB, IPA : domaines de recette, identifiant, secrets, certificat, tailles |
| `surveille.py bascule \| stabilite` | suit un déploiement en lecture seule, mesure la coupure |
| `planche.py`, `contraste.py` | planche de captures légendée, zones masquées ; contraste des couleurs |
| `autotest.py` | vérifie que ces outils marchent sur cette machine : le lancer une fois avant le premier chantier |

## Terminé

Le travail est terminé quand tout ceci est vrai et prouvé dans les documents :

- chaque ligne du périmètre v1 fonctionne sur chaque plateforme du cahier, hors ligne compris s'il le demande ;
- le nombre de passes consécutives sans défaut est atteint, avec toutes les suites vertes ;
- les budgets de vitesse sont tenus, ou leurs écarts acceptés par écrit ;
- aucune faille critique ou élevée n'est ouverte ;
- chaque écran suit les maquettes ou a passé la porte visuelle ;
- l'existant n'a pas changé de comportement ;
- les versions signées sont vérifiées, `STORES.md` est rempli ;
- `BLOCKERS.md` n'a plus aucune ligne « ouvert ».

S'il ne reste que des actions de la personne, livrer le rapport et présenter le travail comme « non terminé, en
attente de… », avec la liste exacte. S'il reste du travail faisable, continuer.
