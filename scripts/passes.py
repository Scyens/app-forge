#!/usr/bin/env python3
"""Registre des passes de bout en bout, et compte des passes consécutives sans défaut.

  passes.py ajoute --plateforme android --version 1a2b3c4 --reussis 10 --total 10 [--echec "r3 : outil, attente courte"]
  passes.py bilan [--plateformes android,ios] [--exige 3] [--version 1a2b3c4]

Règle : une passe est propre quand tout est réussi. Un échec rompt la série, même s'il vient de l'outil. Une nouvelle
version de l'app ou du serveur remet le compte à zéro : passer dans --version un repère qui change avec les deux, par
exemple « app-serveur » (1a2b3c4-9f8e7d6). Une plateforme demandée sans aucune passe compte zéro.
« --exige » suit par défaut la taille écrite dans le cahier : S 1, M 2, L 3. Registre : docs/chantier/passes.jsonl depuis le
dossier courant, ou --registre."""
import argparse
import datetime
import json
import re
import sys
from pathlib import Path


def lit(registre):
    if not registre.exists(): return []
    return [json.loads(x) for x in registre.read_text(encoding='utf-8').splitlines() if x.strip()]


def exigence(registre):
    cahier = registre.parent / 'CAHIER.md'
    m = re.search(r'Taille : ([SML])\b', cahier.read_text(encoding='utf-8')) if cahier.exists() else None
    return {'S': 1, 'M': 2, 'L': 3}[m.group(1)] if m else 3


def serie(passes, version):
    """Passes propres consécutives, en remontant depuis la dernière, tant que la version est la même."""
    n = 0
    for x in reversed(passes):
        if x['version'] != version or x['reussis'] != x['total']: break
        n += 1
    return n


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--registre', default='docs/chantier/passes.jsonl')
    sous = p.add_subparsers(dest='action', required=True)
    q = sous.add_parser('ajoute')
    q.add_argument('--plateforme', required=True); q.add_argument('--version', required=True)
    q.add_argument('--reussis', type=int, required=True); q.add_argument('--total', type=int, required=True)
    q.add_argument('--echec', action='append', default=[]); q.add_argument('--note', default='')
    q = sous.add_parser('bilan')
    q.add_argument('--exige', type=int); q.add_argument('--version'); q.add_argument('--plateformes', default='android,ios')
    a = p.parse_args()
    registre = Path(a.registre)
    passes = lit(registre)
    if a.action == 'ajoute':
        if not 0 <= a.reussis <= a.total or a.total == 0: p.error('nombres incohérents : une passe complète joue au moins un parcours')
        if a.reussis < a.total and not a.echec: p.error('passe avec échec : donner --echec "parcours : cause"')
        x = {'date': datetime.datetime.now().isoformat(timespec='minutes'), 'plateforme': a.plateforme.lower(), 'version': a.version,
             'reussis': a.reussis, 'total': a.total, 'echecs': a.echec, 'note': a.note}
        registre.parent.mkdir(parents=True, exist_ok=True)
        with registre.open('a', encoding='utf-8') as f: f.write(json.dumps(x, ensure_ascii=False) + '\n')
        memes = [y for y in passes + [x] if y['plateforme'] == x['plateforme']]
        print(f"{x['plateforme']} {x['version']} : {x['reussis']}/{x['total']} ; passes consécutives sans défaut : {serie(memes, x['version'])}")
        return 0
    if not passes: print('Aucune passe enregistrée.'); return 1
    version = a.version or passes[-1]['version']
    plateformes = [x.strip().lower() for x in a.plateformes.split(',') if x.strip()]
    if not plateformes: p.error('donner au moins une plateforme')
    a.exige, atteint = a.exige or exigence(registre), True
    print(f'Version : {version} ; exigé : {a.exige} passes consécutives sans défaut')
    for nom in plateformes:
        siennes = [x for x in passes if x['plateforme'] == nom]
        n = serie(siennes, version); atteint &= n >= a.exige
        historique = ' '.join(f"{x['reussis']}/{x['total']}" + ('' if x['version'] == version else '*') for x in siennes[-8:])
        print(f"  {nom:<9} {n} sur {a.exige}   dernières : {historique or 'aucune'}")
        for x in siennes[-3:]:
            for e in x['echecs']: print(f"            échec du {x['date'][:10]} : {e}")
    if any(x['version'] != version for x in passes[-16:]): print('  * autre version, ne compte pas')
    print('Convergence atteinte.' if atteint else 'Convergence non atteinte.')
    return 0 if atteint else 1


if __name__ == '__main__':
    sys.exit(main())
