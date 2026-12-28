#!/usr/bin/env python3
"""Un réseau réglable entre l'app et le serveur local, un serveur en panne, et le relevé des temps de réponse.

  reseau.py lancer --ecoute 8001 --cible 8010 --etat etat.txt [--journal relais.txt] [--pannes 8002]
  reseau.py pannes --port 8002 --etat etat.txt
  reseau.py mode 3g --etat etat.txt [--base]
  reseau.py mode panne --type 503 --etat etat.txt
  reseau.py bilan --journal relais.txt [--budget 4]

Modes : ok (direct), 4g (80 ms, 1,5 Mo/s), 3g (400 ms, 60 Ko/s), edge (900 ms, 12 Ko/s), irregulier (20 ms à 1,6 s par
paquet), coupe (connexions rompues), muet (acceptées, sans réponse), panne (le serveur de « pannes » répond).
« --base » fixe le réseau de fond : pendant une passe en 3G, un essai peut passer à « coupe » puis revenir à « ok »,
c'est-à-dire à la 3G.
Types de panne : 500, 503, 429, 401, 403, 404, vide, tronque, html, lent, redirige. Un seul fichier d'état sert au relais et
aux pannes. « lancer » et « pannes » restent au premier plan : les lancer en arrière-plan.

Le journal garde méthode, chemin sans paramètres (segments longs masqués), code, durée et octets ; jamais d'en-tête ni de
corps. L'app vise le port d'écoute : « adb reverse tcp:8000 tcp:8001 » sur Android, localhost:8001 sur le simulateur."""
import argparse
import asyncio
import os
import random
import re
import socket
import statistics
import struct
import sys
import time
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DEBITS = {'ok': (0, None), '4g': (.08, 1_500_000), '3g': (.4, 60_000), 'edge': (.9, 12_000)}  # aller-retour, octets/s
MODES = [*DEBITS, 'irregulier', 'coupe', 'muet', 'panne']
METHODES = (b'GET ', b'POST ', b'PUT ', b'PATCH ', b'DELETE ', b'HEAD ', b'OPTIONS ')


def lu(fichier):
    try: return fichier.read_text(encoding='utf-8').strip()
    except OSError: return ''


def ecrit(fichier, texte):
    fichier.parent.mkdir(parents=True, exist_ok=True)
    provisoire = fichier.with_name(fichier.name + '.n')
    provisoire.write_text(texte + '\n', encoding='utf-8'); os.replace(provisoire, fichier)


class Relais:
    def __init__(self, a):
        self.hote, self.ecoute, self.etat = a.hote, a.ecoute, Path(a.etat)
        hote, _, port = a.cible.rpartition(':')
        self.cible, self.pannes = (hote or '127.0.0.1', int(port)), ('127.0.0.1', a.pannes)
        self.journal = open(a.journal, 'a', buffering=1, encoding='utf-8') if a.journal else None
        self.paires, self.libre_a, self.compteur = set(), 0.0, 0

    def mode(self):
        m = lu(self.etat).partition(':')[0]
        m = m if m and m != 'ok' else lu(self.etat.with_name(self.etat.name + '.base')) or 'ok'
        return m if m in MODES else 'ok'

    def note(self, cx, texte):
        if self.journal:
            t = time.time()
            self.journal.write(f"{time.strftime('%H:%M:%S', time.localtime(t))}.{int(t * 1000) % 1000:03d} c{cx} {texte}\n")

    def cloture(self, cx, s):
        """La réponse précédente de cette connexion est complète : ce que l'app a reçu, et en combien de temps."""
        if s.get('octets'): self.note(cx, f"= {s['octets']} octets {s['fin'] - s['debut']:.2f}s")

    async def pompe(self, lecteur, ecrivain, descente, cx, s):
        premier = True
        try:
            while True:
                bloc = await lecteur.read(16384)
                if not bloc: break
                maintenant = time.monotonic()
                if not descente and bloc.startswith(METHODES):
                    ligne = bloc.split(b'\r\n', 1)[0].decode('latin-1').split(' ')
                    self.cloture(cx, s)
                    repos = f" repos={maintenant - s['fin']:.1f}s" if s.get('fin') else ''
                    chemin = re.sub(r'[A-Za-z0-9_-]{16,}', '<long>', ligne[1].split('?', 1)[0]) if len(ligne) > 1 else ''
                    s.update(debut=maintenant, octets=0, repondu=False)
                    self.note(cx, f'> {ligne[0]} {chemin} [{self.mode()}]{repos}')
                elif descente and bloc.startswith(b'HTTP/') and not s.get('repondu'):
                    code = bloc.split(b'\r\n', 1)[0].decode('latin-1').split(' ')[1:2]
                    s['repondu'] = True
                    self.note(cx, f"< {code[0] if code else '?'} {maintenant - s.get('debut', maintenant):.2f}s")
                while self.mode() == 'muet': await asyncio.sleep(.1)
                m = self.mode()
                delai, debit = (random.uniform(.02, 1.6), None) if m == 'irregulier' else DEBITS.get(m, (0, None))
                if delai: await asyncio.sleep(delai if premier else delai / 2)  # l'ouverture de la connexion compte une fois
                premier = False
                if descente and debit:  # le débit se partage entre toutes les connexions
                    debut = max(self.libre_a, time.monotonic()); self.libre_a = debut + len(bloc) / debit
                    await asyncio.sleep(max(0, self.libre_a - time.monotonic()))
                ecrivain.write(bloc); await ecrivain.drain()
                if descente: s['octets'] = s.get('octets', 0) + len(bloc); s['fin'] = time.monotonic()
        except (ConnectionError, asyncio.CancelledError, OSError):
            pass
        finally:
            try: ecrivain.close()
            except Exception: pass

    @staticmethod
    def rompt(ecrivain):
        prise = ecrivain.get_extra_info('socket')
        if prise is not None:
            try: prise.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack('ii', 1, 0))
            except OSError: pass
        ecrivain.transport.abort()

    async def sert(self, r, w):
        m = self.mode()
        if m == 'coupe': return self.rompt(w)
        try: sr, sw = await asyncio.open_connection(*(self.pannes if m == 'panne' else self.cible))
        except OSError: return self.rompt(w)
        paire = (w, sw); self.paires.add(paire); self.compteur += 1
        cx, s = self.compteur, {}
        await asyncio.gather(self.pompe(r, sw, False, cx, s), self.pompe(sr, w, True, cx, s))
        self.paires.discard(paire); self.cloture(cx, s)
        if s: self.note(cx, 'x fin' if s.get('repondu') else 'x fin SANS REPONSE')

    async def veille(self):
        dernier = None
        while True:
            m = self.mode()
            if m != dernier:
                print(time.strftime('%H:%M:%S'), 'réseau :', m, flush=True)
                if m == 'coupe' or 'panne' in (m, dernier):
                    for w, sw in list(self.paires): self.rompt(w); sw.close()
                dernier = m
            await asyncio.sleep(.05)

    async def tourne(self):
        if not self.etat.exists(): ecrit(self.etat, 'ok')
        serveur = await asyncio.start_server(self.sert, self.hote, self.ecoute)
        print(f'relais {self.hote}:{self.ecoute} vers {self.cible[0]}:{self.cible[1]}', flush=True)
        async with serveur: await asyncio.gather(serveur.serve_forever(), self.veille())


HTML = b'<!DOCTYPE html><html><head><title>Server Error</title></head><body><h1>Server Error</h1></body></html>'
JSON = 'application/json'
PANNES = {
    '500': (500, 'text/html', HTML, {}), '503': (503, 'text/html', HTML, {'Retry-After': '30'}),
    '429': (429, JSON, b'{"message":"Too many requests"}', {'Retry-After': '10'}),
    '401': (401, JSON, b'{"message":"Unauthenticated"}', {}), '403': (403, JSON, b'{"message":"Forbidden"}', {}),
    '404': (404, JSON, b'{"message":"Not found"}', {}), 'vide': (200, JSON, b'', {}),
    'tronque': (200, JSON, b'{"data":[{"id":1,"na', {}), 'html': (200, 'text/html', HTML, {}),
    'lent': (200, JSON, b'{}', {}), 'redirige': (302, 'text/html', b'', {'Location': 'http://127.0.0.1:1/'}),
}


def pannes(a):
    etat = Path(a.etat)

    def choisie():
        mode, _, nom = lu(etat).partition(':')
        return nom if nom in PANNES else mode if mode in PANNES else '500'

    class Panne(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def repond(self):
            n = int(self.headers.get('Content-Length') or 0)
            if n: self.rfile.read(n)
            nom = choisie()
            code, genre, corps, plus = PANNES[nom]
            if nom == 'lent': time.sleep(a.lenteur)
            self.send_response(code); self.send_header('Content-Type', genre)
            self.send_header('Content-Length', str(len(corps) + (200 if nom == 'tronque' else 0)))
            for k, v in plus.items(): self.send_header(k, v)
            self.end_headers()
            if self.command != 'HEAD': self.wfile.write(corps)
            if nom == 'tronque': self.close_connection = True
            print(time.strftime('%H:%M:%S'), nom, self.command, re.sub(r'[A-Za-z0-9_-]{16,}', '<long>', self.path.split('?')[0]), flush=True)
        do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = do_HEAD = do_OPTIONS = repond

        def log_message(self, *args): pass

    print(f'pannes sur 127.0.0.1:{a.port}, type : {choisie()} (connus : {", ".join(PANNES)})', flush=True)
    ThreadingHTTPServer(('127.0.0.1', a.port), Panne).serve_forever()


def bilan(a):
    req = re.compile(r'^\S+ (c\d+) > (\S+) (\S*) \[(\S+)\](?: repos=([\d.]+)s)?$')
    rep = re.compile(r'^\S+ (c\d+) < (\S+) ([\d.]+)s$')
    fin = re.compile(r'^\S+ (c\d+) = (\d+) octets ([\d.]+)s$')
    mesures, en_cours, coupees = [], {}, []
    for ligne in Path(a.journal).read_text(encoding='utf-8', errors='replace').splitlines():
        m = req.match(ligne)
        if m: en_cours[m[1]] = {'m': m[2], 'p': m[3], 'mode': m[4], 'repos': float(m[5] or 0), 'code': None, 's': 0.0, 'o': 0}; continue
        m = rep.match(ligne)
        if m and m[1] in en_cours: en_cours[m[1]].update(code=m[2], s=float(m[3])); continue
        m = fin.match(ligne)
        if m and m[1] in en_cours: x = en_cours.pop(m[1]); x.update(o=int(m[2]), s=float(m[3])); mesures.append(x); continue
        m = re.match(r'^\S+ (c\d+) x fin SANS REPONSE$', ligne)
        if m and m[1] in en_cours: coupees.append(en_cours.pop(m[1]))
    if not mesures and not coupees: print('Aucune requête dans ce journal.'); return 1

    def quantile(v, q): return sorted(v)[min(len(v) - 1, int(q * len(v)))]
    print(f"{'Réseau':<11}{'Sens':<10}{'Nombre':>7}{'Médiane':>9}{'90 %':>8}{'99 %':>8}{'Max':>8}  Sous {a.budget:g} s")
    groupes = defaultdict(list)
    for x in mesures:
        if x['code'] and x['code'][0] != '5': groupes[(x['mode'], 'lecture' if x['m'] in ('GET', 'HEAD') else 'écriture')].append(x['s'])
    for (mode, sens), v in sorted(groupes.items()):
        print(f"{mode:<11}{sens:<10}{len(v):>7}{statistics.median(v):>8.2f}s{quantile(v, .9):>7.2f}s{quantile(v, .99):>7.2f}s{max(v):>7.2f}s  {100 * sum(t <= a.budget for t in v) / len(v):.1f} %")
    propre = lambda p: re.sub(r'/(?:\d+|<long>)(?=/|$)', '/…', p)
    lourdes = defaultdict(int)
    for x in mesures: lourdes[f"{x['m']} {propre(x['p'])}"] = max(lourdes[f"{x['m']} {propre(x['p'])}"], x['o'])
    print('\nRéponses les plus lourdes : ' + ' ; '.join(f'{k} {o / 1024:.0f} Ko' for k, o in sorted(lourdes.items(), key=lambda t: -t[1])[:5]))
    erreurs = [x for x in mesures if x['code'] and x['code'][0] in '45']
    if erreurs:
        comptes = defaultdict(int)
        for x in erreurs: comptes[f"{x['code']} {x['m']} {propre(x['p'])}"] += 1
        print('Refus et erreurs : ' + ' ; '.join(f'{k} ×{n}' for k, n in sorted(comptes.items(), key=lambda t: -t[1])[:10]))
    if coupees:
        print(f'\n{len(coupees)} requête(s) parties et restées sans réponse :')
        for x in coupees[:12]: print(f"  {x['m']} {propre(x['p'])} [{x['mode']}], connexion au repos depuis {x['repos']:.1f} s")
        if sum(x['repos'] > 2 for x in coupees) >= max(1, len(coupees) // 2):
            print('  Repos long avant la coupure : le serveur fermait sans doute la connexion au même moment. Voir app.md §3.')
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sous = p.add_subparsers(dest='action', required=True)
    q = sous.add_parser('lancer', help='le relais')
    q.add_argument('--ecoute', type=int, required=True); q.add_argument('--cible', required=True, help='port, ou hôte:port')
    q.add_argument('--etat', required=True); q.add_argument('--journal'); q.add_argument('--pannes', type=int, default=8002)
    q.add_argument('--hote', default='127.0.0.1', help='0.0.0.0 pour un vrai téléphone du même réseau')
    q = sous.add_parser('mode', help='changer le réseau')
    q.add_argument('mode', choices=MODES); q.add_argument('--etat', required=True); q.add_argument('--base', action='store_true')
    q.add_argument('--type', choices=list(PANNES), help='avec « panne »')
    q = sous.add_parser('pannes', help='un serveur en panne')
    q.add_argument('--port', type=int, default=8002); q.add_argument('--etat', required=True); q.add_argument('--lenteur', type=float, default=20)
    q = sous.add_parser('bilan', help='temps de réponse et requêtes coupées')
    q.add_argument('--journal', required=True); q.add_argument('--budget', type=float, default=4)
    a = p.parse_args()
    if a.action == 'mode':
        cible = Path(a.etat)
        if a.type and a.mode != 'panne': p.error('--type va avec le mode « panne »')
        if a.mode == 'panne': a.mode = f"panne:{a.type or '500'}"
        if a.base:
            ecrit(cible.with_name(cible.name + '.base'), a.mode); ecrit(cible, 'ok')
        else:
            ecrit(cible, a.mode)
        print(f"réseau {'de fond ' if a.base else ''}: {a.mode}"); return
    if a.action == 'bilan': sys.exit(bilan(a))
    try:
        if a.action == 'pannes': pannes(a)
        else: asyncio.run(Relais(a).tourne())
    except KeyboardInterrupt:
        pass
    except OSError as e:
        print(f'Port indisponible : {e}', file=sys.stderr); sys.exit(2)


if __name__ == '__main__':
    main()
