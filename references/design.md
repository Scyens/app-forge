# Design

## Sommaire

1. Avec des maquettes
2. Sans maquettes
3. Règles de fabrication
4. Moins de gestes
5. La porte visuelle
6. Montrer à la personne

## 1. Avec des maquettes

La personne a préparé ces fichiers pour que l'app leur ressemble : une approximation est ce qu'elle veut éviter.

1. **Copier les originaux** dans le dossier du chantier. Leur donner un numéro par écran, et une ligne par écran dans le
   périmètre.
2. **Mesurer, ne pas estimer.** Un prototype HTML donne les valeurs exactes : lire les styles calculés dans un
   navigateur (tailles, couleurs, rayons, espacements, ombres, durées). Un PDF ou une image se mesure en pixels
   rapportés à la largeur de l'écran.
3. **En tirer des jetons :** couleurs, typographies, rayons, espacements, durées, dans un seul fichier de thème. Un
   écran n'écrit aucune valeur en dur.
4. **Extraire les composants communs** avant les écrans : boutons, champs, cartes, barres, feuilles, états.
5. **Lister ce que la maquette ne montre pas :** erreurs, vide, hors ligne, texte long, petit écran, grand texte,
   deuxième langue, clavier ouvert. Les dessiner dans le même langage et l'écrire dans `DECISIONS.md`.
6. **Comparer par planches :** maquette à gauche, app à droite, même état, même largeur. Corriger, refaire la planche.

Quand deux fichiers se contredisent, demander lequel fait foi, ou prendre le plus récent et l'écrire. Une consigne
générale de la personne (« nos boutons sont tous arrondis ») l'emporte sur un détail d'une image. Un défaut de la
maquette (texte coupé, contraste illisible, donnée de démonstration incohérente) se corrige et se signale.

Rien de la démonstration n'entre dans l'app : ni noms, ni chiffres, ni badges. Un badge « Vérifié » que le serveur ne
donne pas est une information inventée.

## 2. Sans maquettes

Une app qui marche avec les composants par défaut de sa bibliothèque a l'air d'une démonstration. C'est le résultat
naturel d'un agent pressé, et la première chose que la personne verra. Le design est donc un travail à part, fait tôt.

1. **Partir du métier :** le geste principal de chaque rôle, à une main, dehors, sur un téléphone modeste. Écrire les
   vrais textes et des données vraisemblables, longues et courtes, avant de dessiner.
2. **Penser à trois apps que ces gens emploient déjà :** reprendre leurs conventions (où est le bouton d'ajout, comment
   on annule), pas leur apparence.
3. **Écrire une direction d'une page** dans `DECISIONS.md` :
   - l'idée en une phrase, tirée du sujet et non d'une mode ;
   - cinq ou six couleurs nommées par leur rôle (fond, surface, encre, encre légère, accent, alerte), claires et
     sombres, contraste calculé avec `contraste.py` ;
   - une ou deux polices, cinq tailles au plus, chacune avec son usage ;
   - une échelle d'espacements (4, 8, 12, 16, 24, 32), une marge d'écran, une règle de rayon, un jeu d'icônes ;
   - **un** élément propre à cette app, que l'on reconnaîtrait sans le logo. Tout le reste est calme.
4. **Construire trois écrans clés** dans l'app, avec ces données, et leur faire passer la porte du §5. Les montrer si la
   personne est là. Généraliser ensuite.

À éviter : thème par défaut à peine recoloré, dégradés violets, cartes identiques empilées, emoji en guise d'icônes,
illustrations sans rapport, slogans vides.

Si un skill de design est disponible, s'en servir pour la direction, puis revenir ici pour l'exécution.

**Refaire l'aspect d'une app qui existe.** Avant de toucher au code :

- capturer chaque écran avec un jeu de données fixe, écrit dans un script : les mêmes captures serviront d'« avant » ;
- relever ce dont les essais dépendent (identifiants, textes cherchés) et lancer le parcours existant une fois ;
- garder les règles, les identifiants et les appels ; ne changer que l'affichage, et les textes qui y gagnent. Une espace
  insécable ajoutée dans un texte casse un essai qui le cherche avec une espace simple.

À la fin : le même parcours, sans le modifier, puis une planche avant et après, écran par écran.

## 3. Règles de fabrication

- **Icônes :** un seul jeu, pris à sa source officielle, même graisse partout. Vérifier la licence et les icônes
  absentes.
- **Police :** embarquée, licence vérifiée, tous les caractères nécessaires présents (accents, espaces insécables,
  symbole de la monnaie).
- **Logos de tiers** (paiement, connexion) : ressources officielles, tailles permises.
- **Clair et sombre :** décider si le mode sombre existe. Sinon, l'interdire explicitement, barre d'état comprise.
- **Boutons :** un seul principal par écran. Désactivé : lisible, avec la raison visible.
- **Images :** à la taille affichée, avec une couleur d'attente, jamais de saut de mise en page.
- **Zone sûre et bords arrondis :** sur chaque plateforme, en portrait et en paysage si l'app tourne.
- **Style propre à une plateforme** (verre d'iOS, par exemple) : seulement si le composant du système le donne sans
  dupliquer l'interface. Sinon, le dire et garder l'interface commune.

## 4. Moins de gestes

Compter les touchers et les saisies des gestes clés, et fixer un budget : accepter une demande en deux touchers depuis
la notification, terminer une tâche de terrain en quatre. Supprimer toute saisie qu'un choix, un scan, la position ou
une valeur connue peut remplacer. Demander confirmation pour ce qui est irréversible, et seulement pour cela.

## 5. La porte visuelle

Chaque écran la passe avant d'être montré ou déclaré fini. Ouvrir la capture **à sa taille réelle**, une par une : une
planche réduite cache presque tous ces défauts.

| Contrôle | Défaut typique |
|---|---|
| **Première seconde :** l'œil va à l'information ou au geste de l'écran | titre, solde et boutons de même force |
| **Un seul geste principal,** le second plus discret | deux gros boutons identiques l'un sous l'autre |
| **Une seule ligne de marge :** titre, textes, champs et listes commencent au même pixel | 16 dp dans les composants de la bibliothèque, 20 dp dans les nôtres |
| **Espacements de l'échelle,** ce qui va ensemble est proche | vides égaux partout, ou au hasard |
| **Icônes dessinées** | « ‹ Retour », « + » ou « x » tapés au clavier |
| **Couleur d'alerte rare** | tous les montants en rouge : plus rien n'alerte |
| **État dit en mots simples, avec une icône ;** discret quand tout va bien | paragraphe rouge, « synchronisation », « erreur 500 » |
| **Pluriels justes,** mots entiers | « 1 écriture(s) », « Rembourseme / nt » |
| **Chiffres** alignés à droite, chasse fixe, un seul format, monnaie | colonne qui danse, « 5000 » ici et « 5 000 » là |
| **Écran vide** qui dit quoi faire et porte le geste | une phrase grise dans un grand blanc |
| **Pouce :** geste principal en bas, cibles de 48 dp | action fréquente dans le coin du haut |
| **Même règle de bord, d'ombre et de rayon** partout | cadre ici, ombre là |
| **Clavier ouvert :** le champ, son erreur et le bouton restent visibles | l'information utile glisse sous le bouton |
| **Sombre, texte long, petit écran** (360 × 640 dp ; iPhone SE) | bouton sorti de l'écran, contraste perdu |
| **Texte à 150 % beau, à 200 % utilisable** | mots coupés, montant tronqué, boutons côte à côte trop étroits |

`ecran.py reglages --petit oui --texte 1.5 --sombre oui` et `iphone.py reglages` donnent ces états.

Puis nommer les trois défauts les plus gênants de chaque écran, une ligne chacun dans le journal, les corriger,
recapturer, recommencer. La première version en a toujours ; s'arrêter quand il ne reste que des questions de goût. Un
écran qui pourrait appartenir à n'importe quelle autre app n'a pas passé la porte.

## 6. Montrer à la personne

Une planche par bloc : 4 à 8 captures légendées, prises sur l'app réelle, avec les états importants. Masquer codes,
adresses, téléphones et noms réels avant de l'envoyer. Dire en une ligne ce qui a changé et ce qu'on attend d'elle, si on
attend quelque chose. Si elle n'est pas là, garder les planches dans le dossier du chantier et en remettre une par
plateforme avec le rapport.

Les images des stores ont leurs propres règles : `stores.md` §6.
