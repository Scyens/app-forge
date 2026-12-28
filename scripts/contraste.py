#!/usr/bin/env python3
"""Contraste de couleurs, selon les WCAG : 4,5 pour un texte, 3 pour un grand texte, une icône ou le bord d'un champ.

  contraste.py '#1B1B1B/#FAFAF7' '#0B5D51/#FFFFFF' …        chaque paire « devant/fond »
  contraste.py --couleurs encre=#1B1B1B accent=#0B5D51 --fonds fond=#FAFAF7 carte=#FFFFFF      toutes les paires

Code de sortie : 1 si une paire n'atteint pas 3."""
import argparse
import re
import sys


def lumiere(couleur):
    h = couleur.lstrip('#'); h = ''.join(c * 2 for c in h) if len(h) == 3 else h
    if not re.fullmatch(r'[0-9A-Fa-f]{6}', h): sys.exit(f'Couleur attendue : #RRVVBB, sans transparence (reçu : {couleur})')
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    r, g, b = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * r + .7152 * g + .0722 * b


def rapport(a, b):
    x, y = sorted((lumiere(a), lumiere(b)), reverse=True)
    return (x + .05) / (y + .05)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('paires', nargs='*'); p.add_argument('--couleurs', nargs='+', default=[]); p.add_argument('--fonds', nargs='+', default=[])
    a = p.parse_args(); nomme = lambda x: x.split('=', 1) if '=' in x else (x, x)
    try: liste = [(x, *x.split('/')) for x in a.paires] + [(f'{n} sur {m}', c, f) for n, c in map(nomme, a.couleurs) for m, f in map(nomme, a.fonds)]
    except ValueError: p.error('paire attendue : #devant/#fond')
    if not liste or any(len(x) != 3 for x in liste): p.error('donner des paires #devant/#fond, ou --couleurs et --fonds')
    pire = 21
    for nom, devant, fond in liste:
        v = rapport(devant, fond); pire = min(pire, v)
        print(f"{v:5.2f}  {'texte' if v >= 4.5 else 'grand texte, icônes seulement' if v >= 3 else 'INSUFFISANT'}  {nom}")
    return 1 if pire < 3 else 0


if __name__ == '__main__':
    sys.exit(main())
