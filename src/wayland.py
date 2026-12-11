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

MUIS = {'w1': e.BTN_LEFT, 'w2': e.BTN_MIDDLE, 'w3': e.BTN_RIGHT}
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
SCRIPT_ACTIEF = "let w = global.display.focus_window; w ? w.get_wm_class() || '' : ''"


def lees_eval(r):
    """Het antwoord van Cinnamon, of None."""
    try:
        return json.loads(r[1]) if r and r[0] else None
    except ValueError:
        return None


def cinnamon(script):
    return lees_eval(roep(*CINNAMON, GLib.Variant('(s)', (script,))))


def cursor():
    p = cinnamon('global.get_pointer().slice(0, 2)')
    return (p[0], p[1]) if p else None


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
        alle = [c for c in range(1, 249)] + list(MUIS.values())
        try:
            self.uit = evdev.UInput({e.EV_KEY: alle, e.EV_REL: [e.REL_X, e.REL_Y, e.REL_WHEEL, e.REL_WHEEL_HI_RES]},
                                    name='intuos4-linux')
        except (OSError, evdev.UInputError) as fout:
            self.uit = None
            print(T('geen toegang tot uinput, knoppen kunnen geen toetsen sturen:'), fout, flush=True)
        GLib.timeout_add(700, self.kijk_venster)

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
                self.open_oog(evdev.InputDevice(pen), self.lees_pen)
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
        """Pannen buiten tekenprogramma's: de pen omhoog of omlaag bewegen scrollt."""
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
        for c in codes:
            if c in ('w4', 'w5'):
                if neer:
                    r = 1 if c == 'w4' else -1
                    self.uit.write(e.EV_REL, e.REL_WHEEL, r)
                    self.uit.write(e.EV_REL, e.REL_WHEEL_HI_RES, 120 * r)
            else:
                self.uit.write(e.EV_KEY, c, neer)
            self.uit.syn()

    def stuur(self, combi):
        c = self.codes(combi)
        self.druk(c, 1)
        self.druk(c[::-1], 0)

    def houd(self, combi, neer):
        if neer and combi and combi not in self.vast:
            self.vast[combi] = self.codes(combi)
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
        w, h, *_ = kern.doelvlak(doel, sch['deel'])
        l, t, r, o = kern.tabletvlak(sch['vlak'], w, h, sch['verhouding'])
        s = staat().get(doel)
        for sleutel, waarde in (('mapping', GLib.Variant('s', 'relative' if muis else 'absolute')),
                                ('keep-aspect', GLib.Variant('b', False)),
                                ('output', GLib.Variant('as', s[:3] if s else ['', '', ''])),
                                ('area', GLib.Variant('ad', [l, 1 - r, t, 1 - o]))):
            if st.get_value(sleutel) != waarde:
                st.set_value(sleutel, waarde)

    def doe_precisie(self, neer):
        if neer:
            self.melding.toon(T('<span size="x-large">Precisie werkt niet onder Wayland</span>'), 2)

    def opruimen(self):
        self.sluit()
        if self.uit:
            self.uit.close()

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
        if k is not None and k.lower() != self.klasse:
            self.klasse = k.lower()
            self.venster_gewisseld()

    def actief_programma(self):
        return self.klasse
