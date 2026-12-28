# Git, intégration, mise en ligne

## 1. Branches et commits

- Travail sur des branches ; aucune poussée directe sur une branche partagée sans accord.
- Commits petits et complets : chacun compile et passe ses essais. Message clair, avec le pourquoi.
- Commiter avec `commit_sur.py` : il montre ce qui part et refuse secrets, fichiers sensibles et branches partagées.
- Lire la liste des fichiers indexés. Des centaines de fichiers de construction ou des suppressions oubliées s'y
  glissent.
- Ne pas enchaîner essai et commit avec un filtre d'affichage au milieu (`essai | tail && commit`) : c'est le code de
  sortie du filtre qui compte, et un échec passe.
- Erreur dans un message déjà poussé : la corriger dans le journal plutôt que réécrire l'historique.
- Demande de fusion : ce qui change, comment c'est vérifié, ce qui reste.

## 2. Si la CI ne tourne pas

Facturation, quota, panne : c'est un blocage à signaler, pas une permission de s'en passer. Lancer ici les mêmes
contrôles, écrire les commandes et les résultats, et le dire dans la demande de fusion. Distinguer « échoue » et « ne
démarre pas ».

## 3. Avant une mise en ligne

1. **Fusionner dans une copie** et lancer la suite entière sur le résultat exact. Deux branches vertes peuvent donner une
   fusion rouge.
2. **Relire les migrations :** ajouts, données modifiées, verrous longs, ce qui est irréversible. Les lister pour la
   personne.
3. **Relever l'état de départ :** commit servi, routes publiques, temps de réponse, variables d'environnement
   nécessaires. Si le commit servi n'est pas dans le dépôt, on ne sait pas ce qu'on remplace : s'arrêter et demander.
4. **Prévoir le retour :** dernier bon commit, ce qu'une migration empêche de défaire.
5. **Vérifier ce qui n'existe qu'en ligne** (§7).
6. **Demander l'accord** avec un résumé : quoi, où, durée de coupure attendue, risques, retour arrière.

## 4. Mettre en ligne

- Avancer la branche jusqu'au **commit essayé**, sans nouveau commit de fusion : on déploie ce qu'on a testé.
- Savoir quelle branche déploie quoi, dépôt par dépôt. Lire le script de déploiement avant de le lancer.
- **« En ligne » se dit quand la nouvelle version a été vue servie,** pas quand le script se termine. Sans adresse à
  interroger : « envoyé, non vérifié ».
- Noter la mise en ligne dans un commit à part, après elle : le journal ne doit pas déplacer le commit essayé.
- Ordre : serveur, puis portail ou site, puis app.
- Suivre en lecture seule :

```bash
python3 <skill>/scripts/surveille.py bascule --url https://<recette>/api/health \
  --marqueur https://<recette>/version --attendu <commit> --minutes 30
python3 <skill>/scripts/surveille.py stabilite --url https://<recette>/api/health --url https://<recette>/api/<route publique> --minutes 10
```

- Sans route `/version`, choisir un marqueur absent de l'ancienne version : un fichier nouveau, une route nouvelle.
- Un déploiement échoue parfois pour une cause passagère (dépôt injoignable) : l'ancienne version reste servie. Lire le
  journal, relancer dans le cadre du même accord.
- Recette, observation, puis production avec **son** accord.
- Noter dans le journal : heures, commits avant et après, coupure mesurée, réponses anormales, migrations passées.

## 5. Première mise en ligne d'un serveur neuf

Un serveur créé de zéro n'a ni hébergement ni habitudes. Proposer à la personne un choix simple, avec son coût mensuel, et
attendre son accord. Avant d'y mettre de vraies données :

- domaine et certificat, pare-feu, accès par clé, compte de l'hébergeur au nom de la personne ;
- variables et secrets posés sur le serveur, jamais dans le dépôt ;
- **sauvegarde automatique de la base et des fichiers, hors de la machine, et une restauration essayée** : une sauvegarde
  jamais relue n'en est pas une ;
- travailleurs et tâches planifiées supervisés, relancés après un redémarrage ;
- alerte si le serveur ne répond plus, si les erreurs montent, si le disque se remplit ;
- journaux sans donnée personnelle, avec une durée de garde ;
- script de déploiement et retour arrière essayés d'abord sur une recette ;
- une page de notes pour la personne : où c'est hébergé, ce que cela coûte, qui a les accès, comment relancer.

Sans hébergement disponible, livrer le serveur prêt (image ou script d'installation, variables d'exemple, notes) et
inscrire l'hébergement dans `BLOCKERS.md`.

## 6. Après

- Trajets publics en lecture seule, comparés aux relevés d'avant. Pas de compte réel, pas d'écriture en production.
- Travailleurs relancés, tâches planifiées actives, files qui se vident.
- Compteurs de limite : les comparer en appel direct et à travers le site.
- Dix minutes sans anomalie avant d'annoncer que c'est en ligne. Ensuite, dire à la personne quoi surveiller.

## 7. Ce qui n'existe qu'en ligne

| Sujet | Contrôle |
|---|---|
| relais et CDN | adresse réelle du client, cache des réponses privées, options payantes activées (transformation d'images) |
| certificats | chaîne acceptée par la version minimale d'Android annoncée |
| HTTP/2 et HTTP/1.1 | fermeture des connexions inactives, envoi de fichiers |
| variables d'environnement | toutes présentes, aucune valeur de recette ; mode débogage coupé |
| prestataires | clés de production, adresses de rappel, hôtes sortants permis |
| stockage | droits, liens signés, sauvegarde |
| e-mails | domaine authentifié, liens vers le bon environnement, images accessibles |
| journaux | pas de jeton dans les adresses enregistrées par le serveur web |
| demandes en attente | que deviennent-elles avec la nouvelle règle ? |
