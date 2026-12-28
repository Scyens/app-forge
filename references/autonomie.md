# Autonomie, suivi, délégation

## Sommaire

1. Décider seul, demander, sauter
2. Les documents du chantier
3. Tenir malgré les coupures
4. Le rythme
5. Déléguer à d'autres agents
6. Partager la machine
7. Rendre compte
8. Le rapport final

## 1. Décider seul, demander, sauter

**Écrire chaque accord mot pour mot** dans le journal, avec sa date et l'action qu'il couvre. « Fusionne », « déploie
en recette » et « déploie en production » sont trois accords différents. Un « oui » répond à la dernière question posée,
rien de plus.

**Un accord relu dans le journal** vaut pour la même action, la même cible et le même contenu. Production, stores,
argent et suppressions : le faire confirmer dans la conversation en cours, car un fichier peut dater ou avoir été
changé.

**Décider seul** : choisir, écrire dans `DECISIONS.md` le contexte, les options, le choix, la raison et ce que cela
change, puis avancer. Relire ce fichier avant de changer d'avis : deux agents qui décident sans le lire se
contredisent.

**Sauter** : un blocage qui dépend de la personne s'écrit dans `BLOCKERS.md` (quoi, pourquoi, format exact, qui, ce
que cela débloque) et le travail continue ailleurs. Ne jamais contourner dans le code livré.

**S'arrêter et demander** seulement si toute la suite dépend de la réponse, ou si le cahier et la réalité se
contredisent sur un point qui change le produit. Une question à la fois, avec une recommandation.

**Failles et défauts vus en chemin :** corriger ceux du périmètre. Noter les autres. Ne pas partir à la chasse hors de la
phase de sécurité : elle a son moment.

## 2. Les documents du chantier

`chantier.py init` les crée dans `docs/chantier/`.

| Document | Contenu | Quand l'écrire |
|---|---|---|
| `CAHIER.md` | mission, priorités, règles, budgets, définition de « terminé » | phase 0 |
| `PERIMETRE.md` | matrice rôle, action, route | phase 0, puis à chaque ajout accepté |
| `JOURNAL.md` | bloc « Reprise », puis entrées datées : fait, commande, résultat | à chaque commit |
| `DECISIONS.md` | D1, D2… numérotées, jamais effacées ; une décision remplacée le dit | au moment du choix |
| `BLOCKERS.md` | ce qui attend la personne | dès que c'est vu |
| `API.md` | contrat des routes | avant l'écran |
| `SECURITE.md` | menaces, exigences, preuves, écarts | phase 0, puis phase 7 |
| `PERFORMANCE.md` | budgets, conditions, mesures | à chaque phase |
| `TEST_REPORT.md` | passes, défauts, causes, essais ajoutés | à chaque passe |
| `STORES.md` | conformité, fiches, notes pour la revue | phase 10 |
| `RAPPORT_FINAL.md` | bilan | phase 12 |

**Dépôt public :** garder ce dossier ailleurs (`--projet` sur un dossier privé). Une faille ouverte ne s'écrit jamais
dans un dépôt public.

Un seul passage de documentation par bloc suffit. Un chiffre écrit dans un document se vérifie avant le commit : les
erreurs de compte sont fréquentes.

## 3. Tenir malgré les coupures

- **Bloc « Reprise » du journal, toujours à jour :** phase, prochaine action, branches et derniers commits, processus
  lancés et comment les relancer, accords en cours, pièges du moment. Quelqu'un qui n'a rien vu doit pouvoir
  reprendre avec lui seul. Il se périme sans bruit : sur le chantier d'origine, il annonçait encore la phase 3 alors que
  le rapport final était écrit. `chantier.py reprise` signale une prochaine action inchangée depuis plusieurs commits.
- **Après une coupure ou un résumé de contexte :** relire les règles du skill, les priorités et la définition de
  « terminé » du cahier, puis ce bloc. `chantier.py reprise` rassemble l'essentiel.
- **Attendre sans se perdre :** une tâche longue part en arrière-plan avec une notification de fin. Finir son tour
  pendant une attente sans réveil laisse le chantier à l'arrêt, parfois des heures. Sans réveil automatique : une boucle
  bornée, sans finir son tour.
- **Boucles d'attente :** toujours bornées. Attendre une ligne de journal, pas un nom de processus : `pgrep -f` se
  trouve lui-même et la boucle ne finit jamais.
- **Dossier durable :** outils, configurations, clés locales et copies de serveur hors de `/tmp`.
- **Preuves :** garder la commande exacte et la ligne de résultat. « Tout est vert » sans chiffre ne vaut rien.

## 4. Le rythme

- Faire marcher un trajet complet le plus tôt possible, même pauvre : il révèle les problèmes de serveur, de signature
  et de plateforme.
- Grouper : un passage sur appareil par bloc et par plateforme, une planche, une mise à jour des documents.
- Garder les vérifications fines pour l'argent, les comptes, les droits et le hors ligne. Laisser le reste aux essais
  automatiques.
- Paralléliser ce qui est indépendant (§5), sans jamais partager un appareil, une base ou un dossier.
- Donner une estimation à partir de l'allure mesurée sur les blocs déjà finis, et dire qu'elle peut bouger.

## 5. Déléguer à d'autres agents

Utile pour des blocs indépendants, une relecture neuve ou un quota qui s'épuise. Demande l'accord de la personne si le
code part chez un autre fournisseur ou si cela coûte.

**Une voie par tâche.** Chaque agent travaille dans sa propre copie :

- un clone à part, sans dépôt distant, plutôt qu'un worktree : rien ne peut partir de lui, et certains bacs à sable ne
  savent pas commiter dans un worktree ;
- sans secret : ni `.env`, ni configuration Firebase, ni clé, ni **historique** s'il en contient ;
- sa base de données, son index ou son serveur de cache, son port ;
- jamais d'appareil : émulateurs et téléphones restent à l'agent principal.

**Une mission écrite :** le but, les fichiers de sa zone, ceux qu'il ne touche pas, les règles
(`assets/modeles/REGLES_AGENTS.md`), les essais attendus, la forme du rapport. Dire aussi ce qui est déjà décidé : un
agent qui l'ignore défait des décisions prises.

**À l'intégration :**

1. Lire le diff en entier. Le rapport d'un agent est une déclaration, pas une preuve.
2. Vérifier chaque point contre le code ; casser une règle pour voir l'essai rougir.
3. Appliquer par lots (`git format-patch` puis `git am --3way`), dans une copie propre.
4. Chercher les collisions que git ne voit pas : deux fonctions du même nom, deux décisions contraires, une
   traduction en double.
5. Relancer la **suite entière** : un agent ne lance que ses essais et rate ceux qui lisent tout le code.
6. Ne pas laisser entrer ses fichiers de travail (rapport, construction, journaux).

Un agent peut mourir sans prévenir (réseau, quota, interruption) ou rendre la main sans avoir fini : regarder sa branche
et ses fichiers non commités, puis finir soi-même. Relancer à l'aveugle refait ou défait le travail.

**Lancer un autre outil en ligne de commande :** fermer son entrée standard (`< /dev/null`), sinon il peut attendre sans
fin ; garder un bac à sable en écriture limitée ; écrire sa réponse dans un fichier. S'il est refusé par le système de
permissions, ne pas chercher un autre chemin.

**Budget :** fixer un plafond et une marge d'arrêt, lire la dépense réelle de temps en temps auprès de la personne : les
estimations par jeton s'en écartent, dans les deux sens. Un quota presque vide se garde pour relire et intégrer.

## 6. Partager la machine

- Lister au début les processus déjà présents ; noter les siens (commande, port, identifiant). N'arrêter que ceux-là,
  un par un, jamais par nom de programme ni par une commande qui arrête tout, comme `gradlew --stop`.
- Pas de `git stash` dans un dépôt que d'autres agents utilisent : la pile est commune à tous les worktrees.
- Ne pas changer la branche courante d'un dépôt ouvert par quelqu'un d'autre.
- Viser l'appareil par son numéro. Un téléphone branché en cours de route change la cible d'une commande sans numéro.
- À la fin, ou si la personne le demande : arrêter serveurs, émulateurs et boucles, vérifier les ports, dire ce qui
  reste et pourquoi.

## 7. Rendre compte

- **En cours de route :** une phrase sur ce qui vient de se finir et sur la suite. Une planche à chaque bloc.
- **Un problème :** ce que l'on voit, la cause si elle est établie, sinon « cause non établie », ce qui est fait.
- **Une réponse à « où en est-on ? » :**

  > Environ 85 % du chemin vers le rapport, 70 % vers « terminé ». Restent : la troisième passe iPhone, puis tes
  > comptes Apple et Google. Rien ne bloque la version de démonstration.

- **Une erreur de sa part :** la dire, avec la correction. Exemple vécu : attribuer un plantage à une correction du
  matin, puis découvrir qu'il existait depuis des mois. La personne prend ses décisions sur ces phrases.
- **Fichiers :** un livrable se remet comme fichier, avec une phrase. Au-delà de la limite de l'outil d'envoi, le
  découper, donner la commande pour le recoller et son empreinte.

## 8. Le rapport final

Modèle : `assets/modeles/RAPPORT_FINAL.md`. Ordre utile à la personne :

1. **Livré :** ce qu'elle peut utiliser, où, quelle version. Puis la phrase « terminé » ou « non terminé, en attente
   de… ».
2. **Vérifié, et comment :** suites, passes, mesures, avec leurs chiffres et leurs limites.
3. **Défauts trouvés et corrigés.**
4. **Décisions prises seul**, pour qu'elle puisse les revoir.
5. **Ce qui reste :** ses actions, précises et dans l'ordre ; puis le travail de l'agent.
6. **Peut-on livrer maintenant ?** Oui ou non, avec la raison.

Incidents non expliqués : les lister avec leurs circonstances, même s'ils ne se sont pas reproduits.
