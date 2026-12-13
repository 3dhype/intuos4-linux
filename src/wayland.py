# SPDX-License-Identifier: GPL-3.0-or-later
"""De Wayland-kant: knoppen lezen via evdev, toetsen sturen via uinput, schermtoewijzing via het bureaublad.

Onder Wayland mag een programma niet bij andere vensters. Het actieve programma en de cursorplek komen daarom van
Cinnamon zelf. Op een ander bureaublad gelden de instellingen voor alle programma's.
"""
import glob, json, os, time
import intuos4 as kern         # eerst: die kiest de versie van GTK
from gi.repository import Gdk, Gio, GLib
import evdev
from evdev import ecodes as e
from taal import T

PENSOORTEN = (e.BTN_TOOL_PEN, e.BTN_TOOL_RUBBER, e.BTN_TOOL_BRUSH, e.BTN_TOOL_PENCIL, e.BTN_TOOL_AIRBRUSH)
MUIS = {'w1': e.BTN_LEFT, 'w2': e.BTN_MIDDLE, 'w3': e.BTN_RIGHT}
# Cinnamon vertelt een venster pas dat Ctrl, Shift of Alt ingedrukt is als er nog een toets volgt. Voor het wiel en de
# pen sturen we daarom een lege toets mee, die programma's niet zien.
HULPTOETSEN = (e.KEY_LEFTCTRL, e.KEY_RIGHTCTRL, e.KEY_LEFTSHIFT, e.KEY_RIGHTSHIFT, e.KEY_LEFTALT, e.KEY_RIGHTALT)
LEEG = e.KEY_UNKNOWN
EIGEN = 'intuos4-linux'        # naam van ons nagemaakte toetsenbord met muis
VOLGMAAT = 65536               # zoveel stappen heeft de muis die met de pen meeloopt over het hele bureaublad
_bus = None


# ------------------------------------------------------------------ bureaublad
def roep(dienst, pad, iface, naam, arg=None, wacht=800):
    global _bus
    try:
        _bus = _bus or Gio.bus_get_sync(Gio.BusType.SESSION)
        return _bus.call_sync(dienst, pad, iface, naam, arg, None, Gio.DBusCallFlags.NO_AUTO_START, wacht, None).unpack()
    except GLib.Error:
        return None


CINNAMON = ('org.Cinnamon', '/org/Cinnamon', 'org.Cinnamon', 'Eval')
SCRIPT_ACTIEF = ("let f = global.display.focus_window; "
                 "[f ? f.get_wm_class() || '' : '', global.get_pointer().slice(0, 2), "
                 "global.get_window_actors().filter(a => a.visible).map(a => a.meta_window).map(w => { "
                 "let r = w.get_frame_rect(); "
                 "return [r.x, r.y, r.width, r.height, w.get_client_type() == 0 ? w.get_client_pid() : 0]; })]")


def lees_eval(r):
    """Het antwoord van Cinnamon, of None."""
    try:
        return json.loads(r[1]) if r and r[0] else None
    except ValueError:
        return None


def cinnamon(script):
    return lees_eval(roep(*CINNAMON, GLib.Variant('(s)', (script,))))


# Onder Wayland hebben de muis en de pen elk een eigen cursor. Pop-ups horen bij de cursor die het laatst bewoog.
_pen = None             # plek van de pen op het scherm, of None als de muis daarna nog bewoog
_muis = None            # laatst bekende plek van de muiscursor
_bewoog = False         # de pen bewoog sinds de laatste keer kijken


def dichtbij(p, q):
    return bool(p and q) and abs(p[0] - q[0]) <= 3 and abs(p[1] - q[1]) <= 3


def volg_muis(m):
    """Verwerkt de plek van de muiscursor: wie bewoog het laatst, de muis of de pen?"""
    global _pen, _muis, _bewoog
    if m and not dichtbij(m, _muis):
        if _muis and not _bewoog:
            _pen = None
        _muis = m
    _bewoog = False


def muisplek():
    p = cinnamon('global.get_pointer().slice(0, 2)')
    return (p[0], p[1]) if p else None


def cursor():
    m = muisplek()
    volg_muis(m)
    return _pen or m


def zet_muis(x, y):
    """Zet de muiscursor op een plek. Geeft False als het bureaublad dat niet kan."""
    global _muis
    r = roep(*CINNAMON, GLib.Variant('(s)', ('global.set_pointer(%d, %d)' % (x, y),)))
    if not (r and r[0]):
        return False
    _muis = (x, y)
    return True


def echte_muis():
    """Is er een muis of touchpad aangesloten, naast onze eigen nagemaakte?"""
    return cinnamon("imports.gi.Clutter.get_default_backend().get_default_seat().list_devices()"
                    ".some(d => [0, 5].includes(d.get_device_type()) && d.get_device_name() != '%s')" % EIGEN) is not False


def rand():
    """De hoek rechtsonder: daar valt de muiscursor op een paar beeldpunten na buiten het scherm."""
    b, h, x, y = max((s[3] for s in staat().values()), key=lambda v: v[2] + v[0], default=(0, 0, 0, 0))
    return (x + b - 1, y + h - 1) if b else None


def bureaubladvlak():
    """Het hele bureaublad: (x, y, b, h)."""
    v = [s[3] for s in (_staat or staat()).values()]        # niet steeds navragen: dit loopt mee met elke beweging
    if not v:
        return 0, 0, 0, 0
    x0, y0 = min(p[2] for p in v), min(p[3] for p in v)
    return x0, y0, max(p[2] + p[0] for p in v) - x0, max(p[3] + p[1] for p in v) - y0


def penplek(x, y, vlak, scherm):
    """Van tabletcoördinaat naar schermplek: vlak is het tabletdeel (0 tot 1), scherm is (b, h, x, y)."""
    if kern.LINKS:
        x, y = kern.TABLET[0] - x, kern.TABLET[1] - y
    (l, t, r, o), (b, h, sx, sy) = vlak, scherm
    fx = min(1, max(0, (x / kern.TABLET[0] - l) / (r - l)))
    fy = min(1, max(0, (y / kern.TABLET[1] - t) / (o - t)))
    return round(sx + fx * (b - 1)), round(sy + fy * (h - 1))


_chromium = {}          # {pid: draait dit programma op Chromium?}


def chromium(pid):
    """Chromium geeft de pen onder Cinnamon geen cursor: het vraagt die alleen via cursor-shape, en dat mist Cinnamon."""
    if pid <= 0:
        return False
    if pid not in _chromium:
        try:
            map_ = os.path.dirname(os.readlink('/proc/%d/exe' % pid))
            _chromium[pid] = any(os.path.exists(w + map_ + '/chrome_100_percent.pak') for w in ('', '/proc/%d/root' % pid))
        except OSError:
            return False
    return _chromium[pid]


def zonder_cursor(plek, lijst):
    """Ligt er op deze plek een Chromium-venster bovenop? None als er geen venster ligt. Het voorste staat achteraan."""
    for x, y, b, h, pid in reversed(lijst):
        if x <= plek[0] < x + b and y <= plek[1] < y + h:
            return chromium(pid)
    return None


def vensters():
    return set(cinnamon('global.get_window_actors().map(a => a.meta_window).filter(w => w.window_type == 0)'
                        '.map(w => w.get_wm_class()).filter(k => k)') or [])


_staat, _staat_tijd = {}, 0


def staat():
    """Schermen volgens het bureaublad: {aansluiting: (merk, model, serienummer, (b, h, x, y))}.

    Het bureaublad antwoordt soms traag of niet; dan geldt het laatste antwoord.
    """
    global _staat, _staat_tijd
    if time.monotonic() - _staat_tijd > 3:
        for naam in ('cinnamon.Muffin', 'gnome.Mutter'):
            r = roep('org.%s.DisplayConfig' % naam, '/org/%s/DisplayConfig' % naam.replace('.', '/'),
                     'org.%s.DisplayConfig' % naam, 'GetCurrentState', wacht=3000)
            if r:
                _staat = lees_staat(r)
                break
        _staat_tijd = time.monotonic()
    return _staat


def lees_staat(r):
    maat = {}
    for (aansl, *_), modi, _ in r[1]:
        for m in modi:
            if m[6].get('is-current'):
                maat[aansl] = m[1], m[2]
    uit = {}
    for x, y, schaal, draai, _, schermen, _ in r[2]:
        for aansl, merk, model, serie in schermen:
            if aansl in maat:
                b, h = maat[aansl][::-1] if draai % 2 else maat[aansl]
                uit[aansl] = merk, model, serie, (round(b / schaal), round(h / schaal), x, y)
    return uit


def monitorlijst():
    return [(a, s[3]) for a, s in staat().items()]


def tabletvlak(b, h, verhouding):
    """Het tabletdeel (0 tot 1) dat het bureaublad gebruikt voor een scherm van b bij h.

    Een zelf gekozen deel kan niet: libinput slaat 'area' over bij een tablet zonder scherm. 'keep-aspect' werkt wel
    en neemt bij een breed scherm de bovenste strook, bij een smal scherm de linkerstrook.
    """
    if not verhouding:
        return 0, 0, 1, 1
    r = kern.TABLET[0] / kern.TABLET[1] * h / b
    return (0, 0, 1 / r, 1) if r > 1 else (0, 0, 1, r)


def bureaublad(nummer):
    """De tabletinstellingen van het bureaublad, of None."""
    for naam in (('cinnamon', 'gnome') if 'cinnamon' in os.environ.get('XDG_CURRENT_DESKTOP', '').lower()
                 else ('gnome',)):
        schema = 'org.%s.desktop.peripherals.tablet' % naam
        if Gio.SettingsSchemaSource.get_default().lookup(schema, True):
            return Gio.Settings.new_with_path(
                schema, '/org/%s/desktop/peripherals/tablets/056a:%s/' % (naam, nummer.lower()))
    return None


def linkshandig(nummer, keuze):
    st = bureaublad(nummer)
    if not st:
        return bool(keuze)
    if keuze is not None and st.get_boolean('left-handed') != keuze:
        st.set_boolean('left-handed', keuze)
    return st.get_boolean('left-handed')


# ------------------------------------------------------------------ invoer
class Ring:
    """Maakt van de ringstand (1 t/m 71, 0 is los) stapjes: negatief is linksom, positief rechtsom."""
    def __init__(self):
        self.vorig = None

    def stapjes(self, stand):
        vorig, self.vorig = self.vorig, stand or None
        if not stand or vorig is None:
            return 0
        d = (stand - vorig + 36) % 72 - 36
        return d if abs(d) <= 18 else 0


def zoek_invoer(soort):
    """Het evdev-pad van 'Pad' of 'Pen' van de Intuos4."""
    for p in sorted(glob.glob('/sys/class/input/event*/device/name')):
        with open(p) as f:
            naam = f.read().strip()
        if 'Intuos4' in naam and naam.endswith(' ' + soort):
            return '/dev/input/' + p.split('/')[4]
    return None


def toetscode(naam):
    """Evdev-code van een toets in de huidige toetsenbordindeling, of 0."""
    sym = kern.keysym(naam)
    if not sym:
        return 0
    km = Gdk.Keymap.get_for_display(Gdk.Display.get_default())
    ok, keys = km.get_entries_for_keyval(sym)
    keys = sorted((k.level, k.group, k.keycode) for k in keys) if ok else []
    return keys[0][2] - 8 if keys else 0


class IntuosWayland(kern.Intuos):
    def open_invoer(self):
        self.ogen, self.ring, self.vast = [], Ring(), {}     # ogen: [(apparaat, GLib-bron)]
        self.pen_y, self.pan_aan, self.gemeld, self.klasse = None, False, False, ''
        self.pen_xy, self.pen_vlak, self.muis_bij = [None, None], None, None
        self.pen_bij = self.pen_was = False     # de pen is binnen bereik van het tablet
        self.thuis, self.klok = None, None      # waar de muiscursor na het lenen weer heen moet
        self.lijst, self.mee, self.punt_neer = [], False, False     # mee: de muiscursor loopt met de pen mee
        self.erfenis = False    # de pencursor van het vorige programma blijft staan tot de pen wordt opgetild
        alle = [c for c in range(1, 249)] + list(MUIS.values())
        try:
            self.uit = evdev.UInput({e.EV_KEY: alle, e.EV_REL: [e.REL_X, e.REL_Y, e.REL_WHEEL, e.REL_WHEEL_HI_RES]},
                                    name=EIGEN)
        except (OSError, evdev.UInputError) as fout:
            self.uit = None
            print(T('geen toegang tot uinput, knoppen kunnen geen toetsen sturen:'), fout, flush=True)
        try:
            as_ = evdev.AbsInfo(0, 0, VOLGMAAT - 1, 0, 0, 0)
            self.volger = evdev.UInput({e.EV_KEY: list(MUIS.values()), e.EV_ABS: [(e.ABS_X, as_), (e.ABS_Y, as_)]},
                                       name=EIGEN)
        except (OSError, evdev.UInputError):
            self.volger = None
        GLib.timeout_add(700, self.kijk_venster)
        GLib.timeout_add_seconds(3, self.begin_muis)

    # --- apparaat openen en sluiten
    def vind(self):
        self.sluit()
        d = super().vind()
        pad, pen = zoek_invoer('Pad'), zoek_invoer('Pen')
        if not d or not pad:
            return None
        try:
            app = evdev.InputDevice(pad)
            app.grab()          # anders reageert het bureaublad ook op de knoppen
            self.open_oog(app, self.lees_pad)
            if pen:
                app = evdev.InputDevice(pen)
                self.pen_bij = self.pen_was = any(c in PENSOORTEN for c in app.active_keys())
                self.open_oog(app, self.lees_pen)
        except OSError as fout:
            self.sluit()
            if not self.gemeld:
                self.gemeld = True
                print(T('geen toegang tot het tablet:'), fout, flush=True)
            return None
        return d

    def open_oog(self, app, functie):
        app_bron = GLib.io_add_watch(app.fd, GLib.IO_IN | GLib.IO_HUP | GLib.IO_ERR,
                                     lambda *_: self.lees(app, functie))
        self.ogen.append((app, app_bron))

    def sluit(self):
        for app, bron in self.ogen:
            GLib.source_remove(bron)
            app.close()
        self.ogen = []
        self.los()

    def los(self):
        """Laat alle toetsen los die nog ingedrukt zijn."""
        for codes in list(self.vast.values()):
            self.druk(codes[::-1], 0)
        self.vast, self.pan_aan, self.ring = {}, False, Ring()

    def lees(self, app, functie):
        try:
            for ev in app.read():
                functie(ev.type, ev.code, ev.value)
            return True
        except BlockingIOError:
            return True
        except OSError:         # tablet losgehaald, of een andere gebruiker is aan de beurt
            self.ogen = [(a, b) for a, b in self.ogen if a is not app]
            app.close()
            self.sluit()
            self.pad = None
            return False

    def sessie(self, *a):
        super().sessie(*a)
        if not self.voor:
            self.sluit()
            self.pad = None
        # terug: bewaak() ziet dat het tablet er weer is

    def lees_pad(self, soort, code, waarde):
        if soort == e.EV_KEY and e.BTN_0 <= code <= e.BTN_0 + 8 and waarde in (0, 1):
            n = code - e.BTN_0
            self.sein('ring' if n == 0 else kern.volgorde().index(n - 1), waarde == 1)
        elif soort == e.EV_ABS and code == e.ABS_WHEEL:
            d = self.ring.stapjes(waarde)
            for _ in range(abs(d)):
                self.sein('rechts' if d > 0 else 'links', True)

    def lees_pen(self, soort, code, waarde):
        """Onthoudt waar de pen is. Pannen buiten tekenprogramma's: de pen omhoog of omlaag bewegen scrollt."""
        global _pen, _bewoog
        if soort == e.EV_ABS and code in (e.ABS_X, e.ABS_Y):
            self.pen_xy[code == e.ABS_Y] = waarde
        elif soort == e.EV_KEY and code in PENSOORTEN:
            self.pen_bij = waarde == 1
        elif soort == e.EV_KEY and code == e.BTN_TOUCH:
            self.punt_neer = waarde == 1
        elif soort == e.EV_SYN and self.pen_bij != self.pen_was:
            self.pen_was = self.pen_bij
            self.erfenis = self.erfenis and self.pen_bij
            self.wissel_cursor()
        if soort == e.EV_SYN and self.pen_bij and self.pen_vlak and None not in self.pen_xy:
            plek = penplek(*self.pen_xy, *self.pen_vlak)
            if not dichtbij(plek, _pen):
                _pen, _bewoog = plek, True
            self.volg_pen(plek)
        if soort != e.EV_ABS or code != e.ABS_Y or not self.pan_aan:
            return
        if self.pen_y is None:
            self.pen_y = waarde
        stap = kern.TABLET[1] // 30
        n = int((waarde - self.pen_y) / stap)
        if n:
            self.pen_y += n * stap
            omhoog = (n > 0) != kern.LINKS      # slepen naar beneden toont wat erboven staat
            for _ in range(abs(n)):
                self.stuur('w4' if omhoog else 'w5')

    # --- toetsen sturen
    def codes(self, combi):
        uit = []
        for t in combi.split('+'):
            c = MUIS.get(t) or (t if t in ('w4', 'w5') else toetscode(t))
            if not c:
                print(T('toets onbekend:'), t, flush=True)
                return []
            uit.append(c)
        return uit

    def druk(self, codes, neer):
        if not self.uit:
            return
        for i, c in enumerate(codes):
            if c in ('w4', 'w5'):
                if neer:
                    r = 1 if c == 'w4' else -1
                    self.uit.write(e.EV_REL, e.REL_WHEEL, r)
                    self.uit.write(e.EV_REL, e.REL_WHEEL_HI_RES, 120 * r)
            else:
                self.uit.write(e.EV_KEY, c, neer)
            self.uit.syn()
            if neer and c in HULPTOETSEN and (codes[i + 1:] or ['w4'])[0] in (*MUIS.values(), 'w4', 'w5'):
                for op_neer in (1, 0):
                    self.uit.write(e.EV_KEY, LEEG, op_neer)
                    self.uit.syn()

    def volg_pen(self, plek):
        """Laat de muiscursor met de pen meelopen boven vensters waar de pen geen eigen cursor heeft."""
        global _muis
        if not self.volger or self.punt_neer:   # tijdens slepen of selecteren mag de muis er niet tussen komen
            return
        zonder = zonder_cursor(plek, self.lijst)
        if zonder is False:
            self.erfenis = True
        mee = bool(zonder) and not self.erfenis     # anders staan er twee cursors
        if mee and plek != _muis:
            x0, y0, b, h = bureaubladvlak()
            if not b or not h:
                return
            self.volger.write(e.EV_ABS, e.ABS_X, int((plek[0] - x0 + .5) * VOLGMAAT / b))
            self.volger.write(e.EV_ABS, e.ABS_Y, int((plek[1] - y0 + .5) * VOLGMAAT / h))
            self.volger.syn()
            _muis = self.muis_bij = plek
        if self.mee and not mee and not echte_muis():
            self.thuis = rand()
            self.straks_terug()
        self.mee = mee

    def muis_naar_pen(self):
        """Wiel en muisklikken gaan naar de muiscursor; die hoort dus eerst bij de pen te staan."""
        cursor()
        plek = _pen
        if not self.uit or not plek:
            return
        self.straks_terug()
        if dichtbij(plek, self.muis_bij) and dichtbij(plek, _muis):
            return
        if not self.thuis:
            self.thuis = _muis if echte_muis() else rand()
        if self.verplaats(plek):
            self.muis_bij = plek

    def verplaats(self, plek):
        if not zet_muis(*plek):
            return False
        for d in (-1, 1):           # pas na een echte beweging kijkt het bureaublad welk venster eronder ligt
            self.uit.write(e.EV_REL, e.REL_X, d)
            self.uit.syn()
        return True

    def wissel_cursor(self):
        """Zonder muis neemt de muiscursor het over als de pen weg is: het bureaublad wist dan de pencursor."""
        if not self.uit or echte_muis():
            return
        if self.pen_bij:        # meteen wegzetten zou de pencursor wissen, die het bureaublad nu juist opbouwt
            self.thuis = rand()
            self.straks_terug()
            return
        cursor()
        if _pen and self.verplaats(_pen):
            self.muis_bij, self.thuis = _pen, None

    def straks_terug(self):
        if self.klok:
            GLib.source_remove(self.klok)
        self.klok = GLib.timeout_add(500, self.zet_terug)

    def zet_terug(self):
        """Zet de geleende muiscursor weer weg, anders staan er twee cursors in beeld."""
        if self.pan_aan or any(t in MUIS for combi in self.vast for t in combi.split('+')):
            return True
        cursor()
        blijf = self.mee or not self.pen_bij and not echte_muis()       # dan is dit de enige cursor
        if _pen and self.thuis and self.uit and not blijf:  # anders gebruikt iemand de muis nu zelf
            self.verplaats(self.thuis)
        self.klok = self.thuis = self.muis_bij = None
        return False

    def begin_muis(self):
        """Zonder muis staat de muiscursor anders de hele tijd naast die van de pen in beeld."""
        if self.pen_bij:
            self.wissel_cursor()
        return False

    def stuur(self, combi):
        c = self.codes(combi)
        if not self.pan_aan and any(t in MUIS or t in ('w4', 'w5') for t in combi.split('+')):
            self.muis_naar_pen()
        self.druk(c, 1)
        self.druk(c[::-1], 0)

    def houd(self, combi, neer):
        if neer and combi and combi not in self.vast:
            self.vast[combi] = self.codes(combi)
            if any(t in MUIS for t in combi.split('+')):
                self.muis_naar_pen()
            self.druk(self.vast[combi], 1)
        elif not neer and combi in self.vast:
            self.druk(self.vast.pop(combi)[::-1], 0)

    def pan(self, neer):
        combi = {'inkscape': 'w2', 'blender': 'Shift_L+w2'}.get(self.app) or ('space' if self.app in kern.PAN else '')
        if not neer:
            for c in ('space', 'w2', 'Shift_L+w2'):
                self.houd(c, False)
            self.pan_aan = False
        elif combi and self.app != 'standaard':
            self.houd(combi, True)
        else:
            self.muis_naar_pen()
            self.pan_aan, self.pen_y = True, None

    # --- de rest
    def begin(self):
        pass

    def knop_instellen(self, oled, actie):
        pass

    def map(self, punt=None, dwing=False):
        """Schermtoewijzing via de tabletinstellingen van het bureaublad."""
        st = bureaublad(kern.usb_nummer(self.pad)) if self.pad else None
        sch = self.scherm()
        muis = sch['modus'] == 'muis' if self.muis is None else self.muis
        self.gezet['map'] = (muis,)
        if not st:
            return
        doel = 'alles' if self.doel() == 'deel' else self.doel()
        scherm = kern.doelvlak(doel, sch['deel'])
        self.pen_vlak = None if muis else (tabletvlak(*scherm[:2], sch['verhouding']), scherm)
        s = staat().get(doel)
        uitgang = GLib.Variant('as', s[:3] if s else ['', '', ''])
        if st.get_value('output') != uitgang:
            st.set_boolean('keep-aspect', False)    # Cinnamon rekent de verhouding alleen uit als deze verandert
        for sleutel, waarde in (('mapping', GLib.Variant('s', 'relative' if muis else 'absolute')),
                                ('output', uitgang),
                                ('area', GLib.Variant('ad', [0, 0, 0, 0])),
                                ('keep-aspect', GLib.Variant('b', sch['verhouding']))):
            if st.get_value(sleutel) != waarde:
                st.set_value(sleutel, waarde)

    def doe_precisie(self, neer):
        if neer:
            self.melding.toon(T('<span size="x-large">Precisie werkt niet onder Wayland</span>'), 2)

    def opruimen(self):
        self.sluit()
        if self.klok:
            GLib.source_remove(self.klok)
            self.zet_terug()
        for app in (self.uit, self.volger):
            if app:
                app.close()

    def kijk_venster(self):
        """Vraagt Cinnamon welk programma vooraan staat, zonder erop te wachten."""
        global _bus
        if self.voor and self.pad:
            try:
                _bus = _bus or Gio.bus_get_sync(Gio.BusType.SESSION)
                _bus.call(*CINNAMON, GLib.Variant('(s)', (SCRIPT_ACTIEF,)), None,
                          Gio.DBusCallFlags.NO_AUTO_START, 600, None, self.antwoord)
            except GLib.Error:
                pass
        return True

    def antwoord(self, bus, res):
        try:
            k = lees_eval(bus.call_finish(res).unpack())
        except GLib.Error:
            return
        if not k:
            return
        volg_muis(tuple(k[1]))
        self.lijst = k[2]
        if k[0].lower() != self.klasse:
            self.klasse = k[0].lower()
            self.venster_gewisseld()

    def actief_programma(self):
        return self.klasse
