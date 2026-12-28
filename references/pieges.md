# Pièges réels

Tous rencontrés sur le chantier d'origine. Chercher ici le symptôme avant de deviner : la vraie cause était rarement
celle qu'on supposait d'abord.

## Sommaire

1. Réseau et HTTP
2. Sessions et comptes
3. File d'envoi et hors ligne
4. Argent et commandes
5. Serveur et base
6. Temps réel et notifications
7. Interface
8. Clavier et saisie
9. iOS
10. Android
11. Essais
12. Terminal, macOS, outils
13. Git et intégration
14. Assistant IA dans l'app
15. Mise en ligne
16. Le travail de l'agent

## 1. Réseau et HTTP

| On voit | Cause | Parade |
|---|---|---|
| en 3G, une recherche échoue de temps en temps, sans réponse | envoyée en `POST` sur une connexion que le serveur fermait après 5 s d'inactivité ; le moteur ne renvoie que les `GET` | renvoyer une fois, même clé ; dans le journal du relais, chercher une requête suivie de « fin » sans réponse |
| un envoi avec photo est refusé : « nom et prix absents » | corps en morceaux sans longueur, vide derrière FastCGI | annoncer la longueur de chaque fichier |
| erreurs en HTML ou en anglais | en-têtes `Accept` et `Accept-Language` non envoyés | les fixer dans le client HTTP |
| « une erreur est survenue » dans un tunnel | coupure en cours de requête non classée « hors ligne » | classer toutes les erreurs de transport |
| tous les visiteurs reçoivent 429 | la limite compte l'adresse du relais | adresse réelle du client, seulement là où elle est fiable ; comparer les compteurs en direct et à travers le site |
| de vieux téléphones ne joignent plus l'API | autorité racine absente de leur système | essayer la version minimale annoncée, embarquer la racine |
| une page se relit deux fois après « Réessayer » | deux déclencheurs pour la même lecture | un seul point de relance |
| la première page reste vide si le réseau revient | relectures suspendues avant la toute première | toujours tenter la première lecture |

## 2. Sessions et comptes

| On voit | Cause | Parade |
|---|---|---|
| connexion réussie, puis l'app ne fait plus rien | suppression de compte interrompue au lancement précédent, bloquée sur une attente sans limite | reprendre l'effacement, borner chaque étape |
| la session reste ouverte au serveur après déconnexion | refus du serveur (en-tête manquant) ignoré par l'app | vérifier l'effet au serveur dans l'essai |
| déconnexions sans raison | un 403 traité comme un 401, ou la réponse d'un renouvellement perdue | §3 de `serveur.md` |
| données d'une autre boutique | « le premier espace trouvé » | nommer l'espace dans chaque requête |
| iPhone réinstallé, déjà connecté sans qu'on l'ait demandé | le Trousseau survit à la désinstallation | au lancement, oublier un jeton sans données locales |
| une personne ne peut plus se connecter, sans s'être trompée | un inconnu épuise la limite de son identifiant | limite par identifiant et adresse, plafond global plus haut |
| compte perdu avec le téléphone | mot de passe oublié, ni e-mail ni SMS | adresse ou code de secours, ou l'annoncer à la création |
| réponse affichée après la déconnexion | requête encore en vol | rattacher chaque réponse à sa session |
| un ancien nom reste après suppression du compte | copies dans des notifications, des groupes | lister toutes les copies, vérifier en base |
| le compte d'essai ne reçoit plus de code | plafond quotidien voulu, atteint par les passes | vieillir les codes de la base locale seulement |
| la session de la fixture expire en plein parcours | jeton court gardé au départ | ouvrir une session au moment de s'en servir |

## 3. File d'envoi et hors ligne

| On voit | Cause | Parade |
|---|---|---|
| des messages ne partent plus | un accusé de lecture refusé bloquait la même file | file à part, refus sans conséquence abandonné |
| un message hors ligne disparaît après relance | l'écran lisait la mémoire, pas la base | afficher ce qui attend depuis la base |
| une écriture faite en quittant l'écran est perdue | opération annulée avec l'écran | l'écrire hors de la portée de l'écran |
| rien ne repart pendant 30 s au retour du réseau | attente croissante non interrompue | reprendre dès qu'une réponse arrive |
| retirer un refus ne relance rien | actions suivantes sans date d'envoi | relancer la file à chaque retrait |
| la conversation est vide après redémarrage | mémoire vide enregistrée avant la fin du chargement | n'écrire qu'après restauration |
| le serveur dit qu'un champ manque alors que l'app l'a | valeur par défaut non sérialisée | champ obligatoire, ou écriture des défauts |
| un chiffre ancien hors ligne sans avertissement | copie non signalée | dire « hors ligne » et l'heure de la donnée |
| nouveau téléphone : totaux faux pendant une demi-minute | gros compte en cours de téléchargement, montré comme complet | « montants incomplets » jusqu'à la dernière page |
| le total du téléphone dépasse celui du serveur | écriture refusée encore comptée | la sortir du total, la montrer avec sa raison |

## 4. Argent et commandes

| On voit | Cause | Parade |
|---|---|---|
| chaque vendeur reçoit par e-mail le total de toute la commande | le modèle lisait la commande entière | calculer la part, puis vérifier aussi push, facture, export |
| un vendeur silencieux bloque tout le monde | confirmations liées entre elles | chacun sa part, en parallèle, avec son délai |
| « commande reçue » alors que le paiement n'a pas pu s'ouvrir | succès affiché sans preuve | page d'état du paiement, avec reprise |
| « payer » rouvre une page morte | lien déjà consommé | en créer un nouveau après vérification |
| paiement réel non enregistré | file des notifications du prestataire non écoutée | écouter toutes les files, tâche de rapprochement |
| une commande payée redemande des espèces | montant non remis à zéro sur un chemin | essai par moyen de paiement et par étape |
| un choix proposé est refusé ensuite | la liste montre aussi ce que le serveur n'accepte pas | ne proposer que ce qui peut être accepté |
| retraits en attente au changement de règle | demandes sans la preuve nouvelle | échec fermé, fonds rendus, titulaire prévenu |

## 5. Serveur et base

| On voit | Cause | Parade |
|---|---|---|
| l'option par défaut change toute seule | aucun ordre stable après une mise à jour | dernier critère de tri unique |
| une route répond 500 à tout le monde | contrôle de droits appelé sans son objet | essayer chaque route avec un compte permis |
| une route précise ouvre une fiche | route générale déclarée avant | ordre, et essai |
| deux produits montrent la même photo | fichiers rangés par nom | nom unique |
| un champ ne peut plus être vidé | vide changé en `null`, puis filtré | distinguer absent et vidé |
| une route dit « fait » et rien ne change | bouchon oublié | vérifier l'effet, pas la réponse |
| cascade d'erreurs 500 après un refus normal | transaction annulée par la première erreur | point de reprise |
| échec d'une contrainte des semaines plus tard | ancienne date gardée lors d'une seconde revue | essai avec avance du temps |
| les tâches suivent l'ancien code | travailleur jamais relancé | relance dans le script de mise à jour |
| « out of shared memory » | trop de migrations simultanées | trois lots à la fois |
| essais d'accès rouges après un durcissement | l'essai fixait la faille | le corriger et l'écrire |
| connexion coupée au lieu d'un refus 413, par moments | corps abandonné avant la réponse | lire le reste sans le garder, puis refuser |
| une requête mal formée arrête le serveur, sans même un compte | exception hors de toute garde, serveur écrit sans cadriciel | garde autour de tout le traitement, essais avec des entrées absurdes |

## 6. Temps réel et notifications

| On voit | Cause | Parade |
|---|---|---|
| aucun événement reçu | deux objets du même nom, mauvais identifiant visé | un petit client à part pour écouter le canal |
| la connexion reste ouverte en arrière-plan | cycle de vie non suivi | lier au premier plan |
| deux alertes pour un fait | canal et notification | dédoublonner par identifiant |
| une notification ouvre l'accueil | paramètres perdus au lancement à froid, ou relance par le système juste après l'installation | essayer app fermée, une minute après l'installation |
| un vendeur rate ses commandes | alertes coupées par défaut | actives par défaut, réglage par type |
| détails d'argent sur l'écran verrouillé | contenu trop riche | type et identifiants seulement |

## 7. Interface

| On voit | Cause | Parade |
|---|---|---|
| écran blanc après la déconnexion | destination de départ recalculée | la figer |
| page vide après deux « Retour » rapides | double toucher | garde dans le navigateur, essai |
| un appui sur « Envoyer » déclenche autre chose | bouton remplacé sous le doigt | ignorer les appuis un court instant |
| l'onglet choisi change à la rotation | effet d'entrée rejoué | une fois par visite |
| la page ne s'ouvre pas après une création réussie | effet annulé par son propre changement d'état | consommer l'événement en dernier |
| « 31500 F » collé | espace fine absente de la police | tester les caractères, en choisir une présente |
| compte à rebours qui repart | calculé à l'ouverture de l'écran | heure du serveur |
| une date ne s'affiche pas | fraction de seconde non lue | lecteur tolérant, essai avec les deux formats |
| icônes blanches ou noires | teinte perdue en changeant de lecteur d'images | comparer des captures |
| heure et batterie invisibles | barre d'état claire sur fond clair | fixer le style dans les deux thèmes |
| le lien voisin s'ouvre | zone de toucher agrandie par la bibliothèque | ne pas l'agrandir quand une autre cible est proche |
| lecteur d'écran qui répète | texte et description tous deux lus | une seule source |
| un badge « Vérifié » que rien ne prouve | déduit d'un autre champ | n'afficher que ce que le serveur affirme |
| « Rembourseme / nt » sur iPhone, correct sur Android | la police de l'autre plateforme est plus large | boutons l'un sous l'autre ou texte plus court ; regarder les deux plateformes |
| l'app marche et a l'air d'une démonstration | composants par défaut, captures vues seulement en réduction | direction écrite, puis porte visuelle (`design.md` §2 et §5) |

## 8. Clavier et saisie

| On voit | Cause | Parade |
|---|---|---|
| le bouton de validation disparaît | marge du clavier absente, ou appliquée deux fois | une seule fois, au bon niveau, petit écran compris |
| « qa » devient « as » | correction automatique | la couper sur recherches et codes |
| « bienvenue10 » devient « BIENVEN » | capitales appliquées pendant la frappe | seulement à l'affichage |
| un code faux repart après correction | tampon du clavier en avance sur le champ | lire ce qui a changé, pas tout le texte |
| le gestionnaire de mots de passe garde un code | type de contenu absent | le déclarer « code à usage unique » |
| « Rechercher » ne ferme rien | action non traitée ; sur iPhone, rien d'autre ne ferme le clavier | fermer et rendre le focus |
| message caché | affiché derrière le clavier | au-dessus |

## 9. iOS

| On voit | Cause | Parade |
|---|---|---|
| l'app s'ouvre et se ferme aussitôt sur iPhone | garde-fou de version de production, visant une autre API | lire le rapport de plantage ; version de développement pour la recette |
| construction refusée avec un compte gratuit | domaines associés et notifications non permis | droits vides pour l'essai, identifiant propre |
| photo de 1,5 Mo | échelle de qualité différente d'Android | mesurer le poids obtenu |
| écran de lancement lourd ou aux couleurs fausses | image convertie par l'outil | JPEG, puis vérifier le catalogue |
| ancien écran de lancement | cache du système | nouveau nom d'image, ou redémarrage |
| mode d'arrière-plan sans usage | déclaré « au cas où » | le retirer, sinon refus |
| zone morte sous une barre native | vue d'habillage invisible | mesurer les vues, corriger chaque niveau |
| « touche indisponible » dans un essai | clavier sans arbre d'accessibilité | lire sa position, puis toucher la touche d'action |

## 10. Android

| On voit | Cause | Parade |
|---|---|---|
| « ne répond pas » juste après l'installation | vérification du code de débogage, machine chargée | juger sur une version de production |
| construction arrêtée à l'empaquetage | mémoire de Gradle | `--stacktrace` avant toute hypothèse, 4 Go |
| essai des permissions rouge sur un Android récent | permission ajoutée par le système | filtrer les implicites |
| stockage sécurisé effacé sans raison | erreur passagère prise pour définitive | classer, relire, ne pas effacer |
| clé inutilisable après un visage « faible » | exigence du système avant Android 15 | condition selon la version |
| réglages restés devant l'app | ouverture sans nouvelle tâche | drapeau adapté |
| rappel en retard d'une heure | alarme imprécise | deux alarmes, ou alarme exacte justifiée |

## 11. Essais

| On voit | Cause | Parade |
|---|---|---|
| succès avec zéro essai lancé | appareil détaché, filtre faux | lire le nombre d'essais |
| essai vert sans la correction | le composant visé ne s'affichait pas | attendre qu'il soit là |
| mutation survivante | autre protection, faux objet remplacé, ordre instable | comprendre, puis viser juste |
| essai bloqué sans fin | curseur clignotant, vrai fil avec horloge virtuelle | horloge maîtrisée, répartiteur d'essai |
| essai qui ne rend pas la main après un échec | serveur ouvert par l'essai, jamais fermé | fermer dans un `finally` ; avec Node, `--test-force-exit` |
| repère introuvable dans une boîte de dialogue | c'est une autre fenêtre pour l'outil | viser par le texte |
| rouge en CI, vert ici | dépend de la vitesse | attendre un état |
| échecs en série sans lien | cache partagé, compteurs de limites, `.env` modifié pendant la suite | isoler, recommencer proprement |
| toucher sans effet | bouton grisé, sous le pli, clavier, fenêtre d'empreinte devant | attendre « actif », défiler, vérifier le focus |
| texte introuvable | espace insécable, texte fusionné dans le nœud parent | normaliser, arbre non fusionné |
| élément introuvable qui était là hier | liste qui grandit à chaque passe | chercher par nom |
| produit indisponible | stock épuisé par les passes | remise à niveau avant chaque passe |
| le serveur n'a pas encore changé | action encore dans la file en 3G | attendre l'effet, avec une limite |
| app en anglais, en paysage, en gros texte | réglage laissé par un essai | remettre l'état de départ au début du parcours, pas à la fin |

## 12. Terminal, macOS, outils

| On voit | Cause | Parade |
|---|---|---|
| commandes introuvables dans un script zsh | variable nommée `path` | autre nom |
| « no matches found », ou toute la suite lancée | motif `*.x` non protégé | guillemets |
| branche « refs » absurde | `$H:refs` lu comme un modificateur | `${H}:refs` |
| liste d'options traitée comme un seul mot ; `$ADB shell` sans effet | zsh ne découpe pas les variables | tableau ou fonction ; `ecran.py` pour Android |
| script qui déraille au milieu | modifié pendant son exécution | copie, puis remplacement d'un coup |
| boucle d'attente sans fin | `pgrep -f` se voit lui-même | attendre une ligne de journal, avec limite |
| échec passé inaperçu | `commande \| tail && suite` | séparer, ou lire l'état du premier maillon |
| masque de secrets sans effet | `\b` inconnu du `sed` de macOS | essayer le masque sur une fausse valeur |
| serveur local mort après trois jours | `/tmp` nettoyé par le système | dossier durable |
| port 5000 ou 7000 pris | AirPlay sur macOS | autre port |
| un service local ne démarre pas | son port est pris, parfois par l'émulateur Android | `doctor.py --ports` |
| fichier JSON entièrement réécrit | script qui le reformate | insérer du texte, relire le diff |
| outil en ligne de commande muet | il attend l'entrée standard | `< /dev/null` |
| service local refusé dans `~/Documents` | protection de macOS | copier ailleurs |

## 13. Git et intégration

| On voit | Cause | Parade |
|---|---|---|
| suppressions dans un commit sans rapport | index déjà chargé | lire la liste avant de commiter |
| 940 fichiers ajoutés | dossier de construction non ignoré | `.gitignore` de chaque module |
| travail disparu | `stash` pris par un autre worktree | ne pas s'en servir à plusieurs |
| une voie part d'un vieux code | branche locale en retard | partir de la branche distante à jour |
| une fonction n'est plus appelée après fusion | deux du même nom | chercher les doublons après chaque intégration |
| décision défaite par un agent | il ne la connaissait pas | la lui donner dans sa mission |
| poussée sans déploiement | mauvaise branche pour ce dépôt | noter la branche de chacun |
| commit intermédiaire qui ne compile pas | deux changements dans un fichier | vérifier commit par commit dans un clone |

## 14. Assistant IA dans l'app

| On voit | Cause | Parade |
|---|---|---|
| un montant faux accepté | recherche de texte : « a1 » contient « 1 » | comparer des nombres, à des valeurs connues |
| budget du jour épuisé par un inconnu | plafond global seul | plafond par visiteur aussi |
| un secret ancien arrive au modèle | conversation renvoyée par un client modifié | filtrer à chaque tour, côté serveur |
| 25 s de silence | attente du fournisseur | limite courte, message clair |
| promesse que le service ne tient pas | texte écrit sans vérifier | n'affirmer que ce que le serveur sait |
| réponse qui clignote à la fin | deux composants pour un même texte | un seul, du début à la fin |

## 15. Mise en ligne

| On voit | Cause | Parade |
|---|---|---|
| fonction en panne seulement en production | option payante du CDN non activée | liste du §7 de `deploiement.md` |
| déploiement échoué, ancienne version servie | dépôt injoignable un instant | relancer dans le même accord |
| fusion rouge de deux branches vertes | interaction | suite entière sur le résultat |
| « En ligne » annoncé, rien de changé | le script de déploiement n'envoyait rien, ou ailleurs | lire le script, voir la version servie |
| logo invisible dans l'e-mail | mode sombre de la messagerie | fond propre au logo |
| liens de recette vers la production | variable non réglée | relire les e-mails de chaque environnement |
| jetons dans les journaux du serveur web | jeton dans l'adresse | corps ou en-tête, masque dans les journaux |

## 16. Le travail de l'agent

| Erreur commise | Leçon |
|---|---|
| tour terminé pendant une attente : plus de deux heures perdues | réveil sur chaque tâche de fond |
| cause annoncée trop vite, puis démentie | « cause probable » tant qu'elle n'est pas prouvée |
| chiffres faux dans un commit ou un document | recompter depuis la sortie de la commande |
| contexte inventé dans un document (« depuis tel pays ») | n'écrire que ce qui est su |
| processus d'un autre pris pour le sien, et l'inverse | registre des processus lancés |
| secret affiché une fois à cause d'un masque inopérant | l'essayer d'abord, prévenir la personne |
| vérification écran par écran d'un long bloc | un passage par bloc ; la personne attend un produit |
| téléchargement fait sans accord | constructions hors ligne, accord au démarrage |
| quota épuisé avant la fin | déléguer tôt, garder de quoi relire |
