# Notes par pile

Repères de démarrage, commandes de contrôle et pièges. **Vécu** : éprouvé sur le chantier d'origine. **À confirmer** :
bonnes pratiques à vérifier dans la documentation du jour avant de s'y fier. Ne jamais recopier un numéro de version de
mémoire.

**Pile absente de cette page :** relever dans sa documentation les commandes de création, format, analyse, essais, audit
des dépendances et construction de production, les noter dans `DECISIONS.md`, puis suivre la même méthode.

## Sommaire

- Apps : [Kotlin Multiplatform](#kotlin-multiplatform-vécu), [Flutter](#flutter-à-confirmer),
  [React Native et Expo](#react-native-et-expo-à-confirmer), [natif](#natif-à-confirmer),
  [web, administration et bureau](#web-administration-et-bureau-à-confirmer)
- Serveurs : [Laravel](#laravel-vécu), [Node](#node-à-confirmer), [Python](#python-à-confirmer),
  [Go](#go-à-confirmer), [Spring et Ktor](#spring-et-ktor-à-confirmer)
- [Base, cache, temps réel](#base-cache-temps-réel-vécu)

---

## Kotlin Multiplatform (vécu)

**Structure :** `shared/` (code et interface communs), `androidApp/`, `iosApp/`. Depuis Android Gradle Plugin 9, le
plugin d'application Android ne cohabite plus avec le plugin multiplateforme dans un même module : l'app Android a le
sien. Plusieurs apps : un module `core/`, puis un module par app, et un seul framework Kotlin par app iOS.

**Choix éprouvés :** Compose Multiplatform, navigation typée, ViewModel, Koin, Ktor, kotlinx.serialization,
kotlinx-datetime, SQLDelight (ne dépend pas de la version du compilateur), okio, Coil.

```bash
./gradlew :shared:testAndroidHostTest :shared:iosSimulatorArm64Test   # noms selon les cibles : ./gradlew tasks
./gradlew :androidApp:assembleDebug
./gradlew :shared:compileKotlinIosSimulatorArm64                      # à chaque bloc, même sans toucher à iOS
python3 <skill>/scripts/iphone.py projet --dossier app/iosApp …         # projet Xcode neuf (`appareils.md` §3)
python3 <skill>/scripts/iphone.py essayer --dossier app/iosApp …        # construire et jouer les parcours
```

**Partir de rien :** écrire `shared/` et `androidApp/`, faire compiler Android, puis créer le projet iOS avec `iphone.py` et
faire compiler iOS **avant le deuxième écran** : les écarts entre plateformes coûtent peu à ce moment-là. Ne mettre dans le
catalogue de versions que ce qui sert.

**Migrer une app Android existante :** d'abord des essais qui fixent son comportement, puis déplacer le code par
étapes qui compilent chacune (modèles, réseau, stockage, écrans), sans changer les noms de paquets. Comparer des
captures avant et après. Prévoir les équivalents d'Android : HTML, dates, formats, stockage sécurisé, page web, carte,
partage, notifications.

**Pièges :**

- « FqNames can't be derived » : cache incrémental abîmé, effacer `build/kotlin` du module.
- Énumération dans une route de navigation : plantage au lancement sur iOS. Passer du texte.
- Objet compagnon privé dans une classe sérialisable : il masque `serializer()`.
- `kotlinx.serialization` n'écrit pas les valeurs par défaut (`encodeDefaults`).
- `async` en échec dans un `launch` : plantage malgré le `try` autour de `await`. Utiliser `coroutineScope`.
- `catch (e: Exception)` avale l'annulation : relancer `CancellationException`.
- `LaunchedEffect` dont la clé change pendant son exécution : la suite est annulée. Consommer l'événement à la fin.
- `/*` dans un commentaire de documentation ouvre un commentaire jamais fermé.
- Fichier `.sq` : noms réservés et contraintes `CHECK` à éprouver sur chaque migration.
- iOS : API réservées à une version (`#available`), fonctions expérimentales à déclarer, types seulement annoncés.
- JDK : employer celui d'Android Studio si le système n'en a pas (`JAVA_HOME`).
- Mémoire de Gradle : 4 Go pour empaqueter. Construire une fois en ligne après une nouvelle dépendance, puis
  `--offline`.
- « No cached version of … » hors ligne : une dépendance en réclame une autre, plus ancienne, absente du cache. Déclarer
  soi-même la version présente (`constraints { }` ou dépendance directe), sans changer celles qu'on a choisies.
- Essais sur JVM (`testAndroidHostTest`) : rapides, mais ils ne disent rien d'iOS. Ceux du simulateur choisissent
  leur appareil : sur une machine partagée, le fixer (`device`, `standalone`) dans la tâche `iosSimulatorArm64Test`.
- Base SQLDelight en mémoire partagée entre fils : « cannot start a transaction within a transaction ». Pour un essai,
  une base dans un fichier avec `busy_timeout`.
- Envoi lancé en fond par le code essayé : il court contre l'essai. Donner la portée de coroutines en paramètre.

## Flutter (à confirmer)

```bash
flutter create --org com.exemple --platforms=android,ios app
flutter analyze && dart format --set-exit-if-changed . && flutter test
flutter test integration_test -d <appareil>
flutter build appbundle --release && flutter build ipa --release
```

- Architecture : Riverpod ou Bloc, `go_router`, `dio`, `drift` pour la base, `flutter_secure_storage`, `intl` avec
  fichiers ARB.
- Mesurer en `--profile`, jamais en débogage. Taille : `flutter build apk --analyze-size --target-platform android-arm64`.
- Adresses par environnement : `--dart-define-from-file`. Rien de secret dedans, tout se lit dans le paquet.
- Code propre à une plateforme : Pigeon plutôt que des canaux écrits à la main.
- Vérifier chaque greffon : entretien récent, permissions ajoutées, manifeste de confidentialité iOS.

## React Native et Expo (à confirmer)

```bash
npx create-expo-app@latest app
npx tsc --noEmit && npx eslint . && npm test
npx expo prebuild && npx expo run:android && npx expo run:ios
cd android && ./gradlew bundleRelease
```

- TypeScript strict, Expo Router, TanStack Query, `expo-sqlite`, `expo-secure-store`, validation des réponses (Zod).
- Construction locale possible. Un service en ligne de construction ou de mise à jour a un coût et reçoit le code :
  demander.
- Mises à jour à distance du JavaScript : corrections seulement, jamais une fonction que le store n'a pas vue.
- Listes longues : composant recyclé, clés stables. Mesurer sur une version de production.
- Le modèle signe la version « release » avec la clé de débogage : régler la clé d'envoi (`stores.md` §3) avant tout
  envoi. `expo prebuild` peut effacer ce réglage.
- `EXPO_PUBLIC_…` est public : aucun secret.

## Natif (à confirmer)

- Android : Compose, ViewModel, Room, WorkManager, Hilt. `./gradlew lint testDebugUnitTest connectedDebugAndroidTest`.
- iOS : SwiftUI, Swift Concurrency, SwiftData ou SQLite, Swift Testing. `xcodebuild test`.
- Deux apps à maintenir : un contrat d'API et une liste d'écrans uniques, les mêmes parcours sur les deux.

## Web, administration et bureau (à confirmer)

- **Administration :** celle du cadriciel d'abord (Filament pour Laravel, administration de Django), plutôt qu'un site
  écrit à la main. Mêmes droits testés côté serveur, double authentification.
- **Site ou portail :** cadre courant (Next.js, Nuxt, SvelteKit), TypeScript ; format, analyse, essais et construction de
  production ; parcours dans un navigateur (Playwright) sur ordinateur et téléphone, clavier et lecteur d'écran compris.
- Même code avec Flutter ou Compose Multiplatform pour le bureau. Pour le web, préférer une app web classique dès que le
  référencement ou l'accessibilité comptent.
- Bureau : signature et notarisation sur macOS, signature sur Windows, mise à jour, raccourcis clavier, fenêtres
  redimensionnées.

---

## Laravel (vécu)

```bash
composer create-project laravel/laravel serveur
php artisan migrate && php artisan db:seed
vendor/bin/pint --test && vendor/bin/phpstan analyse && php artisan test
php artisan route:list --json > routes-avant.json    # comparer après chaque lot
```

- Règles métier dans des services ou `app/Domain`, validation par `FormRequest`, droits par `Policy`.
- **Droits :** une politique appelée sans son modèle répond 500 à tout le monde. Une route générale déclarée avant une
  route précise la capture.
- **Garde d'authentification :** nommer la garde en cours, sinon l'utilisateur de la requête précédente peut rester en
  mémoire dans les essais.
- **`auth()->id()` nul** dans une file de tâches : passer l'auteur dans le travail.
- **Chaînes vides changées en `null`** puis filtrées : un champ ne peut plus être vidé.
- **Essais :** jetons réels plutôt que `actingAs` pour éprouver les sessions ; points de reprise SQL pour qu'une erreur
  attendue n'annule pas toute la transaction ; index de cache vidé ; traçage (Telescope) coupé.
- **Travailleurs :** `queue:restart` à chaque changement de code ou de route. Écouter toutes les files utilisées.
- **PHP-FPM derrière Apache :** un corps envoyé en morceaux sans longueur arrive vide.
- **macOS :** PHP-FPM qui plante en se connectant à PostgreSQL : `PGGSSENCMODE=disable`. Apache n'a pas accès à
  `~/Documents`. PostgreSQL « became multithreaded » : `LC_ALL=en_US.UTF-8`.
- **Copie du code pour des essais parallèles :** copier `vendor`, ne pas le lier.
- Format : ne reformater que ses lignes, sinon le diff devient illisible.

## Node (à confirmer)

- NestJS ou Fastify, TypeScript strict, Prisma ou Drizzle avec migrations versionnées, validation à l'entrée, BullMQ
  pour les files, Vitest.
- `npx tsc --noEmit && npx eslint . && npm test && npm audit --omit=dev`.
- Version de Node figée : un changement majeur a cassé l'envoi de corps en flux dans un portail (vécu).
- Ne pas bloquer la boucle d'événements : calcul lourd et images hors du processus web.

## Python (à confirmer)

- FastAPI avec SQLAlchemy et Alembic, ou Django avec DRF ; `uv` ou `pip` avec verrouillage ; Pydantic ; Celery, RQ ou
  Dramatiq ; pytest.
- `ruff check . && ruff format --check . && mypy . && pytest -q && pip-audit`.
- Fonctions asynchrones : aucun appel bloquant dedans. Une session de base par requête.
- Montants : entiers ou `Decimal`, jamais `float`.

## Go (à confirmer)

- `net/http` ou chi, `sqlc` ou `pgx`, migrations goose ou atlas, contexte partout, délais sur chaque appel.
- `go vet ./... && staticcheck ./... && go test -race ./... && govulncheck ./...`.

## Spring et Ktor (à confirmer)

- Spring Boot : validation, Spring Security, Flyway, Testcontainers. Ktor : modules par domaine, Exposed ou jOOQ.
- `./gradlew check`.
- Un serveur Kotlin peut partager ses modèles avec une app Kotlin Multiplatform, à condition de garder un contrat
  versionné : l'app installée ne se met pas à jour avec le serveur.

---

## Base, cache, temps réel (vécu)

- PostgreSQL : ordre stable imposé par la requête, contraintes, `EXPLAIN` sur les listes, migrations en plusieurs temps
  pour une grande table (ajouter, remplir, contraindre).
- Une base par agent ou par suite ; migrations simultanées limitées à trois ou quatre.
- Redis : un index ou un serveur par usage ; les données qui comptent ne vivent pas dans le cache.
- WebSocket : battements, reconnexion, autorisation des canaux, relecture par l'API, limites de connexions du relais.
- Vérifier les ports occupés avant de lancer : l'émulateur Android en prend plusieurs.
