# Essais, robustesse, convergence

## Sommaire

1. Ce que prouve chaque niveau
2. Isoler une suite
3. Prouver qu'un essai voit
4. Les parcours de bout en bout
5. Le banc : réseau et pannes
6. Pannes et cas limites
7. Trier un échec
8. Pendant une passe
9. Converger
10. Charge

## 1. Ce que prouve chaque niveau

| Niveau | Prouve | Ne prouve pas |
|---|---|---|
| unitaire, code commun | une règle, un état, un calcul | l'affichage, le réseau réel |
| contrat, contre des réponses enregistrées | l'app comprend le serveur d'aujourd'hui | le serveur de demain : réenregistrer après chaque changement |
| serveur | droits, règles, concurrence simulée | la contention réelle, les réglages de production |
| interface sur appareil | un écran réagit | le trajet complet |
| bout en bout | les rôles travaillent ensemble | ce qui dépend du vrai téléphone et du vrai réseau |
| à la main, comme une personne | ce que les autres ont oublié | la répétition |

**Jouer comme un utilisateur :** créer une boutique, ajouter un produit, acheter, livrer, encaisser, rembourser,
administrer, chacun **par l'interface** de son rôle, mobile ou web. Ne jamais modifier le code ni la base pour qu'un
parcours passe. Un défaut trouvé se corrige dans le dépôt où il se trouve, puis le parcours recommence du début.

## 2. Isoler une suite

- Une base, un cache et un dossier de fichiers par lot. Des lots qui partagent un dossier effacent les fichiers les uns
  des autres.
- Compteurs de limites remis à zéro entre deux lancements : sinon des réponses 429 sans rapport avec le changement.
- Dépendances copiées, pas liées : certains outils refusent un lien symbolique.
- Pas d'outil de traçage pendant la suite, il épuise la mémoire.
- Horloge, langue et fuseau fixés. Date d'essai au format exact du serveur.
- Ne rien modifier dans l'arbre pendant qu'une suite le lit : travailler dans une copie.
- Suite entière avant toute poussée : certains essais lisent tout le code source et cassent loin du changement.

## 3. Prouver qu'un essai voit

Un essai qui n'a jamais échoué ne prouve rien.

- **Correction :** écrire l'essai, le voir échouer, corriger, le voir passer.
- **Règle importante** (argent, droits, file d'envoi, sécurité) : casser la règle avec `mutation.py` et vérifier que
  l'essai rougit **pour la bonne raison**, pas à cause d'une erreur de compilation.

```bash
python3 <skill>/scripts/mutation.py --fichier src/Payout.php \
  --ancien 'if ($amount > $balance)' --nouveau 'if (false)' \
  --attendu 'Failed asserting' -- vendor/bin/pest --filter PayoutTest
```

- Mutation survivante : une seconde protection fait le même travail, l'essai regarde au mauvais endroit, ou la règle ne
  sert à rien. Comprendre laquelle.
- Ne jamais affaiblir une attente pour qu'elle passe. Si l'attente était fausse, l'écrire.

## 4. Les parcours de bout en bout

Dix familles, à traduire dans le métier de l'app. Chacune sur les deux plateformes, en 3G, et au moins une fois avec
l'app fermée de force au milieu.

| N° | Parcours | Ce qu'il faut voir à la fin |
|---|---|---|
| 1 | le trajet principal, payé en ligne, avec tous les rôles | chaque écran à jour, argent juste partout |
| 2 | le même avec l'autre moyen de paiement | espèces, écarts, remises |
| 3 | échec et retour en arrière | statuts et argent justes |
| 4 | annulations et refus, par chaque rôle, à chaque étape | personne ne reste bloqué |
| 5 | tout le trajet hors ligne, puis retour du réseau | aucun doublon, conflits expliqués |
| 6 | concurrence : deux personnes, deux appareils | un seul gagnant, l'autre comprend |
| 7 | attaques : objet d'un autre, codes devinés, jeton volé, session révoquée | refus, blocage, alerte |
| 8 | arrivée d'une nouvelle personne, de l'invitation à la première tâche | documents, validation, notifications |
| 9 | compte : mot de passe oublié, double facteur, appareils, suppression | données effacées, vérifié en base |
| 10 | mise à jour obligatoire et maintenance | écran bloquant, puis levée |

**Écriture des parcours :**

- viser un élément par son identifiant ou son texte exact, jamais par ses coordonnées ;
- attendre un état (bouton actif, ligne reçue), pas une durée ;
- faire défiler jusqu'à l'élément : sous le pli, un toucher tombe ailleurs ;
- vérifier l'effet au serveur, pas seulement à l'écran, en laissant à une file en 3G le temps d'arriver ;
- lire les codes par script, sans les afficher ;
- partir d'un état connu (`ecran.py depart`, données remises à niveau) et non compter sur la fin du parcours d'avant ;
- à l'échec, écrire l'étape, la raison et les repères visibles, sans donnée personnelle.

## 5. Le banc : réseau et pannes

`reseau.py` se place entre l'app et le serveur local.

```bash
python3 <skill>/scripts/reseau.py lancer --ecoute 8001 --cible 8010 --etat <durable>/reseau.etat --journal <durable>/relais.txt
python3 <skill>/scripts/reseau.py pannes --port 8002 --etat <durable>/reseau.etat
python3 <skill>/scripts/reseau.py mode 3g --base --etat <durable>/reseau.etat      # fond en 3G pour toute la passe
python3 <skill>/scripts/reseau.py mode coupe --etat <durable>/reseau.etat          # « mode ok » revient au fond
python3 <skill>/scripts/reseau.py mode panne --type 503 --etat <durable>/reseau.etat
python3 <skill>/scripts/reseau.py bilan --journal <durable>/relais.txt
```

- `lancer` et `pannes` restent au premier plan : les lancer en arrière-plan.
- Modes : `ok`, `4g`, `3g`, `edge`, `irregulier`, `coupe`, `muet`, `panne`. Types de panne : `500`, `503`, `429`, `401`,
  `403`, `404`, `vide`, `tronque`, `html`, `lent`, `redirige`.
- L'app vise le relais : `adb reverse tcp:8000 tcp:8001` sur Android, `localhost:8001` sur le simulateur iOS.
- Le journal dit ce qui est vraiment parti : une requête absente du journal n'a pas quitté l'app. C'est souvent ce qui
  sépare un défaut de l'app d'un défaut de l'outil.
- Couper le réseau de l'appareil lui-même au moins une fois : le mode avion d'un émulateur garde parfois le Wi-Fi.

## 6. Pannes et cas limites

Un essai par ligne applicable, et la ligne dans `TEST_REPORT.md`.

- Serveur lent, muet, 500 en HTML, 503 avec délai, réponse vide, tronquée ou d'un autre type.
- Jeton expiré au milieu d'un envoi ; compte désactivé ; rôle retiré pendant la session.
- Objet annulé, réattribué ou supprimé pendant qu'on le modifie, en ligne puis hors ligne.
- Événement en double ; notification avant l'objet ; temps réel indisponible ; notifications indisponibles.
- Permission refusée, puis retirée en pleine tâche.
- App tuée à chaque étape d'une opération longue : suppression de compte, envoi de photo, paiement.
- Mise à jour de l'app avec des actions en attente.
- Gros compte (des milliers d'écritures) retrouvé sur un téléphone neuf en 3G ; serveur restauré d'une vieille sauvegarde.
- Horloge fausse, stockage plein, appel entrant, rotation, grande taille de texte, langue changée.
- Double toucher sur chaque bouton qui écrit.

## 7. Trier un échec

Trois suspects : l'app, l'outil d'essai, l'environnement. Ne corriger qu'après avoir désigné le bon.

1. **Environnement :** charge de la machine, mémoire de l'émulateur, serveur local à jour, travailleurs vivants, stock et
   quotas suffisants, bon appareil visé.
2. **Journal du relais et du serveur :** la requête est-elle partie ? Qu'a répondu le serveur ?
3. **Écran au moment de l'échec :** l'élément était-il grisé, sous le clavier, sous le pli, derrière une fenêtre du
   système ?
4. **À la main,** sur la même version. Puis sur la version d'avant le changement.
5. **Compter :** sur 20 essais, combien d'échecs avant et après. Une course de 1 sur 10 ne se prouve pas avec un
   seul passage.

Relancer jusqu'au vert sans cause est interdit : c'est ainsi qu'un vrai blocage de session a été pris pour de
l'instabilité. À l'inverse, trois parcours en échec de suite sont venus d'un émulateur usé. Un incident non expliqué
s'écrit avec ses circonstances et se surveille.

Diagnostic d'une attente sans fin : une version de développement avec un message à chaque étape de la chaîne suspecte,
puis retirer ces messages avant tout commit.

## 8. Pendant une passe

- Rien d'autre de lourd : ni construction, ni suite serveur, ni seconde plateforme.
- Ne modifier aucun script lu par la passe.
- Réinstaller l'app **et** l'app d'essai après chaque changement.
- Remettre à niveau stocks, quotas et demandes avant de commencer.
- Une manipulation de l'appareil pendant la passe l'annule : la recommencer.

## 9. Converger

1. Jouer tous les parcours et toutes les suites.
2. Pour chaque défaut : l'écrire (`TEST_REPORT.md`), le corriger du bon côté, ajouter l'essai qui l'aurait vu.
3. Recommencer **tout**.

**Compter juste.** Une passe est complète quand tous les parcours sont joués, et propre quand aucun n'échoue. Un échec
rompt la série, même s'il vient de l'outil. Un changement de l'app ou du serveur remet le compte à zéro sur toutes les
plateformes : la version enregistrée réunit donc les deux commits. Depuis la racine du projet :

```bash
python3 <skill>/scripts/passes.py ajoute --plateforme android --version <app>-<serveur> --reussis 10 --total 10
python3 <skill>/scripts/passes.py bilan --plateformes android,ios      # exigence lue dans le cahier : S 1, M 2, L 3
```

## 10. Charge

En local, ou sur la recette dans un créneau accordé, jamais en production.

- Écrire les hypothèses : nombre d'utilisateurs actifs, pic, envois de position, connexions ouvertes.
- Référence, pic attendu, rupture, pic soudain, endurance de deux heures.
- Objectifs au pic : 95 % des réponses sous 300 ms, 99 % sous 800 ms, moins de 0,1 % d'erreurs. Au-delà, des refus
  propres (429 avec délai), pas d'erreurs 500.
- Couper en local les travailleurs, le temps réel, la base : l'app et le serveur repartent seuls.
