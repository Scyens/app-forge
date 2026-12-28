#!/usr/bin/env python3
"""Prouver qu'un essai voit : casser une règle, lancer l'essai, restaurer le fichier dans tous les cas.

  mutation.py --fichier src/Payout.php --ancien 'if ($amount > $balance)' --nouveau 'if (false)' \\
              [--attendu 'Failed asserting'] [--deja-vert] [--delai 600] -- vendor/bin/pest --filter PayoutTest

« --ancien » doit se trouver une seule fois dans le fichier. Sans « --deja-vert », l'essai est d'abord lancé sur le code
intact : un essai déjà rouge ne prouve rien, et sa durée fixe le délai de l'essai suivant (dix fois plus, 30 s au moins).
Un essai qui échoue peut ne pas rendre la main (serveur resté ouvert) : avec Node, ajouter --test-force-exit.
Le verdict est la dernière ligne. Code de sortie : 0 l'essai a vu la mutation ; 1 il ne l'a pas vue ; 3 résultat à
examiner (compilation, texte attendu absent, délai) ; 2 mauvais usage."""
import argparse
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

COMPILATION = re.compile(r'compilation (?:error|failed)|SyntaxError|Parse error|syntax error|Unresolved reference|cannot find symbol'
                         r'|error TS\d+|\be: file:|error: expected|undefined: ', re.I)


def pose(fichier, contenu):
    """Remplace le fichier d'un seul coup, en gardant ses droits."""
    provisoire = fichier.with_name(fichier.name + '.n')
    provisoire.write_bytes(contenu)
    shutil.copymode(fichier, provisoire)
    os.replace(provisoire, fichier)


def lance(commande, delai):
    # Son propre groupe : au-delà du délai, l'essai s'arrête avec tout ce qu'il a lancé. Un fichier plutôt qu'un tube :
    # un enfant oublié garderait le tube ouvert et bloquerait la lecture.
    with tempfile.TemporaryFile() as f:
        p = subprocess.Popen(commande, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
        try: code = p.wait(delai)
        except BaseException as e:
            try: os.killpg(p.pid, signal.SIGKILL)
            except (AttributeError, OSError): p.kill()
            p.wait()
            if not isinstance(e, subprocess.TimeoutExpired): raise
            code = None
        f.seek(0); return code, f.read().decode('utf-8', 'replace')


def fin(texte, n=12):
    return '\n'.join('    ' + x[:200] for x in [x for x in texte.splitlines() if x.strip()][-n:])


def main():
    if '--' not in sys.argv:
        if {'-h', '--help'} & set(sys.argv): print(__doc__); return 0
        print("Donner la commande d'essai après « -- ». Voir --help.", file=sys.stderr); return 2
    coupe = sys.argv.index('--')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--fichier', required=True); p.add_argument('--ancien', required=True); p.add_argument('--nouveau', required=True)
    p.add_argument('--attendu', help="motif que la sortie doit contenir quand l'essai échoue")
    p.add_argument('--deja-vert', action='store_true'); p.add_argument('--delai', type=float, default=600, help='secondes, au plus')
    a, commande = p.parse_args(sys.argv[1:coupe]), sys.argv[coupe + 1:]
    fichier = Path(a.fichier).resolve()
    if not commande or not fichier.is_file(): p.error('commande vide ou fichier introuvable')
    origine = fichier.read_bytes()
    n = origine.count(a.ancien.encode())
    if n != 1: p.error(f'« --ancien » trouvé {n} fois, il doit l\'être une seule')
    if not a.deja_vert:
        depart = time.time(); code, sortie = lance(commande, a.delai)
        if code != 0:
            print(fin(sortie) + "\nÀ EXAMINER : l'essai échoue déjà sur le code intact, rien à prouver."); return 3
        a.delai = min(a.delai, max(30, 10 * (time.time() - depart)))
    # Fermer la sauvegarde avant de la supprimer, y compris sous Windows.
    with tempfile.NamedTemporaryFile(prefix='mutation-', suffix='-' + fichier.name, delete=False) as copie:
        copie.write(origine)
        secours = Path(copie.name)

    def interrompu(*_): raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrompu)
    try:
        pose(fichier, origine.replace(a.ancien.encode(), a.nouveau.encode()))
        code, sortie = lance(commande, a.delai)
    except KeyboardInterrupt:
        print('Interrompu, fichier restauré.', file=sys.stderr); return 3
    finally:
        pose(fichier, origine)
        if fichier.read_bytes() == origine: secours.unlink()
        else: print(f'ATTENTION, fichier non restauré. Copie : {secours}', file=sys.stderr)
    if code == 0:
        print("NON VUE : l'essai passe avec la règle cassée. Seconde protection, essai qui regarde ailleurs, ou règle inutile ?"); return 1
    if code is None:
        print(fin(sortie) + f'\nÀ EXAMINER : délai de {a.delai:.0f} s dépassé avec la règle cassée, essai arrêté.'); return 3
    if a.attendu and not re.search(a.attendu, sortie):
        print(fin(sortie) + f'\nÀ EXAMINER : échec, mais sans « {a.attendu} ».'); return 3
    if not a.attendu and COMPILATION.search(sortie):
        print(fin(sortie) + '\nÀ EXAMINER : cela ressemble à une erreur de compilation, pas à un essai qui a vu la règle.'); return 3
    print(fin(sortie, 4) + "\nVUE : l'essai échoue quand la règle est cassée, le fichier est restauré."); return 0


if __name__ == '__main__':
    sys.exit(main())
