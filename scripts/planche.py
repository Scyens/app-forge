#!/usr/bin/env python3
"""Assembler des captures en une planche légendée, zones sensibles couvertes.

  planche.py planche.png a.png b.png c.png [--legendes "Accueil|Panier|Paiement"] [--colonnes 4] [--largeur 360]
             [--masque "2:40,310,700,380"]... [--titre "Bloc paiement, Android"]

« --masque N:x0,y0,x1,y1 » couvre une zone de la Nᵉ image, en pixels de l'original. Le masque est peint avant la
réduction : rien de la zone ne reste dans la planche. Toujours regarder la planche avant de la remettre.
Emploie Pillow, dans ce Python ou dans un autre de la machine, sinon ffmpeg (légendes en lettres simples, sans accents)."""
import argparse
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unicodedata
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None
MARGE, FOND, GRIS, ENCRE = 24, '#F2F1EE', '#C9C4BC', '#33302B'
POLICES = ['/System/Library/Fonts/Supplemental/Arial.ttf', '/System/Library/Fonts/Helvetica.ttc', 'C:/Windows/Fonts/arial.ttf',
           '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf']

# Lettres de 5 points sur 8, de l'espace au tilde, pour légender sans Pillow ni police.
POINTS = bytes.fromhex('000000000000005F00000007000700147F147F14242A7F2A12231308646236495620500008070300001C2241000041221C002A1C7F1C2A08083E08080080703000'
                       '0808080808000060600020100804023E5149453E00427F400072494949462141494D331814127F1027454545393C4A49493141211109073649494936464949291E'
                       '0000140000004034000000081422411414141414004122140802015909063E415D594E7C1211127C7F494949363E414141227F4141413E7F494949417F09090901'
                       '3E414151737F0808087F00417F41002040413F017F081422417F404040407F021C027F7F0408107F3E4141413E7F090909063E4151215E7F091929462649494932'
                       '03017F01033F4040403F1F2040201F3F4038403F631408146303047804036159494D43007F4141410204081020004141417F040201020440404040400003070800'
                       '20545478407F284444383844444428384444287F385454541800087E090218A4A49C787F0804047800447D40002040403D007F1028440000417F40007C04780478'
                       '7C080404783844444438FC1824241818242418FC7C08040408485454542404043F44243C4040207C1C2040201C3C4030403C44281028444C9090907C4464544C44'
                       '0008364100000077000000413608000201020402')


def police(taille):
    for f in POLICES:
        if Path(f).exists(): return ImageFont.truetype(f, taille)
    try: return ImageFont.load_default(taille)
    except TypeError: return ImageFont.load_default()


def coupe(dessin, texte, fonte, largeur):
    lignes = ['']
    for mot in texte.split():
        essai = (lignes[-1] + ' ' + mot).strip()
        if dessin.textlength(essai, font=fonte) <= largeur or not lignes[-1]: lignes[-1] = essai
        else: lignes.append(mot)
    return lignes[:3]


def avec_pillow(a, masques, legendes):
    vignettes = []
    for i, f in enumerate(a.images, 1):
        im = Image.open(f).convert('RGB'); d = ImageDraw.Draw(im)
        for x0, y0, x1, y1 in masques.get(i, []): d.rectangle([x0, y0, x1, y1], fill=GRIS)
        vignettes.append(im.resize((a.largeur, max(1, round(im.height * a.largeur / im.width))), Image.LANCZOS))
    fonte, grande = police(max(15, a.largeur // 20)), police(max(20, a.largeur // 13))
    mesure = ImageDraw.Draw(Image.new('RGB', (1, 1)))
    textes = [coupe(mesure, legendes[i], fonte, a.largeur) if i < len(legendes) else [] for i in range(len(vignettes))]
    interligne = max(20, a.largeur // 15)
    colonnes, haut = min(a.colonnes, len(vignettes)), MARGE + (interligne * 2 if a.titre else 0)
    rangs = [range(k, min(k + colonnes, len(vignettes))) for k in range(0, len(vignettes), colonnes)]
    hauteurs = [max(vignettes[i].height + interligne * len(textes[i]) for i in r) + MARGE + 10 for r in rangs]
    planche = Image.new('RGB', (MARGE + colonnes * (a.largeur + MARGE), haut + sum(hauteurs)), FOND)
    d = ImageDraw.Draw(planche)
    if a.titre: d.text((MARGE, MARGE // 2), a.titre, fill=ENCRE, font=grande)
    y = haut
    for r, h in zip(rangs, hauteurs):
        for c, i in enumerate(r):
            x = MARGE + c * (a.largeur + MARGE); planche.paste(vignettes[i], (x, y))
            for k, ligne in enumerate(textes[i]): d.text((x, y + vignettes[i].height + 6 + k * interligne), ligne, fill=ENCRE, font=fonte)
        y += h
    planche.save(a.sortie)


def autre_python():
    """Un autre Python de cette machine qui a Pillow, ou None."""
    for nom in ['python3', '/usr/bin/python3', 'python'] + [f'python3.{v}' for v in range(16, 8, -1)]:
        chemin = shutil.which(nom)
        if chemin and subprocess.run([chemin, '-c', 'import PIL.Image'], capture_output=True, stdin=subprocess.DEVNULL).returncode == 0: return chemin


def bandeau(texte, largeur, echelle, lignes):
    """Une bande de texte, au format PPM, dessinée point par point."""
    texte = texte.translate({0x2019: "'", 0xab: '"', 0xbb: '"', 0x2013: '-', 0x2014: '-', 0x153: 'oe'})
    texte = ''.join(c for c in unicodedata.normalize('NFKD', texte) if ' ' <= c <= '~')
    encre, fond = bytes.fromhex(ENCRE[1:]), bytes.fromhex(FOND[1:]); place, image = largeur // (6 * echelle), b''
    for ligne in (textwrap.wrap(texte, place) + [''] * lignes)[:lignes]:
        for y in range(9):
            rang = b''.join((encre if x < 5 and y < 8 and POINTS[(ord(c) - 32) * 5 + x] >> y & 1 else fond) * echelle for c in ligne for x in range(6))
            image += (rang + fond * (largeur - len(rang) // 3)) * echelle
    return b'P6 %d %d 255\n' % (largeur, 9 * echelle * lignes) + image


def avec_ffmpeg(a, masques, legendes):
    tailles = []
    for f in a.images:
        r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', f], capture_output=True, text=True)
        tailles.append(tuple(int(x) for x in r.stdout.strip().split(',')[:2]))
    n, l = len(tailles), a.largeur // 2 * 2
    h = max(round(b * l / c) for c, b in tailles) // 2 * 2
    colonnes, filtres = min(a.colonnes, n), []
    dossier = tempfile.TemporaryDirectory(prefix='planche-'); bandes = []

    def bande(texte, largeur, echelle, lignes):
        f = Path(dossier.name) / f'{len(bandes)}.ppm'; f.write_bytes(bandeau(texte, largeur, echelle, lignes)); bandes.append(str(f)); return n + len(bandes) - 1
    for i in range(n):
        boites = ''.join(f'drawbox=x={x0}:y={y0}:w={x1 - x0}:h={y1 - y0}:color=0xC9C4BC:t=fill,' for x0, y0, x1, y1 in masques.get(i + 1, []))
        filtres.append(f'[{i}:v]format=rgb24,{boites}scale={l}:{h}:force_original_aspect_ratio=decrease,pad={l}:{h}:0:0:0xF2F1EE,setsar=1[v{i}]')
        if legendes: filtres[-1] = filtres[-1][:-len(f'[v{i}]')] + f'[i{i}];[{bande(legendes[i] if i < len(legendes) else "", l, 2, 3)}:v]format=rgb24,pad={l}:ih+6:0:6:0xF2F1EE,setsar=1[t{i}];[i{i}][t{i}]vstack[v{i}]'
        filtres[-1] = filtres[-1][:-len(f'[v{i}]')] + f',pad=iw+{MARGE}:ih+{MARGE}:{MARGE // 2}:{MARGE // 2}:0xF2F1EE[v{i}]'
    pas = h + MARGE + (60 if legendes else 0)
    if n > 1:
        places = '|'.join(f'{(i % colonnes) * (l + MARGE)}_{(i // colonnes) * pas}' for i in range(n))
        filtres.append(''.join(f'[v{i}]' for i in range(n)) + f'xstack=inputs={n}:layout={places}:fill=0xF2F1EE[s]')
    fin = '[s]' if n > 1 else '[v0]'
    if a.titre:
        total = colonnes * (l + MARGE)
        filtres.append(f'[{bande(a.titre, total - MARGE, 3, 1)}:v]format=rgb24,pad={total}:ih+{MARGE}:{MARGE // 2}:{MARGE // 2}:0xF2F1EE,setsar=1[t];[t]{fin}vstack[p]'); fin = '[p]'
    cmd = ['ffmpeg', '-v', 'error', '-y'] + [x for f in [*a.images, *bandes] for x in ('-i', f)] + ['-filter_complex', ';'.join(filtres), '-map', fin, '-frames:v', '1', a.sortie]
    r = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    dossier.cleanup()
    if r.returncode: sys.exit('ffmpeg : ' + r.stderr.strip()[-600:])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('sortie'); p.add_argument('images', nargs='+'); p.add_argument('--legendes', default='')
    p.add_argument('--colonnes', type=int, default=4); p.add_argument('--largeur', type=int, default=360)
    p.add_argument('--masque', action='append', default=[]); p.add_argument('--titre', default='')
    p.add_argument('--ffmpeg', action='store_true', help='forcer ffmpeg')
    a = p.parse_args()
    for f in a.images:
        if not Path(f).is_file(): p.error(f'image introuvable : {f}')
    masques = {}
    for m in a.masque:
        x = re.fullmatch(r'(\d+):(\d+),(\d+),(\d+),(\d+)', m.replace(' ', ''))
        if not x or not 1 <= int(x[1]) <= len(a.images) or int(x[4]) <= int(x[2]) or int(x[5]) <= int(x[3]): p.error(f'masque invalide : {m} (attendu N:x0,y0,x1,y1)')
        masques.setdefault(int(x[1]), []).append(tuple(int(v) for v in x.groups()[1:]))
    legendes = [x.strip() for x in a.legendes.split('|')] if a.legendes else []
    if len(legendes) > len(a.images): p.error('plus de légendes que d\'images')
    if not Image and not a.ffmpeg and not os.environ.get('PLANCHE_RELAIS'):
        autre = autre_python()
        if autre: return subprocess.run([autre, __file__, *sys.argv[1:]], env={**os.environ, 'PLANCHE_RELAIS': '1'}).returncode
    if Image and not a.ffmpeg: avec_pillow(a, masques, legendes)
    elif shutil.which('ffmpeg') and shutil.which('ffprobe'): avec_ffmpeg(a, masques, legendes)
    else: sys.exit('Ni Pillow ni ffmpeg. Avec accord : python3 -m pip install --user pillow')
    print(f'{a.sortie} : {len(a.images)} image(s), {math.ceil(len(a.images) / a.colonnes)} rangée(s), {sum(map(len, masques.values()))} zone(s) masquée(s). La regarder avant de la remettre.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
