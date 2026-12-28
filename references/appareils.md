# Émulateurs, simulateurs, téléphones

## Sommaire

1. Avant tout passage
2. Android
3. iOS
4. Vrais téléphones
5. Secrets et captures
6. Quand l'appareil ment

## 1. Avant tout passage

- `doctor.py --attendre` : charge de la machine redescendue sous le nombre de cœurs. Sur une machine
  surchargée, l'app paraît figée, les touchers se perdent, le système de l'émulateur plante.
- **Si elle ne redescend pas,** parce que d'autres travaillent dessus : jouer quand même avec des délais d'attente
  triplés, noter la charge à côté du résultat, ne rien mesurer, et rejouer une fois au calme tout échec avant d'en
  chercher la cause dans l'app.
- La bonne version est installée : comparer le commit ou l'heure de construction.
- Le serveur local répond et sert le code du jour (`serveur.md` §11).
- Les durées ne se mesurent que sur une version de production ou équivalente. Une version de débogage peut mettre
  plusieurs secondes à vérifier son code au premier lancement.

## 2. Android

**Créer le sien, puis le lancer.** Un appareil à soi évite de déranger ceux des autres et part d'un état connu.

```bash
sdkmanager "system-images;android-36;google_apis;arm64-v8a"      # téléchargement : accord du démarrage
avdmanager create avd -n Essai -k "system-images;android-36;google_apis;arm64-v8a" -d pixel_6
python3 <skill>/scripts/ecran.py demarrer Essai --port 5580      # rend la main quand il est prêt, réglages remis à zéro
export ANDROID_SERIAL=emulator-5580
```

Sur une machine Intel ou AMD, l'image se termine par `x86_64`.

**Le piloter.** `ecran.py` attend, touche, écrit et capture par identifiant ou par texte ; il relit ce qu'il a écrit, ferme
le clavier qui couvre un bouton, cache les mots de passe et dit ce qui était à l'écran quand il échoue. Chaque élément
utile porte un identifiant : en Compose, `testTag` et, sur la racine, `Modifier.semantics { testTagsAsResourceId = true }`.
Pour un parcours, copier le fichier dans les essais du projet et l'importer :

```python
from ecran import Ecran
e = Ecran('emulator-5580', captures='sorties')
e.lance('com.exemple.app'); e.touche('#nouveau'); e.ecris('#montant', '1500'); e.touche('Enregistrer')
e.reseau(False); e.attends('pas encore envoyé'); e.reseau(True); e.attends('Tout est à jour', 60)
```

- Une boîte de dialogue Compose est une autre fenêtre : `testTagsAsResourceId` n'y vaut pas. La viser par son texte, ou
  répéter le réglage dans son contenu.
- Viser toujours l'appareil par `ANDROID_SERIAL`. Un téléphone branché en cours de route fait échouer toute commande sans
  numéro.
- Ports : `adb reverse tcp:8000 tcp:8001` ; à refaire après un redémarrage.
- **Usure :** après deux ou trois jours, `system_server` gonfle et tout ralentit. Redémarrage à froid, puis
  déverrouiller l'écran et refaire les ports. Un écran verrouillé fait échouer tous les parcours à la connexion.
- Fenêtres « ne répond pas » du système : `settings put global hide_error_dialogs 1` sur son émulateur.
- **Essais d'interface :** installer les deux APK avec `adb install -r -t` et lancer `am instrument -w`. La commande
  Gradle désinstalle l'app à la fin et perd la session.
- « No compatible devices » ou un succès avec zéro essai lancé : lire le nombre d'essais, pas seulement le code de
  sortie.
- **Ouvrir l'app** par son icône (`monkey -p <id> -c android.intent.category.LAUNCHER 1`) : `am start` sur l'activité
  peut en empiler une seconde. Juste après une installation, le système peut relancer l'app sans les paramètres d'une
  notification.
- `input text` perd des caractères sous charge, coupe aux espaces et refuse les accents : `ecran.py ecrire` s'occupe des
  deux premiers ; les accents s'essaient à la main ou dans un essai d'interface.
- La touche Retour ferme le clavier s'il est ouvert, sinon elle quitte l'écran : vérifier avant d'appuyer.
- Un balayage instantané est lu comme un toucher : lui donner 400 ms.
- Le mode avion garde parfois le Wi-Fi : `ecran.py reseau non` coupe tout et vérifie que c'est coupé.
- Taille de texte et d'écran, mode sombre : `ecran.py depart` au **début** de chaque parcours. Remis à la fin, ils
  survivent à un échec, et parfois à l'arrêt de l'émulateur.
- Capture noire : écran protégé par l'app, c'est voulu. L'émulateur sait capturer lui-même pour vérifier.
- Essayer aussi la version minimale d'Android annoncée : certificats racines absents, petite mémoire, autre clavier.

## 3. iOS

`iphone.py` crée un projet Xcode complet pour une app Kotlin Multiplatform ou SwiftUI, prépare un simulateur et joue les
parcours sans ouvrir Xcode. Avec Flutter ou Expo, le projet existe déjà : garder le leur, et reprendre seulement les
gestes de `assets/projet-ios/Parcours/Ecran.swift`.

```bash
python3 <skill>/scripts/iphone.py projet --dossier app/iosApp --nom "Mon app" --identifiant com.exemple.app \
  --module shared --cadre Shared --port 8000
python3 <skill>/scripts/iphone.py simulateur "Essai"                       # rend son identifiant
python3 <skill>/scripts/iphone.py essayer --dossier app/iosApp --simulateur <identifiant> --captures <dossier>
```

- `Ecran.swift` vise comme `ecran.py` : le même parcours s'écrit une fois pour chaque plateforme, presque mot pour mot.
- Hors ligne, passer `--offline` à Gradle : réglage `OPTIONS_GRADLE` du projet.
- Un simulateur ne se coupe pas du réseau : arrêter le serveur local ou passer le relais en `coupe`.
- Le désigner par son identifiant. Ne pas toucher à ceux des autres ; supprimer le sien à la fin
  (`xcrun simctl delete <identifiant>`).
- **Désinstaller ne vide pas le Trousseau :** l'app réinstallée retrouve l'ancien jeton. Au lancement, un jeton sans
  données locales s'oublie.
- **Clavier :** il peut apparaître après la frappe, et ses touches manquer dans l'arbre d'accessibilité. Attendre la
  fin de son animation avant de toucher un bouton du bas. Une frappe envoyée par le Mac peut masquer le clavier
  logiciel.
- **Saisie de texte :** `Ecran.swift` tape lettre par lettre et relit. Une valeur longue se colle, puis le
  presse-papiers se vide. Un toucher envoyé aussitôt après une saisie la coupe.
- **Défilement :** partir de la marge droite. Près du bord gauche, le système lit un retour en arrière.
- Touchers perdus pendant une transition : attendre un repère de l'écran suivant.
- Un lien universel s'ouvre dans Safari tant que le domaine n'est pas vérifié : le confier à l'essai, qui ouvre l'app.
- Notifications : pas toujours de jeton sur le simulateur. Le dire au lieu de conclure à un succès.
- L'icône et l'écran de lancement restent en mémoire après une réinstallation : redémarrer le simulateur.
- Relancer l'app après un arrêt : attendre qu'elle ne tourne plus.
- Mac nécessaire pour toute construction. Garder les produits de construction dans un dossier durable.

## 4. Vrais téléphones

Un émulateur ne dit rien de la vitesse, de la batterie, du capteur d'empreinte ni des économiseurs d'énergie.

- Demander **un** créneau, prêt à l'avance : versions construites, liste des gestes, durée. La personne branche, on
  installe, on mesure, elle repart.
- Installer par-dessus (`adb install -r`), ne rien effacer ni désinstaller.
- **iPhone avec un compte gratuit :** profil valable 7 jours, pas de domaines associés ni de notifications, identifiant
  différent. Le dire avant : l'app cessera de s'ouvrir à cette date.
- App qui s'ouvre et se referme : lire le rapport de plantage avant toute hypothèse. Un garde-fou de version de
  production en est une cause fréquente (`app.md` §1).
- Viser un Android modeste du pays : économie d'énergie agressive, peu de mémoire. C'est lui qui décide des budgets.
- Sans téléphone disponible : écrire le trajet exact à faire et à filmer, l'ajouter à `BLOCKERS.md`, et ne pas déclarer
  l'étape vérifiée sur appareil.

## 5. Secrets et captures

- Mot de passe d'essai, codes et liens passent par un script, qui les lit et les saisit sans les écrire à l'écran.
- `planche.py --masque` couvre codes, adresses et noms réels avant tout envoi. Regarder la planche avant de la remettre.
- Un vidage d'écran ou un journal d'appareil peut contenir un code : masquer à la lecture, effacer après usage.
- Vérifier le masque lui-même sur une fausse valeur : un motif qui ne fonctionne pas sur ce système laisse tout passer.

## 6. Quand l'appareil ment

| On voit | Vérifier d'abord |
|---|---|
| l'app « ne répond pas » | charge du Mac, version de débogage fraîchement installée |
| écran blanc au démarrage | fenêtre de lancement du système restée devant ; l'arbre d'accessibilité est complet |
| toucher sans effet | bouton grisé, clavier, transition, fenêtre du système devant l'app |
| parcours en échec à la même étape pour tous | écran verrouillé, session expirée, quota de codes atteint |
| app en anglais, en paysage ou en très gros texte | réglage laissé par un essai précédent : `ecran.py depart` |
| boucle d'attente du démarrage sans fin | `$ADB` contenant plusieurs mots : zsh ne le découpe pas (`pieges.md` §12) |
| une action que personne n'a faite | quelqu'un d'autre touche l'appareil |
| compilation mobile incrémentale absurde | effacer le cache de construction du module |
