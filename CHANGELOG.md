# Historique des versions

## [1.0.1](https://github.com/Scyens/app-forge/releases/tag/v1.0.1) · 28 décembre 2026

### Correction sous Windows

Le script [`mutation.py`](scripts/mutation.py) ferme désormais la copie de secours dès que l’écriture se termine. Le fichier peut ainsi être supprimé après restauration du code, y compris lorsque l’essai dépasse son délai. Les arguments de la commande restent identiques.

Sur Windows, [`autotest.py`](scripts/autotest.py) lance le diagnostic depuis un dossier stable. Un service qui reste actif après le diagnostic ne bloque plus le nettoyage du répertoire temporaire. Le bilan distingue les contrôles réussis, les échecs et les vérifications indisponibles.

Les 48 autres fichiers du paquet restent identiques. Le dépôt ajoute les guides de démarrage en français et en anglais, la construction du paquet et les tests GitHub Actions sur Linux, Windows et macOS.

## [1.0.0](https://github.com/Scyens/app-forge/releases/tag/v1.0.0) · 28 décembre 2026

Première publication de l’archive originale d’App Forge. Elle contient la méthode, 14 guides, 13 scripts Python, 13 modèles de documents et un projet Xcode.

**Limite connue sous Windows** La suppression de la sauvegarde de mutation peut échouer avec `WinError 32`. Utilisez la version 1.0.1 ou ultérieure.
