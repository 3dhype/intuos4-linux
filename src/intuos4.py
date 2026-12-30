#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Wacom Intuos4 en Cintiq Companion op Linux laten werken zoals op Windows.

Knoppen van boven naar beneden (standaard van Wacom): Instellingen, Radiaalmenu,
Precisie, Schermwissel, Shift, Ctrl, Alt, Pannen. De middelste ringknop wisselt de
ringfunctie. De OLED-schermpjes tonen wat elke knop doet.

De Cintiq Companion heeft acht knoppen zonder schermpjes en geen ring; de pen werkt daar op het scherm zelf.
"""
import os
os.environ['GDK_BACKEND'] = 'x11'
import copy, fcntl, glob, json, math, re, signal, struct, subprocess, sys, time
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, Gio, GLib
from PIL import Image, ImageDraw, ImageFont
from Xlib import X, XK, display
from Xlib.ext import xinput, xtest
import kleur
from taal import T

# ---------------------------------------------------------------- instellingen
# USB-nummer: maat van het tabletvlak in tabletpunten
MODELLEN = {'00B9': (44704, 27940),     # Intuos4 M (PTK-640)
            '00BA': (65024, 40640),     # Intuos4 L (PTK-840)
            '00BB': (97536, 60960),     # Intuos4 XL (PTK-1240)
            '00BC': (40640, 25400)}     # Intuos4 Wireless (PTK-540WL), met kabel
PENNEN = ['Pen stylus', 'Pen eraser', 'Pen cursor']
WAYLAND = os.environ.get('XDG_SESSION_TYPE') == 'wayland'
# Cintiq Companion (DTH-W1300): een computer met ingebouwd pentablet, dus altijd hetzelfde tablet
COMPANION = '/sys/bus/hid/drivers/wacom/0003:056A:030A.*'
VINGERS = '/sys/bus/hid/drivers/wacom/0003:056A:030C.*/input/input*/event*'      # het aanraakscherm ervan
GEBAREN = 'org.cinnamon.gestures'       # Cinnamon voert gebaren zelf uit, met touchegg
INGEBOUWD = 'LVDS|eDP|DSI'
CINTIQ = bool(glob.glob(COMPANION))
VLAK_CINTIQ = [400, 400, 59152, 33448]      # het deel van het tabletvlak dat precies onder het beeld ligt
TABLET = MODELLEN['00BA']      # wordt bijgewerkt zodra het tablet gevonden is
# Schermtoewijzing. doel: 'alles', een aansluiting zoals 'DP-0', of 'deel' (zie 'deel', in beeldpunten).
# vlak: gebruikt deel van het tablet (links, boven, rechts, onder; 0 tot 1). wissel: schermen voor Schermwissel,
# leeg betekent allemaal.
SCHERM = {'doel': 'alles', 'deel': [0, 0, 1920, 1200], 'vlak': [0, 0, 1, 1], 'verhouding': True,
          'modus': 'pen', 'wissel': []}
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
LETTER = 13                    # bij 13 zijn de letterlijnen precies 1 pixel dik

# Ringfunctie: (naam, linksom, rechtsom, aantal ringstapjes per actie).
# 'w4' = muiswiel omhoog, 'w5' = omlaag; toetsen met + ertussen.
SCROLL = (T('Scrollen'), 'w4', 'w5', 2)
RING = {
    'standaard': [SCROLL, (T('Zoomen'), 'Control_L+w5', 'Control_L+w4', 3),
                  (T('Tabbladen'), 'Control_L+Prior', 'Control_L+Next', 6), ('Volume', 'VolOmlaag', 'VolOmhoog', 3)],
    'krita': [(T('Zoomen'), 'w5', 'w4', 3), (T('Lagen'), 'Next', 'Prior', 5),
              (T('Penseelgrootte'), 'bracketleft', 'bracketright', 2), (T('Canvas draaien'), '4', '6', 3)],
    'gimp': [(T('Zoomen'), 'Control_L+w5', 'Control_L+w4', 3), (T('Lagen'), 'Next', 'Prior', 5),
             (T('Penseelgrootte'), 'bracketleft', 'bracketright', 2),
             (T('Ongedaan / opnieuw'), 'Control_L+z', 'Control_L+y', 6)],
    'photopea': [(T('Zoomen'), 'Alt_L+w5', 'Alt_L+w4', 3), (T('Lagen'), 'Alt_L+bracketleft', 'Alt_L+bracketright', 5),
                 (T('Penseelgrootte'), 'bracketleft', 'bracketright', 2),
                 (T('Ongedaan / opnieuw'), 'Control_L+z', 'Control_L+Shift_L+z', 6)],
    'inkscape': [(T('Zoomen'), 'Control_L+w5', 'Control_L+w4', 3), SCROLL,
                 (T('Voorwerp omlaag / omhoog'), 'Next', 'Prior', 5),
                 (T('Ongedaan / opnieuw'), 'Control_L+z', 'Control_L+Shift_L+z', 6)],
    'blender': [(T('Zoomen'), 'w5', 'w4', 2), (T('Ongedaan / opnieuw'), 'Control_L+z', 'Control_L+Shift_L+z', 6),
                (T('Penseelgrootte'), 'bracketleft', 'bracketright', 2), (T('Beeld draaien'), 'KP_4', 'KP_6', 3)],
}
# Wat de penpunt doet zolang Pannen is ingedrukt.
PAN = {'standaard': 'pan', 'krita': 'key +space button +1', 'gimp': 'key +space button +1',
       'photopea': 'key +space button +1', 'inkscape': 'button +2', 'blender': 'key +shift button +2'}
MENU = [[T('Kopiëren'), 'Control_L+c'], [T('Plakken'), 'Control_L+v'], [T('Opnieuw'), 'Control_L+Shift_L+z'],
        [T('Opslaan'), 'Control_L+s'], [T('Alles selecteren'), 'Control_L+a'], [T('Verwijderen'), 'Delete'],
        [T('Ongedaan maken'), 'Control_L+z'], [T('Knippen'), 'Control_L+x']]
# [tekst op het schermpje, actie, toetsen of opdracht]
KNOPPEN = [[':info', 'info', ''], [T('Radiaal-menu'), 'menu', ''], [T('Precisie'), 'precisie', ''],
           [T('Scherm-wissel'), 'scherm', ''], ['Shift', 'toets', 'Shift_L'], ['Ctrl', 'toets', 'Control_L'],
           ['Alt', 'toets', 'Alt_L'], [':hand', 'pan', '']]
# Companion: twee losse knoppen, de cirkel (boven, rechts, onder, links) en weer twee losse knoppen
KNOPPEN_CINTIQ = [KNOPPEN[0], KNOPPEN[1], [T('Inzoomen'), 'toets', 'Control_L+KP_Add'],
                  [T('Opnieuw'), 'toets', 'Control_L+Shift_L+z'], [T('Uitzoomen'), 'toets', 'Control_L+KP_Subtract'],
                  [T('Ongedaan maken'), 'toets', 'Control_L+z'], ['Ctrl', 'toets', 'Control_L'], KNOPPEN[7]]
PLEKKEN_CINTIQ = [T('Bovenste knop'), T('Tweede knop'), T('Cirkel boven'), T('Cirkel rechts'), T('Cirkel onder'),
                  T('Cirkel links'), T('Derde knop'), T('Onderste knop')]
# [soort, omschrijving, standaardtekst op het schermpje]; ':naam' is een icoontje uit ICONEN.
# 'startmenu' is geen eigen soort: het instellenvenster bewaart het als de toets Super_L.
ACTIES = [['toets', T('Toets(en)…'), ''], ['commando', T('Programma starten…'), T('Start')],
          ['startmenu', T('Menu van het bureaublad openen'), ':mint'],
          ['info', T('Knoppenoverzicht tonen'), ':info'], ['menu', T('Radiaalmenu'), T('Radiaal-menu')],
          ['precisie', T('Precisiestand'), T('Precisie')], ['scherm', T('Schermwissel'), T('Scherm-wissel')],
          ['muis', T('Pen- of muismodus'), T('Pen / muis')], ['pan', T('Pannen'), ':hand'],
          ['ring', T('Volgende ringfunctie'), 'Ring'],
          ['w2', T('Middelklik'), T('Middel-klik')], ['w3', T('Rechtsklik'), T('Rechts-klik')],
          ['dubbel', T('Dubbelklik'), T('Dubbel-klik')], ['venster', T('Instellingenvenster openen'), 'Wacom'],
          ['niets', T('Niets'), '']]
NIET_CINTIQ = ('precisie', 'muis', 'ring')      # de pen moet daar onder de punt blijven, en er is geen ring
NAMEN = {'standaard': T('Alle programma\'s'), 'krita': 'Krita', 'gimp': 'GIMP', 'photopea': 'Photopea',
         'inkscape': 'Inkscape', 'blender': 'Blender'}
EXTRA = {'VolOmlaag': 0x1008FF11, 'VolOmhoog': 0x1008FF13}     # mediatoetsen
# elke knop heeft een eigen onzichtbare toets waarop dit programma reageert
SEIN = ['XF86Launch5', 'XF86Launch6', 'XF86Launch7', 'XF86Launch8', 'XF86Launch3',
        'XF86Launch1', 'XF86Launch2', 'XF86LaunchA']
CODES = {192: 0, 193: 1, 194: 2, 195: 3, 210: 4, 156: 5, 157: 6, 128: 7,
         196: 'ring', 211: 'links', 212: 'rechts'}
CONFIG = os.path.expanduser('~/.config/intuos4.json')
# Pennen. Drukgevoeligheid en de gewone knopfuncties bewaart het bureaublad zelf, per serienummer; dat werkt
# onder X11 en Wayland. Wat het bureaublad niet kan (toetsen, pannen, de acties van de tabletknoppen) regelt
# dit programma, alleen onder X11, en staat in de instellingen onder 'pennen'.
PEN_GEWOON = [['default', T('Standaard')], ['middle', T('Middelklik')], ['right', T('Rechtsklik')],
              ['back', T('Terug')], ['forward', T('Vooruit')], ['disabled', T('Uit')]]
PEN_ACTIES = ['toets', 'pan', 'dubbel', 'precisie', 'menu', 'scherm', 'muis', 'info', 'ring', 'venster', 'commando']
PEN_SLEUTEL = ['button-action', 'secondary-button-action']     # onderste en bovenste knop
PEN_SEIN = [20, 21]            # X-knop waarmee een penknop dit programma een seintje geeft
# drukcurves van zacht naar stevig, dezelfde als in de instellingen van het bureaublad
DRUK = [[0, 75, 25, 100], [0, 50, 50, 100], [0, 25, 75, 100], [0, 0, 100, 100],
        [25, 0, 100, 75], [50, 0, 100, 50], [75, 0, 100, 25]]
PENLOG = os.path.expanduser('~/.cache/intuos4-pennen.json')     # welke pennen gezien zijn, en welke soort
STIFTEN = '/usr/share/libwacom/libwacom.stylus'
SYSTEEM = '/usr/share/cinnamon/cinnamon-settings/cinnamon-settings.py'     # Systeeminstellingen van Cinnamon
VENSTER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instellingen.py')
# -----------------------------------------------------------------------------


def acties():
    """De acties die op dit tablet zin hebben."""
    return [a for a in ACTIES if not (CINTIQ and a[0] in NIET_CINTIQ)]


def standaard():
    """De fabrieksinstellingen. knoppen = None betekent: die van alle programma's."""
    knoppen = KNOPPEN_CINTIQ if CINTIQ else KNOPPEN
    return copy.deepcopy({
        'helderheid': 10, 'linkshandig': None, 'menu': MENU, 'scherm': SCHERM, 'pennen': {}, 'systeem': True,
        'programmas': {k: {'naam': NAMEN[k], 'zoek': k, 'knoppen': knoppen if k == 'standaard' else None,
                           'ring': [list(f) for f in r]} for k, r in RING.items()}})


def laad():
    try:
        with open(CONFIG) as f:
            c = json.load(f)
        st = c['programmas']['standaard']
        assert len(c['menu']) == 8 and st['knoppen']
        for pr in c['programmas'].values():
            assert len(pr['ring']) == 4 and (pr['knoppen'] is None or len(pr['knoppen']) == 8)
            assert pr['zoek']
        c['scherm'] = {**copy.deepcopy(SCHERM), **c.get('scherm', {})}
        for sch in [c['scherm']] + [pr['scherm'] for pr in c['programmas'].values() if pr.get('scherm')]:
            assert len(sch['deel']) == 4 and len(sch['vlak']) == 4
            assert sch['vlak'][2] > sch['vlak'][0] and sch['vlak'][3] > sch['vlak'][1]
        c['linkshandig'] = c.get('linkshandig')
        c['pennen'] = c.get('pennen') or {}
        c['systeem'] = c.get('systeem') is not False
        for pen in c['pennen'].values():
            assert isinstance(pen['naam'], str) and len(pen['knoppen']) == 2
            assert all(k is None or (len(k) == 2 and k[0] in PEN_ACTIES) for k in pen['knoppen'])
        c['helderheid'] = max(0, min(15, int(c['helderheid'])))
        return c
    except FileNotFoundError:
        pass
    except Exception as e:
        print(T('instellingen onleesbaar, standaard gebruikt:'), repr(e), flush=True)
    return standaard()


def _wl():
    """De Wayland-kant, pas geladen als die nodig is."""
    import wayland
    return wayland


def cursor():
    """Plek van de muiscursor op het scherm."""
    p = _wl().cursor() if WAYLAND else None
    return p or tuple(Gdk.Display.get_default().get_default_seat().get_pointer().get_position()[1:])


def monitoren():
    """Alle aangesloten schermen: [(aansluiting, naam, (b, h, x, y))], van links naar rechts."""
    d = Gdk.Display.get_default()
    lijst = _wl().monitorlijst() if WAYLAND else []
    for i in range(0 if lijst else d.get_n_monitors()):
        m = d.get_monitor(i)
        g, f = m.get_geometry(), m.get_scale_factor()
        lijst.append((m.get_model() or 'scherm%d' % i, (g.width * f, g.height * f, g.x * f, g.y * f)))
    lijst.sort(key=lambda m: (m[1][2], m[1][3]))
    namen = [T('Scherm %d') % (i + 1) for i in range(len(lijst))]
    if len({m[1][2] for m in lijst}) == len(lijst):
        namen = {2: [T('Linker scherm'), T('Rechter scherm')],
                 3: [T('Linker scherm'), T('Middelste scherm'), T('Rechter scherm')]}.get(len(lijst), namen)
    if CINTIQ:
        namen = [T('Ingebouwd scherm') if re.match(INGEBOUWD, m[0]) else n for m, n in zip(lijst, namen)]
    return [(m[0], n, m[1]) for m, n in zip(lijst, namen)]


def ingebouwd():
    """Aansluiting van het eigen scherm van de Companion."""
    m = [x[0] for x in monitoren()]
    return next((x for x in m if re.match(INGEBOUWD, x)), m[0] if m else 'alles')


def echt_doel(doel):
    """Op de Companion hoort de pen bij het eigen scherm, tenzij een ander aangesloten scherm gekozen is."""
    return doel if not CINTIQ or doel in [x[0] for x in monitoren()] else ingebouwd()


def doelen():
    """De keuzes voor de pen: [(id, naam)]."""
    m = monitoren()
    if CINTIQ:
        eigen = ingebouwd()
        return sorted((x[:2] for x in m), key=lambda x: x[0] != eigen)
    return [('alles', T('Alle schermen'))] + ([x[:2] for x in m] if len(m) > 1 else [])


def doelvlak(doel, deel):
    """Het schermvlak (b, h, x, y) bij een doel."""
    m = monitoren()
    for naam, _, vlak in m:
        if naam == doel:
            return vlak
    x0, y0 = min(v[2] for *_, v in m), min(v[3] for *_, v in m)
    x1, y1 = max(v[2] + v[0] for *_, v in m), max(v[3] + v[1] for *_, v in m)
    if doel == 'deel':
        x, y = min(max(deel[0], x0), x1 - 50), min(max(deel[1], y0), y1 - 50)
        return max(50, min(deel[2], x1 - x)), max(50, min(deel[3], y1 - y)), x, y
    return x1 - x0, y1 - y0, x0, y0


def tabletvlak(vlak, b, h, verhouding):
    """Het tabletdeel (0 tot 1, zoals je het voor je ziet) dat bij een schermvlak van b bij h hoort."""
    l, t, r, o = vlak
    if verhouding:
        tb, th = (r - l) * TABLET[0], (o - t) * TABLET[1]
        if b / h > tb / th:         # breed scherm: bovenste strook van het tablet
            o = t + tb * h / b / TABLET[1]
        else:                       # smal scherm: strook in het midden
            nb, mid = th * b / h / TABLET[0], (l + r) / 2
            l, r = mid - nb / 2, mid + nb / 2
    return l, t, r, o


# ---------------------------------------------------------------- pennen
def pen_schema():
    """(schema, map) van de peninstellingen van het bureaublad, of None."""
    naam = 'cinnamon' if 'cinnamon' in os.environ.get('XDG_CURRENT_DESKTOP', '').lower() else 'gnome'
    schema = 'org.%s.desktop.peripherals.tablet.stylus' % naam
    if Gio.SettingsSchemaSource.get_default().lookup(schema, True):
        return schema, '/org/%s/desktop/peripherals/stylus/' % naam
    return None


def pen_bureaublad(serie):
    """De instellingen van het bureaublad voor één pen (serie als hex-tekst), of None."""
    s = pen_schema()
    return Gio.Settings.new_with_path(s[0], s[1] + serie + '/') if s else None


def pen_log():
    try:
        with open(PENLOG) as f:
            log = json.load(f)
        return log if isinstance(log.get('pennen'), dict) else {'pennen': {}}
    except (OSError, ValueError, AttributeError):
        return {'pennen': {}}


def pen_soort(tool):
    """Naam van een pensoort volgens libwacom, zoals 'Grip Pen', of ''."""
    try:
        with open(STIFTEN) as f:
            m = re.search(r'^\[0x%x\][^[]*?^Name=(.*)$' % int(tool, 16), f.read(), re.M | re.I)
        return m[1].strip() if m else ''
    except (OSError, ValueError):
        return ''


def pennen(cfg):
    """Alle bekende pennen: [(serie, naam)], de laatst gebruikte eerst."""
    log, series = pen_log(), set(cfg['pennen'])
    series |= set(log['pennen'])
    s = pen_schema()
    if s:
        r = subprocess.run(['dconf', 'list', s[1]], capture_output=True, text=True) if os.path.exists(
            '/usr/bin/dconf') else None
        series |= {n.strip('/') for n in (r.stdout.split() if r else []) if re.fullmatch(r'[0-9a-f]+/', n)}
    series.discard('0')
    return [(n, pen_naam(cfg, n, log)) for n in sorted(series, key=lambda n: (n != log.get('laatst'), n))]


def pen_naam(cfg, serie, log=None):
    eigen = cfg['pennen'].get(serie, {}).get('naam')
    if eigen:
        return eigen
    soort = pen_soort((log or pen_log())['pennen'].get(serie, {}).get('soort', '0'))
    return '%s %s' % (soort or 'Pen', serie)


def pen_stand(d, apparaat, vorige=False):
    """(serie, soort) van de pen die nu bij het tablet is, of None. Serie en soort als hex-tekst.
    Met vorige=True: anders de pen die het laatst bij het tablet was."""
    try:
        r = d.xinput_get_device_property(apparaat, d.intern_atom('Wacom Serial IDs'), X.AnyPropertyType, 0, 5)
        v = r.value[1]
        if len(v) == 5 and (v[3] or vorige and v[1]):
            return ('%x' % v[3], '%x' % v[4]) if v[3] else ('%x' % v[1], '%x' % v[2])
        return None
    except Exception:
        return None


def gebaren():
    """De gebareninstellingen van Cinnamon (Gio.Settings), of None als die er niet zijn."""
    bron = Gio.SettingsSchemaSource.get_default()
    return Gio.Settings.new(GEBAREN) if CINTIQ and bron and bron.lookup(GEBAREN, True) else None


class Vingerrust:
    """Zet aanraken en gebaren op de Companion stil zolang de pen in de buurt is.

    De kernel negeert vingers al bij de pen, maar laat ze weer toe zodra de pen weg is, ook als je hand nog ligt.
    Daarom houdt dit het aanraakscherm vast (EVIOCGRAB) tot de pen even weg is en er niets meer op het scherm ligt.
    Vastpakken en loslaten gebeurt alleen zonder vingers op het scherm, anders blijft een aanraking hangen.
    Stopt het programma, dan laat de kernel het aanraakscherm vanzelf los."""
    NA = .6         # seconden rust nadat de pen weg is

    def __init__(self, open_=None, klok=time.monotonic):
        self.open, self.klok = open_ or self.zoek, klok
        self.app, self.vast, self.pen, self.aan, self.eind, self.loopt = None, False, False, False, 0, None

    @staticmethod
    def zoek():
        import evdev
        pad = next(iter(glob.glob(VINGERS)), None)
        return evdev.InputDevice('/dev/input/' + os.path.basename(pad)) if pad else None

    def zet(self, aan, pen):
        """aan: gebaren zijn in gebruik; pen: er is nu een pen in de buurt."""
        if self.pen and not pen:
            self.eind = self.klok() + self.NA
        self.aan, self.pen = aan, pen
        if not aan:
            self.los()
        elif not self.loopt and self.kijk():
            self.loopt = GLib.timeout_add(50, self.tik)

    def tik(self):
        if self.kijk():
            return True
        self.loopt = None
        return False

    def kijk(self):
        """Eén stap; geeft True zolang er nog iets te doen is."""
        if not self.aan:
            return False
        nodig = self.pen or self.klok() < self.eind
        if nodig == self.vast:
            return self.vast and not self.pen
        try:
            self.app = self.app or self.open()
            if self.app is None:
                return False
            if not self.app.active_keys():      # niets op het scherm
                if nodig:
                    self.app.grab()
                    self.vast = True
                else:
                    self.los()
        except OSError as e:
            print(T('aanraakscherm:'), e, flush=True)
            self.los()
            return False
        return self.vast != self.pen

    def los(self):
        """Laat het aanraakscherm los."""
        if self.app is not None:
            try:
                self.app.close()        # laat ook los wat vastgehouden werd
            except OSError:
                pass
        self.app, self.vast = None, False


def pen_apparaat(d, naam):
    """XInput-nummer van een apparaat, of None."""
    for a in d.xinput_query_device(xinput.AllDevices).devices:
        if a.name == naam:
            return a.deviceid
    return None


def druk_stand(curve):
    """Plek van een drukcurve op de schaal van zacht (0) tot stevig (6)."""
    return min(range(len(DRUK)), key=lambda i: sum(abs(a - b) for a, b in zip(DRUK[i], curve)))


def druk_om(druk, nu, straks):
    """Rekent een druk (0 tot 1) die met curve 'nu' binnenkomt om naar wat curve 'straks' zou geven."""
    if list(nu) == list(straks):
        return druk

    def punt(t, a, b):              # bezier van 0 naar 100 met stuurpunten a en b
        return (3 * (1 - t) ** 2 * t * a + 3 * (1 - t) * t * t * b) / 100 + t ** 3

    def zoek(waarde, a, b):         # bij welke t hoort deze waarde
        laag, hoog = 0.0, 1.0
        for _ in range(24):
            mid = (laag + hoog) / 2
            laag, hoog = (mid, hoog) if punt(mid, a, b) < waarde else (laag, mid)
        return (laag + hoog) / 2
    druk = max(0.0, min(1.0, druk))
    kaal = punt(zoek(druk, nu[1], nu[3]), nu[0], nu[2])       # de druk zoals het tablet hem meet
    return punt(zoek(kaal, straks[0], straks[2]), straks[1], straks[3])


def keysym(naam):
    if naam in EXTRA:
        return EXTRA[naam]
    k = XK.string_to_keysym(naam) or Gdk.keyval_from_name(naam)
    return 0 if k == 0xFFFFFF else k


X_KNOP = [2, 3, 8, 9, 10, 11, 12, 13]       # X-knop bij OLED 0..7
X_KNOP_CINTIQ = [2, 3, 11, 10, 13, 12, 8, 9]        # X-knop bij PLEKKEN_CINTIQ
NAAM, LINKS = '', False         # naam van het tablet in X; knoppen rechts (tablet 180 graden gedraaid)


def volgorde():
    """Nummers van de schermpjes, van boven naar beneden."""
    return list(range(7, -1, -1)) if LINKS else list(range(8))


def usb_nummer(d):
    """'.../0003:056A:00BA.0001/wacom_led' wordt '00BA'."""
    return d.split(':')[-1][:4].upper()


def vind_tablet(linkshandig=None):
    """Zoekt het tablet op en onthoudt naam, maat en stand. Geeft de map van de schermpjes, of None."""
    global NAAM, TABLET, LINKS
    d = oled_dir()
    if not d:
        return None
    if WAYLAND and not CINTIQ:
        TABLET = MODELLEN[usb_nummer(d)]
        LINKS = _wl().linkshandig(usb_nummer(d), linkshandig)
        return d
    r = subprocess.run(['xsetwacom', 'list', 'devices'], capture_output=True, text=True).stdout
    m = re.search(r'^(.*%s.*?)Pad pad' % ('(?:30A|Companion)' if CINTIQ else 'Intuos4'), r, re.M)
    if not m or NAAM_PEN not in r:
        return None
    NAAM = m[1]
    PENNEN[:] = [p for p in ('Pen stylus', 'Pen eraser', 'Pen cursor') if NAAM + p in r]
    if CINTIQ:
        return d
    TABLET = MODELLEN[usb_nummer(d)]
    r = subprocess.run(['xsetwacom', 'get', NAAM + NAAM_PEN, 'Rotate'], capture_output=True, text=True).stdout
    LINKS = r.strip().lower() == 'half' if linkshandig is None else linkshandig
    if linkshandig is not None and (r.strip().lower() == 'half') != linkshandig:
        for p in PENNEN:
            xset(p, 'Rotate', 'half' if linkshandig else 'none')
    return d


NAAM_PEN = 'Pen stylus'


def xset(apparaat, *args):
    r = subprocess.run(['xsetwacom', 'set', NAAM + apparaat, *map(str, args)],
                       capture_output=True, text=True)
    if r.returncode or r.stderr.strip():
        print('xsetwacom', apparaat, args, r.stderr.strip(), flush=True)


def oled_dir():
    """De map van de schermpjes, of op de Companion die van het tablet zelf."""
    if CINTIQ:
        return next(iter(glob.glob(COMPANION)), None)
    for nr in MODELLEN:
        d = glob.glob('/sys/bus/hid/drivers/wacom/0003:056A:%s.*/wacom_led' % nr)
        if d:
            return d[0]
    return None


def breek(tekst, breedte):
    """Verdeelt een te lange tekst over twee regels, na een streepje, plus of spatie."""
    if breedte(tekst) <= 62:
        return tekst
    keuzes = [(tekst[:i + 1].strip(), tekst[i + 1:].strip()) for i, c in enumerate(tekst) if c in ' -+']
    keuzes = [k for k in keuzes if all(k)]
    return '\n'.join(min(keuzes, key=lambda k: max(map(breedte, k)))) if keuzes else tekst


# De icoontjes van Wacom zelf, beeldpunt voor beeldpunt afgelezen van het schermpje van een Intuos4.
ICOON_INFO = """
.....###.....
....#...#....
...#.....#...
...#.....#...
...#.....#...
....#...#....
.....###.....
.............
.............
##########...
#........#...
#........#...
####.....#...
...#.....#...
...#.....#...
...#.....#...
...#.....#...
...#.....#...
...#.....#...
...#.....#...
...#.....#...
####.....####
#...........#
#...........#
#...........#
#############
"""

ICOON_HAND = """
...........#............
..........#.#...........
.........#...#...##.....
....##...#...#..#..#....
...#..#..#...#..#..#....
...#...#.#...#.#...#....
...#...#.#...#.#...#....
...#....##...#.#..#..##.
....#...##....#...#.#..#
....#....#....#..#.#...#
.....#...#....#..#.#...#
.##..#...........##...#.
#..#..#..........#....#.
#...#.#..............#..
#....#...............#..
.#...................#..
.#..................#...
..#.................#...
...#...............#....
....#..............#....
.....#.............#....
......#...........#.....
.......#..........#.....
........#........#......
.........#......#.......
..........######........
"""


# Eigen icoontjes voor de knop die het menu van het bureaublad opent.
# De logo's van Linux Mint, Tux, Debian en Cinnamon zijn verkleind uit de pictogrammen van Papirus
# en Numix-Circle (beide GPL-3.0); de merken zelf horen bij hun eigenaars.
ICOON_BLAD = """
....................######...
................####.#...###.
..............##.....#......#
............##.......#......#
..........##.........#...#..#
..........#....#....#..##...#
........##.....#....#.#.....#
.......#.......#....##......#
.......#.......#...#..####.#.
......#..#.....#.##.......##.
.....#...#.....##.........#..
.....#...#....###.........#..
....#....#...#...###.....#...
....#....#..#.......##..#....
...#.....###............#....
...#.....##...........##.....
...#...##..###.......#.......
...#..#.......##....##.......
...###............##.........
...#............##...........
..#.###.....####.............
.#....######.................
.#...........................
#............................
"""

ICOON_RASTER = """
#######..#######..#######
#.....#..#.....#..#.....#
#.....#..#.....#..#.....#
#.....#..#.....#..#.....#
#.....#..#.....#..#.....#
#.....#..#.....#..#.....#
#######..#######..#######
.........................
.........................
#######..#######..#######
#.....#..#.....#..#.....#
#.....#..#.....#..#.....#
#.....#..#.....#..#.....#
#.....#..#.....#..#.....#
#.....#..#.....#..#.....#
#######..#######..#######
.........................
.........................
#######..#######..#######
#.....#..#.....#..#.....#
#.....#..#.....#..#.....#
#.....#..#.....#..#.....#
#.....#..#.....#..#.....#
#.....#..#.....#..#.....#
#######..#######..#######
"""

ICOON_LIJST = """
######################
######################
######################
......................
......................
......................
......................
......................
######################
######################
######################
......................
......................
......................
......................
......................
######################
######################
######################
"""

ICOON_VENSTER = """
######################..............
#.......#............#..............
#.......#............#..............
#.#####.#..########..#..............
#.......#............#..............
#.......#............#..............
#.......#............#..............
#.#####.#..########..#..............
#.......#............#..............
#.......#............#..............
#.......#............#..............
#.#####.#..########..#..............
#.......#............#..............
#.......#............#..............
#.......#............#..............
#.#####.#..########..#..............
#.......#............#..............
#.......#............#..............
#.......#............#..............
######################..............
....................................
....................................
####################################
#####..............................#
#####..............................#
####################################
"""

ICOON_MINT = """
..........########..........
........##........##........
......##............##......
.....#................#.....
....#..................#....
...#.###................#...
..#..###.................#..
..#..###....#########....#..
.#...###...###########....#.
.#...###..#############...#.
#....###..###..###..###....#
#....###..###..###..###....#
#....###..###..###..###....#
#....###..###..###..###....#
#....###..###..###..###....#
#....###..###..###..###....#
#....###..###..###..###....#
#....###............###....#
.#...####..........####...#.
.#....################....#.
..#...################...#..
..#.....############.....#..
...#....................#...
....#..................#....
.....#................#.....
......##............##......
........##........##........
..........########..........
"""

ICOON_TUX = """
..........####..........
.........######.........
........########........
.......##..##..##.......
.......#.##..##.#.......
.......#........#.......
.......#..####..#.......
.......#.######.#.......
.......#..####..#.......
......###..##..###......
......###......###......
......###......###......
.....####......####.....
....#####......#####....
....####........####....
...#####........#####...
...####..........####...
...................#....
...###...........#...#..
..#####..........#..##..
.######.........#######.
.#######........########
.########.......########
.########.......#######.
##########.####.######..
.#########.####.#####...
.....#####.####.####....
.......#...##...........
"""

ICOON_DEBIAN = """
.........#########........
.......##############.....
.....##################...
....######.........######.
...#####.............#####
..###.................####
.###...................##.
.##..........####......###
###........##..........###
##.........#............##
##........#............###
##........#............##.
##........#............##.
##........##..........##..
##.........##........##...
##..........###....###....
###..........#######......
.###......................
..##......................
..###.....................
...##.....................
....##....................
.....##...................
......###.................
........###...............
..........##..............
"""

ICOON_CINNAMON = """
..........########..........
........############........
......################......
.....#####........#####.....
....####............####....
...####..............####...
..####................####..
..###..................###..
.###....................###.
.###....................###.
###..........##..........###
###.........###....##....###
###........#####..####...###
###.......#####..#####...###
###.......#####.#######..###
###......#####..########.###
###.....######.#############
###....#####################
.###..#####################.
.###.######################.
..########################..
..########################..
...######################...
....####################....
.....##################.....
......################......
........############........
..........########..........
"""


def icoon(tekening):
    """Een tekening van # en . midden op een schermpje van 64 bij 32."""
    rijen = tekening.split()
    im = Image.new('L', (64, 32), 0)
    x0, y0 = (64 - len(rijen[0])) // 2, (32 - len(rijen)) // 2
    for y, rij in enumerate(rijen):
        for x, c in enumerate(rij):
            if c == '#':
                im.putpixel((x0 + x, y0 + y), 255)
    return im


# naam: (omschrijving, tekening). Op een knop staat dan ':naam' in plaats van tekst.
ICONEN = {'info': (T('Instellingen'), ICOON_INFO), 'hand': (T('Pannen'), ICOON_HAND),
          'blad': (T('Blad'), ICOON_BLAD), 'raster': (T('Raster'), ICOON_RASTER),
          'lijst': (T('Lijst'), ICOON_LIJST), 'venster': (T('Menuvenster'), ICOON_VENSTER),
          'mint': ('Linux Mint', ICOON_MINT), 'tux': ('Tux', ICOON_TUX), 'debian': ('Debian', ICOON_DEBIAN),
          'cinnamon': ('Cinnamon', ICOON_CINNAMON)}
# Tot versie 1.9 kreeg een knop een icoontje als de tekst precies deze standaardnaam was.
OUDE_NAMEN = {T('Instel-lingen'): 'info', T('Pannen'): 'hand'}


def icoon_van(tekst):
    """De naam van het icoontje op deze knop, of None als er tekst op staat."""
    if tekst.startswith(':') and tekst[1:] in ICONEN:
        return tekst[1:]
    return OUDE_NAMEN.get(tekst)


def oled_plaatje(tekst):
    naam = icoon_van(tekst)
    if naam:
        return icoon(ICONEN[naam][1])
    im = Image.new('L', (64, 32), 0)
    dr = ImageDraw.Draw(im)
    dr.fontmode = '1'           # geen vervaging, dus scherpe lijnen van 1 pixel
    for size in range(LETTER, 7, -1):
        f = ImageFont.truetype(FONT, size)
        t2 = breek(tekst.strip(), lambda t: dr.textlength(t, font=f))
        l, t, r, b = dr.multiline_textbbox((0, 0), t2, font=f, spacing=1, align='center')
        if r - l <= 62 and b - t <= 31:
            break
    dr.multiline_text(((64 - r + l) // 2 - l, (32 - b + t) // 2 - t), t2, font=f, fill=255,
                      spacing=1, align='center')
    return im


def oled_beeld(tekst):
    im = oled_plaatje(tekst)
    if LINKS:
        im = im.rotate(180)
    p = im.load()
    # elk blok van 64 bytes is twee beeldlijnen, van rechts naar links
    return bytes((p[63 - x, y] >> 4) | (p[63 - x, y + 1] & 0xF0)
                 for y in range(0, 32, 2) for x in range(64))


def toetsnaam(combi):
    """'Control_L+Shift_L+z' wordt 'Ctrl + Shift + Z'."""
    mooi = {'Control_L': 'Ctrl', 'Shift_L': 'Shift', 'Alt_L': 'Alt', 'Super_L': 'Super', 'Next': 'Page Down',
            'Prior': 'Page Up', 'bracketleft': '[', 'bracketright': ']', 'space': T('Spatie'), 'plus': '+', 'minus': '-',
            'KP_Add': 'Num +', 'KP_Subtract': 'Num −', 'Return': 'Enter', 'w4': T('wiel omhoog'), 'w5': T('wiel omlaag'),
            'VolOmhoog': T('harder'), 'VolOmlaag': T('zachter')}
    return ' + '.join(mooi.get(t, t.upper() if len(t) == 1 else t.replace('XF86', '')) for t in combi.split('+') if t)


def omschrijving(knop):
    _, actie, waarde = knop
    if actie == 'toets' and waarde == 'Super_L':
        return next(a[1] for a in ACTIES if a[0] == 'startmenu')
    if actie == 'toets':
        return toetsnaam(waarde) or T('Niets')
    if actie == 'commando':
        return T('Start ') + waarde
    return next((a[1] for a in ACTIES if a[0] == actie), T('Niets'))


class Venster(Gtk.Window):
    """Zwevend venster dat de focus bij het programma laat."""
    def __init__(self):
        super().__init__(type=Gtk.WindowType.POPUP)
        self.set_app_paintable(True)
        v = self.get_screen().get_rgba_visual()
        if v:
            self.set_visual(v)
        self.connect('draw', self.teken)

    def vlak(self, cr, w, h):
        cr.set_operator(0); cr.paint(); cr.set_operator(2)
        cr.set_source_rgba(.1, .1, .12, .93)

    def teken(self, _, cr):
        pass


class Melding(Venster):
    def __init__(self):
        super().__init__()
        self.label = Gtk.Label(margin=24)
        self.add(self.label)
        self.timer = None

    def teken(self, _, cr):
        a = self.get_allocation()
        self.vlak(cr, a.width, a.height)
        cr.rectangle(0, 0, a.width, a.height); cr.fill()

    def toon(self, markup, sec):
        self.weg()
        self.label.set_markup('<span foreground="white">%s</span>' % markup)
        self.label.show(); self.resize(1, 1)
        maat = self.get_preferred_size()[1]
        w, h = maat.width, maat.height
        d = Gdk.Display.get_default()
        px, py = cursor()
        g = d.get_monitor_at_point(px, py).get_geometry()
        self.move(g.x + (g.width - w) // 2, g.y + g.height - h - 90)
        self.show()
        self.timer = GLib.timeout_add(int(sec * 1000), self._tijd)

    def _tijd(self):
        self.timer = None
        self.hide()

    def weg(self):
        if self.timer:
            GLib.source_remove(self.timer); self.timer = None
        self.hide()


class Radiaal(Venster):
    R = 170
    def __init__(self, kies):
        super().__init__()
        self.kies, self.over, self.keuzes = kies, -1, MENU
        self.set_default_size(2 * self.R, 2 * self.R)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.POINTER_MOTION_MASK)
        self.connect('button-press-event', self.klik)
        self.connect('motion-notify-event', self.beweeg)

    def wissel(self):
        if self.get_visible():
            return self.hide()
        x, y = cursor()
        self.over = -1
        self.move(x - self.R, y - self.R); self.show()

    def vak(self, e):
        dx, dy = e.x - self.R, e.y - self.R
        d = math.hypot(dx, dy)
        if d < 45 or d > self.R:
            return -1
        return round((math.atan2(dy, dx) + math.pi / 2) / (math.pi / 4)) % 8

    def beweeg(self, _, e):
        self.over = self.vak(e); self.queue_draw()

    def klik(self, _, e):
        i = self.vak(e); self.hide()
        if i >= 0:
            GLib.timeout_add(120, lambda: self.kies(self.keuzes[i][1]) and False)

    def teken(self, _, cr):
        R = self.R
        self.vlak(cr, 2 * R, 2 * R)
        for i, (naam, _t) in enumerate(self.keuzes):
            m = i * math.pi / 4 - math.pi / 2
            cr.set_source_rgba(*((*kleur.vlak(), .96) if i == self.over else (.1, .1, .12, .93)))
            cr.new_path()
            cr.arc(R, R, R - 2, m - .38, m + .38); cr.arc_negative(R, R, 46, m + .36, m - .36)
            cr.close_path(); cr.fill_preserve()
            cr.set_source_rgb(.45, .45, .5); cr.set_line_width(1); cr.stroke()
            cr.set_source_rgb(1, 1, 1); cr.set_font_size(13)
            naam = naam.replace(' ', '\n', 1)
            for n, regel in enumerate(naam.split('\n')):
                e = cr.text_extents(regel)
                cr.move_to(R + 112 * math.cos(m) - e.width / 2,
                           R + 112 * math.sin(m) + 5 + 15 * n - 7 * naam.count('\n'))
                cr.show_text(regel)
        cr.set_source_rgba(.1, .1, .12, .93); cr.new_path(); cr.arc(R, R, 42, 0, 7); cr.fill()
        cr.set_source_rgb(1, 1, 1)
        cr.move_to(R - cr.text_extents(T('Sluiten')).width / 2, R + 5); cr.show_text(T('Sluiten'))


class Intuos:
    def __init__(self):
        self.cfg = laad()
        self.actief, self.gezet = {}, {}
        self.app, self.precisie = 'standaard', False
        self.vers = False
        self.voor, self.wachters = True, []     # voor: deze gebruiker zit nu achter het scherm
        self.tijdelijk, self.muis = None, None      # keuze via de knoppen, tot een ander programma anders wil
        self.sch_nu = None
        for sein in ('monitors-changed', 'size-changed'):
            Gdk.Screen.get_default().connect(sein, self.schermen_veranderd)
        self.modus = {}             # ringfunctie per programma
        self.stap, self.neer, self.pad = 0, 0, None
        self.melding, self.menu = Melding(), Radiaal(self.stuur)
        self.rust, self.gebaren, self.pen_ids = Vingerrust(), gebaren(), []
        if self.gebaren:
            self.gebaren.connect('changed::enabled', lambda *_: self.pen_dichtbij())
        self.open_invoer()
        GLib.timeout_add_seconds(2, self.bewaak)
        self.volg_sessie()
        self.kijk = Gio.File.new_for_path(CONFIG).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None)
        self.kijk.connect('changed', self.gewijzigd)
        self.bewaak()
        self.venster_gewisseld()

    # --- wat onder Wayland anders gaat
    def open_invoer(self):
        self.d = display.Display()
        self.root = self.d.screen().root
        self.A_ACTIEF = self.d.intern_atom('_NET_ACTIVE_WINDOW')
        self.root.change_attributes(event_mask=X.PropertyChangeMask)
        self.xi = self.d.query_extension('XInputExtension').major_opcode
        self.d.xinput_query_version()
        self.root.xinput_select_events([(xinput.AllMasterDevices,
                                         xinput.RawKeyPressMask | xinput.RawKeyReleaseMask
                                         | xinput.RawButtonPressMask | xinput.RawButtonReleaseMask)])
        self.d.flush()
        GLib.io_add_watch(self.d.fileno(), GLib.IO_IN, lambda *a: self.verwerk())
        GLib.timeout_add(500, self.verwerk)     # vangt op wat al in de wachtrij stond

    def vind(self):
        return vind_tablet(self.cfg['linkshandig'])

    def begin(self):
        if not CINTIQ:
            xset('Pad pad', 'Button', 1, 'key XF86Launch9')
            xset('Pad pad', 'AbsWheelUp', 'key XF86Launch4')
            xset('Pad pad', 'AbsWheelDown', 'key XF86LaunchB')
        xset('Pen stylus', 'Button', 1, 'button +1')
        self.pen_id = pen_apparaat(self.d, NAAM + 'Pen stylus')
        gum = pen_apparaat(self.d, NAAM + 'Pen eraser') if self.gebaren else None
        self.pen_ids = [i for i in (self.pen_id, gum) if i is not None]
        if self.pen_ids:
            self.root.xinput_select_events([(i, xinput.PropertyEventMask) for i in self.pen_ids])
            self.d.flush()
        self.pen_dichtbij()
        self.pen_nu = self.pen_knoppen = None
        self.pen_gewisseld()

    # --- pennen
    def pen_dichtbij(self):
        """Pen of gum komt of gaat, of de gebaren gaan aan of uit: vingers wel of niet laten rusten."""
        if self.gebaren:
            self.rust.zet(self.voor and self.gebaren.get_boolean('enabled'),
                          any(pen_stand(self.d, i) for i in self.pen_ids))

    def pen_gewisseld(self):
        """Een pen komt bij het tablet: zijn knoppen instellen en onthouden dat hij er was."""
        stand = pen_stand(self.d, self.pen_id, True) if self.pen_id is not None else None
        if not stand:
            return
        serie, soort = stand
        log = pen_log()
        if log['pennen'].get(serie, {}).get('soort') != soort or log.get('laatst') != serie:
            ander = log.get('laatst') not in (serie, None)
            log['pennen'][serie] = {'soort': soort}
            log['laatst'] = serie
            if ander:
                self.melding.toon('<span size="x-large">%s</span>'
                                  % GLib.markup_escape_text(pen_naam(self.cfg, serie, log)), 1.5)
            try:
                with open(PENLOG + '.nieuw', 'w') as f:
                    json.dump(log, f)
                os.replace(PENLOG + '.nieuw', PENLOG)
            except OSError as fout:
                print(PENLOG, fout, flush=True)
        self.pen_nu = serie
        knoppen = []
        for i, k in enumerate(self.pen_knop(i) for i in range(2)):
            if k is None:
                knoppen.append('button +%d' % (i + 2))
            elif k[0] == 'toets':
                knoppen.append('key ' + ' '.join('+' + t for t in k[1].split('+')) if k[1] else 'button 0')
            elif k[0] == 'pan':
                knoppen.append('pan')
            else:
                knoppen.append('button +%d' % PEN_SEIN[i])
        if knoppen != self.pen_knoppen:
            self.pen_knoppen = knoppen
            for i, x in enumerate(knoppen):
                xset('Pen stylus', 'Button', i + 2, x)

    def pen_knop(self, i):
        """Eigen actie [soort, waarde] van penknop i van de huidige pen, of None."""
        return (self.cfg['pennen'].get(self.pen_nu or '', {}).get('knoppen') or [None, None])[i]

    def knop_instellen(self, oled, actie):
        xset('Pad pad', 'Button', (X_KNOP_CINTIQ if CINTIQ else X_KNOP)[oled], actie)

    def pan(self, neer):
        xset('Pen stylus', 'Button', 1, PAN.get(self.app, 'pan') if neer else 'button +1')

    def houd(self, combi, neer):
        """Alleen voor Wayland; onder X11 regelt xsetwacom de toetsen."""

    def opruimen(self):
        self.rust.los()
        if self.pad:
            xset('Pen stylus', 'Button', 1, 'button +1')
            self.tijdelijk, self.muis = None, None
            self.map(dwing=True)

    # --- slaapstand en gebruikerswissel
    def volg_sessie(self):
        """Laat systemd-logind melden wanneer de computer wakker wordt of de gebruiker wisselt."""
        Gdk.Display.get_default().get_default_seat().connect('device-added', lambda *_: self.herstel())
        L, M = 'org.freedesktop.login1', '/org/freedesktop/login1'
        try:
            self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)

            def roep(pad, iface, naam, arg):
                return self.bus.call_sync(L, pad, iface, naam, arg, None, 0, 5000, None).unpack()[0]
            self.bus.signal_subscribe(L, L + '.Manager', 'PrepareForSleep', M, None, 0, self.slaap)
            gebr = roep(M, L + '.Manager', 'GetUser', GLib.Variant('(u)', (os.getuid(),)))
            sessie = roep(gebr, 'org.freedesktop.DBus.Properties', 'Get',
                          GLib.Variant('(ss)', (L + '.User', 'Display')))[1]
            self.bus.signal_subscribe(L, 'org.freedesktop.DBus.Properties', 'PropertiesChanged', sessie,
                                      L + '.Session', 0, self.sessie)
            self.voor = roep(sessie, 'org.freedesktop.DBus.Properties', 'Get',
                             GLib.Variant('(ss)', (L + '.Session', 'Active')))
        except GLib.Error as e:
            print(T('logind niet bereikbaar:'), e.message, flush=True)

    def slaap(self, _bus, _van, _pad, _iface, _sein, arg):
        if not arg.unpack()[0]:         # False betekent: wakker geworden
            print(time.strftime('%H:%M:%S'), T('wakker uit slaapstand'), flush=True)
            self.herstel()

    def sessie(self, _bus, _van, _pad, _iface, _sein, arg):
        nieuw = arg.unpack()[1].get('Active')
        if nieuw is None or nieuw == self.voor:
            return
        self.voor = nieuw
        self.pen_dichtbij()         # een andere gebruiker moet het aanraakscherm kunnen gebruiken
        print(time.strftime('%H:%M:%S'), T('gebruiker terug') if nieuw else T('andere gebruiker actief'), flush=True)
        if nieuw:
            self.herstel()

    def herstel(self, *_):
        """Stelt alles opnieuw in, en herhaalt dat: kort na het ontwaken laat het tablet soms beeldjes vallen."""
        for w in self.wachters:
            GLib.source_remove(w)
        self.wachters = [GLib.timeout_add(ms, self._herstel) for ms in (1500, 6000, 20000, 60000)]
        self.vers = True            # bij de eerste knopdruk gaan de beeldjes nog een keer mee
        return True

    def _herstel(self):
        self.wachters.pop(0)
        if self.pad and self.voor:
            if os.path.exists(self.pad) and self.vind():
                self.alles()
            else:
                self.pad = None         # tablet is er nog niet; bewaak() pakt het op
        return False

    # --- tablet instellen
    def bewaak(self):
        """Stelt het tablet in bij de start en na opnieuw aansluiten."""
        p = oled_dir()
        if p != self.pad and self.voor:
            if p is None:
                self.pad = None
            elif (CINTIQ or os.access(p + '/button7_rawimg', os.W_OK)
                  and os.access(p + '/status_led0_select', os.W_OK)) and self.vind():
                self.pad = p
                self.alles()
        return True

    def alles(self):
        self.gezet, self.precisie = {}, False
        self.begin()
        self.pas_toe()
        print(time.strftime('%H:%M:%S'), T('tablet ingesteld'), flush=True)

    def ververs(self):
        """Stuurt alleen de beeldjes, de helderheid en het lampje opnieuw."""
        self.gezet = {k: v for k, v in self.gezet.items() if k != 'licht' and k[0] != 'tekst'}
        self.pas_toe()
        return False

    def pas_toe(self):
        """Zet knoppen, schermpjes en lampje goed voor het actieve programma."""
        self.menu.keuzes = self.cfg['menu']
        if not self.pad or not self.voor:
            return
        sch = self.scherm()
        if sch != self.sch_nu:
            self.sch_nu, self.tijdelijk, self.muis, self.precisie = sch, None, None, False
        if not self.precisie:
            self.map()
        for plek, oled in enumerate(volgorde()):
            tekst, actie, waarde = self.knoppen()[plek]
            if actie == 'toets' and waarde:
                x = 'key ' + ' '.join('+' + t for t in waarde.split('+'))
            else:
                x = 'key +' + SEIN[plek]
            if self.gezet.get(('knop', plek)) != x:
                self.gezet['knop', plek] = x
                self.knop_instellen(oled, x)
            if not CINTIQ and self.gezet.get(('tekst', plek)) != tekst:
                self.gezet['tekst', plek] = tekst
                self.schrijf('button%d_rawimg' % oled, oled_beeld(tekst))
        if CINTIQ:
            return
        if self.gezet.get('licht') != self.cfg['helderheid']:
            self.gezet['licht'] = self.cfg['helderheid']
            self.schrijf('buttons_luminance', b'%d' % self.cfg['helderheid'])
        self.lampje()

    def profiel(self):
        pr = self.cfg['programmas']
        return pr.get(self.app) or pr['standaard']

    def knoppen(self):
        return self.profiel()['knoppen'] or self.cfg['programmas']['standaard']['knoppen']

    def gewijzigd(self, *_):
        GLib.timeout_add(150, self.herlaad)

    def herlaad(self):
        c = laad()
        if c != self.cfg:
            self.cfg = c
            self.app = None
            if self.pad and c['linkshandig'] is not None and c['linkshandig'] != LINKS:
                self.vind()
                self.gezet = {}
            self.venster_gewisseld()
            if getattr(self, 'pen_id', None) is not None:
                self.pen_knoppen = None
                self.pen_gewisseld()
            print(T('instellingen herladen'), flush=True)
        return False

    def ringstand(self):
        """De gekozen ringfunctie; slaat uitgezette functies over."""
        ring, m = self.profiel()['ring'], self.modus.get(self.app, 0)
        for n in range(4):
            if ring[(m + n) % 4]:
                return ring, (m + n) % 4
        return ring, 0

    def schrijf(self, naam, data):
        try:
            with open(os.path.join(self.pad, naam), 'wb') as f:
                f.write(data)
        except (OSError, TypeError) as e:
            print(T('schrijven'), naam, e, flush=True)

    def lampje(self):
        # gedraaid tablet: het bovenste lampje is fysiek nummer 3
        m = self.ringstand()[1]
        self.schrijf('status_led0_select', b'%d' % (3 - m if LINKS else m))

    def scherm(self):
        return self.profiel().get('scherm') or self.cfg['scherm']

    def doel(self):
        return echt_doel(self.tijdelijk or self.scherm()['doel'])

    def map(self, punt=None, dwing=False):
        """Verbindt het tablet met het gekozen schermvlak."""
        sch = self.scherm()
        muis = not CINTIQ and (sch['modus'] == 'muis' if self.muis is None else self.muis)
        w, h, x, y = doelvlak('alles' if muis else self.doel(), sch['deel'])
        l, t, r, o = tabletvlak(sch['vlak'], w, h, sch['verhouding'] and not muis)
        if LINKS:
            l, t, r, o = 1 - r, 1 - o, 1 - l, 1 - t
        vlak = [round(l * TABLET[0]), round(t * TABLET[1]), round(r * TABLET[0]), round(o * TABLET[1])]
        if CINTIQ:
            vlak, punt = VLAK_CINTIQ, None
        if punt and not muis:   # halve snelheid, met de cursor op zijn plek
            w, h, x, y = w // 2, h // 2, (x + punt[0]) // 2, (y + punt[1]) // 2
        nieuw = (vlak, w, h, x, y, muis)
        if self.gezet.get('map') == nieuw and not dwing:
            return
        self.gezet['map'] = nieuw
        for pen in PENNEN:
            if pen != 'Pen cursor':
                xset(pen, 'Mode', 'Relative' if muis else 'Absolute')
            xset(pen, 'Area', *vlak)
            xset(pen, 'MapToOutput', '%dx%d+%d+%d' % (w, h, x, y))

    def wissel_scherm(self):
        lijst = [d for d, _ in doelen() if d in self.scherm()['wissel'] or not self.scherm()['wissel']]
        lijst = lijst or ['alles']
        nu = self.doel()
        self.tijdelijk = lijst[(lijst.index(nu) + 1) % len(lijst)] if nu in lijst else lijst[0]
        self.precisie, self.muis = False, False
        self.map()

    def pen_naam(self):
        if self.gezet.get('map', [False])[-1]:
            return T('Muismodus')
        return dict(doelen()).get(self.doel(), T('Deel van het scherm') if self.doel() == 'deel' else T('Alle schermen'))

    def schermen_veranderd(self, *_):
        GLib.timeout_add(2000, lambda: self.pad and self.map(dwing=True) and False)

    # --- X
    def verwerk(self):
        while self.d.pending_events():
            e = self.d.next_event()
            if e.type == X.PropertyNotify and e.atom == self.A_ACTIEF:
                self.venster_gewisseld()
            elif e.type == 35 and getattr(e, 'extension', 0) == self.xi and isinstance(e.data, bytes):
                if e.evtype == xinput.PropertyEvent:
                    van = struct.unpack_from('=H', e.data, 0)[0]
                    if van in self.pen_ids:
                        self.pen_dichtbij()
                    if van == self.pen_id:
                        self.pen_gewisseld()
                    continue
                code = struct.unpack_from('=I', e.data, 6)[0]
                if e.evtype in (xinput.RawKeyPress, xinput.RawKeyRelease):
                    wat = CODES.get(code)
                else:
                    wat = 'pen%d' % PEN_SEIN.index(code) if code in PEN_SEIN else None
                if wat is not None:
                    self.sein(wat, e.evtype in (xinput.RawKeyPress, xinput.RawButtonPress))
        return True

    def actief_programma(self):
        try:
            a = self.root.get_full_property(self.A_ACTIEF, X.AnyPropertyType)
            k = self.d.create_resource_object('window', a.value[0]).get_wm_class() if a and a.value[0] else ()
            return ' '.join(k or ()).lower()
        except Exception:
            return ''

    def venster_gewisseld(self):
        k = self.actief_programma()
        app = next((n for n, pr in self.cfg['programmas'].items()
                    if n != 'standaard' and pr['zoek'].lower() in k), 'standaard')
        if app != self.app:
            self.app = app
            self.pas_toe()

    def sein(self, wat, neer):
        """Vertaalt een knop naar zijn actie; loslaten hoort bij de actie van het indrukken."""
        if self.vers and neer:
            self.vers = False
            GLib.idle_add(self.ververs)
        if isinstance(wat, int) or wat in ('pen0', 'pen1'):
            if neer:
                self.actief[wat] = (self.knoppen()[wat][1:] if isinstance(wat, int)
                                    else self.pen_knop(int(wat[3])) or ('niets', ''))
            actie, waarde = self.actief.get(wat, ('niets', ''))
        else:
            actie, waarde = wat, ''
        self.toets(actie, neer, waarde)

    def stuur(self, combi):
        """Stuurt een toetscombinatie of wielstap naar het actieve programma."""
        acties = []
        for t in combi.split('+'):
            if t in ('w1', 'w2', 'w3', 'w4', 'w5'):
                acties.append((X.ButtonPress, X.ButtonRelease, int(t[1])))
            else:
                acties.append((X.KeyPress, X.KeyRelease, self.d.keysym_to_keycode(keysym(t))))
        for neer, _, c in acties:
            xtest.fake_input(self.d, neer, c)
        for _, op, c in reversed(acties):
            xtest.fake_input(self.d, op, c)
        self.d.flush()

    # --- knoppen
    def toets(self, wat, neer, waarde=''):
        ring, m = self.ringstand()
        if wat == 'pan':
            self.pan(neer)
        elif wat == 'toets':
            self.houd(waarde, neer)
        elif wat == 'precisie':
            self.doe_precisie(neer)
        elif not neer:
            return
        elif wat in ('w2', 'w3'):
            self.stuur(wat)
        elif wat == 'dubbel':
            self.stuur('w1')
            self.stuur('w1')
        elif wat in ('commando', 'venster'):
            opdracht = ['sh', '-c', waarde] if wat == 'commando' else ['/usr/bin/python3', VENSTER]
            if wat == 'venster' or waarde.strip():
                GLib.spawn_async(opdracht, flags=GLib.SpawnFlags.SEARCH_PATH)
        elif wat in ('links', 'rechts') and ring[m]:
            self.stap += 1
            if self.stap >= ring[m][3]:
                self.stap = 0
                self.stuur(ring[m][1 if wat == 'links' else 2])
        elif wat == 'ring' and ring[m]:
            for _ in range(4):
                m = (m + 1) % 4
                if ring[m]:
                    break
            self.modus[self.app], self.stap = m, 0
            self.lampje()
            self.melding.toon('<span size="x-large">Ring: %s</span>' % GLib.markup_escape_text(T(ring[m][0])), 1.5)
        elif wat == 'scherm':
            self.wissel_scherm()
            self.melding.toon('<span size="x-large">Pen: %s</span>' % self.pen_naam(), 1.5)
        elif wat == 'muis':
            self.muis = not self.gezet['map'][-1]
            self.precisie = False
            self.map()
            self.melding.toon('<span size="x-large">Pen: %s</span>' % self.pen_naam(), 1.5)
        elif wat == 'menu':
            self.menu.wissel()
        elif wat == 'info':
            if self.melding.get_visible():
                self.melding.weg()
            else:
                regels = ['%d.  %s' % (i + 1, GLib.markup_escape_text(omschrijving(k))) for i, k in enumerate(self.knoppen())]
                r = ['%s %s' % ('●' if i == m else '○', GLib.markup_escape_text(T(f[0]))) for i, f in enumerate(ring) if f]
                if CINTIQ:
                    regels = ['%s:  %s' % (p, GLib.markup_escape_text(omschrijving(k)))
                              for p, k in zip(PLEKKEN_CINTIQ, self.knoppen())]
                uitleg = '' if CINTIQ else '<b>Ring</b>\n%s\n\n' % '\n'.join(r)
                self.melding.toon('<big><b>%s</b> %s\n%s\n\n%s<b>Pen</b>\n%s</big>'
                                  % (T('Knoppen'), T('(boven naar beneden)'), '\n'.join(regels), uitleg,
                                     self.pen_naam()), 8)

    def doe_precisie(self, neer):
        """Kort tikken zet precisie aan of uit; vasthouden werkt zolang je drukt."""
        if neer:
            self.neer = time.monotonic()
            if self.precisie:
                self.precisie, self.neer = False, 0
                self.map()
            else:
                self.precisie = True
                q = self.root.query_pointer()
                self.map((q.root_x, q.root_y))
        elif self.precisie and self.neer and time.monotonic() - self.neer > .4:
            self.precisie = False
            self.map()


def handtekening(map_):
    """Welke programmabestanden er zijn en wanneer ze veranderd zijn."""
    return sorted((f, os.stat(f).st_mtime_ns) for f in glob.glob(os.path.join(map_, '*.py')))


def bewaak_update(doe, map_=None, wacht=3000):
    """Roept doe() aan als de programmabestanden veranderen, bijvoorbeeld na een update van
    het pakket. Wacht eerst tot er een tijdje niets meer verandert: dpkg zet de bestanden één
    voor één neer. Geeft de bewaker terug; die moet blijven bestaan."""
    map_ = map_ or os.path.dirname(os.path.abspath(__file__))
    begin = handtekening(map_)
    klok = []

    def kijk():
        klok.clear()
        if handtekening(map_) != begin and os.path.exists(os.path.join(map_, 'intuos4.py')):
            doe()
        return False

    def veranderd(*_):
        if klok:
            GLib.source_remove(klok.pop())
        klok.append(GLib.timeout_add(wacht, kijk))
    m = Gio.File.new_for_path(map_).monitor_directory(Gio.FileMonitorFlags.NONE, None)
    m.connect('changed', veranderd)
    return m


def main():
    slot = open(os.path.join(os.environ.get('XDG_RUNTIME_DIR', '/tmp'), 'intuos4.lock'), 'w')
    try:
        fcntl.flock(slot, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit(T('intuos4 draait al'))
    if WAYLAND and CINTIQ:
        sys.exit(T('De Cintiq Companion werkt alleen onder X11.'))
    t = _wl().IntuosWayland() if WAYLAND else Intuos()

    def stop():
        t.opruimen()
        Gtk.main_quit()
    def bijgewerkt():
        print(T('programma bijgewerkt, opnieuw starten'), flush=True)
        t.opruimen()
        # het slot gaat vanzelf open: Python opent bestanden met close-on-exec
        os.execv(sys.executable, [sys.executable, '-u', os.path.abspath(__file__)] + sys.argv[1:])
    bewaker = bewaak_update(bijgewerkt)   # noqa: F841  (moet blijven bestaan)
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGHUP, t.herstel)
    for s in (signal.SIGTERM, signal.SIGINT):
        GLib.unix_signal_add(GLib.PRIORITY_HIGH, s, stop)
    Gtk.main()


if __name__ == '__main__':
    import intuos4          # als gewone module, zodat wayland.py dezelfde gegevens deelt
    intuos4.main()
