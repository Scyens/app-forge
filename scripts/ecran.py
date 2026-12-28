#!/usr/bin/env python3
"""Piloter un écran Android, en ligne de commande ou depuis un script de parcours.

  ecran.py demarrer Essai --port 5580      lance l'émulateur, attend qu'il soit prêt, remet ses réglages à zéro
  ecran.py voir                            repères, textes et états visibles, mots de passe cachés
  ecran.py attendre '#accueil' [--delai 30] [--absent] [--defiler]
  ecran.py toucher '#valider'              ou : toucher 'Enregistrer'
  ecran.py ecrire '#montant' 1500          ou : ecrire '#secret' --variable MOT_DE_PASSE_ESSAI
  ecran.py touche retour|entree|accueil    et : glisser haut|bas
  ecran.py capture accueil.png
  ecran.py reseau non|oui
  ecran.py reglages [--texte 1.5] [--sombre oui] [--petit oui] [--langue en --app com.exemple.app]
      --petit : 360 × 640 dp, le plus petit écran courant ; « ecran.py depart » remet tout à zéro
  ecran.py barre propre|normale            barre d'état de vitrine : 9:41, Wi-Fi et batterie pleins, sans notification
  ecran.py app com.exemple.app lancer|tuer|effacer        et : installer app.apk
  ecran.py arreter

« #repère » vise un identifiant (« resource-id », ou « testTag » de Compose avec testTagsAsResourceId), « =texte » un
texte exact, le reste un morceau de texte ou de description. Une espace insécable vaut une espace.
Appareil : --appareil, sinon ANDROID_SERIAL, sinon l'unique émulateur allumé. Un vrai téléphone se nomme toujours, et
« reseau », « reglages », « barre », « app … effacer » et « arreter » le refusent.

Depuis Python, après avoir copié ce fichier dans les essais du projet :
  from ecran import Ecran
  e = Ecran('emulator-5580'); e.lance('com.exemple.app'); e.ecris('#montant', '1500'); e.touche('#valider'); e.attends('Enregistré')"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

TOUCHES = {'retour': 4, 'entree': 66, 'accueil': 3, 'supprimer': 67, 'suivant': 61}
VIDAGE = '/data/local/tmp/ecran.xml'


class Echec(Exception): pass


def outil(nom):
    exe = '.exe' if os.name == 'nt' else ''
    sous = 'platform-tools' if nom == 'adb' else 'emulator'
    for racine in (os.environ.get('ANDROID_HOME'), os.environ.get('ANDROID_SDK_ROOT'), Path.home() / 'Library/Android/sdk', Path.home() / 'Android/Sdk',
                   Path(os.environ.get('LOCALAPPDATA', '.')) / 'Android/Sdk'):
        if racine and (Path(racine) / sous / (nom + exe)).exists(): return str(Path(racine) / sous / (nom + exe))
    if shutil.which(nom): return shutil.which(nom)
    raise Echec(f'{nom} introuvable : régler ANDROID_HOME')


def norme(t):
    return re.sub(r'\s+', ' ', re.sub('[\u00a0\u202f\u2009]', ' ', t or '').replace('\u2019', "'")).strip()


def correspond(n, vise):
    if vise.startswith('#'): return n['repere'] == vise[1:] or n['repere'].endswith('/' + vise[1:])
    if vise.startswith('='): return norme(vise[1:]) in (norme(n['texte']), norme(n['desc']))
    return norme(vise) in norme(n['texte']) or norme(vise) in norme(n['desc'])


class Ecran:
    def __init__(self, serie=None, captures='.', adb=None):
        self.chemin, self.captures = adb or os.environ.get('ADB') or outil('adb'), Path(captures)
        self.serie = serie or os.environ.get('ANDROID_SERIAL') or self._seul()

    def _seul(self):
        r = subprocess.run([self.chemin, 'devices'], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=30)
        vus = re.findall(r'^(\S+)\tdevice$', r.stdout, re.M); emulateurs = [x for x in vus if x.startswith('emulator-')]
        if len(emulateurs) != 1:
            raise Echec(f"{len(emulateurs)} émulateur(s) allumé(s){' : ' + ', '.join(emulateurs) if emulateurs else ''}. Nommer l'appareil avec --appareil.")
        return emulateurs[0]

    def adb(self, *a, delai=90):
        try: r = subprocess.run([self.chemin, '-s', self.serie, *map(str, a)], capture_output=True, stdin=subprocess.DEVNULL, timeout=delai)
        except subprocess.TimeoutExpired: raise Echec(f'{self.serie} ne répond plus après {delai} s : {" ".join(map(str, a))[:80]}') from None
        if r.returncode: raise Echec(f"adb {' '.join(map(str, a))[:60]} : {(r.stderr or r.stdout).decode('utf-8', 'replace').strip()[-300:]}")
        return r.stdout

    def shell(self, commande, delai=90): return self.adb('shell', commande, delai=delai).decode('utf-8', 'replace').replace('\r', '')

    def _emulateur(self, geste):
        if not self.serie.startswith('emulator-'): raise Echec(f'{geste} : refusé sur un vrai téléphone ({self.serie})')

    # --- lire

    def elements(self, delai=25):
        fin, tour = time.time() + delai, 0
        while tour < 4 or time.time() < fin:
            tour += 1
            # Effacer d'abord : si le vidage échoue, on relirait l'écran précédent.
            brut = self.shell(f'rm -f {VIDAGE}; uiautomator dump {VIDAGE} >/dev/null 2>&1; cat {VIDAGE} 2>/dev/null; true')
            try: racine = ET.fromstring(brut[brut.index('<'):])
            except (ValueError, ET.ParseError): time.sleep(.7); continue  # app qui démarre, écran en mouvement
            sortie = []
            for x in racine.iter('node'):
                x0, y0, x1, y1 = map(int, re.findall(r'-?\d+', x.get('bounds', '[0,0][0,0]')))
                if x1 > x0 and y1 > y0:
                    sortie.append({'repere': x.get('resource-id', ''), 'texte': x.get('text', ''), 'desc': x.get('content-desc', ''), 'actif': x.get('enabled') != 'false',
                                   'coche': x.get('checked') == 'true', 'secret': x.get('password') == 'true', 'champ': x.get('class', '').endswith('EditText'),
                                   'focus': x.get('focused') == 'true', 'zone': (x0, y0, x1, y1), 'milieu': ((x0 + x1) // 2, (y0 + y1) // 2)})
            return sortie
        raise Echec(f'écran illisible pendant {delai} s : animation sans fin, ou appareil surchargé')

    def visible(self):
        return [' '.join(filter(None, ['#' + n['repere'].split('/')[-1] if n['repere'] else '', '(caché)' if n['secret'] else norme(n['texte']) or norme(n['desc']), '' if n['actif'] else '[grisé]',
                                       '[coché]' if n['coche'] else ''])) for n in self.elements() if n['repere'] or n['texte'] or n['desc']]

    def attends(self, vise, delai=30, absent=False, defiler=False):
        fin, tour = time.time() + delai, 0
        while True:
            trouve = [n for n in self.elements() if correspond(n, vise)]
            if bool(trouve) != absent: return trouve[0] if trouve else None
            if time.time() > fin: break
            if defiler: self.glisse('haut' if tour < 8 else 'bas'); tour += 1
            else: time.sleep(.4)
        image = self.captures / time.strftime('echec-%H%M%S.png')
        try: self.capture(image)
        except (Echec, OSError): image = 'capture impossible'
        cache = ' Le clavier est ouvert et cache le bas.' if self.clavier() else ''
        raise Echec(f"« {vise} » {'encore là' if absent else 'absent'} après {delai:.0f} s.{cache} Écran ({image}) : " + ' | '.join(self.visible()[:40]))

    def clavier(self):
        """Haut du clavier en pixels, ou None s'il est fermé."""
        if 'mInputShown=true' not in self.shell('dumpsys input_method | grep -o "mInputShown=[a-z]*" | head -1; true'): return None
        m = re.search(r'touchable region=SkRegion\(\((\d+),(\d+),', self.shell('dumpsys window InputMethod; true'))
        return int(m[2]) if m else self.taille()[1] * 6 // 10

    def taille(self): return tuple(int(x) for x in re.findall(r'(\d+)x(\d+)', self.shell('wm size'))[-1])

    # --- agir

    def touche(self, vise, delai=30, long=False, defiler=False):
        fin = time.time() + delai
        while True:
            n = self.attends(vise, max(1, fin - time.time()), defiler=defiler)
            if n['actif']: break
            if time.time() > fin: raise Echec(f'« {vise} » est resté grisé {delai:.0f} s')
            time.sleep(.4)
        for _ in range(3 if defiler else 0):
            # À peine sorti du bord, l'élément n'est qu'un liseré : le toucher tomberait à côté.
            if n['zone'][3] - n['zone'][1] >= self.densite() * 24 // 160: break
            self.glisse('haut' if n['milieu'][1] > self.taille()[1] // 2 else 'bas', court=True); n = self.attends(vise, 10)
        haut = self.clavier()
        if haut and n['milieu'][1] > haut: self.appuie('retour'); time.sleep(.6); n = self.attends(vise, 10)
        x, y = n['milieu']
        self.shell(f'input swipe {x} {y} {x} {y} 800' if long else f'input tap {x} {y}'); time.sleep(.4)
        return n

    def ecris(self, vise, valeur, ajouter=False):
        if not valeur.isascii(): raise Echec("adb n'écrit que des caractères sans accent : employer une valeur ASCII, ou essayer les accents à la main")
        nu = lambda t: re.sub(r'[^a-z0-9]', '', t.lower())  # un champ peut grouper les milliers ou mettre en capitales
        # Le champ qui a le focus d'abord : visé par son texte d'invite, il n'est plus trouvable une fois rempli.
        relu = lambda: next((x for x in self.elements() if x['focus'] and x['champ']), None) or self.attends(vise, 10)
        for pas in (8, 1):
            for _ in range(2):
                avant = self.touche(vise); time.sleep(.3); n = relu()
                ailleurs = avant['champ'] and avant['repere'] and n['repere'] != avant['repere']
                if not ailleurs: break
            if ailleurs: raise Echec(f"« {vise} » ne prend pas le focus : la frappe irait dans « {n['repere'] or 'un autre champ'} »")
            for essai in range(0 if ajouter else 3):
                if not n['texte']: break
                # Tout sélectionner échoue parfois sans le dire : relire, puis effacer lettre par lettre.
                self.shell('input keycombination 113 29; input keyevent 67' if essai == 0 else f"input keyevent 123 {'67 ' * (len(n['texte']) + 2)}"); time.sleep(.2); n = relu()
            depart = n['texte'] if ajouter else ''
            for morceau in re.findall('.{1,%d}' % pas, valeur):
                for bout in re.split(r'(?<=%)(?=s)', morceau):
                    self.shell("input text '" + bout.replace(' ', '%s').replace("'", "'\\''") + "'")
            time.sleep(.3); n = relu()
            # Un secret se lit en points : on en compare le nombre. Certains champs ne rendent rien, on ne peut alors rien dire.
            if (not n['texte'] or len(n['texte']) == len(depart + valeur)) if n['secret'] else nu(n['texte']) == nu(depart + valeur): return n
        raise Echec(f"« {vise} » ne contient pas exactement la valeur écrite : frappe perdue, ancien texte resté, ou champ qui la transforme"
                    + ('' if n['secret'] else f" ({len(n['texte'])} caractères au lieu de {len(depart + valeur)})"))

    def appuie(self, nom): self.shell(f'input keyevent {TOUCHES[nom]}'); time.sleep(.3)

    def densite(self): return int(re.findall(r'\d+', self.shell('wm density'))[-1])

    def glisse(self, sens, court=False):
        l, h = self.taille(); h = min(h, self.clavier() or h)  # sur le clavier ouvert, un balayage écrit du texte
        a, b = (h * 7 // 10, h * (5 if court else 3) // 10); a, b = (a, b) if sens == 'haut' else (b, a)
        # 400 ms : un balayage instantané est lu comme un toucher. À droite du centre, loin des bords.
        self.shell(f'input swipe {l * 7 // 10} {a} {l * 7 // 10} {b} 400'); time.sleep(.4)

    def capture(self, fichier):
        image = self.adb('exec-out', 'screencap', '-p'); debut = image.find(b'\x89PNG')
        if debut < 0: raise Echec('capture refusée par l\'appareil')
        Path(fichier).parent.mkdir(parents=True, exist_ok=True); Path(fichier).write_bytes(image[debut:])
        if len(image) < 15000: print(f'{fichier} : image presque vide, écran éteint ou protégé par l\'app ?', file=sys.stderr)

    def reseau(self, oui):
        self._emulateur('reseau'); etat = 'enable' if oui else 'disable'
        self.shell(f"cmd connectivity airplane-mode {'disable' if oui else 'enable'}; svc wifi {etat}; svc data {etat}")
        for _ in range(40):
            if ('Active default network: none' in self.shell('dumpsys connectivity | grep "Active default network"; true')) != oui: return
            time.sleep(.5)
        raise Echec(f"le réseau n'est pas {'revenu' if oui else 'coupé'} après 20 s")

    def reglages(self, texte=None, sombre=None, langue=None, app=None, petit=None):
        self._emulateur('reglages')
        if petit is not None: self.shell('wm size 720x1280; wm density 320' if petit else 'wm size reset; wm density reset')
        if texte is not None: self.shell(f'settings put system font_scale {float(texte)}')
        if sombre is not None: self.shell(f"cmd uimode night {'yes' if sombre else 'no'}")
        if langue is not None: self.shell(f"cmd locale set-app-locales {app} --user 0 --locales '{langue}'")
        time.sleep(1.5)

    def barre(self, propre=True):
        self._emulateur('barre'); envoi = 'am broadcast -a com.android.systemui.demo -e command '
        ordres = ['enter', 'clock -e hhmm 0941', 'battery -e level 100 -e plugged false', 'network -e wifi show -e level 4 -e fully true', 'network -e mobile hide',
                  'notifications -e visible false'] if propre else ['exit']
        self.shell('settings put global sysui_demo_allowed 1; ' + '; '.join(envoi + o for o in ordres) + ' >/dev/null')

    def depart(self):
        """L'état connu : texte et écran normaux, clair, portrait, réseau présent, écran allumé et déverrouillé."""
        self._emulateur('depart')
        self.shell('settings put global hide_error_dialogs 1; settings put system accelerometer_rotation 0; settings put system user_rotation 0; '
                   'svc power stayon true; input keyevent 224; wm dismiss-keyguard; true')
        self.reglages(1.0, False, petit=False); self.barre(False); self.reseau(True)

    def lance(self, app):
        # Un toucher dans le coin d'abord : après une frappe simulée, l'appareil se croit sans écran tactile, donne le focus
        # au premier champ et ouvre le clavier.
        if self.shell(f'input tap 1 1; monkey -p {app} -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1 || echo absent'):
            raise Echec(f"{app} ne s'ouvre pas : installée ? identifiant exact ?")

    def tue(self, app): self.shell(f'am force-stop {app}')

    def efface(self, app): self._emulateur('effacer'); self.shell(f'pm clear {app}')

    def installe(self, apk): self.adb('install', '-r', '-t', apk, delai=300)

    def demarre(self, avd, fenetre=False, delai=300):
        self._emulateur('demarrer'); port = self.serie.split('-')[1]
        en_ligne = re.search(rf'^{self.serie}\t', subprocess.run([self.chemin, 'devices'], capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout, re.M)
        journal = Path(tempfile.gettempdir()) / f'emulateur-{port}.log'
        if en_ligne:
            nom = self.adb('emu', 'avd', 'name').decode().split()[0]
            if nom != avd: raise Echec(f'{self.serie} est déjà pris par « {nom} » : choisir un autre port pair, de 5554 à 5682')
            p = None
        else:
            options = ['-no-audio', '-no-boot-anim', '-no-snapshot-load', '-memory', '4096'] + ([] if fenetre else ['-no-window'])
            with open(journal, 'wb') as f:
                p = subprocess.Popen([os.environ.get('EMULATEUR') or outil('emulator'), '-avd', avd, '-port', port, *options], stdin=subprocess.DEVNULL, stdout=f, stderr=f, start_new_session=True)
        fin = time.time() + delai
        while time.time() < fin:
            if p and p.poll() is not None: raise Echec(f"l'émulateur s'est arrêté : {journal.read_text(errors='replace')[-600:]}")
            try:
                if self.shell('getprop sys.boot_completed; pm path android', 20).startswith('1\npackage:'): self.depart(); return
            except Echec: pass
            time.sleep(2)
        raise Echec(f'pas prêt après {delai} s. Journal : {journal}')

    def arrete(self): self._emulateur('arreter'); self.adb('emu', 'kill')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--appareil'); p.add_argument('--captures', default='.', help="dossier des captures d'échec")
    s = p.add_subparsers(dest='geste', required=True); ouinon = {'oui': True, 'non': False}
    x = s.add_parser('demarrer'); x.add_argument('avd'); x.add_argument('--port', type=int, default=5580); x.add_argument('--fenetre', action='store_true'); x.add_argument('--delai', type=int, default=300)
    s.add_parser('voir'); s.add_parser('arreter'); s.add_parser('depart')
    x = s.add_parser('attendre'); x.add_argument('vise'); x.add_argument('--delai', type=float, default=30); x.add_argument('--absent', action='store_true'); x.add_argument('--defiler', action='store_true')
    x = s.add_parser('toucher'); x.add_argument('vise'); x.add_argument('--delai', type=float, default=30); x.add_argument('--long', action='store_true'); x.add_argument('--defiler', action='store_true')
    x = s.add_parser('ecrire'); x.add_argument('vise'); x.add_argument('valeur', nargs='?'); x.add_argument('--variable', help="variable d'environnement qui contient la valeur"); x.add_argument('--ajouter', action='store_true')
    x = s.add_parser('touche'); x.add_argument('nom', choices=TOUCHES)
    x = s.add_parser('glisser'); x.add_argument('sens', choices=['haut', 'bas'])
    x = s.add_parser('capture'); x.add_argument('fichier')
    x = s.add_parser('reseau'); x.add_argument('etat', choices=ouinon)
    x = s.add_parser('reglages'); x.add_argument('--texte', type=float); x.add_argument('--sombre', choices=ouinon); x.add_argument('--petit', choices=ouinon); x.add_argument('--langue'); x.add_argument('--app')
    x = s.add_parser('barre'); x.add_argument('etat', choices=['propre', 'normale'])
    x = s.add_parser('app'); x.add_argument('id'); x.add_argument('action', choices=['lancer', 'tuer', 'effacer'])
    x = s.add_parser('installer'); x.add_argument('apk')
    a = p.parse_args(); g = a.geste
    if g == 'reglages' and a.langue and not a.app: p.error('--langue demande --app')
    if g == 'ecrire' and (a.valeur is None) == (a.variable is None): p.error('donner une valeur, ou --variable')
    if g == 'ecrire' and a.variable and not os.environ.get(a.variable): p.error(f'la variable {a.variable} est vide')
    try:
        e = Ecran(f'emulator-{a.port}' if g == 'demarrer' else a.appareil, a.captures)
        if g == 'demarrer': e.demarre(a.avd, a.fenetre, a.delai); print(f'Prêt. À faire une fois : export ANDROID_SERIAL={e.serie}')
        elif g == 'voir': print('\n'.join(e.visible()))
        elif g == 'attendre': n = e.attends(a.vise, a.delai, a.absent, a.defiler); print('absent' if a.absent else '(caché)' if n['secret'] else norme(n['texte']) or a.vise)
        elif g == 'toucher': e.touche(a.vise, a.delai, a.long, a.defiler)
        elif g == 'ecrire': e.ecris(a.vise, a.valeur if a.variable is None else os.environ[a.variable], a.ajouter)
        elif g == 'touche': e.appuie(a.nom)
        elif g == 'glisser': e.glisse(a.sens)
        elif g == 'capture': e.capture(a.fichier); print(a.fichier)
        elif g == 'reseau': e.reseau(ouinon[a.etat])
        elif g == 'reglages': e.reglages(a.texte, ouinon.get(a.sombre), a.langue, a.app, ouinon.get(a.petit))
        elif g == 'barre': e.barre(a.etat == 'propre')
        elif g == 'app': {'lancer': e.lance, 'tuer': e.tue, 'effacer': e.efface}[a.action](a.id)
        elif g == 'installer': e.installe(a.apk)
        elif g == 'depart': e.depart()
        else: e.arrete()
    except Echec as x: print(f'ÉCHEC : {x}', file=sys.stderr); return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
