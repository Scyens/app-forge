#!/usr/bin/env python3
"""Relève l'environnement d'un chantier d'app : outils, versions, appareils, mémoire, charge, ports.

  doctor.py [--pile kmp,laravel] [--ports 8000,8010] [--json]
  doctor.py --attendre [CHARGE] [--max 900]   attend une machine calme ; sans valeur, une charge égale au nombre de cœurs

Piles connues : kmp, flutter, rn, android, ios, laravel, node, python, go, spring, ktor.
N'installe rien et n'affiche aucun secret. Code de sortie : 1 si un outil indispensable à la pile manque."""
import argparse
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MAC, WIN = platform.system() == 'Darwin', platform.system() == 'Windows'
MAISON = Path.home()

# nom : (commande de version, comment l'obtenir)
OUTILS = {
    'git': (['git', '--version'], 'https://git-scm.com'),
    'gh': (['gh', '--version'], 'https://cli.github.com (dépôts GitHub, demandes de fusion)'),
    'java': (['java', '-version'], "JDK 21, ou celui d'Android Studio (JAVA_HOME)"),
    'adb': (['adb', '--version'], 'SDK Android, platform-tools'),
    'emulator': (['emulator', '-version'], 'SDK Android, emulator'),
    'xcodebuild': (['xcodebuild', '-version'], "Xcode, depuis l'App Store (Mac seulement)"),
    'pod': (['pod', '--version'], 'CocoaPods, si le projet en dépend'),
    'flutter': (['flutter', '--version'], 'https://docs.flutter.dev/get-started/install'),
    'node': (['node', '--version'], 'https://nodejs.org (version LTS)'),
    'npm': (['npm', '--version'], 'avec Node'),
    'php': (['php', '--version'], 'PHP, version demandée par le projet'),
    'composer': (['composer', '--version', '--no-ansi'], 'https://getcomposer.org'),
    'python3': (['python3', '--version'], 'https://www.python.org'),
    'uv': (['uv', '--version'], 'https://docs.astral.sh/uv'),
    'go': (['go', 'version'], 'https://go.dev/dl'),
    'docker': (['docker', '--version'], 'Docker, ou des services locaux à la place'),
    'psql': (['psql', '--version'], 'PostgreSQL'),
    'redis-cli': (['redis-cli', '--version'], 'Redis'),
    'gitleaks': (['gitleaks', 'version'], 'recherche de secrets ; sinon commit_sur.py a son contrôle réduit'),
    'semgrep': (['semgrep', '--version'], 'analyse statique'),
    'k6': (['k6', 'version'], 'charge'),
    'maestro': (['maestro', '--version'], 'parcours automatisés, facultatif'),
    'ffmpeg': (['ffmpeg', '-version'], 'planches et vidéos, facultatif'),
}
ANDROID = ['java', 'adb', 'emulator']
IOS = ['xcodebuild'] if MAC else []
PILES = {  # pile : (indispensables, utiles)
    'kmp': (ANDROID + IOS, []),
    'flutter': (['flutter'] + ANDROID + IOS, ['pod']),
    'rn': (['node', 'npm'] + ANDROID + IOS, ['pod']),
    'android': (ANDROID, []),
    'ios': (['xcodebuild'], ['pod']),
    'laravel': (['php', 'composer'], ['psql', 'redis-cli', 'node']),
    'node': (['node', 'npm'], ['psql', 'redis-cli']),
    'python': (['python3'], ['uv', 'psql', 'redis-cli']),
    'go': (['go'], ['psql', 'redis-cli']),
    'spring': (['java'], ['docker', 'psql']),
    'ktor': (['java'], ['docker', 'psql']),
}
UTILES = ['gh', 'gitleaks', 'semgrep', 'ffmpeg', 'k6']
PORTS = [3000, 5000, 5432, 6379, 7000, 8000, 8001, 8002, 8010, 8080]


def lance(cmd, delai=20):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=delai, errors='replace', stdin=subprocess.DEVNULL)
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired):
        return None, ''


def sdk_android():
    pistes = [os.environ.get('ANDROID_HOME'), os.environ.get('ANDROID_SDK_ROOT'), MAISON / 'Library/Android/sdk',
              MAISON / 'Android/Sdk', Path(os.environ.get('LOCALAPPDATA', '')) / 'Android/Sdk']
    return next((Path(p) for p in pistes if p and Path(p).is_dir()), None)


def cherche(nom):
    """Le chemin d'un outil, dans le PATH ou à ses emplacements habituels."""
    trouve, exe = shutil.which(nom), '.exe' if WIN else ''
    sdk = sdk_android()
    if nom == 'adb' and sdk and (sdk / f'platform-tools/adb{exe}').exists():
        return trouve or str(sdk / f'platform-tools/adb{exe}')
    if nom == 'emulator' and sdk and (sdk / f'emulator/emulator{exe}').exists():
        return trouve or str(sdk / f'emulator/emulator{exe}')
    if nom == 'java':
        maison_java = os.environ.get('JAVA_HOME')
        pistes = [Path(maison_java) / f'bin/java{exe}'] if maison_java else []
        if trouve and lance([trouve, '-version'])[0] == 0:
            return trouve
        pistes += [Path('/Applications/Android Studio.app/Contents/jbr/Contents/Home/bin/java'),
                   Path('/opt/android-studio/jbr/bin/java'), Path('C:/Program Files/Android/Android Studio/jbr/bin/java.exe')]
        return next((str(p) for p in pistes if p.exists()), None)
    return trouve


def releve_outil(nom):
    chemin = cherche(nom)
    if not chemin:
        return {'nom': nom, 'present': False}
    code, sortie = lance([chemin] + OUTILS[nom][0][1:], 60)
    m = re.search(r'\d+(?:\.\d+)+', sortie)
    if code != 0 and not m:
        return {'nom': nom, 'present': False}
    return {'nom': nom, 'present': True, 'version': m.group(0) if m else '?', 'chemin': chemin,
            'hors_path': shutil.which(nom) != chemin}


def appareils():
    sortie = {}
    adb = cherche('adb')
    if adb:
        lignes = lance([adb, 'devices'])[1].splitlines()
        sortie['android'] = [ligne.split() for ligne in lignes if re.match(r'\S+\s+(device|offline|unauthorized)$', ligne)]
    emulateur = cherche('emulator')
    if emulateur:
        sortie['emulateurs_crees'] = [x for x in lance([emulateur, '-list-avds'])[1].splitlines() if re.match(r'^[\w.-]+$', x)]
    if MAC and shutil.which('xcrun'):
        texte = lance(['xcrun', 'simctl', 'list', 'devices', 'booted'], 40)[1]
        sortie['simulateurs_allumes'] = [m.group(1).strip() for m in re.finditer(r'^\s+(.+?\([0-9A-F-]{36}\)) \(Booted\)', texte, re.M)]
    return sortie


def memoire():
    """(totale, disponible) en Go, ou None."""
    try:
        if MAC:
            total = int(lance(['sysctl', '-n', 'hw.memsize'])[1])
            texte = lance(['vm_stat'])[1]
            page = int(re.search(r'page size of (\d+)', texte).group(1))
            libre = sum(int(m.group(1)) for m in re.finditer(r'Pages (?:free|inactive|speculative|purgeable):\s+(\d+)', texte)) * page
        elif Path('/proc/meminfo').exists():
            infos = dict(re.findall(r'^(\w+):\s+(\d+) kB', Path('/proc/meminfo').read_text(), re.M))
            total, libre = int(infos['MemTotal']) * 1024, int(infos.get('MemAvailable', infos['MemFree'])) * 1024
        else:
            return None
        return round(total / 1e9, 1), round(libre / 1e9, 1)
    except (ValueError, AttributeError, KeyError):
        return None


def charge():
    try:
        return round(os.getloadavg()[0], 1)
    except (OSError, AttributeError):
        return None


def port_occupe(port):
    for famille, hote in ((socket.AF_INET, '127.0.0.1'), (socket.AF_INET6, '::1')):
        try:
            with socket.socket(famille, socket.SOCK_STREAM) as s:
                s.settimeout(.4)
                if s.connect_ex((hote, port)) == 0:
                    qui = ''
                    if shutil.which('lsof'):
                        lignes = lance(['lsof', '-nP', f'-iTCP:{port}', '-sTCP:LISTEN'])[1].splitlines()[1:]
                        qui = ', '.join(sorted({' '.join(x.split()[:2]) for x in lignes}))
                    return qui or 'processus non identifié'
        except OSError:
            continue
    return None


def attendre(seuil, maximum):
    debut, derniere = time.time(), None
    while True:
        c = charge()
        if c is None:
            print("Charge non mesurable sur ce système."); return 0
        if c <= seuil:
            print(f'Machine calme : charge {c} (seuil {seuil}).'); return 0
        if time.time() - debut > maximum:
            print(f'Toujours chargée après {maximum} s : {c} (seuil {seuil}). Chercher qui occupe la machine.'); return 1
        if derniere is None or time.time() - derniere > 60:
            print(f'Charge {c}, on attend moins de {seuil}…', flush=True); derniere = time.time()
        time.sleep(5)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--pile', default='', help='piles séparées par des virgules : ' + ', '.join(PILES))
    p.add_argument('--ports', default='', help='ports à contrôler, séparés par des virgules')
    p.add_argument('--json', action='store_true')
    p.add_argument('--attendre', type=float, metavar='CHARGE', nargs='?', const=float(os.cpu_count() or 4))
    p.add_argument('--max', type=int, default=900, metavar='SECONDES')
    a = p.parse_args()
    if a.attendre is not None:
        sys.exit(attendre(a.attendre, a.max))
    piles = [x.strip().lower() for x in a.pile.split(',') if x.strip()]
    inconnues = [x for x in piles if x not in PILES]
    if inconnues:
        p.error(f"pile inconnue : {', '.join(inconnues)} (connues : {', '.join(PILES)})")
    exiges, utiles = ['git'], list(UTILES)
    for x in piles:
        exiges += [o for o in PILES[x][0] if o not in exiges]
        utiles += [o for o in PILES[x][1] if o not in utiles]
    utiles = [o for o in utiles if o not in exiges]
    if not piles:
        utiles = [o for o in OUTILS if o not in exiges]
    # Chaque outil met parfois plusieurs secondes à donner sa version : tous à la fois
    with ThreadPoolExecutor(8) as ensemble:
        futurs = {n: ensemble.submit(releve_outil, n) for n in exiges + utiles}
        futur_appareils = ensemble.submit(appareils)
        outils = {n: f.result() for n, f in futurs.items()}
        releve_appareils = futur_appareils.result()
    disque = shutil.disk_usage(MAISON)
    ports = [int(x) for x in a.ports.split(',') if x.strip()] or PORTS
    releve = {
        'systeme': f'{platform.system()} {platform.release()} {platform.machine()}', 'processeurs': os.cpu_count(),
        'memoire_go': memoire(), 'charge': charge(), 'disque_libre_go': round(disque.free / 1e9), 'outils': outils,
        'manquants': [n for n in exiges if not outils[n]['present']], 'appareils': releve_appareils,
        'ports_occupes': {str(x): q for x in ports for q in [port_occupe(x)] if q},
    }
    if a.json:
        print(json.dumps(releve, ensure_ascii=False, indent=2))
        sys.exit(1 if releve['manquants'] else 0)
    mem = releve['memoire_go']
    print(f"Système : {releve['systeme']}, {releve['processeurs']} processeurs, "
          f"mémoire {mem[0]} Go dont {mem[1]} disponibles" if mem else f"Système : {releve['systeme']}")
    print(f"Charge : {releve['charge']} ; disque libre : {releve['disque_libre_go']} Go")
    for titre, noms in (('Indispensables', exiges), ('Utiles', utiles)):
        print(f'\n{titre}')
        for n in noms:
            o = outils[n]
            if o['present']:
                print(f"  oui  {n:<11} {o['version']}" + (f"  (hors du PATH : {o['chemin']})" if o['hors_path'] else ''))
            else:
                print(f"  NON  {n:<11} {OUTILS[n][1]}")
    ap = releve['appareils']
    print('\nAppareils')
    print('  Android branchés ou lancés : ' + (', '.join(f'{x[0]} ({x[1]})' for x in ap.get('android', [])) or 'aucun'))
    print('  Émulateurs créés : ' + (', '.join(ap.get('emulateurs_crees', [])) or 'aucun'))
    if MAC:
        print('  Simulateurs iOS allumés : ' + (', '.join(ap.get('simulateurs_allumes', [])) or 'aucun'))
    if len(ap.get('android', [])) > 1:
        print('  Plusieurs appareils : fixer ANDROID_SERIAL avant toute commande.')
    print('\nPorts occupés : ' + ('; '.join(f'{x} ({q})' for x, q in releve['ports_occupes'].items()) or 'aucun parmi ' + ', '.join(map(str, ports))))
    alertes = []
    if releve['manquants']: alertes.append('outils indispensables absents : ' + ', '.join(releve['manquants']))
    if mem and mem[1] < 5: alertes.append(f'{mem[1]} Go disponibles : un émulateur Android en veut 4 à 5')
    if releve['disque_libre_go'] < 25: alertes.append(f"{releve['disque_libre_go']} Go de disque libres : prévoir 25 Go")
    if releve['charge'] and releve['charge'] > 2 * (os.cpu_count() or 1): alertes.append('machine très chargée : pas de passage sur appareil maintenant')
    if 'ios' in piles and not MAC: alertes.append('construire pour iOS demande un Mac')
    if not MAC and any(x in piles for x in ('kmp', 'flutter', 'rn')): alertes.append('sans Mac : Android seulement ; iOS à inscrire dans BLOCKERS.md')
    print('\n' + ('À régler : ' + ' ; '.join(alertes) if alertes else 'Rien à régler.'))
    sys.exit(1 if releve['manquants'] else 0)


if __name__ == '__main__':
    main()
