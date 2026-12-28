# Vitesse

Deux vitesses comptent : celle de l'app, et celle du travail de la personne qui s'en sert.

## 1. Budgets de départ

À adapter dans `CAHIER.md`. Les mesurer sur le téléphone modeste visé ; une mesure sur émulateur est « indicative » et se
dit comme telle.

| Mesure | Entrée de gamme | Milieu de gamme | Haut de gamme |
|---|---|---|---|
| démarrage à froid jusqu'à un écran utilisable | 2,5 s | 1,5 s | 1 s |
| démarrage à chaud | 0,8 s | 0,5 s | 0,4 s |
| ouverture d'un écran depuis les données locales | 300 ms | 200 ms | 200 ms |
| réaction visible à un toucher | 100 ms | 100 ms | 100 ms |
| images saccadées au défilement | 1 % | 1 % | 1 % |

- Actualisation par le réseau : 90 % sous 1,5 s en 4G, sous 4 s en 3G.
- Serveur : 95 % des réponses sous 300 ms.
- Nouvel événement visible en 2 s app ouverte ; notification en 10 s app fermée.
- Taille mesurée à chaque version ; au-delà de 10 % de hausse, expliquer.
- Gestes clés : nombre de touchers fixé (`design.md` §4).

## 2. Mesurer honnêtement

- **Version de production** ou équivalente : code réduit, sans débogage. Prévoir une version de mesure signée avec la clé
  de développement.
- **Signal « écran utilisable » :** l'app l'annonce elle-même (`reportFullyDrawn` sur Android, un repère de mesure sur
  iOS), quand les vraies données sont affichées.
- **Dix démarrages au moins,** le premier écarté. Noter la médiane et l'étendue.
- **Comparer avant et après en alternant** les deux versions sur le même appareil, dans la même heure. Deux séries
  séparées mesurent surtout l'humeur de la machine.
- **Machine et téléphone au repos,** batterie chargée, conditions écrites à côté du chiffre.
- **Réseau :** `reseau.py bilan` donne médiane, 90 % et maximum, et les réponses les plus lourdes.

```bash
# Android : démarrage à froid
adb shell am force-stop <id> && adb shell am start -W -n <id>/<activité>
adb logcat -d | grep "Fully drawn"
```

Un chiffre hors budget se corrige, ou s'écrit avec sa raison pour que la personne décide.

## 3. Ce qui pèse, dans l'ordre où le chercher

1. **Attendre le réseau pour afficher.** Montrer d'abord les données locales, puis rafraîchir.
2. **Travail au démarrage :** bibliothèques initialisées trop tôt, lecture de fichiers ou de clés sur le fil principal,
   appels au magasin de clés pour chaque ligne (ouvrir une clé de données une fois).
3. **Trop d'appels :** une route agrégée, pas de lecture en double au retour sur un écran, connexions réutilisées.
4. **Réponses lourdes :** première synchronisation, listes sans pagination, champs inutiles. Regarder les plus grosses
   d'abord.
5. **Images** plus grandes que leur cadre, décodées sur le fil principal.
6. **Listes** sans clé stable, écran entier redessiné à chaque changement.
7. **Requêtes SQL** répétées par ligne, index manquants.
8. **Animations** longues, ou qui bloquent les touchers.
9. **Polices, images de lancement, ressources** en double dans le paquet.

Sur Android : réduction du code (R8), profils de base. Sur iOS : Instruments pour le lancement et les saccades. Une
optimisation sans mesure avant et après ne s'intègre pas.

## 4. La vitesse du travail

- Accès direct à la tâche depuis la notification.
- Première proposition déjà choisie quand elle est la plus probable.
- Aucune attente bloquante : l'action part dans la file, l'écran avance, un refus revient avec son explication.
- Pas de verrouillage ni de confirmation là où rien n'est en jeu.

## 5. À écrire dans PERFORMANCE.md

Date, version, appareil, conditions, commande, tableau, comparaison avec le budget et avec la mesure précédente,
limites. Séparer clairement ce qui est mesuré sur un vrai téléphone de ce qui est indicatif.
