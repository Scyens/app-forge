#!/usr/bin/env python3
"""Commiter ce qui est indexé, seulement si rien de dangereux n'y est.

  commit_sur.py <dépôt> -m "message" [--autoriser MOTIF]... [--branche-partagee]
  commit_sur.py <dépôt> --message-fichier message.txt
  commit_sur.py <dépôt> --controle            contrôle sans commiter

Refuse : fichiers de clés et de configuration sensible, dossiers de construction, secrets (gitleaks s'il est là, sinon
contrôle réduit), commit direct sur main, staging, production… quand le dépôt a un distant.
« --autoriser » lève le refus d'un fichier précis, par exemple 'app/google-services.json'. « --branche-partagee »
suppose l'accord écrit de la personne. La valeur d'un secret n'est jamais affichée.
Code de sortie : 0 fait ; 2 rien d'indexé ou mauvais usage ; 3 refusé."""
import argparse
import fnmatch
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

SENSIBLES = ['.env', '.env.*', '*.jks', '*.keystore', '*.p8', '*.p12', '*.pfx', '*.pem', '*.key', 'id_rsa*', 'id_ed25519*',
             'google-services.json', 'GoogleService-Info*.plist', '*service-account*.json', '*serviceaccount*.json',
             '*credentials*.json', 'local.properties', 'key.properties', 'upload.properties', '*.mobileprovision', '.netrc', 'auth.json']
MODELES_PERMIS = ['.env.example', '.env.sample', '.env.dist', '.env.template', '*.pub']
CONSTRUCTION = {'node_modules', '.gradle', 'DerivedData', 'Pods', '.dart_tool', '__pycache__', '.kotlin', '.expo', 'xcuserdata'}
PARTAGEES = {'main', 'master', 'staging', 'recette', 'production', 'prod', 'release', 'develop'}
REGLES = [
    ('clé privée', re.compile(r'-----BEGIN (?:[A-Z]+ )*PRIVATE KEY')),
    ('clé AWS', re.compile(r'\bA(?:KIA|SIA)[0-9A-Z]{16}\b')),
    ('clé Google', re.compile(r'\bAIza[0-9A-Za-z_-]{35}\b')),
    ('jeton GitHub', re.compile(r'\b(?:gh[pousr]_[0-9A-Za-z]{36,}|github_pat_[0-9A-Za-z_]{40,})')),
    ('clé Stripe', re.compile(r'\b[sr]k_live_[0-9A-Za-z]{16,}')),
    ('clé de modèle IA', re.compile(r'\bsk-(?:ant-|proj-)?[0-9A-Za-z_-]{24,}')),
    ('jeton Slack', re.compile(r'\bxox[abprs]-[0-9A-Za-z-]{12,}')),
    ('jeton signé', re.compile(r'\beyJ[0-9A-Za-z_-]{12,}\.eyJ[0-9A-Za-z_-]{12,}\.[0-9A-Za-z_-]{12,}')),
    ('mot de passe dans une adresse', re.compile(r'\b[a-z][a-z0-9+]*://[^\s:/@]+:[^\s:/@]{6,}@(?!localhost|127\.0\.0\.1)')),
]
AFFECTATION = re.compile(r'''(?i)(?:pass(?:word|wd)?|mot_?de_?passe|secret|token|jeton|api_?key|access_?key)[\w-]*["']?\s*(?:=>|[:=])\s*["']([^"'\s$]{12,})["']''')


def entropie(t):
    return -sum(n / len(t) * math.log2(n / len(t)) for n in (t.count(c) for c in set(t)))


def git(depot, *args, entree=None):
    return subprocess.run(['git', '-C', str(depot), *args], capture_output=True, text=True, errors='replace', input=entree)


def ajouts(depot):
    """(fichier, numéro de ligne, texte) de chaque ligne ajoutée à l'index."""
    fichier, numero = '', 0
    for x in git(depot, 'diff', '--cached', '--unified=0', '--no-color', '--no-ext-diff').stdout.splitlines():
        if x.startswith('+++ '): fichier = x[6:] if x.startswith('+++ b/') else x[4:]
        elif x.startswith('@@'):
            m = re.search(r'\+(\d+)', x); numero = int(m.group(1)) if m else 0
        elif x.startswith('+'): yield fichier, numero, x[1:]; numero += 1


def secrets(depot):
    """Les secrets possibles : (outil, liste de « fichier:ligne règle »), jamais la valeur."""
    if shutil.which('gitleaks'):
        base = ['--staged', '--no-banner', '--redact', '--verbose', '--no-color']
        for cmd in (['gitleaks', 'git', '--pre-commit', *base], ['gitleaks', 'protect', *base]):
            r = subprocess.run(cmd, cwd=depot, capture_output=True, text=True, errors='replace', stdin=subprocess.DEVNULL)
            if r.returncode == 0: return 'gitleaks', []
            if 'unknown command' in r.stderr or 'unknown flag' in r.stderr: continue
            champs = re.findall(r'^(RuleID|File|Line):\s*(.+)$', r.stdout, re.M)
            trouves = [f'{champs[i + 1][1]}:{champs[i + 2][1]} {champs[i][1]}' for i in range(0, len(champs) - 2, 3)]
            return 'gitleaks', trouves or ['fuite signalée sans détail : relancer gitleaks à la main']
    trouves = []
    for fichier, n, texte in ajouts(depot):
        if 'gitleaks:allow' in texte: continue
        for nom, motif in REGLES:
            if motif.search(texte): trouves.append(f'{fichier}:{n} {nom}')
        for m in AFFECTATION.finditer(texte):
            if entropie(m.group(1)) > 3.4: trouves.append(f'{fichier}:{n} valeur secrète probable')
    return 'contrôle réduit (gitleaks absent)', sorted(set(trouves))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('depot'); p.add_argument('-m', '--message'); p.add_argument('--message-fichier')
    p.add_argument('--autoriser', action='append', default=[]); p.add_argument('--branche-partagee', action='store_true')
    p.add_argument('--controle', action='store_true')
    a = p.parse_args()
    haut = git(a.depot, 'rev-parse', '--show-toplevel')
    if haut.returncode: p.error('ce dossier n\'est pas un dépôt git')
    depot = Path(haut.stdout.strip())
    message = Path(a.message_fichier).read_text(encoding='utf-8') if a.message_fichier else a.message
    if not a.controle and not (message or '').strip(): p.error('message vide')
    etat = [x.split('\t') for x in git(depot, 'diff', '--cached', '--name-status').stdout.splitlines() if x]
    if not etat: print("Rien d'indexé."); return 2
    print(f'{len(etat)} fichier(s) :')
    for x in etat[:40]: print('  ' + ' '.join(x))
    if len(etat) > 40: print(f'  … et {len(etat) - 40} autres')
    supprimes = sum(x[0] == 'D' for x in etat)
    if supprimes: print(f'  dont {supprimes} suppression(s) : voulues ?')
    refus = []
    permis = lambda f: any(fnmatch.fnmatch(f, m) or fnmatch.fnmatch(Path(f).name, m) for m in a.autoriser)
    for x in etat:
        f, nom = x[-1], Path(x[-1]).name
        if x[0] == 'D' or permis(f): continue
        if any(fnmatch.fnmatch(nom, m) for m in SENSIBLES) and not any(fnmatch.fnmatch(nom, m) for m in MODELES_PERMIS):
            refus.append(f'fichier sensible : {f}')
        elif set(Path(f).parts[:-1]) & CONSTRUCTION: refus.append(f'fichier de construction : {f}')
        elif (depot / f).is_file() and (depot / f).stat().st_size > 5_000_000: print(f'  lourd : {f}, {(depot / f).stat().st_size // 1_000_000} Mo')
    construits = [x[-1] for x in etat if x[0] != 'D' and 'build' in Path(x[-1]).parts[:-1] and not permis(x[-1])]
    if len(construits) > 20: refus.append(f'{len(construits)} fichiers sous build/ : compléter .gitignore')
    outil, fuites = secrets(depot)
    refus += [f'secret possible : {x}' for x in fuites]
    branche = git(depot, 'symbolic-ref', '--short', 'HEAD').stdout.strip()
    if not branche: refus.append('aucune branche courante (HEAD détachée) : le commit se perdrait')
    if branche in PARTAGEES and git(depot, 'remote').stdout.strip() and not a.branche_partagee:
        refus.append(f'branche partagée « {branche} » : créer une branche de travail, ou --branche-partagee avec un accord écrit')
    if refus:
        print('REFUSÉ, rien n\'est commité :'); [print('  - ' + x) for x in refus[:20]]
        if len(refus) > 20: print(f'  … et {len(refus) - 20} autres')
        return 3
    print(f'Contrôle : {outil}, rien trouvé.')
    if a.controle: return 0
    r = git(depot, 'commit', '-q', '-F', '-', entree=message)
    if r.returncode: print((r.stdout + r.stderr).strip()[-1500:]); return 3
    print(git(depot, 'log', '-1', '--format=%h %s').stdout.strip()[:120])
    return 0


if __name__ == '__main__':
    sys.exit(main())
