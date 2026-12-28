# Versions signées et stores

## Sommaire

1. À vérifier le jour même
2. L'identité, avant le premier envoi
3. Signer
4. Contrôler le paquet
5. Conformité
6. Les images des fiches
7. Remettre le paquet
8. iOS en pratique

## 1. À vérifier le jour même

Ces règles changent chaque année. Relevé de décembre 2026, à recontrôler sur la page officielle :

| Règle | Valeur au relevé | Source |
|---|---|---|
| niveau d'API cible, Google Play | Android 16 (API 36) pour les nouvelles apps et les mises à jour, depuis le 31 août 2026 | [target-sdk](https://developer.android.com/google/play/requirements/target-sdk) |
| compte Google personnel créé après le 13 novembre 2023 | test fermé avec 12 testeurs inscrits pendant 14 jours d'affilée avant la production | [aide Play Console](https://support.google.com/googleplay/android-developer/answer/14151465) |
| images Google Play | icône 512 × 512 ; présentation 1024 × 500, obligatoire ; 2 à 8 captures de téléphone, côtés de 320 à 3840 px, JPEG ou PNG sans transparence. Pour être mis en avant : au moins 4 captures de 1080 × 1920 | [éléments de la fiche](https://support.google.com/googleplay/android-developer/answer/9866151) |
| images App Store | iPhone grand écran (1320 × 2868, 1290 × 2796 ou 1260 × 2736) ; iPad 13 pouces (2064 × 2752) si l'app prend en charge l'iPad ; 1 à 10 par taille, sans transparence. La taille obligatoire change : la lire sur la page | [spécifications](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications) |
| construction iOS | Xcode 26 et SDK iOS 26 au moins, depuis le 28 avril 2026 ; cible iOS 13 au moins ; questionnaire d'âge à jour | [exigences à venir](https://developer.apple.com/news/upcoming-requirements/) |

## 2. L'identité, avant le premier envoi

- **L'identifiant ne change plus** après le premier envoi. Le faire confirmer par la personne, sur les deux stores.
- **Ancien nom :** chercher toute trace (identifiant, domaines, e-mails, textes, nom du projet Firebase affiché, images)
  avec un essai qui échoue s'il réapparaît.
- **Une app par produit :** identifiant, icône, fiche, fichiers Firebase et versions propres.
- **Nom du fichier de configuration Firebase :** l'identifiant de l'app doit y figurer. S'il manque un client OAuth, la
  connexion Google échouera même si tout compile ; il faut l'empreinte de la clé d'envoi **et** celle de Google Play.
- **Compte développeur au nom de la société** de préférence : exigé par Apple dans les domaines réglementés, et plus
  simple chez Google.

## 3. Signer

- Créer une clé d'envoi par app, hors de tout dépôt, avec un mot de passe aléatoire jamais affiché :

```bash
mkdir -p ~/.cles-apps/<app> && chmod 700 ~/.cles-apps ~/.cles-apps/<app>
```

  Un script écrit le fichier `upload.properties` (droits 600), puis `keytool -genkeypair` lit le mot de passe depuis ce
  fichier ou l'environnement, jamais en clair sur la ligne de commande.
- La configuration de construction lit ces valeurs par des propriétés Gradle. Sans elles, la version se construit non
  signée et le dit.
- **Dire à la personne où est la clé et d'en garder une copie.** Perdue, elle bloque toutes les mises à jour jusqu'à la
  réinitialisation par Google.
- Activer la signature par Google Play : Google garde la clé finale, on garde la clé d'envoi.
- Numéro de version interne (`versionCode`, `CFBundleVersion`) augmenté à **chaque** envoi, même refusé.

## 4. Contrôler le paquet

Ne jamais envoyer un paquet sans l'avoir ouvert :

```bash
python3 <skill>/scripts/paquet.py app-release.aab --identifiant com.exemple.app \
  --interdit recette.exemple.com --interdit <ancien nom> --exige api.exemple.com --empreinte <SHA-256 de la clé d'envoi>
```

- Aucun domaine de recette, aucune adresse locale servant d'API (des bibliothèques en citent, c'est normal), le domaine
  de production présent, le bon identifiant, aucune trace de l'ancien nom, aucun secret, signature de la bonne clé,
  version non débogable.
- Taille comparée à la version précédente.
- Installer la version signée sur un émulateur et faire le trajet principal : la réduction du code casse parfois ce qui
  marchait en débogage.

## 5. Conformité

Une ligne par point dans `STORES.md`, avec la preuve.

**Les deux stores**

- Politique de confidentialité publique, liée dans l'app ; textes exacts sur les données.
- Suppression du compte dans l'app et par une adresse web.
- Compte de démonstration par rôle, avec des données réalistes, qui marche sans SMS ni document ; notes de revue
  expliquant les rôles, la position, les paiements.
- Contenu publié par les utilisateurs : signaler, bloquer, modérer.
- Permissions demandées au moment utile, avec une phrase précise ; aucune en trop.
- Aucune fonction cachée, activée à distance ou inachevée ; aucun texte « bientôt ».
- Biens numériques : achat intégré en règle générale ; les exceptions dépendent du pays et du store, à relire le jour
  même. Biens physiques et services rendus : paiement normal.

**Apple**

- Étiquettes de confidentialité et manifeste, cohérents avec le code et ses bibliothèques.
- Connexion par un service tiers : proposer aussi un service équivalent respectueux de la vie privée, comme Sign in
  with Apple.
- Position « pendant l'utilisation » ; seuls les modes d'arrière-plan réellement utilisés.
- App native, pas un site emballé ; utilisable sur iPad en mode compatibilité.
- Chiffrement : déclarer l'usage de la cryptographie du système.

**Google**

- Formulaire « Sécurité des données » cohérent avec le code et avec les étiquettes d'Apple, dont les catégories diffèrent.
- Services au premier plan et fonctions financières déclarés ; pas de position en arrière-plan sans nécessité prouvée.
- Classification du contenu, public visé.

## 6. Les images des fiches

Elles servent telles quelles : elles doivent sembler faites par l'équipe du produit.

- **De vrais écrans** de la version à publier, avec des données de démonstration soignées : noms du pays, vraies photos
  aux droits clairs, montants crédibles, aucune donnée réelle, aucun écran vide.
- **Une idée par image,** une légende de cinq mots au plus, qui dit un bénéfice. Même grille, même police que la marque.
- **À éviter :** dégradés criards, halos, objets flottants, emoji, superlatifs, faux avis, texte illisible en miniature.
  Google refuse aussi les cadres de téléphone, les doigts, « meilleur », « n° 1 », les prix et « installez » ; la légende
  tient dans un cinquième de l'image.
- Ordre : le geste principal d'abord. Les deux premières images décident.
- Barre d'état propre : heure fixe, batterie et réseau pleins, ni opérateur ni notification. `ecran.py barre propre` la
  pose sur l'émulateur, `iphone.py simulateur` sur le simulateur. Même série dans chaque langue publiée.
- Capturer par script pour pouvoir refaire la série à chaque version, puis regarder chaque original à taille réelle.
- Faire valider la planche par la personne avant tout envoi.

## 7. Remettre le paquet

À la personne qui enverra le paquet au store, donner un dossier avec les fichiers signés, un `LISEZMOI` (app,
identifiant, version, empreinte de signature, étapes, ce qui manque encore) et **aucune clé**. Toutes les apps du projet
ensemble si elle le demande. Dire ce qui ne marche pas encore, par exemple une connexion tierce non configurée.

La publication elle-même demande son accord, à chaque fois.

## 8. iOS en pratique

- Identifiant enregistré avec ses capacités : notifications, domaines associés, connexion Apple.
- Clé de notifications créée par la société et chargée chez le service d'envoi.
- Archive en version de production, export pour App Store Connect, envoi en test interne d'abord.
- Fichier d'association du domaine servi en JSON, sans redirection.
- Sans compte payant : construire et essayer sur simulateur, préparer l'archive, et inscrire le reste dans
  `BLOCKERS.md`.
