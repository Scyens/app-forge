# Relectures

Trois relectures différentes trouvent des défauts différents. Aucune ne remplace les essais.

## 1. Relire son diff

Avant chaque commit, le diff entier, comme s'il venait d'un autre :

- Fait-il seulement ce qui était prévu ? Fichiers de construction, messages de diagnostic, code mort ?
- Que se passe-t-il si la réponse est vide, en retard, en double, ou arrive après une déconnexion ?
- Le même défaut existe-t-il dans l'écran, la route ou la plateforme voisine ?
- L'essai échoue-t-il sans la correction ?
- Un ancien client du serveur est-il touché ?

## 2. Relecture par un agent neuf

Pour les fondations, l'argent, les comptes, les droits, la file d'envoi, et avant la convergence. L'agent n'a pas suivi
le travail : c'est ce qui rend sa relecture utile. Un autre modèle voit encore autre chose, si la personne accepte que le
code parte chez lui. Sans sous-agents : relire dans une session neuve, ou à défaut relire le diff à froid et le dire dans
le rapport.

Consigne type, en lecture seule :

```text
Relis ce changement comme un attaquant et comme un téléphone en 3G. Lecture seule, ne modifie rien.
Zone : <chemins ou diff>. Règles du projet : <CAHIER, DECISIONS utiles>.
Cherche les défauts réels : droits, argent, concurrence, perte de données, état impossible, blocage, régression
d'un ancien client, écart avec la maquette. Ignore le style.
Pour chaque constat : fichier et ligne, scénario concret (entrée, état, résultat faux), gravité, correction proposée,
essai qui l'aurait vu. Dis ce que tu n'as pas vérifié. Pas de constat sans scénario.
```

**Traiter les constats :**

1. Vérifier chacun dans le code. Certains sont faux, certains sont justes mais mal expliqués.
2. Corriger avec un essai rouge puis vert, ou refuser en écrivant pourquoi.
3. Faire contrôler les corrections par une seconde relecture, limitée à ces points : une correction en casse parfois
   une autre.
4. Compter dans `TEST_REPORT.md` : reçus, confirmés, corrigés, refusés.

## 3. L'œil de la personne

Prendre chaque rôle, avec un compte aux données réalistes, et se servir de l'app. Ces questions viennent de défauts que
seul un vrai usage a révélés :

- **Chacun ne voit-il que sa part ?** L'e-mail d'une commande à deux vendeurs donnait à chacun le total des deux. Relire
  chaque e-mail, notification, facture et export avec un cas à plusieurs parties.
- **Quelqu'un peut-il bloquer les autres ?** Confirmations l'une après l'autre, personne silencieuse, stock épuisé.
- **Deux écrans disent-ils la même chose ?** Une liste « sans commande », une fiche qui en montre une.
- **Le mot est-il juste ?** Un « client » qui n'a jamais commandé est-il un client ?
- **Que demande-t-on trop souvent ?** Empreinte à chaque ouverture, confirmation inutile, permission répétée.
- **Que manque-t-il par défaut ?** Alertes coupées chez des gens qui en vivent.
- **Une fonction annoncée marche-t-elle vraiment ?** Le détourage d'image dépendait d'une option de production jamais
  activée.
- **En mode sombre, en plein soleil, à une main, en marchant ?**
- **Dans la messagerie, sur le téléphone d'un autre, sans l'app installée ?**

## 4. Relecture du design

**Avec des maquettes :** planche maquette et app côte à côte, écran par écran : ordre, tailles, espacements, couleurs, textes
au caractère près, états. Noter les écarts, corriger ou justifier.

**Sans maquettes :** la porte visuelle de `design.md` §5, captures ouvertes une par une à leur taille réelle, par un agent
qui n'a pas dessiné l'interface quand c'est possible.

Puis la même revue en deuxième langue et en grand texte.

## 5. Quand s'arrêter

Quand une relecture neuve ne trouve plus que du mineur, et que les derniers constats sérieux ont chacun leur essai. Deux
tours suffisent d'ordinaire ; un troisième sur la même zone rapporte peu.
