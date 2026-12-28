# L'app

Principes valables pour toute pile, puis les points où un vrai chantier a trébuché. Les commandes propres à chaque pile
sont dans `piles.md`.

## Sommaire

1. Structure
2. Le squelette d'abord
3. Réseau
4. Hors ligne et file d'envoi
5. Temps réel et notifications
6. Session, stockage, biométrie
7. Navigation
8. Clavier et saisie
9. Textes, langues, dates, montants
10. Photos, position, permissions
11. Écrans : états, accessibilité, animations
12. Mises à jour et maintenance
13. Plusieurs apps dans un dépôt

## 1. Structure

- **Données à sens unique :** l'écran affiche un état, exposé par son ViewModel, tenu d'un dépôt, tenu de la base locale
  et du serveur. Aucune règle métier dans un écran.
- **Le code propre à une plateforme reste mince :** entrée de l'app et ponts vers le système, derrière une interface
  commune.
- **Dépendances :** peu, justifiées (maintenance, licence, poids, plateformes), figées.
- **Montants** en entiers. **Heures** du serveur, corrigées de l'écart avec l'horloge du téléphone.
- **Configurations :** développement, recette, production. La version de production ne contient aucune adresse de
  recette et refuse de démarrer si l'API n'est pas la bonne ; se rappeler ce garde-fou quand une version de production
  s'ouvre et se ferme aussitôt sur un téléphone d'essai.

## 2. Le squelette d'abord

Avant le premier bloc de fonctions, faire marcher sur les deux plateformes : lancement, connexion, un écran avec de
vraies données, une écriture par la file, un événement temps réel, déconnexion qui efface tout. C'est là que se
révèlent la signature, les permissions, le stockage sécurisé et les réglages réseau.

Y mettre dès le début : thème et jetons de design, textes traduits, journal sans donnée personnelle, rapport de
plantage, tests qui tournent sur les deux plateformes.

## 3. Réseau

- **Un seul renouvellement de jeton à la fois,** les autres requêtes attendent son résultat.
- **Renvoi automatique :** une lecture, oui. Une écriture, seulement avec la même clé d'idempotence. Une recherche
  envoyée en `POST` est une lecture : elle doit profiter de la même règle.
- **Connexion réutilisée au moment où le serveur la ferme :** la requête finit sans réponse. Les moteurs HTTP
  renvoient les `GET`, pas les `POST`. En 3G, avec un serveur qui ferme après 5 s d'inactivité, cela arrive souvent :
  renvoyer une fois, avec la même clé. Pas de renvoi après un délai dépassé.
- **Erreurs distinctes à l'écran :** hors ligne, serveur en panne, session finie, droit refusé, refus métier avec sa
  raison. Une connexion coupée en pleine requête est « hors ligne », pas « une erreur est survenue ».
- **Toujours envoyer** `Accept: application/json` et la langue choisie dans l'app : sinon le serveur répond en HTML, ou
  dans la langue du téléphone.
- **Longueur annoncée** pour les fichiers envoyés.
- **Sérialisation :** certains outils n'écrivent pas les valeurs par défaut, et le serveur refuse alors un champ
  « absent ». Valeur d'énumération inconnue, champ manquant, date avec fraction de seconde : ne jamais planter.
- **Réponse arrivée après une déconnexion ou un changement d'espace :** la jeter.
- **« En ligne »** se prouve par une réponse du serveur, pas par l'icône du réseau.

## 4. Hors ligne et file d'envoi

Pour une app de terrain, la base locale est la source des écrans et toute écriture passe par une file persistante.

**Le modèle le plus simple qui tient : un journal.** Quand le métier s'y prête (crédits, stocks, présences, relevés), on
ajoute des écritures et on en annule, on n'en modifie ni n'en efface aucune. Deux appareils ne se contredisent alors
jamais, un renvoi est sans danger, l'historique est gratuit, et un solde est toujours la somme de ses écritures.

- Chaque action porte un identifiant unique, qui sert de clé d'idempotence.
- **Ordre par objet,** pas global : une course bloquée n'arrête pas les messages d'une autre.
- Attente croissante avec une part de hasard ; respecter `Retry-After` ; repartir dès que le serveur répond.
- **Un refus arrête l'objet concerné et s'explique.** Un accusé de lecture refusé s'abandonne sans rien bloquer. Une
  écriture refusée ne reste pas comptée dans un total local que le serveur n'a pas : la montrer à part, avec sa raison et
  un geste pour la corriger ou la retirer.
- Acquitter seulement une réponse complète et claire. Une réponse vide ou tronquée n'est pas un succès.
- La file survit à la fermeture, au redémarrage et à la mise à jour : tester une migration de la base avec des actions
  en attente.
- Écrire la file **avant** de lancer l'envoi, dans une opération que la fermeture de l'écran n'annule pas.
- Montrer ce qui attend. Après une relance, un message en attente est toujours visible.
- Le serveur reste maître : afficher son état et dire ce qui a changé.
- **Nouveau téléphone, téléchargement en cours :** les totaux sont encore faux. Le dire (« montants incomplets ») jusqu'à
  la dernière page reçue. Ce défaut ne se voit qu'avec un gros compte en 3G : l'essayer ainsi.
- **Le serveur a perdu des données** (sauvegarde restaurée) : il ne connaît plus le curseur du téléphone, le lui dit, et
  le téléphone renvoie ce qu'il a. L'idempotence rend ce renvoi sans danger.
- À la déconnexion, effacer. Session perdue sans demande : garder la file, attachée à son compte. Un autre compte ne
  s'ouvre pas par-dessus une file non envoyée sans prévenir.
- Un curseur de synchronisation n'avance pas au-delà d'un objet illisible.

## 5. Temps réel et notifications

- Connexion seulement au premier plan ; notifications en arrière-plan.
- Reconnexion avec attente croissante, puis rattrapage par l'API. Canal refusé : ne pas redemander en boucle.
- Un même fait peut arriver par le canal et par la notification : une seule alerte.
- Un événement peut précéder l'objet : relire maintenant, et une fois encore quelques secondes après.
- **Permission** demandée après la connexion, avec une phrase d'explication, jamais au premier lancement.
- **Toucher une notification** ouvre l'écran exact, app fermée comprise.
- Ne jamais attendre un service de notifications sans limite de temps, surtout à la déconnexion ou à la suppression du
  compte : une seule tâche bloquée empêche la connexion suivante.
- Le simulateur iOS ne reçoit pas toujours de jeton ; un téléphone sans services Google n'en a pas.

## 6. Session, stockage, biométrie

- Jetons dans le stockage sécurisé du système (Keychain, Keystore), jamais dans les préférences.
- **Erreur de stockage sécurisé :** passagère ou définitive ? Effacer sur une erreur passagère déconnecte sans raison ;
  attendre sur une clé vraiment perdue bloque l'app. Relire deux fois avant de conclure.
- **Effacement interrompu** (app tuée pendant une suppression de compte) : le reprendre au lancement suivant, chaque
  étape bornée.
- **Biométrie : pour l'argent et la sécurité seulement.** La demander à chaque retour dans l'app gêne quelqu'un qui
  travaille ou conduit. Un verrouillage général reste un choix de la personne, désactivé par défaut.
- Écrans d'argent et de pièces d'identité : capture bloquée sur Android, contenu masqué dans le sélecteur d'apps sur
  iOS.
- Exclure les données chiffrées par une clé de l'appareil des sauvegardes du système.

## 7. Navigation

- **Double toucher :** deux appuis rapides ouvrent deux pages ou vident la pile. Une garde dans le navigateur, testée.
- **Bouton remplacé sous le doigt :** quand « Envoyer » devient « Arrêter », un second appui touche le nouveau bouton.
  Rester sourd quelques centaines de millisecondes.
- **Destination de départ figée :** la recalculer après une déconnexion donne un écran blanc.
- **Rotation, retour, changement de thème :** un effet lancé à l'entrée de l'écran repart et défait le choix de la
  personne. L'appliquer une fois par visite.
- **Types dans les routes :** du texte et des nombres. Une énumération dans une route a fait planter l'app iOS au
  lancement en Kotlin Multiplatform.
- **Navigation hors du fil principal :** plantage à la destruction de l'écran.
- Liens vers l'app : liens vérifiés du domaine, pas de schéma maison pour une action sensible, aucune action faite à la
  simple ouverture.

## 8. Clavier et saisie

- Le champ actif et le bouton de validation restent visibles, clavier ouvert, sur le plus petit écran visé (à défaut,
  360 × 640 dp sur Android, 375 × 667 points sur iPhone). Appliquer la marge du clavier une seule fois.
- « Rechercher » et « Terminé » ferment le clavier. Le pavé numérique d'iOS n'a pas de touche de retour.
- Messages passagers au-dessus du clavier.
- Correction automatique coupée pour les codes, identifiants, recherches et adresses.
- Mise en capitales à l'affichage, pas dans la valeur pendant la frappe : des caractères se perdent.
- Champ de code : coller, remplissage automatique, effacement d'un chiffre au milieu, ancien code encore dans le tampon
  du clavier.
- Clavier adapté, type de contenu déclaré, pour que le gestionnaire de mots de passe ne propose pas d'enregistrer un
  code.
- Préférer un choix, un scan, la position ou une valeur connue à une saisie.

## 9. Textes, langues, dates, montants

- Aucun texte en dur ; un essai repère les textes hors traduction et les traductions manquantes ou inutiles.
- Un même mot peut avoir deux sens : une clé par sens.
- **Espaces insécables** du français (« 1 500 F », « Vraiment ? ») : vérifier que la police les contient, sinon le
  montant se colle. Les normaliser avant de comparer un texte dans un essai.
- Séparateur décimal, mois, pluriels, ordre des mots : par langue.
- Dates du serveur avec ou sans fraction de seconde.
- Texte long, grande taille de texte, petit écran : le bouton principal reste atteignable.

## 10. Photos, position, permissions

- Sélecteur de photos du système : aucune permission de galerie.
- Compresser en mesurant le poids **sur chaque plateforme** : la même « qualité 85 » donne 300 Ko ici et 1,5 Mo là.
  Couleurs en sRGB, position retirée des métadonnées.
- Une photo prise hors ligne se garde scellée jusqu'à l'envoi, puis s'efface.
- Position seulement pendant la tâche qui en a besoin, arrêt immédiat à la fin, à la déconnexion et à la révocation.
  Permission « pendant l'utilisation » ; sur Android, un service visible.
- Permission refusée ou retirée en pleine tâche : expliquer, proposer les réglages, ne pas bloquer le reste.

## 11. Écrans : états, accessibilité, animations

- Aspect et textes : la porte visuelle de `design.md` §5, à chaque écran.
- Six états par écran : chargement, contenu, vide, erreur, hors ligne avec des données anciennes, refus.
- **Cohérence entre écrans :** une liste qui dit « sans commande » et une fiche qui en montre une est un défaut. Même
  définition, même source.
- Un chiffre de résumé utilise la même règle que la liste qu'il annonce.
- Accessibilité : nom de chaque bouton-icône, pas de lecture en double, cibles de 48 dp, contraste, texte à 200 %.
- Icônes de la barre d'état lisibles sur fond clair et sombre.
- **Animations brèves,** qui expliquent un changement et n'attendent jamais. Le geste de retour suit le doigt. Respecter
  le réglage « réduire les animations ».
- Écran de lancement : le vrai logo ; vérifier le format d'image, certains sont convertis en gros fichiers.

## 12. Mises à jour et maintenance

Au lancement et au retour au premier plan, l'app demande au serveur sa version minimale, sa dernière version et l'état de
maintenance, **pour cette app**. En dessous du minimum : écran bloquant avec le lien du store. Une erreur du serveur ne
lève ni ne pose le blocage. Ne pas s'en servir pour révéler une fonction que la revue n'a pas vue : les stores
l'interdisent.

## 13. Plusieurs apps dans un dépôt

Code commun dans des modules partagés, une app par produit. Sortir le code commun sans changer ses noms de paquets, puis
prouver que la première app est identique : mêmes essais, même taille à quelques octets près, même démarrage. Chaque app
a sa version, son identifiant, sa fiche et ses fichiers de configuration : une mise à jour de l'une n'oblige pas
l'autre.
