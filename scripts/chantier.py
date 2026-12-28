#!/usr/bin/env python3
"""Les documents d'un chantier d'app : les créer, reprendre après une coupure, contrôler avant de conclure.

  chantier.py init --nom "Mon app" [--taille S|M|L] [--projet .] [--dossier docs/chantier]
  chantier.py reprise [--projet .] [--dossier ...]     code 2 si aucun chantier n'est ouvert
  chantier.py verifie [--projet .] [--dossier ...]     code 1 s'il reste quelque chose

« init » n'écrase jamais un fichier existant."""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

MODELES = Path(__file__).resolve().parent.parent / 'assets' / 'modeles'
S = ['CAHIER.md', 'PERIMETRE.md', 'JOURNAL.md', 'DECISIONS.md', 'BLOCKERS.md', 'API.md', 'TEST_REPORT.md', 'STORES.md', 'RAPPORT_FINAL.md']
M = S + ['SECURITE.md', 'PERFORMANCE.md']
TAILLES = {'S': S, 'M': M, 'L': M + ['REGLES_AGENTS.md']}
IGNORES = {'.git', 'node_modules', 'vendor', 'build', '.gradle', 'Pods', 'DerivedData', '.dart_tool', 'dist', '.venv', 'venv'}
A_REMPLIR = '[À remplir'


def git(depot, *args):
    try:
        r = subprocess.run(['git', '-C', str(depot), *args], capture_output=True, text=True, timeout=30, errors='replace')
        return r.stdout.strip() if r.returncode == 0 else ''
    except (OSError, subprocess.TimeoutExpired):
        return ''


def trouve_dossier(projet, demande):
    """Le dossier demandé, sinon le journal le plus récent posé à côté d'un cahier, de décisions ou de blocages."""
    direct = projet / demande
    if (direct / 'JOURNAL.md').exists():
        return direct
    trouves = []
    for racine, dossiers, fichiers in os.walk(projet):
        dossiers[:] = [d for d in sorted(dossiers) if d not in IGNORES]
        if len(Path(racine).relative_to(projet).parts) >= 4:
            dossiers[:] = []
        if 'JOURNAL.md' in fichiers and {'CAHIER.md', 'DECISIONS.md', 'BLOCKERS.md'} & set(fichiers):
            trouves.append(Path(racine))
    trouves.sort(key=lambda d: (d / 'JOURNAL.md').stat().st_mtime, reverse=True)
    if len(trouves) > 1:
        print('Plusieurs chantiers, le plus récent est retenu. Autres : ' + ', '.join(str(d.relative_to(projet)) for d in trouves[1:6]) + '\n')
    return trouves[0] if trouves else None


def depots(projet):
    """Le dépôt du projet et ceux posés à côté, à deux niveaux au plus."""
    trouves = []
    for racine, dossiers, fichiers in os.walk(projet):
        profondeur = len(Path(racine).relative_to(projet).parts)
        if '.git' in dossiers or '.git' in fichiers:
            trouves.append(Path(racine))
        dossiers[:] = [d for d in sorted(dossiers) if d not in IGNORES] if profondeur < 2 else []
    if not trouves:
        haut = git(projet, 'rev-parse', '--show-toplevel')
        trouves = [Path(haut)] if haut else []
    return trouves[:8]


def section(texte, titre):
    m = re.search(rf'^## {re.escape(titre)}\s*\n(.*?)(?=^## |\Z)', texte, re.S | re.M)
    return m.group(1).strip() if m else ''


def lit(dossier, nom):
    f = dossier / nom
    return f.read_text(encoding='utf-8') if f.exists() else ''


def retard(dossier):
    """Commits passés depuis que la « Prochaine action » du journal a changé : (nombre, date), ou None."""
    x = git(dossier, 'log', '-1', '--format=%h %cs', '-G', 'Prochaine action', '--', 'JOURNAL.md').split()
    n = git(dossier, 'rev-list', '--count', f'{x[0]}..HEAD') if len(x) == 2 else ''
    return (int(n), x[1]) if n.isdigit() and int(n) > 8 else None


def lignes_ouvertes(blocages):
    return [x for x in blocages.splitlines() if re.match(r'^\|\s*B\d+', x) and re.search(r'\|\s*ouvert', x, re.I)]


def init(a, projet):
    dossier = projet / a.dossier
    dossier.mkdir(parents=True, exist_ok=True)
    jour = datetime.date.today().isoformat()
    crees, gardes = [], []
    for nom in TAILLES[a.taille]:
        cible = dossier / nom
        if cible.exists():
            gardes.append(nom); continue
        texte = (MODELES / nom).read_text(encoding='utf-8').replace('{{NOM}}', a.nom).replace('{{DATE}}', jour).replace('{{TAILLE}}', a.taille)
        cible.write_text(texte, encoding='utf-8'); crees.append(nom)
    print(f'{dossier}\n  créés : ' + (', '.join(crees) or 'aucun'))
    if gardes: print('  déjà là, gardés : ' + ', '.join(gardes))
    print('Remplir CAHIER.md en premier, puis le bloc « Reprise » de JOURNAL.md.')
    return 0


def reprise(a, projet):
    d = trouve_dossier(projet, a.dossier)
    if d is None:
        print(f'Aucun chantier ouvert sous {projet}. Commencer par la phase 0, puis « chantier.py init ».'); return 2
    journal = lit(d, 'JOURNAL.md')
    bloc = next((x for x in (section(journal, t) for t in ('Reprise', 'État actuel', 'État')) if x), '')
    print(f'Chantier : {d}\n\n## Reprise\n{bloc[:6000] or "(bloc absent : le recréer en premier)"}')
    titres = re.findall(r'^### (.+)$', journal, re.M) or re.findall(r'^## (.+)$', journal, re.M)
    if titres: print('\nDernières entrées du journal : ' + ' · '.join(t[:110] for t in titres[-3:]))
    vieux = retard(d)
    if vieux: print(f'\nATTENTION : « Prochaine action » n\'a pas changé depuis {vieux[0]} commits ({vieux[1]}). Bloc sans doute périmé :\n  le vérifier avec « git log » et les dernières entrées, puis le réécrire avant de continuer.')
    ouverts = lignes_ouvertes(lit(d, 'BLOCKERS.md'))
    print(f'\nBlocages ouverts : {len(ouverts)}')
    for x in ouverts[:8]: print('  ' + ' · '.join(c.strip() for c in x.strip('|').split('|')[:2]))
    decisions = re.findall(r'^## (D\d+\. .+)$', lit(d, 'DECISIONS.md'), re.M)
    if decisions: print('\nDernières décisions : ' + ' · '.join(decisions[-3:]))
    registre = d / 'passes.jsonl'
    if registre.exists():
        passes = [json.loads(x) for x in registre.read_text(encoding='utf-8').splitlines() if x.strip()]
        for x in passes[-3:]: print(f"Passe {x['plateforme']} {x['version']} : {x['reussis']}/{x['total']} ({x['date']})")
    print('\nDépôts')
    for r in depots(projet):
        branche = git(r, 'rev-parse', '--abbrev-ref', 'HEAD') or '(aucun commit)'
        modifies = len([x for x in git(r, 'status', '--porcelain').splitlines() if x])
        ecart = git(r, 'rev-list', '--left-right', '--count', '@{upstream}...HEAD').split()
        suivi = f'{ecart[1]} à pousser, {ecart[0]} à récupérer' if len(ecart) == 2 else 'sans branche distante'
        print(f"  {r.name or r} · {branche} · {git(r, 'log', '-1', '--format=%h %s')[:90]} · {modifies} fichier(s) en cours · {suivi}")
    print('\nÀ relire avant de continuer : les règles du skill, CAHIER.md (§2, §3, §9), puis « Prochaine action ».')
    return 0


BOUCHONS = re.compile(r'\b(TODO|FIXME|XXX)\b|NotImplementedError|lorem ipsum|bient[oô]t disponible|coming soon', re.I)
COUPES = re.compile(r'@Ignore\b|@Disabled\b|\b(?:it|test|describe)\.skip\(|\bx(?:it|describe)\(|markTestSkipped|\bt\.Skip\(|pytest\.mark\.skip|->skip\(|skip:\s*true')
CODE = {'.kt', '.kts', '.swift', '.dart', '.ts', '.tsx', '.js', '.jsx', '.php', '.py', '.go', '.java', '.rb', '.vue', '.xml', '.arb'}


def verifie(a, projet):
    d = trouve_dossier(projet, a.dossier)
    if d is None:
        print('Aucun chantier ouvert.'); return 2
    reste = []
    m = re.search(r'Taille : ([SML])\b', lit(d, 'CAHIER.md'))
    absents = [x for x in TAILLES[m.group(1) if m else 'S'] if not (d / x).exists() and x != 'REGLES_AGENTS.md']
    if absents: reste.append('documents absents : ' + ', '.join(absents) + ' (« init » les ajoute sans toucher aux autres)')
    for f in sorted(d.glob('*.md')):
        n = f.read_text(encoding='utf-8').count(A_REMPLIR)
        if n: reste.append(f'{f.name} : {n} emplacement(s) « À remplir »')
    vieux = retard(d)
    if vieux: reste.append(f'JOURNAL.md : « Prochaine action » inchangée depuis {vieux[0]} commits, à réécrire')
    cases = [x for x in lit(d, 'CAHIER.md').splitlines() if re.match(r'^\s*- \[ \]', x)]
    if cases: reste.append(f'CAHIER.md : {len(cases)} condition(s) de fin non cochée(s)')
    ouverts = lignes_ouvertes(lit(d, 'BLOCKERS.md'))
    if ouverts: reste.append(f'BLOCKERS.md : {len(ouverts)} blocage(s) ouvert(s) : le travail est « en attente de… »')
    sans_preuve = 0
    for ligne in lit(d, 'PERIMETRE.md').splitlines():
        c = [x.strip() for x in ligne.strip().strip('|').split('|')]
        if len(c) >= 8 and c[6].lower() == 'v1' and not c[7]: sans_preuve += 1
    if sans_preuve: reste.append(f'PERIMETRE.md : {sans_preuve} action(s) v1 sans preuve à l\'écran')
    numeros = re.findall(r'^## D(\d+)\.', lit(d, 'DECISIONS.md'), re.M)
    doubles = sorted({x for x in numeros if numeros.count(x) > 1}, key=int)
    if doubles: reste.append('DECISIONS.md : numéros en double : ' + ', '.join('D' + x for x in doubles))
    trouves, coupes = [], []
    for r in depots(projet):
        for nom in git(r, 'ls-files').splitlines():
            f = r / nom
            if f.suffix not in CODE or set(Path(nom).parts) & IGNORES or not f.is_file() or f.stat().st_size > 600_000: continue
            for i, ligne in enumerate(f.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
                if BOUCHONS.search(ligne): trouves.append(f'{r.name}/{nom}:{i}')
                if COUPES.search(ligne): coupes.append(f'{r.name}/{nom}:{i}')
    if trouves: reste.append(f'{len(trouves)} reste(s) de bouchon à examiner : ' + ', '.join(trouves[:12]))
    if coupes: reste.append(f'{len(coupes)} essai(s) désactivé(s) à examiner : ' + ', '.join(coupes[:12]))
    if not reste:
        print('Rien ne reste dans les documents ni dans le code suivi. Les preuves, elles, se relisent à la main.'); return 0
    print('Reste à traiter ou à dire dans le rapport :')
    for x in reste: print('  - ' + x)
    return 1


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sous = p.add_subparsers(dest='action', required=True)
    for nom, f in (('init', init), ('reprise', reprise), ('verifie', verifie)):
        q = sous.add_parser(nom)
        q.add_argument('--projet', default='.'); q.add_argument('--dossier', default='docs/chantier')
        q.set_defaults(f=f)
        if nom == 'init':
            q.add_argument('--nom', required=True); q.add_argument('--taille', choices=TAILLES, default='M')
    a = p.parse_args()
    projet = Path(a.projet).expanduser().resolve()
    if not projet.is_dir(): p.error(f'dossier introuvable : {projet}')
    sys.exit(a.f(a, projet))


if __name__ == '__main__':
    main()
