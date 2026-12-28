#!/usr/bin/env python3
"""Contrôler un paquet avant de l'envoyer : APK, AAB ou IPA.

  paquet.py app-release.aab --identifiant com.exemple.app --exige api.exemple.com \\
            --interdit recette.exemple.com --interdit ancien-nom [--empreinte AB:CD:…] [--precedent ancienne.aab] [--hotes]

Cherche dans chaque fichier du paquet, en UTF-8 et en UTF-16. Contrôle l'identifiant, la version, le mode débogable, la
signature, les adresses locales, les secrets (règle et fichier seulement, jamais la valeur) et la taille.
Un paquet de débogage contient toujours des adresses locales : contrôler la version de production.
Code de sortie : 0 rien à signaler ; 1 au moins un problème ; 2 fichier illisible."""
import argparse
import os
import plistlib
import re
import shutil
import struct
import subprocess
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

SECRETS = [
    ('clé privée', re.compile(rb'-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----\s*[A-Za-z0-9+/=]{20}')),
    ('clé AWS', re.compile(rb'\bA(?:KIA|SIA)[0-9A-Z]{16}\b')),
    ('clé Stripe secrète', re.compile(rb'\b[sr]k_live_[0-9A-Za-z]{16,}')),
    ('jeton GitHub', re.compile(rb'\bgh[pousr]_[0-9A-Za-z]{36,}')),
    ('clé de modèle IA', re.compile(rb'\bsk-(?:ant-|proj-)[0-9A-Za-z_-]{24,}')),
    ('compte de service', re.compile(rb'"type"\s*:\s*"service_account"')),
]
LOCAUX = ['10.0.2.2', '192.168.']
HOTE = re.compile(rb'https?://([A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?\.[A-Za-z]{2,}|localhost)(?=[^A-Za-z0-9.-]|$)')


def varint(b, i):
    v = d = 0
    while True:
        x = b[i]; i += 1; v |= (x & 127) << d; d += 7
        if x < 128: return v, i


def champs(b):
    """Les champs d'un message protobuf : (numéro, valeur)."""
    i = 0
    while i < len(b):
        cle, i = varint(b, i); genre = cle & 7
        if genre == 0: v, i = varint(b, i)
        elif genre == 2: n, i = varint(b, i); v = b[i:i + n]; i += n
        elif genre == 1: v = b[i:i + 8]; i += 8
        elif genre == 5: v = b[i:i + 4]; i += 4
        else: raise ValueError('protobuf')
        yield cle >> 3, v


def manifeste_aab(b):
    """{élément: {attribut: valeur}} des éléments manifest et application d'un AAB (XmlNode d'aapt2)."""
    sortie = {}

    def noeud(m):
        for n, v in champs(m):
            if n != 1: continue
            nom, attributs, enfants = '', {}, []
            for k, w in champs(v):
                if k == 3: nom = w.decode()
                elif k == 4:
                    a = {q: x for q, x in champs(w) if q in (2, 3)}
                    attributs[a.get(2, b'').decode()] = a.get(3, b'').decode('utf-8', 'replace')
                elif k == 5: enfants.append(w)
            if nom in ('manifest', 'application', 'uses-sdk') and nom not in sortie: sortie[nom] = attributs
            for e in enfants: noeud(e)
    noeud(b); return sortie


def manifeste_apk(b):
    """Le même relevé depuis le XML binaire d'un APK."""
    sortie, chaines, i = {}, [], 8
    while i + 8 <= len(b):
        genre, entete, taille = struct.unpack_from('<HHI', b, i)
        if genre == 0x0001:
            n, _, drapeaux, debut = struct.unpack_from('<IIII', b, i + 8)
            for o in struct.unpack_from(f'<{n}I', b, i + entete):
                j = i + debut + o
                if drapeaux & 0x100:
                    j += 2 if b[j] & 128 else 1
                    longueur = b[j]; j += 1
                    if longueur & 128: longueur = (longueur & 127) << 8 | b[j]; j += 1
                    chaines.append(b[j:j + longueur].decode('utf-8', 'replace'))
                else:
                    longueur = struct.unpack_from('<H', b, j)[0]; j += 2
                    if longueur & 0x8000: longueur = (longueur & 0x7fff) << 16 | struct.unpack_from('<H', b, j)[0]; j += 2
                    chaines.append(b[j:j + 2 * longueur].decode('utf-16-le', 'replace'))
        elif genre == 0x0102:
            nom = chaines[struct.unpack_from('<I', b, i + 20)[0]]
            depart, pas, combien = struct.unpack_from('<HHH', b, i + 24)
            attributs = {}
            for k in range(combien):
                j = i + 16 + depart + k * pas
                _, cle, brut, _, _, sorte, valeur = struct.unpack_from('<IIIHBBI', b, j)
                attributs[chaines[cle]] = (chaines[brut] if brut != 0xffffffff else chaines[valeur] if sorte == 3
                                           else ('true' if valeur else 'false') if sorte == 0x12 else str(valeur))
            if nom in ('manifest', 'application', 'uses-sdk') and nom not in sortie: sortie[nom] = attributs
        i += max(taille, 8)
    return sortie


def identite(z, noms, chemin):
    """(identifiant, version, numéro interne, débogable)"""
    if chemin.suffix == '.ipa':
        nom = next((n for n in noms if re.fullmatch(r'Payload/[^/]+\.app/Info\.plist', n)), None)
        p = plistlib.loads(z.read(nom)) if nom else {}
        return p.get('CFBundleIdentifier'), p.get('CFBundleShortVersionString'), p.get('CFBundleVersion'), None
    lit, nom = (manifeste_aab, 'base/manifest/AndroidManifest.xml') if 'base/manifest/AndroidManifest.xml' in noms else (manifeste_apk, 'AndroidManifest.xml')
    try: m = lit(z.read(nom))
    except (KeyError, ValueError, IndexError, struct.error): return None, None, None, None
    racine = m.get('manifest', {})
    return (racine.get('package'), racine.get('versionName'), racine.get('versionCode'), m.get('application', {}).get('debuggable') == 'true')


def signature(chemin, noms):
    if chemin.suffix == '.ipa':
        return 'signé' if any('_CodeSignature/' in n for n in noms) else None
    jar = any(re.fullmatch(r'META-INF/[^/]+\.(RSA|DSA|EC)', n) for n in noms)
    bloc = chemin.suffix == '.apk' and b'APK Sig Block 42' in chemin.read_bytes()
    if not jar and not bloc: return None
    sortie = ' et '.join(x for x, oui in (('v1', jar), ('v2 ou plus', bloc)) if oui)
    # Le « keytool » du PATH de macOS est une coquille vide sans JDK installé : on essaie jusqu'à obtenir une réponse
    pistes = [shutil.which('keytool'), Path(os.environ.get('JAVA_HOME') or '.') / 'bin/keytool',
              '/Applications/Android Studio.app/Contents/jbr/Contents/Home/bin/keytool', '/opt/android-studio/jbr/bin/keytool']
    for keytool in [str(x) for x in pistes if jar and x and Path(x).exists()]:
        r = subprocess.run([keytool, '-J-Duser.language=en', '-printcert', '-jarfile', str(chemin)], capture_output=True, text=True, errors='replace')
        proprio, empreinte = re.search(r'Owner\s*: (.+)', r.stdout), re.search(r'SHA-?256\s*: ([0-9A-F:]{95})', r.stdout)
        if empreinte:
            sortie += (f' ; {proprio.group(1).strip()}' if proprio else '') + f'\n              SHA-256 {empreinte.group(1)}'
            break
    return sortie


def famille(nom):
    if nom.endswith('.dex'): return 'code (dex)'
    m = re.search(r'(?:^|/)lib/([^/]+)/', nom)
    if m: return f'bibliothèques {m.group(1)}'
    if re.search(r'(^|/)res/|resources\.(arsc|pb)$', nom): return 'ressources'
    if re.search(r'(^|/)assets/', nom): return 'assets'
    if '/Frameworks/' in nom: return 'frameworks'
    if 'BUNDLE-METADATA' in nom: return 'métadonnées, non livrées au téléphone'
    return 'autres'


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('paquet'); p.add_argument('--identifiant'); p.add_argument('--interdit', action='append', default=[])
    p.add_argument('--exige', action='append', default=[]); p.add_argument('--precedent'); p.add_argument('--hotes', action='store_true')
    p.add_argument('--empreinte', help="SHA-256 du certificat attendu, celui de la clé d'envoi")
    a = p.parse_args()
    chemin = Path(a.paquet)
    try: z = zipfile.ZipFile(chemin); noms = z.namelist()
    except (OSError, zipfile.BadZipFile) as e: print(f'Illisible : {e}', file=sys.stderr); return 2
    problemes, trouves, exiges, hotes, familles = [], defaultdict(list), set(), defaultdict(int), defaultdict(int)
    cherches = {t: (t.encode(), t.encode('utf-16-le'), t.encode('utf-16-be')) for t in [*a.interdit, *a.exige, *LOCAUX]}
    for info in z.infolist():
        familles[famille(info.filename)] += info.compress_size
        if info.is_dir() or info.filename.startswith('BUNDLE-METADATA'): continue
        b = z.read(info)
        for t, formes in cherches.items():
            if any(f in b for f in formes) or t in info.filename: trouves[t].append(info.filename)
        for nom, motif in SECRETS:
            if motif.search(b): problemes.append(f'secret possible ({nom}) dans {info.filename}')
        for h in set(HOTE.findall(b)): hotes[h.decode()] += 1
    ident, version, numero, debogable = identite(z, noms, chemin)
    signe = signature(chemin, noms)
    taille = chemin.stat().st_size
    print(f'{chemin.name} : {taille / 1e6:.1f} Mo\n  identifiant {ident or "?"}\n  version     {version or "?"} ({numero or "?"})')
    print(f'  signature   {signe or "AUCUNE"}')
    print('  contenu     ' + ' ; '.join(f'{k} {v / 1e6:.1f} Mo' for k, v in sorted(familles.items(), key=lambda x: -x[1])[:7]))
    if a.identifiant and ident != a.identifiant: problemes.append(f'identifiant {ident}, attendu {a.identifiant}')
    if debogable: problemes.append('paquet débogable')
    if not signe: problemes.append('paquet non signé')
    if a.empreinte and a.empreinte.replace(':', '').upper() not in (signe or '').replace(':', ''): problemes.append('signature : pas le certificat attendu, ou empreinte illisible ici (keytool)')
    for t in a.interdit:
        if trouves[t]: problemes.append(f'« {t} » présent dans {len(trouves[t])} fichier(s) : ' + ', '.join(trouves[t][:4]))
    for t in a.exige:
        if not trouves[t]: problemes.append(f'« {t} » absent du paquet')
    locaux = [t for t in LOCAUX if trouves[t]] + (['localhost'] if 'localhost' in hotes else [])
    if locaux: print('  à regarder  adresses locales citées (' + ', '.join(locaux) + ') : normales dans une bibliothèque, pas comme adresse de l\'API')
    if a.hotes: print('  hôtes       ' + ', '.join(sorted(hotes)))
    if a.precedent:
        avant = Path(a.precedent).stat().st_size; ecart = 100 * (taille - avant) / avant
        print(f'  précédent   {avant / 1e6:.1f} Mo, soit {ecart:+.1f} %')
        if ecart > 10: problemes.append(f'taille en hausse de {ecart:.0f} % : à expliquer')
    print('\nÀ corriger :\n' + '\n'.join('  - ' + x for x in problemes) if problemes else '\nRien à signaler.')
    return 1 if problemes else 0


if __name__ == '__main__':
    sys.exit(main())
