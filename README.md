# ![App Forge par Scyens — Android, iOS et backend](docs/app-forge.svg)

[![Tests](https://github.com/Scyens/app-forge/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Scyens/app-forge/actions/workflows/ci.yml)  **[Télécharger le skill](https://github.com/Scyens/app-forge/releases/latest/download/app-forge.skill)**  ·  [Versions](https://github.com/Scyens/app-forge/releases)  ·  [English](README.en.md)

**App Forge** guide un agent de développement dans la création ou la reprise d’une application mobile et de son serveur. Il relie chaque fonctionnalité à un parcours utilisateur, à des tests et à une preuve de son fonctionnement sur les plateformes visées.

Par exemple, si un livreur valide une livraison hors connexion, que se passe-t-il quand le réseau revient deux fois de suite ? App Forge aide à décrire le résultat attendu, à simuler la coupure et à vérifier que le serveur n’enregistre qu’une livraison.

## Démarrage rapide

1. Téléchargez [`app-forge.skill`](https://github.com/Scyens/app-forge/releases/latest/download/app-forge.skill) et importez-le dans un agent compatible avec ce format. Si votre outil attend un dossier, suivez la [procédure manuelle](#installation-manuelle).
2. Ouvrez le projet dans votre agent. Pour repartir de zéro, utilisez un dossier vide.
3. Adaptez cette demande à votre projet.

> Utilise App Forge pour créer une application de livraison Android et iOS avec son API. Un livreur doit pouvoir confirmer une livraison hors connexion. Commence par le cahier des charges, puis teste la synchronisation après deux coupures réseau. Montre les résultats par plateforme et demande mon accord avant tout déploiement.

Le premier document à relire est [`CAHIER.md`](assets/modeles/CAHIER.md). À la session suivante, le bloc **Reprise** de [`JOURNAL.md`](assets/modeles/JOURNAL.md) indique la prochaine action, les commandes à relancer et les points en attente.

## Ce que le skill apporte

| Étape | Résultat à examiner | Ressources |
| --- | --- | --- |
| Cadrage | Périmètre de la première version, critères de réussite, choix techniques | [Cadrage](references/cadrage.md) · [Piles](references/piles.md) |
| Développement | Contrat d’API, droits par rôle, écrans et états hors ligne | [Serveur](references/serveur.md) · [App](references/app.md) · [Design](references/design.md) |
| Vérification | Parcours sur appareil, captures, performances et tests de panne | [Appareils](references/appareils.md) · [Essais](references/essais.md) · [Vitesse](references/vitesse.md) |
| Livraison | Contrôle des APK, AAB et IPA, fiches des stores et rapport final | [Sécurité](references/securite.md) · [Stores](references/stores.md) · [Déploiement](references/deploiement.md) |

La méthode couvre notamment Kotlin Multiplatform, Flutter, React Native et le développement natif. Les [instructions complètes](SKILL.md) précisent quand demander un accord et comment consigner un blocage.

## Installation manuelle

Les scripts demandent **Python 3.9 ou plus** et l’autotest utilise **Git**. Dans un dossier vide contenant le fichier téléchargé, lancez les commandes suivantes. Sous Windows, remplacez `python3` par `py -3` et activez le mode UTF-8 de Python dans PowerShell avec `$env:PYTHONUTF8 = "1"`.

```sh
python3 -m zipfile -e app-forge.skill .
python3 app-forge/scripts/autotest.py
```

Copiez le dossier `app-forge` dans le répertoire des skills de votre agent. Gardez `SKILL.md`, `references/`, `scripts/` et `assets/` ensemble. Chaque [version](https://github.com/Scyens/app-forge/releases) fournit un fichier `SHA256SUMS` pour contrôler l’intégrité du téléchargement.

### Essayer les outils sans appareil

Depuis le dossier qui contient `app-forge/`, créez un exemple local.

```sh
mkdir livraisons
python3 app-forge/scripts/chantier.py init --projet livraisons --nom "Livraisons" --taille S
python3 app-forge/scripts/chantier.py reprise --projet livraisons
```

Vous trouverez neuf documents dans `livraisons/docs/chantier/`. Relancer `init` préserve les fichiers déjà présents. Après avoir renseigné le cahier, lancez `python3 app-forge/scripts/chantier.py verifie --projet livraisons` pour repérer ce qui reste à compléter.

### Prérequis selon l’usage

- **Android** utilise le SDK Android et ADB pour piloter un émulateur ou un téléphone.
- **iOS** nécessite un Mac et Xcode 16 ou plus pour compiler l’application et exécuter les parcours.
- **Planches de captures** Installez Pillow ou utilisez FFmpeg avec FFprobe si vous souhaitez assembler les captures.
- **Publication** Les comptes, les clés de signature et l’autorisation de publier restent sous votre contrôle.

L’autotest signale les vérifications indisponibles par `absent`. Il teste les outils du skill. Les parcours de votre application restent à valider sur vos appareils cibles.

## Pour aller plus loin

Les [14 guides](references/), [13 scripts Python](scripts/), [13 modèles de documents](assets/modeles/) et le [projet Xcode](assets/projet-ios/) sont consultables séparément.

[Historique](CHANGELOG.md) · [Contribuer](CONTRIBUTING.md) · [Signaler un problème](https://github.com/Scyens/app-forge/issues/new/choose) · [Sécurité](SECURITY.md)
