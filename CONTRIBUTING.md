# Contribuer à App Forge

Pour un défaut de fonctionnement, ouvrez une [issue](https://github.com/Scyens/app-forge/issues/new/choose) avec un exemple reproductible. Pour une faille, utilisez le [canal privé](SECURITY.md).

## Préparer un changement

1. Travaillez sur une branche dédiée. Limitez chaque demande de fusion à un problème identifiable.
2. Gardez les instructions et les messages des scripts en français. Si une commande publique change, actualisez les deux guides de démarrage.
3. Ajoutez un cas de régression dans [`autotest.py`](scripts/autotest.py) pour un correctif de script. Utilisez des dossiers temporaires, des données fictives et des serveurs locaux.
4. Vérifiez les liens, les exemples et les résultats sur les systèmes concernés. Précisez les contrôles indisponibles.

## Vérifier les sources

Depuis la racine du dépôt, avec Python 3.9+ et Git, lancez par exemple le groupe `documents`, puis la suite complète.

```sh
python3 scripts/autotest.py documents
python3 scripts/autotest.py
git diff --check
```

Sous Windows, utilisez `py -3` et activez `$env:PYTHONUTF8 = "1"` dans PowerShell. Le pilote Android simulé de l’autotest fonctionne sur Linux et macOS. Les vérifications du projet avec Xcode nécessitent un Mac. Pillow permet de contrôler le masquage des captures.

## Vérifier le paquet

Après avoir enregistré les changements dans Git, exécutez les commandes suivantes dans un clone propre.

```sh
python3 tools/package.py
python3 -m zipfile -e dist/app-forge.skill dist
python3 dist/app-forge/scripts/autotest.py
```

La construction lit le dernier commit local (`HEAD`). Seuls `SKILL.md`, `assets/`, `references/` et `scripts/` entrent dans `dist/app-forge.skill`. Le fichier `dist/SHA256SUMS` contient son empreinte. Les artefacts de distribution restent hors du dépôt.

Avant d’envoyer une demande de fusion, décrivez le comportement observé, les changements, les commandes exécutées et les limites des essais. Retirez toute information privée des exemples.
