#!/usr/bin/env python3
"""Suivre une mise en ligne, en lecture seule (requêtes GET seulement).

  surveille.py bascule --url https://hote/api/health --marqueur https://hote/version [--attendu 1a2b3c4] [--minutes 60]
  surveille.py stabilite --url https://hote/api/health [--url ...] [--minutes 10] [--pas 15] [--lent 3]

« bascule » attend que le marqueur réponde 200 (et contienne --attendu), et mesure la coupure de --url pendant ce temps.
Sans route de version, choisir un marqueur qui n'existe que dans la nouvelle version.
Code de sortie : 0 tout va bien ; 1 nouvelle version absente, réponse anormale ou trop lente."""
import argparse
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

AGENT = 'surveillance-mise-en-ligne/1.0'


def appel(url, delai=20):
    """(code, durée, début du corps). Code 0 : pas de réponse."""
    debut = time.time()
    if shutil.which('curl'):
        with tempfile.TemporaryDirectory() as dossier:
            corps = Path(dossier) / 'corps'
            r = subprocess.run(['curl', '-s', '-o', str(corps), '-w', '%{http_code} %{time_total}', '--max-time', str(delai), '-A', AGENT,
                                '-H', 'Accept: application/json, */*', '--proto', '=http,https', '--', url], capture_output=True, text=True)
            code, _, duree = (r.stdout or '0 0').partition(' ')
            texte = corps.read_bytes()[:20000].decode('utf-8', 'replace') if corps.exists() else ''
            return int(code or 0), float((duree or '0').replace(',', '.')), texte
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': AGENT}), timeout=delai) as r:
            return r.status, time.time() - debut, r.read(20000).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, time.time() - debut, ''
    except (urllib.error.URLError, OSError):
        return 0, time.time() - debut, ''


def heure(): return time.strftime('%H:%M:%S')


def bascule(a):
    debut, n, mauvais, premiere, derniere, avant = time.time(), 0, 0, None, None, None
    while time.time() - debut < a.minutes * 60:
        code, _, _ = appel(a.url[0]); n += 1
        if code != 200:
            mauvais += 1; premiere = premiere or heure(); derniere = heure()
        if code != avant: print(f'{heure()} {a.url[0]} : {code or "pas de réponse"}', flush=True); avant = code
        m, _, corps = appel(a.marqueur)
        if m == 200 and code == 200 and (not a.attendu or re.search(a.attendu, corps)):
            coupure = f'{mauvais} relevé(s) non 200 sur {n}, de {premiere} à {derniere}' if mauvais else f'aucune coupure vue sur {n} relevés'
            print(f'{heure()} nouvelle version servie, {int(time.time() - debut)} s après le début ; {coupure}'); return 0
        time.sleep(a.pas)
    print(f'{heure()} nouvelle version absente après {a.minutes:g} min ; {mauvais} relevé(s) non 200 sur {n}'); return 1


def stabilite(a):
    debut, releves, anormaux = time.time(), {u: [] for u in a.url}, 0
    while True:
        for u in a.url:
            code, duree, _ = appel(u); releves[u].append(duree)
            if code != 200: anormaux += 1; print(f'{heure()} {code or "pas de réponse"} {u}', flush=True)
        if time.time() - debut + a.pas > a.minutes * 60: break
        time.sleep(a.pas)
    lents = 0
    for u, v in releves.items():
        lents += sum(x > a.lent for x in v)
        print(f'{u} : {len(v)} relevés, médiane {statistics.median(v) * 1000:.0f} ms, maximum {max(v) * 1000:.0f} ms')
    print(f'{sum(map(len, releves.values()))} requêtes, {anormaux} non 200, {lents} au-delà de {a.lent:g} s')
    return 1 if anormaux or lents else 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sous = p.add_subparsers(dest='action', required=True)
    q = sous.add_parser('bascule'); q.set_defaults(f=bascule)
    q.add_argument('--url', action='append', required=True); q.add_argument('--marqueur', required=True); q.add_argument('--attendu')
    q.add_argument('--minutes', type=float, default=60); q.add_argument('--pas', type=float, default=3)
    q = sous.add_parser('stabilite'); q.set_defaults(f=stabilite)
    q.add_argument('--url', action='append', required=True); q.add_argument('--minutes', type=float, default=10)
    q.add_argument('--pas', type=float, default=15); q.add_argument('--lent', type=float, default=3)
    a = p.parse_args()
    for u in [*a.url, getattr(a, 'marqueur', None) or a.url[0]]:
        if not re.match(r'https?://', u): p.error(f'adresse invalide : {u}')
    try: sys.exit(a.f(a))
    except KeyboardInterrupt: print('arrêté'); sys.exit(1)


if __name__ == '__main__':
    main()
