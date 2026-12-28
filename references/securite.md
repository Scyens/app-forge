# Sécurité

## Sommaire

1. Les menaces d'abord
2. Exigences du serveur
3. Exigences de l'app
4. Actions sensibles : la clé de l'appareil
5. Corriger une faille de bout en bout
6. Secrets
7. Vie privée
8. Contrôles outillés
9. Test d'intrusion
10. Le registre

## 1. Les menaces d'abord

Avant les parcours, pour chaque rôle : les biens (argent, données des clients, pièces d'identité, compte), l'attaquant
(client malveillant, collègue fraudeur, concurrent, voleur de téléphone, réseau espionné, app modifiée), la mesure et
la preuve attendue. Questions qui trouvent les vrais problèmes :

- Que se passe-t-il si je change l'identifiant dans l'adresse ?
- Qui gagne de l'argent en appelant cette route deux fois, ou dans le désordre ?
- Que garde la personne qui vient de perdre son rôle ?
- Qu'apprend-on en comparant deux réponses : compte existant ou non, code presque juste ?
- Que voit celui qui tient le téléphone déverrouillé, ou seulement son écran verrouillé ?
- Quelle route répond « fait » sans rien faire ?

## 2. Exigences du serveur

Tout `serveur.md` §3 à §7, chaque point avec sa preuve dans le registre. En plus :

- essais répétés limités par compte, adresse et appareil, alerte au titulaire. Un blocage par numéro permet à un tiers
  de bloquer quelqu'un : ralentir plutôt que fermer, et garder une autre voie d'entrée. Un code court
  (4 chiffres) n'est sûr que si très peu d'essais par jour sont permis ;
- entrées validées, requêtes paramétrées, contenus affichés échappés ; une requête absurde (corps `null`, adresse mal
  formée, corps énorme) est refusée sans arrêter le serveur ;
- appels sortants limités à une liste d'hôtes, sans redirection suivie vers le réseau interne ;
- aucune trace d'exécution renvoyée, mode débogage coupé, y compris en recette ;
- codes de remise ou de retrait vérifiés par le serveur, jamais envoyés à l'app de celui qui doit les demander.

## 3. Exigences de l'app

- HTTPS seulement en recette et en production. L'exception HTTP vers `localhost` vit dans la seule configuration de
  développement ; vérifier dans le manifeste final qu'elle n'y est pas restée. Épinglage : sur les autorités, avec une
  clé de secours, une date de fin et une procédure de changement essayée ; sinon, ne pas épingler.
- Jetons dans le stockage sécurisé, champs sensibles de la base chiffrés avec les outils du système, jamais un
  algorithme maison.
- Rien de personnel dans les journaux, rapports de plantage, statistiques ou notifications.
- Effacement complet à la déconnexion, à la révocation et à la suppression du compte : base, images, cookies des pages
  web, fichiers partagés, historique de recherche, panier.
- Écrans sensibles protégés contre la capture ; presse-papiers vide ou à durée courte.
- Aucun secret dans le paquet : `paquet.py` le vérifie. Ce qui est dans l'app est public.
- Page web intégrée (paiement) : hôtes permis, pas de pont JavaScript, cookies effacés à la fin.
- Intégrité de l'appareil (Play Integrity, App Attest) : enregistrer d'abord sans bloquer. Beaucoup de téléphones
  modestes n'atteignent pas le meilleur niveau.

## 4. Actions sensibles : la clé de l'appareil

Pour un retrait, un changement de compte de versement, une remise d'espèces, un mot de passe :

1. À l'activation, l'app crée une paire de clés dans le matériel sécurisé, protégée par la biométrie ou le code. Le
   serveur garde la clé publique.
2. Le serveur donne un défi à usage unique, valable deux minutes, lié à l'action et à ses paramètres.
3. L'app signe ; le serveur vérifie signature, appareil, but, paramètres et usage unique, dans la transaction de
   l'action.

C'est plus sûr qu'un code par SMS, qui arrive sur le téléphone volé, et plus rapide qu'un mot de passe. Un appareil
récent attend un délai de sécurité avant de faire sortir de l'argent.

## 5. Corriger une faille de bout en bout

1. **La reproduire** par un essai qui échoue, avec deux comptes si c'est un problème de droits.
2. **Trouver la cause,** pas le symptôme.
3. **Chercher le même motif** dans tout le code : une faille est rarement seule.
4. **Corriger côté serveur d'abord.** L'app se modifie, l'API est ce que l'attaquant appelle.
5. **Traiter le passé :** données déjà exposées, jetons déjà émis, demandes en attente. Choisir l'issue la plus sûre et
   prévenir les personnes touchées si nécessaire.
6. **Vérifier que les autres clients marchent encore.**
7. **Faire relire la correction :** elle ouvre parfois une autre porte.
8. **En production :** la mettre en ligne séparément et vite, avec accord. Dans un dépôt public, garder la branche
   privée jusqu'au déploiement et ne pas décrire l'exploitation dans le message de commit.

## 6. Secrets

- Fichiers à ne jamais commiter : `.env`, clés `.jks`, `.keystore`, `.p8`, `.p12`, comptes de service, fichiers de
  configuration Firebase si le dépôt est partagé.
- `commit_sur.py` contrôle chaque commit. Chercher aussi dans **tout l'historique** au début du chantier
  (`gitleaks git`) : un ancien secret reste lisible après sa suppression.
- Un secret trouvé ou collé dans une conversation est à renouveler. Le dire, sans le répéter.
- Les fichiers de clés vivent dans un dossier personnel aux droits restreints, avec une sauvegarde faite par la
  personne.
- Une fausse valeur d'essai trop réaliste déclenche les alertes : en choisir une manifestement fausse.

## 7. Vie privée

- Ne donner à chaque rôle que ce dont il a besoin, le temps où il en a besoin : le téléphone du client pendant la
  course, masqué ensuite.
- Durées de conservation écrites : positions, pièces d'identité, messages, journaux.
- Suppression du compte dans l'app et par une page web, avec ce qui est gardé et pourquoi.
- Statistiques et publicité : rien sans nécessité et sans accord.

## 8. Contrôles outillés

En continu : recherche de secrets, analyse statique (Semgrep, règles de la pile), audit des dépendances de chaque
gestionnaire. Sur une version candidate : `paquet.py`, analyse du paquet (MobSF si disponible), configuration TLS des
serveurs (testssl.sh). Un outil absent se signale ; il ne s'installe qu'avec l'accord donné au démarrage.

Vérifier chaque alerte dans le code : beaucoup sont fausses, quelques-unes changent tout.

## 9. Test d'intrusion

En local, sans demander. Sur une recette, avec l'accord écrit du propriétaire et dans le créneau prévu. Jamais en
production.

- Comptes d'essai : deux par rôle, pour les accès croisés.
- Accès aux objets d'un autre par chaque route, essais répétés, rejeu, désordre, montants modifiés, canaux des autres,
  fichiers piégés, liens piégés.
- Rapport : gravité, cause, correction, essai qui empêche le retour. La personne l'accepte ; un test par quelqu'un
  d'extérieur reste conseillé quand il y a de l'argent.

## 10. Le registre

`SECURITE.md` tient une ligne par exigence :

| Exigence | Référence (MASVS, ASVS, API Top 10) | Preuve : fichier, essai, relevé | État | Écart et décision |
|---|---|---|---|---|

« Fait » sans preuve compte comme un écart. Critique et élevé : corrigés avant publication. Moyen : un plan daté.
