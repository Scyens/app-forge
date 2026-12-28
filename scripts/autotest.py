#!/usr/bin/env python3
"""Vérifier que les outils du skill marchent sur cette machine (une vingtaine de secondes, tout dans un dossier temporaire).

  autotest.py            tout, en parallèle
  autotest.py reseau     un seul groupe

Aucune connexion extérieure : les serveurs d'essai écoutent sur 127.0.0.1."""
import http.client
import io
import os
import plistlib
import random
import re
import shutil
import socket
import string
import struct
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ICI = Path(__file__).resolve().parent


class Groupe:
    def __init__(self, nom, dossier): self.nom, self.d, self.lignes, self.bon = nom, dossier, [], True

    def lance(self, script, *args, cwd=None, env=None, commande_brute=False):
        cmd = list(args) if commande_brute else [sys.executable, '-B', str(ICI / script), *map(str, args)]
        r = subprocess.run(cmd, capture_output=True, text=True, errors='replace', cwd=cwd or self.d, env=env, timeout=120, stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout + r.stderr

    def verifie(self, quoi, condition, vu=''):
        self.bon &= bool(condition)
        self.lignes.append(('  ok     ' if condition else '  ÉCHEC  ') + quoi + ('' if condition else f' : {str(vu).strip()[-400:]}'))


def port_libre():
    with socket.socket() as s: s.bind(('127.0.0.1', 0)); return s.getsockname()[1]


def serveur(gestion):
    s = ThreadingHTTPServer(('127.0.0.1', 0), gestion)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, s.server_address[1]


def attends(condition, secondes=8):
    fin = time.time() + secondes
    while time.time() < fin:
        if condition(): return True
        time.sleep(.05)
    return False


def environnement(g):
    # Sous Windows, un service lancé par le diagnostic (ex. ADB) peut garder
    # son dossier courant ouvert au-delà de la durée de cet autotest.
    dossier = Path.home() if os.name == 'nt' else g.d
    code, sortie = g.lance('doctor.py', '--pile', 'python', '--json', cwd=dossier)
    g.verifie('doctor : relevé', code in (0, 1) and '"outils"' in sortie, sortie)
    code, sortie = g.lance('doctor.py', '--attendre', '10000')
    g.verifie('doctor : attente', code == 0, sortie)


def documents(g):
    code, sortie = g.lance('chantier.py', 'reprise')
    g.verifie('chantier : rien d\'ouvert, code 2', code == 2, sortie)
    code, sortie = g.lance('chantier.py', 'init', '--nom', 'Essai', '--taille', 'L')
    d = g.d / 'docs/chantier'
    g.verifie('chantier : documents créés', code == 0 and (d / 'STORES.md').exists() and '{{' not in (d / 'CAHIER.md').read_text(encoding='utf-8'), sortie)
    (d / 'JOURNAL.md').write_text('# J\n\n## Reprise\n\n- repère unique\n\n## Entrées\n\n### 2026-01-02\n', encoding='utf-8')
    g.lance('chantier.py', 'init', '--nom', 'Autre')
    code, sortie = g.lance('chantier.py', 'reprise')
    g.verifie('chantier : reprise, rien d\'écrasé', code == 0 and 'repère unique' in sortie and '2026-01-02' in sortie, sortie)
    code, sortie = g.lance('chantier.py', 'verifie')
    g.verifie('chantier : contrôle final, reste signalé', code == 1 and 'BLOCKERS.md' in sortie and 'absents' not in sortie, sortie)
    (d / 'SECURITE.md').unlink(); code, sortie = g.lance('chantier.py', 'verifie')
    g.verifie('chantier : document absent signalé', code == 1 and 'absents : SECURITE.md' in sortie, sortie)


def renvois(g):
    """Les textes du skill citent des fichiers, des sections et des commandes qui existent."""
    racine, manques = ICI.parent, []
    textes = {p.relative_to(racine).as_posix(): p.read_text(encoding='utf-8') for p in [racine / 'SKILL.md', *racine.glob('references/*.md')]}
    modeles = {p.name for p in racine.glob('assets/modeles/*.md')}
    for nom, t in textes.items():
        for m in re.finditer(r'`(?:references/)?([a-z_]+\.md)`(?: §(\d+))?', t):
            cible = textes.get('references/' + m[1])
            if cible is None or (m[2] and not re.search(rf'^## {m[2]}\.', cible, re.M)): manques.append(f'{nom} : {m[0]}')
        manques += [f'{nom} : {m[1]}' for m in re.finditer(r'`([A-Z_]{4,}\.md)`', t) if m[1] not in modeles | {'README.md', 'CLAUDE.md', 'AGENTS.md'}]
        for m in re.finditer(r'\b([a-z_]+)\.py(?: ([a-z]+)\b)?', t):
            f = ICI / f'{m[1]}.py'
            if not f.exists(): manques.append(f'{nom} : {m[0]}')
        for m in re.finditer(r'scripts/([a-z_]+)\.py((?:[^\n`]|\\\n)*)', t):
            f = ICI / f'{m[1]}.py'
            if f.exists(): manques += [f'{nom} : {m[1]}.py {o}' for o in re.findall(r'(?<= )--[a-z][a-z-]+', m[2].split(' -- ')[0]) if o not in f.read_text(encoding='utf-8')]
    g.verifie('renvois : fichiers, sections, scripts et options cités existent', not manques, ' ; '.join(manques[:8]))
    muets = [p.name for p in ICI.glob('*.py') if g.lance(p.name, '--help')[0] != 0]
    g.verifie('renvois : chaque script répond à --help', not muets, muets)


def mutation(g):
    (g.d / 'r.py').write_text('def ok(a, b):\n    return a > b\n'); origine = (g.d / 'r.py').read_bytes()
    (g.d / 'bon.py').write_text('import r\nassert not r.ok(1, 2), "refus attendu"\n'); (g.d / 'faible.py').write_text('import r\nassert r.ok(3, 2)\n')
    base = ['--fichier', 'r.py', '--ancien', 'a > b', '--nouveau', 'True', '--']
    (g.d / 'bloque.py').write_text('import r, time\nif r.ok(1, 2): time.sleep(60)\n')
    for nom, essai, attendu in (('vue', 'bon.py', 0), ('non vue', 'faible.py', 1), ('essai bloqué, arrêté', 'bloque.py', 3)):
        code, sortie = g.lance('mutation.py', '--delai', 2, *base, sys.executable, '-B', essai)
        g.verifie(f'mutation : {nom}, fichier restauré', code == attendu and (g.d / 'r.py').read_bytes() == origine, sortie)


def commits(g):
    git = lambda *a: g.lance('', 'git', '-c', 'user.name=t', '-c', 'user.email=t@example.com', *a, commande_brute=True)
    if not shutil.which('git'): g.verifie('git présent', False, 'git absent'); return
    git('init', '-q', '.'); git('config', 'user.name', 't'); git('config', 'user.email', 't@example.com'); git('checkout', '-q', '-b', 'travail')
    (g.d / 'a.txt').write_text('a\n'); git('add', 'a.txt')
    code, sortie = g.lance('commit_sur.py', '.', '-m', 'un'); g.verifie('commit : normal', code == 0, sortie)
    (g.d / '.env').write_text('X=1\n'); git('add', '-f', '.env')
    code, sortie = g.lance('commit_sur.py', '.', '-m', 'x'); g.verifie('commit : .env refusé', code == 3, sortie); git('reset', '-q')
    cle = 'AK' + 'IA' + ''.join(random.Random(4).choices(string.ascii_uppercase + '234567', k=16))
    (g.d / 'c.py').write_text(f'cle = "{cle}"\n'); git('add', 'c.py')
    code, sortie = g.lance('commit_sur.py', '.', '-m', 'x')
    g.verifie('commit : secret refusé, jamais affiché', code == 3 and cle not in sortie, sortie.replace(cle, '…'))


def registre(g):
    aj = lambda *a: g.lance('passes.py', '--registre', 'p.jsonl', 'ajoute', '--plateforme', 'android', '--version', a[0], '--reussis', a[1], '--total', 10, *a[2:])
    aj('v1', 10); aj('v1', 9, '--echec', 'r3'); aj('v2', 10); aj('v2', 10)
    bilan = lambda *a: g.lance('passes.py', '--registre', 'p.jsonl', 'bilan', *a)
    code, sortie = bilan('--plateformes', 'android'); g.verifie('passes : 2 sur 3', code == 1 and '2 sur 3' in sortie, sortie)
    aj('v2', 10); code, sortie = bilan('--plateformes', 'android'); g.verifie('passes : convergence', code == 0, sortie)
    code, sortie = bilan(); g.verifie('passes : iOS jamais joué, pas de convergence', code == 1 and '0 sur 3' in sortie, sortie)
    (g.d / 'CAHIER.md').write_text('Taille : S.', encoding='utf-8'); code, sortie = bilan('--plateformes', 'android'); g.verifie('passes : exigence lue dans le cahier', code == 0 and 'exigé : 1' in sortie, sortie); (g.d / 'CAHIER.md').unlink()
    aj('v3', 10); code, sortie = bilan('--plateformes', 'android'); g.verifie('passes : nouvelle version, compte remis à zéro', code == 1 and '1 sur 3' in sortie, sortie)


def surveillance(g):
    # Déclencher la panne au deuxième relevé, même si Python démarre lentement.
    class H(BaseHTTPRequestHandler):
        releves = 0

        def do_GET(self):
            if self.path == '/a': H.releves += 1
            corps = b'nouveau' if H.releves >= 3 else b'ancien'
            self.send_response(502 if H.releves == 2 else 200)
            self.send_header('Content-Length', str(len(corps))); self.end_headers(); self.wfile.write(corps)

        def log_message(self, *a): pass
    s, port = serveur(H); u = f'http://127.0.0.1:{port}'
    code, sortie = g.lance('surveille.py', 'bascule', '--url', u + '/a', '--marqueur', u + '/v', '--attendu', 'nouveau', '--minutes', .2, '--pas', .2)
    g.verifie('surveille : bascule et coupure', code == 0 and 'nouvelle version' in sortie and 'non 200' in sortie, sortie)
    s.shutdown(); s.server_close()
    code, sortie = g.lance('surveille.py', 'stabilite', '--url', u + '/a', '--minutes', .005, '--pas', .2); g.verifie('surveille : serveur arrêté vu', code == 1, sortie)


def paquets(g):
    f = g.d / 'x.ipa'
    with zipfile.ZipFile(f, 'w') as z:
        z.writestr('Payload/X.app/Info.plist', plistlib.dumps({'CFBundleIdentifier': 'com.exemple.app', 'CFBundleShortVersionString': '1.0', 'CFBundleVersion': '3'}, fmt=plistlib.FMT_BINARY))
        z.writestr('Payload/X.app/X', 'https://api.exemple.com/v1'.encode() + 'recette.exemple.com'.encode('utf-16-le')); z.writestr('Payload/X.app/_CodeSignature/CodeResources', 'x')
    code, sortie = g.lance('paquet.py', f, '--identifiant', 'com.exemple.app', '--exige', 'api.exemple.com'); g.verifie('paquet : bon', code == 0 and '1.0 (3)' in sortie, sortie)
    code, sortie = g.lance('paquet.py', f, '--identifiant', 'autre', '--interdit', 'recette.exemple.com'); g.verifie('paquet : recette en UTF-16 et identifiant vus', code == 1 and 'recette' in sortie and 'autre' in sortie, sortie)


def png(chemin, largeur, hauteur, zone):
    x0, y0, x1, y1 = zone
    lignes = b''.join(b'\0' + b''.join(b'\xff\0\0' if x0 <= x < x1 and y0 <= y < y1 else b'\x20\x60\x90' for x in range(largeur)) for y in range(hauteur))
    bloc = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    chemin.write_bytes(b'\x89PNG\r\n\x1a\n' + bloc(b'IHDR', struct.pack('>IIBBBBB', largeur, hauteur, 8, 2, 0, 0, 0)) + bloc(b'IDAT', zlib.compress(lignes)) + bloc(b'IEND', b''))


FAUX_ADB = r'''#!%s -B
import re, shlex, sys
from pathlib import Path
d = Path(__file__).parent; a = sys.argv[1:]; lit = lambda n, x='': (d / n).read_text(encoding='utf-8') if (d / n).exists() else x
if a[0] == 'devices': print('List of devices attached\nemulator-5580\tdevice\nVRAI123\tdevice'); sys.exit()
a = a[2:]
with open(d / 'appels', 'a', encoding='utf-8') as f: f.write(' '.join(a) + '\n')
if a[0] == 'exec-out': sys.stdout.buffer.write(b'avertissement\n\x89PNG' + b'x' * 20000); sys.exit()
c = a[1]; page = lit('page', 'un')
if 'uiautomator dump' in c:
    n = lambda z, **k: '<node bounds="%%s" enabled="%%s" password="%%s" resource-id="%%s" text="%%s" class="%%s" focused="%%s"/>' %% (
        z, k.get('e', 'true'), k.get('p', 'false'), k.get('i', ''), k.get('t', ''), 'android.widget.EditText' if 'f' in k else '', str(k.get('f') == lit('focus')).lower())
    champ = lit('nom').replace('&', '&amp;').replace('"', '&quot;')
    vue = {'un': n('[0,100][1080,200]', t='Total 5\u00a0000') + n('[40,300][1040,400]', i='app:id/nom', t=champ, f='nom') + n('[40,500][1040,600]', i='secret', p='true', t=lit('mdp', 'MotSecret'), f='mdp')
           + n('[100,2000][300,2100]', i='valider', t='Valider') + n('[100,700][300,800]', i='gris', t='Bientôt', e='false')}.get(page, n('[0,0][1080,100]', t='Enregistré'))
    print('<?xml version="1.0"?><hierarchy>' + vue + '</hierarchy>')
elif c.startswith('dumpsys input_method'): print('mInputShown=' + lit('clavier', 'false'))
elif c.startswith('dumpsys window'): print('touchable region=SkRegion((0,1500,1080,2400))')
elif c.startswith('dumpsys connectivity'): print('Active default network: ' + ('none' if lit('avion') else '101'))
elif c.startswith('wm size'): print('Physical size: 1080x2400')
elif 'airplane-mode' in c: (d / 'avion').write_text('oui' if 'airplane-mode enable' in c else '')
elif c == 'input keyevent 4': (d / 'clavier').write_text('false')
elif c.startswith('input keycombination'): (d / lit('focus')).write_text(lit(lit('focus'))[:-1], encoding='utf-8')  # comme en vrai, parfois : la sélection rate
elif c.startswith('input keyevent 123'): (d / lit('focus')).write_text(lit(lit('focus'))[:-c.count('67')], encoding='utf-8')
elif c.startswith('input tap'):
    x, y = map(int, c.split()[2:4])
    if (x, y) == (200, 2050) and lit('clavier', 'false') == 'false': (d / 'page').write_text('deux')
    if 300 < y < 600 and not lit('fige'): (d / 'focus').write_text('nom' if y < 400 else 'mdp')
elif c.startswith('input text'):
    t = shlex.split(c)[2].replace('%%s', ' '); (d / lit('focus')).write_text(lit(lit('focus')) + ('*' * len(t) if lit('focus') == 'mdp' else t), encoding='utf-8')
'''


def ecran_android(g):
    if os.name == 'nt': g.lignes.append('  absent  écran Android : faux appareil prévu pour macOS et Linux'); return
    adb = g.d / 'adb'; adb.write_text(FAUX_ADB % sys.executable, encoding='utf-8'); adb.chmod(0o755)
    env = {k: v for k, v in os.environ.items() if k != 'ANDROID_SERIAL'} | {'ADB': str(adb), 'SECRET_ESSAI': 'xyz-789'}
    e = lambda *a: g.lance('ecran.py', *a, env=env)
    code, sortie = e('voir'); g.verifie('écran : lecture, mot de passe caché, émulateur préféré au téléphone', code == 0 and '#secret (caché)' in sortie and 'MotSecret' not in sortie and 'Total 5 000' in sortie, sortie)
    (g.d / 'nom').write_text('ancien'); valeur = "l'epi 100%sel"; lu = lambda n: (g.d / n).read_text()
    code, sortie = e('ecrire', '#nom', valeur); g.verifie('écran : écriture exacte, ancien texte effacé même si la sélection rate', code == 0 and lu('nom') == valeur, sortie + lu('nom'))
    (g.d / 'mdp').write_text('**'); code, sortie = e('ecrire', '#secret', '--variable', 'SECRET_ESSAI'); g.verifie('écran : secret écrit, compté, jamais montré', code == 0 and 'xyz' not in sortie and lu('mdp') == '*' * 7, sortie)
    (g.d / 'fige').write_text('oui'); code, sortie = e('ecrire', '#nom', 'x'); g.verifie('écran : frappe refusée quand le focus reste ailleurs', code == 1 and 'focus' in sortie and lu('mdp') == '*' * 7, sortie)
    code, sortie = e('attendre', 'Absent partout', '--delai', '.1'); g.verifie('écran : échec expliqué, capture faite', code == 1 and 'Total 5 000' in sortie and 'MotSecret' not in sortie and list(g.d.glob('echec-*.png')), sortie)
    code, sortie = e('toucher', '#gris', '--delai', '.1'); g.verifie('écran : bouton grisé refusé', code == 1 and 'grisé' in sortie, sortie)
    (g.d / 'clavier').write_text('true'); code, sortie = e('toucher', '#valider'); g.verifie('écran : clavier fermé avant de toucher dessous', code == 0 and e('attendre', '=Enregistré', '--delai', '.1')[0] == 0, sortie)
    code, sortie = e('reseau', 'non'); g.verifie('écran : réseau coupé et vérifié', code == 0 and (g.d / 'avion').read_text() == 'oui', sortie)
    code, sortie = e('--appareil', 'VRAI123', 'app', 'com.x', 'effacer'); g.verifie('écran : données d\'un vrai téléphone protégées', code == 1 and 'vrai téléphone' in sortie and 'pm clear' not in (g.d / 'appels').read_text(), sortie)


def projet_ios(g):
    commun = ['--nom', 'Mon épicerie', '--identifiant', 'com.exemple.epicerie']
    code, sortie = g.lance('iphone.py', 'projet', '--dossier', 'a/iosApp', *commun, '--module', 'shared'); d = g.d / 'a/iosApp'
    textes = {p.name: p.read_text(encoding='utf-8') for p in d.rglob('*') if p.is_file()}; pbx = textes.get('project.pbxproj', '')
    g.verifie('iOS : projet Kotlin complet', code == 0 and not any('{{' in t for t in textes.values()) and ':shared:embedAndSign' in pbx and 'import Shared' in textes['Application.swift'] and 'Monepicerie.app' in pbx, sortie)
    code, sortie = g.lance('iphone.py', 'projet', '--dossier', 'a/iosApp', *commun); g.verifie('iOS : projet existant jamais écrasé', code == 1 and 'déjà' in sortie, sortie)
    g.lance('iphone.py', 'projet', '--dossier', 'b/iosApp', *commun); g.verifie('iOS : projet SwiftUI seul', 'gradlew' not in (g.d / 'b/iosApp/iosApp.xcodeproj/project.pbxproj').read_text(encoding='utf-8'))
    if not shutil.which('xcodebuild') or subprocess.run(['xcodebuild', '-version'], capture_output=True).returncode: g.lignes.append('  absent  iOS : Xcode, projet non ouvert'); return
    for x in 'ab':
        code, sortie = g.lance('', 'xcodebuild', '-list', '-project', str(g.d / x / 'iosApp/iosApp.xcodeproj'), commande_brute=True); g.verifie(f'iOS : projet {x} lu par Xcode', code == 0 and 'Parcours' in sortie, sortie)


def planches(g):
    code, sortie = g.lance('contraste.py', '#000/#FFF', '#767676/#FFFFFF'); g.verifie('contraste : valeurs connues', code == 0 and '21.00' in sortie and '4.54  texte' in sortie, sortie)
    code, sortie = g.lance('contraste.py', '#C9C4BC/#FFFFFF'); g.verifie('contraste : paire illisible signalée', code == 1 and 'INSUFFISANT' in sortie, sortie)
    try: import PIL.Image as pil
    except ImportError: pil = None
    ffmpeg = shutil.which('ffmpeg') and shutil.which('ffprobe')
    if not pil and not ffmpeg: g.lignes.append('  absent  planche : ni Pillow ni ffmpeg sur cette machine'); return
    for i in (1, 2): png(g.d / f'{i}.png', 90, 160, (10, 20, 60, 50))
    code, sortie = g.lance('planche.py', 's.png', '1.png', '2.png', '--largeur', 90, '--masque', '1:5,15,65,55', '--masque', '2:5,15,65,55', '--legendes', 'Un|Deux')
    g.verifie('planche : assemblée', code == 0 and (g.d / 's.png').stat().st_size > 200, sortie)
    if ffmpeg:
        dim = lambda f: struct.unpack('>II', (g.d / f).read_bytes()[16:24])
        g.lance('planche.py', 'n.png', '1.png', '2.png', '--largeur', 90, '--ffmpeg'); code, sortie = g.lance('planche.py', 'l.png', '1.png', '2.png', '--largeur', 90, '--ffmpeg', '--titre', 'Été', '--legendes', 'Un|Deux')
        g.verifie('planche : titre et légendes sans Pillow', code == 0 and dim('l.png')[1] > dim('n.png')[1] + 60, sortie)
    if pil:
        rouges = sum(1 for r, v, b in pil.open(g.d / 's.png').convert('RGB').getdata() if r > 200 and v < 90 and b < 90)
        g.verifie('planche : zones bien couvertes', rouges == 0, f'{rouges} points rouges')


def reseau(g):
    class H(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def do_GET(self):
            c = b'x' * (30000 if 'gros' in self.path else 20)
            self.send_response(200); self.send_header('Content-Length', str(len(c))); self.end_headers(); self.wfile.write(c)

        def do_POST(self):
            self.rfile.read(int(self.headers.get('Content-Length') or 0)); self.close_connection = True; self.connection.shutdown(socket.SHUT_RDWR)

        def log_message(self, *a): pass
    s, cible = serveur(H); ecoute, panne = port_libre(), port_libre()
    base = [sys.executable, '-B', str(ICI / 'reseau.py')]
    procs = [subprocess.Popen(base + ['lancer', '--ecoute', str(ecoute), '--cible', str(cible), '--etat', 'e', '--journal', 'j', '--pannes', str(panne)], cwd=g.d, stdout=subprocess.DEVNULL),
             subprocess.Popen(base + ['pannes', '--port', str(panne), '--etat', 'e', '--lenteur', '.3'], cwd=g.d, stdout=subprocess.DEVNULL)]

    def appel(m='GET', chemin='/a', corps=None):
        c = http.client.HTTPConnection('127.0.0.1', ecoute, timeout=6); t = time.time()
        try: c.request(m, chemin, corps); r = c.getresponse(); r.read(); return r.status, time.time() - t
        except (OSError, http.client.HTTPException) as e: return type(e).__name__, time.time() - t
        finally: c.close()

    def ouvert(port):
        with socket.socket() as x: return x.connect_ex(('127.0.0.1', port)) == 0

    def mode(*a): g.lance('reseau.py', 'mode', *a, '--etat', 'e'); time.sleep(.15)
    try:
        g.verifie('réseau : lancement', attends(lambda: ouvert(ecoute) and ouvert(panne)))
        v = appel(); g.verifie('réseau : direct', v[0] == 200 and v[1] < 1, v)
        mode('3g', '--base'); v = appel(chemin='/gros'); g.verifie('réseau : 3G ralentie', v[0] == 200 and v[1] > .9, v)
        mode('coupe'); v = appel(); g.verifie('réseau : coupure', not isinstance(v[0], int), v)
        mode('ok'); v = appel(); g.verifie('réseau : retour à la 3G de fond', v[0] == 200 and v[1] > .4, v)
        mode('ok', '--base')
        for p, attendu in (('500', 500), ('503', 503), ('vide', 200), ('tronque', 'IncompleteRead')):
            mode('panne', '--type', p); v = appel(); g.verifie(f'réseau : panne {p}', v[0] == attendu, v)
        mode('ok'); v = appel('POST', '/recherche', b'{}'); g.verifie('réseau : coupure du serveur transmise aussitôt', not isinstance(v[0], int) and v[1] < 2, v)
        appel(chemin='/invitation/abcdefghijklmnopqrstuvwxyz?jeton=secret'); time.sleep(.2)
        journal = (g.d / 'j').read_text(encoding='utf-8'); g.verifie('réseau : journal masqué', 'secret' not in journal and 'abcdefghij' not in journal and '<long>' in journal)
        code, sortie = g.lance('reseau.py', 'bilan', '--journal', 'j'); g.verifie('réseau : bilan, requête sans réponse vue', code == 0 and 'sans réponse' in sortie and 'POST /recherche' in sortie, sortie)
    finally:
        for p in procs: p.terminate()
        for p in procs: p.wait(5)
        s.shutdown()


GROUPES = {'environnement': environnement, 'documents': documents, 'renvois': renvois, 'mutation': mutation, 'commits': commits, 'passes': registre,
           'surveillance': surveillance, 'paquets': paquets, 'planches': planches, 'reseau': reseau, 'android': ecran_android, 'ios': projet_ios}


def joue(nom, racine):
    d = racine / nom; d.mkdir(); g = Groupe(nom, d)
    try: GROUPES[nom](g)
    except Exception as e: g.verifie('groupe joué jusqu\'au bout', False, f'{type(e).__name__} : {e}')
    return g


def main():
    if {'-h', '--help'} & set(sys.argv): print(__doc__); return 0
    noms = sys.argv[1:] or list(GROUPES)
    inconnus = [n for n in noms if n not in GROUPES]
    if inconnus: print(f"Groupe inconnu : {', '.join(inconnus)}. Connus : {', '.join(GROUPES)}", file=sys.stderr); return 2
    if isinstance(sys.stdout, io.TextIOWrapper): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    print(f'Python {sys.version.split()[0]}, {sys.platform}'); debut = time.time()
    with tempfile.TemporaryDirectory(prefix='app-forge-') as t, ThreadPoolExecutor(4) as ensemble:
        groupes = list(ensemble.map(lambda n: joue(n, Path(os.path.realpath(t))), noms))
    for g in groupes: print(f'{g.nom}\n' + '\n'.join(g.lignes))
    lignes = [x for g in groupes for x in g.lignes]
    absents = sum(x.startswith('  absent') for x in lignes)
    n, mauvais = len(lignes) - absents, sum(x.startswith('  ÉCHEC') for x in lignes)
    print(f'\nBilan en {time.time() - debut:.0f} s. Réussites : {n - mauvais}/{n}. '
          f'Échecs : {mauvais}. Vérifications indisponibles : {absents}.')
    return 1 if mauvais else 0


if __name__ == '__main__':
    sys.exit(main())
