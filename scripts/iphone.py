#!/usr/bin/env python3
"""iOS sans ouvrir Xcode : créer le projet, préparer un simulateur, jouer des parcours. Demande un Mac avec Xcode 16 ou plus.

  iphone.py projet --dossier app/iosApp --nom "Mon app" --identifiant com.exemple.app --module shared --cadre Shared
      projet Xcode complet : app, essais d'interface (Parcours/), manifeste de confidentialité, adresse du serveur exigée
      en https pour la version publiée. Sans « --module » : app SwiftUI seule, sans code Kotlin.
  iphone.py simulateur "Essai" [--modele "iPhone 17"]      le crée au besoin, l'allume, réglages de départ, rend son identifiant
  iphone.py reglages <identifiant> [--texte 3] [--sombre oui]            --texte : de 0, normal, à 8, le plus grand
  iphone.py essayer --dossier app/iosApp --simulateur <identifiant> [--seul Parcours/testOuverture]...
      [--captures dossier] [--variable NOM]... [--deja-construit] [--produits dossier durable]
      construit, joue, ne montre que les résultats ; tout le reste va dans un journal. Zéro essai joué est un échec.

Une valeur passe aux essais par « --variable NOM », lue dans l'environnement : elle n'apparaît pas dans la commande."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

MODELE = Path(__file__).resolve().parent.parent / 'assets/projet-ios'
TAILLES = ['large', 'extra-large', 'extra-extra-large', 'extra-extra-extra-large'] + ['accessibility-' + x for x in
           ('medium', 'large', 'extra-large', 'extra-extra-large', 'extra-extra-extra-large')]
KOTLIN = r'''# Framework Kotlin. Java : JAVA_HOME, celui du PATH, ou celui d'Android Studio.
if [ -z "$JAVA_HOME" ] && ! java -version >/dev/null 2>&1; then export JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home"; fi
cd "$SRCROOT/{{REMONTE}}"
./gradlew $OPTIONS_GRADLE :{{MODULE}}:embedAndSignAppleFrameworkForXcode
'''
SWIFTUI = '''import SwiftUI

@main
struct Application: App {
    var body: some Scene {
        WindowGroup { Text(verbatim: "{{NOM}}") }
    }
}
'''


def simctl(*a, json_=False):
    r = subprocess.run(['xcrun', 'simctl', *a], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
    if r.returncode: sys.exit(f"simctl {' '.join(a[:2])} : {(r.stderr or r.stdout).strip()[-300:]}")
    return json.loads(r.stdout) if json_ else r.stdout.strip()


def projet(a):
    d = Path(a.dossier)
    if (d / 'iosApp.xcodeproj').exists(): sys.exit(f'{d} contient déjà un projet : rien n\'est changé.')
    if not re.fullmatch(r'[A-Za-z][\w-]*(\.[A-Za-z][\w-]*)+', a.identifiant) or '_' in a.identifiant: sys.exit('Identifiant attendu : com.exemple.app, sans « _ »')
    produit = re.sub(r'[^A-Za-z0-9]', '', unicodedata.normalize('NFKD', a.produit or a.nom)) or 'App'
    if a.cadre and produit.lower() == a.cadre.lower(): produit += 'App'  # l'app et le framework ne peuvent pas porter le même nom
    remonte = os.path.relpath(a.gradle or d.parent, d)
    corps = KOTLIN.replace('{{REMONTE}}', remonte).replace('{{MODULE}}', (a.module or '').strip(':'))
    corps = corps.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
    num = 'AF%022d' % 10
    phase = (f'\t\t{num} = {{isa = PBXShellScriptBuildPhase; alwaysOutOfDate = 1; buildActionMask = 2147483647; files = (); inputPaths = (); name = "Code Kotlin"; '
             f'outputPaths = (); runOnlyForDeploymentPostprocessing = 0; shellPath = /bin/sh; shellScript = "{corps}"; }};\n')
    # -lsqlite3 : demandé par les bibliothèques de base de données de Kotlin/Native, sans effet sinon.
    reglages = (f'OPTIONS_GRADLE = ""; FRAMEWORK_SEARCH_PATHS = "$(SRCROOT)/{remonte}/{(a.module or "").strip(":").replace(":", "/")}/build/xcode-frameworks/$(CONFIGURATION)/$(SDK_NAME)"; '
                f'OTHER_LDFLAGS = ("$(inherited)", "-framework", {a.cadre}, "-lsqlite3"); ')
    valeurs = {'PRODUIT': produit, 'NOM': a.nom.replace('"', "'"), 'IDENTIFIANT': a.identifiant, 'MINIMUM': a.minimum, 'PORT': str(a.port), 'LANGUE': a.langue,
               'CADRE': a.cadre, 'PHASE_KOTLIN': phase if a.module else '', 'REF_KOTLIN': num + ', ' if a.module else '', 'REGLAGES_KOTLIN': reglages if a.module else ''}
    for f in sorted(MODELE.rglob('*')):
        if not f.is_file() or f.name.startswith('.'): continue
        texte = f.read_text(encoding='utf-8')
        if f.name == 'Application.swift' and not a.module: texte = SWIFTUI
        for cle, v in valeurs.items(): texte = texte.replace('{{' + cle + '}}', v)
        cible = d / f.relative_to(MODELE); cible.parent.mkdir(parents=True, exist_ok=True)
        if not cible.exists(): cible.write_text(texte, encoding='utf-8')
    print(f'Projet créé : {d}/iosApp.xcodeproj, produit « {produit} », schéma « iosApp ».\nReste à faire : une icône de 1024 px sans transparence dans '
          f'iosApp/Assets.xcassets/AppIcon.appiconset, les données déclarées dans PrivacyInfo.xcprivacy'
          + (', et `fun MainViewController()` dans iosMain/kotlin/MainViewController.kt.' if a.module else '.'))


def regle(u, texte, sombre):
    if texte is not None: simctl('ui', u, 'content_size', TAILLES[texte])
    if sombre is not None: simctl('ui', u, 'appearance', 'dark' if sombre == 'oui' else 'light')


def simulateur(a):
    tous = [(x, v) for systeme, liste in simctl('list', 'devices', 'available', '-j', json_=True)['devices'].items() for x in liste for v in [systeme] if 'iOS' in systeme]
    siens = [x for x, _ in tous if x['name'] == a.nom]
    if len(siens) > 1: sys.exit(f'{len(siens)} simulateurs portent ce nom : en choisir un autre')
    u = siens[0]['udid'] if siens else simctl('create', a.nom, a.modele)
    if not siens or siens[0]['state'] != 'Booted': simctl('boot', u)
    simctl('bootstatus', u, '-b'); regle(u, 0, 'non')
    simctl('status_bar', u, 'override', '--time', '9:41', '--batteryState', 'charged', '--batteryLevel', '100', '--wifiBars', '3')
    print(u)


def essayer(a):
    d = Path(a.dossier).resolve(); produits = Path(a.produits).resolve() if a.produits else d / 'build/produits'; produits.mkdir(parents=True, exist_ok=True)
    journal = produits / 'essai.log'; env = dict(os.environ)
    for nom in a.variable:
        if not env.get(nom): sys.exit(f'La variable {nom} est vide')
        env['TEST_RUNNER_' + nom] = env[nom]
    if a.captures: Path(a.captures).mkdir(parents=True, exist_ok=True); env['TEST_RUNNER_CAPTURES'] = str(Path(a.captures).resolve())
    base = ['xcodebuild', '-project', str(d / 'iosApp.xcodeproj'), '-scheme', 'iosApp', '-destination', f'platform=iOS Simulator,id={a.simulateur}', '-derivedDataPath', str(produits)]

    def joue(quoi, *plus):
        debut = time.time()
        with open(journal, 'ab') as f: code = subprocess.run(base + [quoi, *plus], stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env).returncode
        return code, time.time() - debut
    journal.write_bytes(b'')
    if not a.deja_construit:
        code, duree = joue('build-for-testing')
        if code:
            lignes = [x for x in journal.read_text(errors='replace').splitlines() if re.search(r'\berror:|^e: |FAILURE:|What went wrong', x)]
            print('\n'.join(x[:300] for x in dict.fromkeys(lignes[:15]))); print(f'ÉCHEC de construction en {duree:.0f} s. Journal : {journal}'); return 1
        print(f'Construit en {duree:.0f} s.')
    code, duree = joue('test-without-building', '-parallel-testing-enabled', 'NO', *[f'-only-testing:Parcours/{x}' for x in a.seul])
    texte = journal.read_text(errors='replace')
    faits = re.findall(r"Test Case '-\[\S+ (\S+)\]' (passed|failed) \(([\d.]+) seconds\)", texte)
    for nom, etat, s in faits: print(f"  {'ok    ' if etat == 'passed' else 'ÉCHEC '} {nom} ({float(s):.0f} s)")
    for x in dict.fromkeys(re.findall(r'^(.*\.swift:\d+: error: .*)$', texte, re.M)): print('  ' + x[:900])
    rates = sum(e != 'passed' for _, e, _ in faits)
    if not faits: print("Aucun essai joué. " + ' '.join(texte.strip().splitlines()[-4:])[:500])
    print(f'{len(faits)} essai(s), {rates} échec(s), {duree:.0f} s. Journal : {journal}')
    return 0 if faits and not rates and code == 0 else 1


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest='geste', required=True)
    x = s.add_parser('projet'); x.add_argument('--dossier', required=True); x.add_argument('--nom', required=True); x.add_argument('--identifiant', required=True)
    x.add_argument('--module', help='module Gradle qui produit le framework, par exemple shared'); x.add_argument('--cadre', default='Shared', help='baseName du framework')
    x.add_argument('--gradle', help='dossier de gradlew ; par défaut, celui qui contient --dossier'); x.add_argument('--produit', help="nom de l'exécutable, tiré du nom sinon")
    x.add_argument('--minimum', default='16.0'); x.add_argument('--port', type=int, default=8000, help='port du serveur local'); x.add_argument('--langue', default='fr')
    x = s.add_parser('simulateur'); x.add_argument('nom'); x.add_argument('--modele', default='iPhone 17')
    x = s.add_parser('reglages'); x.add_argument('simulateur'); x.add_argument('--texte', type=int, choices=range(len(TAILLES))); x.add_argument('--sombre', choices=['oui', 'non'])
    x = s.add_parser('essayer'); x.add_argument('--dossier', required=True); x.add_argument('--simulateur', required=True); x.add_argument('--seul', action='append', default=[])
    x.add_argument('--captures'); x.add_argument('--variable', action='append', default=[]); x.add_argument('--deja-construit', action='store_true'); x.add_argument('--produits')
    a = p.parse_args()
    if a.geste != 'projet' and not shutil.which('xcrun'): sys.exit('Xcode absent : iOS ne se construit que sur un Mac avec Xcode.')
    if a.geste == 'reglages': regle(a.simulateur, a.texte, a.sombre); return 0
    return {'projet': projet, 'simulateur': simulateur, 'essayer': essayer}[a.geste](a) or 0


if __name__ == '__main__':
    sys.exit(main())
