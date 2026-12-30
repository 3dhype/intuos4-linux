#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Instellingenvenster voor de Wacom Intuos4 en Cintiq Companion. Wijzigingen werken na Toepassen."""
import gettext, json, math, os, sys, time
import cairo
sys.dont_write_bytecode = True
import intuos4 as kern
import kleur as thema
from gi.repository import Gtk, Gdk, GdkPixbuf, Gio, GLib
from PIL import Image
from Xlib import display
from taal import T

RINGKEUZES = [[T('Scrollen'), 'w4', 'w5', 2], [T('Zoomen (Ctrl + wiel)'), 'Control_L+w5', 'Control_L+w4', 3],
              [T('Zoomen (wiel)'), 'w5', 'w4', 3], [T('Zoomen (Alt + wiel)'), 'Alt_L+w5', 'Alt_L+w4', 3],
              [T('Tabbladen'), 'Control_L+Prior', 'Control_L+Next', 6], ['Volume', 'VolOmlaag', 'VolOmhoog', 3],
              [T('Lagen (Page Up/Down)'), 'Next', 'Prior', 5],
              [T('Lagen (Alt + [ ])'), 'Alt_L+bracketleft', 'Alt_L+bracketright', 5],
              [T('Penseelgrootte ([ ])'), 'bracketleft', 'bracketright', 2],
              [T('Ongedaan / opnieuw (Ctrl + Y)'), 'Control_L+z', 'Control_L+y', 6],
              [T('Ongedaan / opnieuw (Ctrl + Shift + Z)'), 'Control_L+z', 'Control_L+Shift_L+z', 6],
              [T('Canvas draaien (4 en 6)'), '4', '6', 3], [T('Beeld draaien (cijferblok)'), 'KP_4', 'KP_6', 3]]
# Gebaren van Cinnamon (zie cs_gestures.py daar); de namen komen uit de vertaling van Cinnamon zelf
GEBAAR_ACTIES = [('', 'Disabled'), ('WORKSPACE_NEXT', 'Switch to right workspace'),
                 ('WORKSPACE_PREVIOUS', 'Switch to left workspace'),
                 ('TOGGLE_EXPO', 'Show the workspace selector (Expo)'),
                 ('TOGGLE_OVERVIEW', 'Show the window selector (Scale)'), ('TOGGLE_DESKTOP', 'Show desktop'),
                 ('MINIMIZE', 'Minimize window'), ('MAXIMIZE', 'Maximize window'), ('CLOSE', 'Close window'),
                 ('FULLSCREEN', 'Make window fullscreen'), ('UNFULLSCREEN', 'Exit window fullscreen'),
                 ('WINDOW_WORKSPACE_NEXT', 'Move window to right workspace'),
                 ('WINDOW_WORKSPACE_PREVIOUS', 'Move window to left workspace'),
                 ('PUSH_TILE_UP', 'Push tile up'), ('PUSH_TILE_DOWN', 'Push tile down'),
                 ('PUSH_TILE_LEFT', 'Push tile left'), ('PUSH_TILE_RIGHT', 'Push tile right'),
                 ('VOLUME_UP', 'Volume up'), ('VOLUME_DOWN', 'Volume down'), ('TOGGLE_MUTE', 'Volume mute'),
                 ('MEDIA_PLAY_PAUSE', 'Toggle Play / Pause'), ('MEDIA_NEXT', 'Next track'),
                 ('MEDIA_PREVIOUS', 'Previous track'), ('ZOOM_IN', 'Zoom desktop in'),
                 ('ZOOM_OUT', 'Zoom desktop out'), ('EXEC', 'Run a command')]
GEBAAR_SOORTEN = [('swipe-left', T('Veeg naar links')), ('swipe-right', T('Veeg naar rechts')),
                  ('swipe-up', T('Veeg omhoog')), ('swipe-down', T('Veeg omlaag')),
                  ('pinch-in', T('Knijp naar elkaar')), ('pinch-out', T('Spreid uit elkaar')), ('tap', T('Tik'))]
MODS = {'Control_R': 'Control_L', 'Shift_R': 'Shift_L', 'Alt_R': 'Alt_L', 'Super_R': 'Super_L', 'Meta_L': 'Alt_L',
        'Control_L': 'Control_L', 'Shift_L': 'Shift_L', 'Alt_L': 'Alt_L', 'Super_L': 'Super_L'}
VOLG = ['Control_L', 'Shift_L', 'Alt_L', 'Super_L']


class Opnemer(Gtk.Dialog):
    """Vraagt om een toetscombinatie op het toetsenbord."""
    def __init__(self, ouder):
        super().__init__(title=T('Toetsen kiezen'), transient_for=ouder, modal=True)
        self.add_button(T('Annuleren'), Gtk.ResponseType.CANCEL).set_can_focus(False)
        self.set_default_size(380, -1)
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=24, margin_bottom=12)
        kop = Gtk.Label()
        kop.set_markup('<b>%s</b>' % T('Druk op de toets of combinatie'))
        self.lbl = Gtk.Label(label='…')
        self.lbl.get_style_context().add_class('title-1')
        self.lbl.set_markup('<span size="xx-large">…</span>')
        for w in (kop, self.lbl, grijs(T('Voor alleen Shift, Ctrl of Alt: druk die in en laat los.'), xalign=.5,
                                       justify=Gtk.Justification.CENTER)):
            v.pack_start(w, False, False, 0)
        self.get_content_area().add(v)
        self.in_, self.combi = [], ''
        self.connect('key-press-event', self.neer)
        self.connect('key-release-event', self.los)
        self.connect('map-event', self.grijp)
        self.show_all()

    def grijp(self, *_):
        self.get_display().get_default_seat().grab(self.get_window(), Gdk.SeatCapabilities.KEYBOARD,
                                                   True, None, None, None)

    def naam(self, e):
        km = Gdk.Keymap.get_for_display(self.get_display())
        _, sym, *_r = km.translate_keyboard_state(e.hardware_keycode, 0, e.group)
        return Gdk.keyval_name(sym) or ''

    def klaar(self, delen):
        self.get_display().get_default_seat().ungrab()
        self.combi = '+'.join([m for m in VOLG if m in delen] + [d for d in delen if d not in VOLG])
        self.response(Gtk.ResponseType.OK)

    def neer(self, _, e):
        n = self.naam(e)
        m = MODS.get(n)
        if m:
            if m not in self.in_:
                self.in_.append(m)
            self.lbl.set_markup('<span size="xx-large">%s</span>'
                                % GLib.markup_escape_text(kern.toetsnaam('+'.join(self.in_)) + ' + …'))
        elif n and kern.keysym(n):
            self.klaar(self.in_ + [n])
        return True

    def los(self, _, e):
        if self.in_ and MODS.get(self.naam(e)):
            self.klaar(list(self.in_))
        return True

    @classmethod
    def vraag(cls, ouder):
        d = cls(ouder)
        ok = d.run() == Gtk.ResponseType.OK
        d.get_display().get_default_seat().ungrab()
        combi = d.combi
        d.destroy()
        return combi if ok else None


def x_vensters():
    """De programma's die nu open zijn."""
    klassen = set()
    try:
        d = display.Display()
        lijst = d.screen().root.get_full_property(d.intern_atom('_NET_CLIENT_LIST'), 0)
        for w in lijst.value:
            try:
                k = d.create_resource_object('window', w).get_wm_class()
            except Exception:
                continue
            if k:
                klassen.add(k[1])
        d.close()
    except Exception as e:
        print(e)
    return klassen


def plaatje(tekst, b=102, h=54):
    im = Image.new('L', (68, 36), 60)
    im.paste(kern.oled_plaatje(tekst), (2, 2))
    im = im.convert('RGB').resize((b, h), Image.LANCZOS)
    return GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(im.tobytes()), GdkPixbuf.Colorspace.RGB,
                                           False, 8, b, h, 3 * b)


def grijs(tekst, **extra):
    """Uitleg in grijze letters, die afbreekt als hij te lang is."""
    extra = {'xalign': 0, 'max_width_chars': 78, **extra}
    l = Gtk.Label(label=tekst, wrap=True, **extra)
    l.get_style_context().add_class('dim-label')
    return l


def klein(tekst):
    """Klein grijs kopje boven een kolom."""
    l = Gtk.Label(xalign=0)
    l.set_markup('<small>%s</small>' % GLib.markup_escape_text(tekst))
    l.get_style_context().add_class('dim-label')
    return l


def scheiding(tekst):
    """Dunne lijn met een woordje in het midden."""
    h = Gtk.Box(spacing=8)
    for w, vul in ((Gtk.Separator(valign=Gtk.Align.CENTER), True), (klein(tekst), False),
                   (Gtk.Separator(valign=Gtk.Align.CENTER), True)):
        h.pack_start(w, vul, vul, 0)
    return h


class Sleepvlak(Gtk.DrawingArea):
    """Tekening op schaal waarin je met slepen een vlak kiest."""
    def __init__(self, ruimte, blokken, vlak, klaar=None, licht=None, hoogte=130, breedte=400,
                 kader=None, onder=None):
        super().__init__()
        self.ruimte, self.blokken, self.vlak, self.klaar, self.licht = ruimte, blokken, vlak, klaar, licht
        self.kader, self.onder = kader or ruimte, onder     # kader: alles wat getekend wordt; onder: achtergrond
        self.schaal = min(breedte / self.kader[2], hoogte / self.kader[3])
        self.set_size_request(round(self.kader[2] * self.schaal) + 4, round(self.kader[3] * self.schaal) + 4)
        self.set_halign(Gtk.Align.START)
        self.begin = None
        self.connect('draw', self.teken)
        if klaar:
            self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                            | Gdk.EventMask.BUTTON_MOTION_MASK)
            self.connect('button-press-event', self.neer)
            self.connect('motion-notify-event', self.beweeg)
            self.connect('button-release-event', self.los)

    def punt(self, e):
        x, y, b, h = self.ruimte
        return (min(max((e.x - 2) / self.schaal + self.kader[0], x), x + b),
                min(max((e.y - 2) / self.schaal + self.kader[1], y), y + h))

    def neer(self, _, e):
        self.begin, self.oud = self.punt(e), self.vlak

    def beweeg(self, _, e):
        if self.begin:
            (a, b), (c, d) = self.begin, self.punt(e)
            self.vlak = (min(a, c), min(b, d), abs(a - c), abs(b - d))
            self.queue_draw()

    def los(self, _, e):
        if not self.begin:
            return
        self.begin = None
        if self.vlak[2] < self.ruimte[2] * .04 or self.vlak[3] < self.ruimte[3] * .04:
            self.vlak = self.oud        # te klein, waarschijnlijk een losse klik
        elif self.vlak != self.oud:
            self.klaar(self.vlak)
        self.queue_draw()

    def teken(self, _, cr):
        k = self.schaal

        def blok(v):
            cr.rectangle((v[0] - self.kader[0]) * k + 2.5, (v[1] - self.kader[1]) * k + 2.5, v[2] * k - 1, v[3] * k - 1)
        if self.onder:
            self.onder(cr, self.kader[2] * k, self.kader[3] * k)
        cr.set_line_width(1)
        for v, naam in self.blokken:
            blok(v)
            cr.set_source_rgb(.16, .16, .18)
            cr.fill_preserve()
            cr.set_source_rgb(.5, .5, .55)
            cr.stroke()
        for v, vul in ((self.licht and self.licht(), .15), (self.vlak, .45)):
            if v:
                blok(v)
                cr.set_source_rgba(*thema.lijn(), vul)
                cr.fill_preserve()
                cr.set_source_rgb(*thema.lijn())
                cr.stroke()
        cr.set_source_rgb(1, 1, 1)
        cr.set_font_size(12)
        for v, naam in self.blokken:
            t = cr.text_extents(naam)
            cr.move_to((v[0] + v[2] / 2 - self.kader[0]) * k - t.width / 2, (v[1] + v[3] / 2 - self.kader[1]) * k + 5)
            cr.show_text(naam)


def rond(cr, x, y, b, h, r):
    cr.new_sub_path()
    for mx, my, a in ((x + b - r, y + r, -1), (x + b - r, y + h - r, 0), (x + r, y + h - r, 1), (x + r, y + r, 2)):
        cr.arc(mx, my, r, a * math.pi / 2, (a + 1) * math.pi / 2)
    cr.close_path()


def nummer(cr, n, x, y, r=9):
    """Rondje in de themakleur met een nummer."""
    cr.new_path()
    cr.arc(x, y, r, 0, 2 * math.pi)
    cr.set_source_rgb(*thema.bol())
    cr.fill()
    cr.set_source_rgb(1, 1, 1)
    cr.set_font_size(12)
    cr.move_to(x - 3.5, y + 4.5)
    cr.show_text(str(n))


def teken_tablet(knoppen, links):
    """Maakt een tekenfunctie voor de Intuos4: behuizing, knoppen, schermpjes en ring."""
    labels = [plaatje(k[0], 28, 14) for k in knoppen]

    def teken(cr, b, h):
        rond(cr, 2, 2, b, h, 13)
        cr.set_source_rgb(.1, .1, .11)
        cr.fill_preserve()
        cr.set_source_rgb(.36, .36, .4)
        cr.set_line_width(1.2)
        cr.stroke()
        strook = b * .19                # glanzende strook met de knoppen
        x0 = b - strook + 2 if links else 2
        rond(cr, x0 + 3, 6, strook - 6, h - 8, 9)
        cr.set_source_rgb(.05, .05, .06)
        cr.fill()
        mx, my, r = x0 + strook / 2, h / 2 + 2, h * .115
        vrij = h / 2 - r - 16           # ruimte boven en onder de ring
        for i, im in enumerate(labels):
            y = 10 + (i + .5) * vrij / 4 if i < 4 else my + r + 8 + (i - 3.5) * vrij / 4
            kb = strook - 28 - 18       # knop zit aan de buitenkant, schermpje aan de binnenkant
            kx, sx = (x0 + strook - 7 - kb, x0 + 8) if links else (x0 + 7, x0 + strook - 8 - 28)
            rond(cr, kx, y - vrij / 8 + 2, kb, vrij / 4 - 4, 3)
            cr.set_source_rgb(.24, .24, .27)
            cr.fill()
            Gdk.cairo_set_source_pixbuf(cr, im, sx, y - 7)
            cr.paint()
        cr.new_path()
        for straal, kleur in ((r, .27), (r * .5, .12), (r * .42, .33)):
            cr.arc(mx, my, straal, 0, 2 * math.pi)
            cr.set_source_rgb(kleur, kleur, kleur + .03)
            cr.fill()
        for i in range(4):              # de vier ledjes; het bovenste hoort bij functie 1
            cr.arc(mx + (-1 if links else 1) * (r + 5) * math.cos((i - 1.5) * .42),
                   my + (r + 5) * math.sin((i - 1.5) * .42), 1.8, 0, 2 * math.pi)
            cr.set_source_rgb(*((.55, .78, 1) if i == 0 else (.3, .3, .34)))
            cr.fill()
    return teken


class Pentekening(Gtk.DrawingArea):
    """Een Intuos4-pen van opzij, met nummers bij de punt, de twee knoppen en de gum."""
    def __init__(self):
        super().__init__()
        self.set_size_request(440, 74)
        self.set_halign(Gtk.Align.START)
        self.connect('draw', self.teken)

    def teken(self, _, cr):
        y = 50
        cr.set_line_width(1)
        cr.move_to(4, y)                                       # punt
        cr.line_to(40, y - 9)
        cr.line_to(40, y + 9)
        cr.close_path()
        cr.set_source_rgb(.55, .55, .58)
        cr.fill()
        for x0, x1, h, kleur in ((40, 200, 13, .13), (200, 386, 11, .2), (386, 420, 10, .32)):
            cr.rectangle(x0, y - h, x1 - x0, 2 * h)            # grip, huls, gum
            cr.set_source_rgb(kleur, kleur, kleur + .03)
            cr.fill_preserve()
            cr.set_source_rgb(.42, .42, .46)
            cr.stroke()
        for x in (128, 166):                                   # de twee knoppen op de grip
            cr.rectangle(x, y - 19, 30, 7)
            cr.set_source_rgb(.55, .55, .6)
            cr.fill()
        cr.set_font_size(12)
        for n, x, ty in ((1, 8, y - 8), (2, 143, y - 18), (3, 181, y - 18), (4, 404, y - 10)):
            cr.set_source_rgb(*thema.lijn())
            cr.move_to(x, ty - 2)
            cr.line_to(x, 16)
            cr.stroke()
            nummer(cr, n, x, 10)


def teken_companion(cr, actief=True, naam='', nummers=False):
    """Tekent de Cintiq Companion; één eenheid is één millimeter van de echte computer."""
    rond(cr, 1, 1, 373, 246, 13)
    cr.set_source_rgb(.1, .1, .11)
    cr.fill_preserve()
    cr.set_source_rgb(.4, .4, .44)
    cr.set_line_width(1.2)
    cr.stroke()
    cr.rectangle(*COMPANION_BEELD)
    cr.set_source_rgb(*(thema.vlak() if actief else (.16, .16, .19)))
    cr.fill_preserve()
    cr.set_source_rgb(*(thema.lijn() if actief else (.36, .36, .4)))
    cr.set_line_width(1)
    cr.stroke()
    midden_tekst(cr, naam, *COMPANION_BEELD)
    for y in (59.5, 79, 156.5, 176):                            # de losse knoppen
        rond(cr, 24, y, 20, 14.5, 2)
        cr.set_source_rgb(.24, .24, .27)
        cr.fill_preserve()
        cr.set_source_rgb(.4, .4, .44)
        cr.set_line_width(.6)
        cr.stroke()
    for straal, kleur in ((19.5, .24), (8.5, .1), (7, .3)):     # de cirkel met de middelste knop
        cr.new_path()
        cr.arc(34, 125, straal, 0, 2 * math.pi)
        cr.set_source_rgb(kleur, kleur, kleur + .03)
        cr.fill()
    cr.set_source_rgb(.75, .75, .8)
    for x, y in ((31.2, 122.2), (34.4, 122.2), (31.2, 125.4), (34.4, 125.4)):       # Windows-teken
        cr.rectangle(x, y, 2.5, 2.5)
        cr.fill()
    for hoek in range(4):                                       # pijltjes: boven, rechts, onder, links
        if nummers:
            break
        cr.save()
        cr.translate(34, 125)
        cr.rotate(hoek * math.pi / 2)
        cr.move_to(0, -16)
        cr.line_to(2.4, -12.5)
        cr.line_to(-2.4, -12.5)
        cr.close_path()
        cr.set_source_rgb(.6, .6, .65)
        cr.fill()
        cr.restore()


COMPANION_BEELD = 64, 41, 294, 165
COMPANION_PLEK = [(34, 66.7), (34, 86.2), (34, 111), (48, 125), (34, 139), (20, 125), (34, 163.7), (34, 183.2)]


def midden_tekst(cr, tekst, x, y, b, h):
    cr.select_font_face('sans-serif', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(12)
    m = cr.text_extents(tekst)
    cr.set_source_rgb(1, 1, 1)
    cr.move_to(x + (b - m.width) / 2, y + h / 2 + 4)
    cr.show_text(tekst)
    cr.new_path()


class Knoppentekening(Gtk.DrawingArea):
    """De knoppenkant van de Companion, uitvergroot, met dezelfde nummers als in de lijst ernaast."""
    X, Y, B, H, SCHAAL = 0, 46, 88, 157, 2.1

    def __init__(self):
        super().__init__()
        self.set_size_request(round(self.B * self.SCHAAL), round(self.H * self.SCHAAL))
        self.set_valign(Gtk.Align.CENTER)
        self.connect('draw', self.teken)

    def teken(self, _, cr):
        b, h, z = self.B * self.SCHAAL, self.H * self.SCHAAL, self.SCHAAL
        cr.rectangle(0, 0, b, h)
        cr.clip()
        cr.push_group()
        cr.save()
        cr.scale(z, z)
        cr.translate(-self.X, -self.Y)
        teken_companion(cr, nummers=True)
        cr.restore()
        for i, (x, y) in enumerate(COMPANION_PLEK):
            nummer(cr, i + 1, (x - self.X) * z, (y - self.Y) * z)
        cr.pop_group_to_source()
        loop = cairo.LinearGradient(b * .72, 0, b, 0)           # rechts loopt de tekening weg
        loop.add_color_stop_rgba(0, 0, 0, 0, 1)
        loop.add_color_stop_rgba(1, 0, 0, 0, 0)
        cr.mask(loop)


class Companiontekening(Gtk.DrawingArea):
    """De Companion met de schermen die eraan hangen. Het gekleurde scherm is waar de pen werkt; klik om te kiezen."""
    B2 = 170        # breedte van een los scherm

    def __init__(self, schermen, eigen, doel, kies):
        super().__init__()
        self.doel, self.kies, self.vakken, x = doel, kies, [], 0
        self.schaal = .92 if len(schermen) > 1 else 1.3
        hoogte = round(248 * self.schaal)
        for d, naam, (b, h, *_) in schermen:                    # van links naar rechts, zoals ze staan
            if d == eigen:
                vak = (x, 0, 375 * self.schaal, hoogte)
            else:
                vh = min(hoogte - 40, self.B2 * h / b)
                vb = vh * b / h
                vak = (x, (hoogte - vh - 24) / 2, vb, vh)
            self.vakken.append((d, naam, d == eigen, vak))
            x += vak[2] + 18
        self.set_size_request(round(x - 18), hoogte)
        self.set_halign(Gtk.Align.START)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.connect('draw', self.teken)
        self.connect('button-press-event', self.klik)

    def klik(self, _, e):
        for d, _naam, _eigen, (x, y, b, h) in self.vakken:
            if x <= e.x <= x + b and y <= e.y <= y + h and d != self.doel:
                self.kies(d)
                break
        return True

    def teken(self, _, cr):
        for d, naam, eigen, (x, y, b, h) in self.vakken:
            actief = d == self.doel
            cr.save()
            cr.translate(x, y)
            if eigen:
                cr.scale(self.schaal, self.schaal)
                teken_companion(cr, actief, naam)
            else:
                cr.set_source_rgb(.36, .36, .4)                 # voet
                cr.rectangle(b / 2 - 8, h, 16, 18)
                cr.fill()
                rond(cr, b / 2 - 32, h + 17, 64, 7, 3)
                cr.fill()
                rond(cr, .6, .6, b - 1.2, h, 5)
                cr.set_source_rgb(.1, .1, .11)
                cr.fill_preserve()
                cr.set_source_rgb(.4, .4, .44)
                cr.set_line_width(1.2)
                cr.stroke()
                cr.rectangle(6, 6, b - 12, h - 12)
                cr.set_source_rgb(*(thema.vlak() if actief else (.16, .16, .19)))
                cr.fill_preserve()
                cr.set_source_rgb(*(thema.lijn() if actief else (.36, .36, .4)))
                cr.set_line_width(1)
                cr.stroke()
                midden_tekst(cr, naam, 0, 0, b, h)
            cr.restore()


class Proefvlak(Gtk.DrawingArea):
    """Vlak om de pen te proberen: de lijn wordt dikker als je harder drukt; de gum veegt uit.
    Elk lijnstukje wordt één keer op een eigen beeld getekend, zodat lang tekenen niet trager wordt."""
    B, H = 440, 84

    def __init__(self, pen_gezien, omrekenen=lambda gum: None):
        """omrekenen(gum) geeft een functie die de druk aanpast aan een nog niet toegepaste instelling, of None."""
        super().__init__()
        self.omrekenen, self.om = omrekenen, None
        self.set_size_request(self.B, self.H)
        self.set_halign(Gtk.Align.START)
        self.vorig, self.pen_gezien, self.serie, self.getoond = None, pen_gezien, None, 0
        self.beeld = cairo.ImageSurface(cairo.FORMAT_RGB24, self.B, self.H)
        self.wis()
        self.druk = Gtk.Label(label='', xalign=0, width_chars=12)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                        | Gdk.EventMask.POINTER_MOTION_MASK)
        self.connect('draw', self.teken)
        self.connect('button-press-event', self.neer)
        self.connect('motion-notify-event', self.beweeg)
        self.connect('button-release-event', self.los)

    def wis(self):
        cr = cairo.Context(self.beeld)
        cr.set_source_rgb(.1, .1, .11)
        cr.paint()
        self.queue_draw()

    @staticmethod
    def gegevens(e):
        """(druk 0 tot 1, gum, serie of None) van een gebeurtenis."""
        ok, druk = Gdk.Event.get_axis(e, Gdk.AxisUse.PRESSURE)
        tool = Gdk.Event.get_device_tool(e)
        bron = Gdk.Event.get_source_device(e)
        gum = bool(tool and tool.get_tool_type() == Gdk.DeviceToolType.ERASER) or \
            bool(bron and bron.get_source() == Gdk.InputSource.ERASER)
        serie = '%x' % tool.get_serial() if tool and tool.get_serial() else None
        return (druk if ok else .5), gum, serie

    def neer(self, _, e):
        self.vorig = (e.x, e.y)
        self.om = self.omrekenen(self.gegevens(e)[1])
        self.beweeg(_, e)
        return True

    def los(self, *_):
        self.vorig = None
        if self.serie:                  # pas na het tekenen een andere pen kiezen
            self.pen_gezien(self.serie)
        return True

    def beweeg(self, _, e):
        druk, gum, self.serie = self.gegevens(e)
        if not self.vorig:
            return False
        if self.om:
            druk = self.om(druk)
        nu = time.monotonic()
        if nu - self.getoond > .05:
            self.druk.set_text('%s: %d%%' % (T('Druk'), round(druk * 100)))
            self.getoond = nu
        dik = 4 + druk * 24 if gum else 1 + druk * 9
        (x0, y0), (x1, y1) = self.vorig, (e.x, e.y)
        cr = cairo.Context(self.beeld)
        cr.set_source_rgb(*((.1, .1, .11) if gum else thema.lijn()))
        cr.set_line_width(dik)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.move_to(x0, y0)
        cr.line_to(x1, y1)
        cr.stroke()
        r = dik / 2 + 2
        self.queue_draw_area(int(min(x0, x1) - r), int(min(y0, y1) - r), int(abs(x1 - x0) + 2 * r) + 1,
                             int(abs(y1 - y0) + 2 * r) + 1)
        self.vorig = (e.x, e.y)
        return True

    def teken(self, _, cr):
        cr.set_source_surface(self.beeld, 0, 0)
        cr.paint()


class Inhoud(Gtk.Box):
    """Alle instellingen in één vak: los in een venster (los=True) of als pagina in Systeeminstellingen."""
    def __init__(self, los=True):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.los = los
        self.cfg, self.prof, self.wacht = kern.laad(), 'standaard', None
        self.toegepast = json.dumps(self.cfg, sort_keys=True)   # zo werkt het tablet nu
        self.bureaus, self.vergeten = {}, set()     # peninstellingen van het bureaublad; pennen die weg mogen
        self.gebaren, self.vingers = kern.gebaren(), 3
        if self.gebaren:
            self.gebaren.delay()
        self.pen, self.pen_x = None, None       # gekozen pen; X-verbinding om te zien welke pen er is
        kern.vind_tablet(self.cfg['linkshandig'])
        # vaste breedtes, zodat dezelfde soort kolom op elk tabblad even breed is
        self.labels, self.acties, self.extra = (Gtk.SizeGroup(mode=Gtk.SizeGroupMode.HORIZONTAL) for _ in range(3))
        hb = Gtk.Box(spacing=8, margin=10)
        hb.pack_start(Gtk.Label(label=T('Instellingen voor')), False, False, 0)
        self.kies = Gtk.ComboBoxText()
        self.kies.connect('changed', self.ander_profiel)
        hb.pack_start(self.kies, False, False, 0)
        for icoon, tip, fn in (('list-add-symbolic', T('Programma toevoegen'), self.erbij),
                               ('list-remove-symbolic', T('Dit programma verwijderen'), self.eraf)):
            b = Gtk.Button.new_from_icon_name(icoon, Gtk.IconSize.BUTTON)
            b.set_tooltip_text(tip)
            b.connect('clicked', fn)
            hb.pack_start(b, False, False, 0)
        self.min = b
        self.nb = Gtk.Notebook(margin_start=12, margin_end=12)
        self.paden = []
        for naam in (T('Knoppen'), 'Ring', 'Pen', T('Scherm'), T('Radiaalmenu'), T('Gebaren')):
            vak = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True,
                                     max_content_height=760)
            self.paden.append(vak)
            if not (kern.CINTIQ and naam == 'Ring' or naam == T('Gebaren') and not self.gebaren):
                self.nb.append_page(vak, Gtk.Label(label=naam))
        onder = Gtk.Box(spacing=8, margin=10)
        b = Gtk.Button(label=T('Standaard herstellen…'))
        b.connect('clicked', self.herstel)
        onder.pack_start(b, False, False, 0)
        self.systeem = Gtk.CheckButton(label=T('Tonen in Systeeminstellingen'), no_show_all=True,
                                       visible=os.path.exists(kern.SYSTEEM))
        self.systeem.set_tooltip_text(T('Zet deze instellingen ook als pagina bij Apparatuur in Systeeminstellingen. '
                                        'Je ziet het verschil als je Systeeminstellingen opnieuw opent.'))
        self.systeem.connect('toggled', self.systeem_om)
        onder.pack_start(self.systeem, False, False, 8)
        self.stand = Gtk.Label()
        self.stand.get_style_context().add_class('dim-label')
        onder.pack_start(self.stand, False, False, 8)
        self.toepas = Gtk.Button(label=T('Toepassen'), sensitive=False)
        self.toepas.get_style_context().add_class('suggested-action')
        self.toepas.connect('clicked', lambda _: self.bewaar())
        onder.pack_end(self.toepas, False, False, 0)
        if los:
            b = Gtk.Button(label=T('Sluiten'))
            b.connect('clicked', lambda _: self.get_toplevel().close())
            onder.pack_end(b, False, False, 0)
        for w, vul in ((hb, False), (self.nb, True), (onder, False)):
            self.pack_start(w, vul, vul, 0)
        if not los:
            self.connect('map', self.in_systeem)
            self.connect('unmap', self.uit_systeem)
        self.vul_profielen()
        if not kern.WAYLAND:
            GLib.timeout_add(300, self.kijk_pen)

    def systeem_om(self, w):
        self.cfg['systeem'] = w.get_active()
        self.straks()

    # --- toepassen
    def straks(self):
        """Iets is veranderd: kijk zo of er iets toe te passen is."""
        if not self.wacht:
            self.wacht = GLib.timeout_add(50, self.kijk_stand)

    def kijk_stand(self):
        self.wacht = None
        anders = self.gewijzigd()
        self.toepas.set_sensitive(anders)
        self.stand.set_text(T('Nog niet toegepast') if anders else '')
        return False

    def gewijzigd(self):
        if self.vergeten or json.dumps(self.cfg, sort_keys=True) != self.toegepast:
            return True
        for b, nu in [(b, kern.pen_bureaublad(serie)) for serie, b in self.bureaus.items()] + (
                [(self.gebaren, kern.gebaren())] if self.gebaren else []):
            if any(b.get_value(k) != nu.get_value(k) for k in b.props.settings_schema.list_keys()):
                return True
        return False

    def bewaar(self):
        """Past alle wijzigingen toe; het achtergrondprogramma ziet het nieuwe bestand vanzelf."""
        tmp = kern.CONFIG + '.nieuw'
        with open(tmp, 'w') as f:
            json.dump(self.cfg, f, indent=1, ensure_ascii=False)
        os.replace(tmp, kern.CONFIG)
        self.toegepast = json.dumps(self.cfg, sort_keys=True)
        for b in list(self.bureaus.values()) + [self.gebaren] * bool(self.gebaren):
            b.apply()
        Gio.Settings.sync()
        if self.vergeten:
            log = kern.pen_log()
            for serie in self.vergeten:
                log['pennen'].pop(serie, None)
                if log.get('laatst') == serie:
                    log.pop('laatst')
            with open(kern.PENLOG, 'w') as f:
                json.dump(log, f)
            self.vergeten.clear()
        self.kijk_stand()

    def venster(self):
        """Het venster eromheen, als ouder voor vragen (None zolang er nog geen is)."""
        t = self.get_toplevel()
        return t if isinstance(t, Gtk.Window) else None

    def in_systeem(self, *_):
        """Als pagina in Systeeminstellingen: bij sluiten vragen of wijzigingen toegepast moeten worden."""
        boven = self.get_toplevel()
        if getattr(self, 'boven', None) is not boven:
            self.boven = boven
            boven.connect('delete-event', lambda *_: self.get_mapped() and not self.mag_dicht())

    def uit_systeem(self, *_):
        # terug naar het overzicht met wijzigingen die nog niet toegepast zijn
        if self.boven.get_visible() and self.gewijzigd():
            GLib.idle_add(lambda: self.mag_dicht() and False)

    def mag_dicht(self):
        """Vraagt bij openstaande wijzigingen wat ermee moet. Geeft True als het venster dicht mag."""
        if not self.gewijzigd():
            return True
        m = Gtk.MessageDialog(transient_for=self.venster(), modal=True, message_type=Gtk.MessageType.QUESTION,
                              text=T('Wijzigingen toepassen?'),
                              secondary_text=T('Je hebt instellingen veranderd die nog niet zijn toegepast.'))
        m.add_buttons(T('Niet toepassen'), Gtk.ResponseType.NO, T('Annuleren'), Gtk.ResponseType.CANCEL,
                      T('Toepassen'), Gtk.ResponseType.YES)
        m.set_default_response(Gtk.ResponseType.YES)
        m.get_widget_for_response(Gtk.ResponseType.YES).get_style_context().add_class('suggested-action')
        keus = m.run()
        m.destroy()
        if keus == Gtk.ResponseType.YES:
            self.bewaar()
        return keus in (Gtk.ResponseType.YES, Gtk.ResponseType.NO)

    def pen_bureau(self, serie):
        """De bureaubladinstellingen van een pen; wijzigingen wachten tot Toepassen."""
        if serie not in self.bureaus:
            b = kern.pen_bureaublad(serie)
            if not b:
                return None
            b.delay()
            self.bureaus[serie] = b
        return self.bureaus[serie]

    # --- programma's
    def vul_profielen(self):
        self.kies.handler_block_by_func(self.ander_profiel)
        self.kies.remove_all()
        for k, p in self.cfg['programmas'].items():
            self.kies.append(k, kern.NAMEN[k] if k == 'standaard' else p['naam'])
        self.kies.handler_unblock_by_func(self.ander_profiel)
        self.kies.set_active_id(self.prof)
        self.systeem.set_active(self.cfg['systeem'])

    def ander_profiel(self, _):
        self.prof = self.kies.get_active_id() or 'standaard'
        self.min.set_sensitive(self.prof != 'standaard')
        self.bouw()

    def erbij(self, _):
        klassen = {k: k for k in (kern._wl().vensters() if kern.WAYLAND else x_vensters())
                   if k.lower() not in ('nemo-desktop', 'instellingen.py', 'intuos4-instellingen')}
        dlg = Gtk.Dialog(title=T('Programma toevoegen'), transient_for=self.venster(), modal=True)
        dlg.add_buttons(T('Annuleren'), Gtk.ResponseType.CANCEL, T('Toevoegen'), Gtk.ResponseType.OK)
        dlg.set_default_response(Gtk.ResponseType.OK)
        dlg.get_widget_for_response(Gtk.ResponseType.OK).get_style_context().add_class('suggested-action')
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin=24, margin_bottom=12)
        kop = Gtk.Label(xalign=0)
        kop.set_markup('<b>%s</b>' % T('Kies een programma dat nu open is'))
        c = Gtk.ComboBoxText()
        for k in sorted(klassen, key=str.lower):
            c.append(k, k.split('.')[-1].capitalize())
        c.set_active(0)
        for w in (kop, c, grijs(T('Daarna kun je knoppen, ring en scherm voor dit programma apart instellen. '
                                  'Staat het er niet bij, open het dan eerst.'), max_width_chars=48)):
            v.pack_start(w, False, False, 0)
        dlg.get_content_area().add(v)
        dlg.show_all()
        if dlg.run() == Gtk.ResponseType.OK and c.get_active_id():
            zoek = c.get_active_id().lower()
            bestaand = next((n for n, p in self.cfg['programmas'].items()
                             if n != 'standaard' and p['zoek'].lower() in zoek), None)
            if not bestaand:
                self.cfg['programmas'][zoek] = {
                    'naam': c.get_active_text(), 'zoek': zoek, 'knoppen': None,
                    'ring': json.loads(json.dumps(self.cfg['programmas']['standaard']['ring']))}
                self.straks()
            self.prof = bestaand or zoek
            self.vul_profielen()
        dlg.destroy()

    def vraag(self, tekst, ja, uitleg=None):
        """Vraagt bevestiging voor iets dat niet terug te draaien is."""
        m = Gtk.MessageDialog(transient_for=self.venster(), modal=True, message_type=Gtk.MessageType.WARNING, text=tekst,
                              secondary_text=uitleg)
        m.add_buttons(T('Annuleren'), Gtk.ResponseType.CANCEL, ja, Gtk.ResponseType.OK)
        m.set_default_response(Gtk.ResponseType.CANCEL)
        m.get_widget_for_response(Gtk.ResponseType.OK).get_style_context().add_class('destructive-action')
        r = m.run() == Gtk.ResponseType.OK
        m.destroy()
        return r

    def eraf(self, _):
        if self.prof != 'standaard' and self.vraag(
                T('De instellingen voor %s verwijderen?') % self.cfg['programmas'][self.prof]['naam'], T('Verwijderen'),
                T('Daarna gelden voor dit programma weer de instellingen van Alle programma\'s.')):
            del self.cfg['programmas'][self.prof]
            self.prof = 'standaard'
            self.straks()
            self.vul_profielen()

    def herstel(self, _):
        if self.vraag(T('Alle Wacom-instellingen terugzetten naar de standaard?'), T('Terugzetten'),
                      T('Je eigen knoppen, ringfuncties, programma\'s, schermkeuze en pennamen gaan verloren zodra je op Toepassen drukt.')):
            self.cfg, self.prof = kern.standaard(), 'standaard'
            self.straks()
            self.vul_profielen()

    # --- pagina's
    def bouw(self):
        for i in range(len(self.paden)):
            self.vul_vak(i)

    def vul_vak(self, i):
        """Bouwt één tabblad opnieuw op, en houdt de schuifstand vast."""
        vak = self.paden[i]
        schuif = vak.get_vadjustment().get_value()
        kind = vak.get_child()
        if kind:
            kind.destroy()
        vak.add((self.p_knoppen, self.p_ring, self.p_pen, self.p_scherm, self.p_menu, self.p_gebaren)[i]())
        vak.show_all()
        GLib.idle_add(vak.get_vadjustment().set_value, schuif)
        return False

    def pagina(self, *delen):
        """Zet secties onder elkaar, met vaste ruimte ertussen."""
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14, margin=14)
        for d in delen:
            if d:
                v.pack_start(d, False, False, 0)
        return v

    def sectie(self, titel=None, uitleg=None, breed=78):
        """Een kopje, eventueel grijze uitleg, en een rooster. Geeft (sectie, rooster)."""
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        if titel:
            k = Gtk.Label(xalign=0)
            k.set_markup('<b>%s</b>' % GLib.markup_escape_text(titel))
            v.pack_start(k, False, False, 0)
        if uitleg:
            v.pack_start(grijs(uitleg, max_width_chars=breed), False, False, 0)
        g = Gtk.Grid(row_spacing=5, column_spacing=10, margin_start=10)
        v.pack_start(g, False, False, 0)
        return v, g

    def regel(self, g, rij, titel, w, breed=1):
        """Eén regel in een rooster: label in de vaste eerste kolom, daarnaast het onderdeel."""
        l = Gtk.Label(label=titel, xalign=0, valign=Gtk.Align.CENTER)
        if isinstance(w, (Sleepvlak, Pentekening, Gtk.Grid)) or (isinstance(w, Gtk.Box) and
                                                               w.get_orientation() == Gtk.Orientation.VERTICAL):
            l.set_valign(Gtk.Align.START)
            l.set_margin_top(4)
        self.labels.add_widget(l)
        g.attach(l, 0, rij, 1, 1)
        g.attach(w, 1, rij, breed, 1)

    def toetsknop(self, waarde, klaar):
        b = Gtk.Button(label=kern.toetsnaam(waarde) or T('Kies toetsen…'))

        def klik(_):
            c = Opnemer.vraag(self.venster())
            if c:
                b.set_label(kern.toetsnaam(c))
                klaar(c)
        b.connect('clicked', klik)
        return b

    def eigen_vinkje(self, tekst, aan, om):
        """Vinkje 'eigen instellingen voor dit programma', met uitleg als het uit staat."""
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        ch = Gtk.CheckButton(label=tekst, active=aan)
        ch.connect('toggled', lambda c: (om(c.get_active()), self.straks(), GLib.idle_add(self.bouw)))
        v.pack_start(ch, False, False, 0)
        if not aan:
            v.pack_start(grijs(T('Nu gelden de instellingen van Alle programma\'s.'), margin_start=26), False, False, 0)
        return v

    def p_knoppen(self):
        prof = self.cfg['programmas'][self.prof]
        vink = None
        if self.prof != 'standaard':
            vink = self.eigen_vinkje(T('Eigen knoppen voor ') + prof['naam'], prof['knoppen'] is not None,
                                     lambda aan: prof.__setitem__('knoppen', json.loads(json.dumps(
                                         self.cfg['programmas']['standaard']['knoppen'])) if aan else None))
        lijst = prof['knoppen'] or self.cfg['programmas']['standaard']['knoppen']
        s, g = self.sectie()
        g.set_sensitive(prof['knoppen'] is not None)
        if kern.CINTIQ:
            for x, t in enumerate((T('Knop'), T('Actie'))):
                g.attach(klein(t), x, 0, 1, 1)
            for i in range(8):
                self.knoprij(g, i + 1 + (i > 1) + (i > 5), lijst[i], '%d  %s' % (i + 1, kern.PLEKKEN_CINTIQ[i]))
            for rij in (3, 8):
                g.attach(Gtk.Separator(margin_top=4, margin_bottom=4), 0, rij, 3, 1)
            naast = Gtk.Box(spacing=24)
            naast.pack_start(s, False, False, 0)
            naast.pack_start(Knoppentekening(), False, False, 0)
            return self.pagina(vink, naast, grijs(T('De middelste knop van de cirkel is een Windows-toets. Die opent het '
                                                'menu van het bureaublad en is hier niet in te stellen.')))
        for x, t in enumerate((T('Schermpje'), T('Tekst'), T('Actie'))):
            g.attach(klein(t), x, 0, 1, 1)
        for i in range(8):
            self.knoprij(g, i + 1 + (i > 3), lijst[i])
        g.attach(scheiding(T('ring')), 0, 5, 4, 1)
        s2, g2 = self.sectie()
        h = Gtk.Box(spacing=10)
        sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 15, 1)
        sc.set_size_request(240, -1)
        sc.set_draw_value(False)
        sc.set_value(self.cfg['helderheid'])
        sc.connect('value-changed', lambda s: (self.cfg.__setitem__('helderheid', int(s.get_value())), self.straks()))
        for w in (Gtk.Label(label=T('Donker')), sc, Gtk.Label(label=T('Licht'))):
            h.pack_start(w, False, False, 0)
        g2.attach(Gtk.Label(label=T('Helderheid van de schermpjes'), xalign=0), 0, 0, 1, 1)
        g2.attach(h, 1, 0, 1, 1)
        return self.pagina(vink, s, s2)

    def knoprij(self, g, rij, k, plek=None):
        """Eén knop. plek: naam van de knop, voor een tablet zonder schermpjes."""
        im = Gtk.Image.new_from_pixbuf(plaatje(k[0], 68, 36))
        kies = Gtk.MenuButton(image=im, relief=Gtk.ReliefStyle.NONE, valign=Gtk.Align.CENTER,
                              tooltip_text=T('Kies een icoontje of tekst'))
        tekst = Gtk.Entry(width_chars=14, max_length=24, valign=Gtk.Align.CENTER)
        actie = Gtk.ComboBoxText(valign=Gtk.Align.CENTER)
        for soort, oms, _ in kern.acties():
            actie.append(soort, oms)
        actie.set_active_id('startmenu' if k[1:] == ['toets', 'Super_L'] else k[1])
        extra = Gtk.Box(valign=Gtk.Align.CENTER)
        self.extra.add_widget(extra)
        stil = []      # zolang hier de tekst gezet wordt, is het geen typen

        def toon():
            """Tekstvak en schermpje volgen k[0]. Bij een icoontje staat zijn naam grijs in het tekstvak."""
            naam = kern.icoon_van(k[0])
            stil.append(1)
            tekst.set_text(kern.ICONEN[naam][0] if naam else k[0])
            stil.pop()
            tekst.set_sensitive(not naam)
            tekst.set_tooltip_text(T('Icoontje') if naam else
                                   T('Na een streepje of spatie mag de tekst naar de tweede regel'))
            im.set_from_pixbuf(plaatje(k[0], 68, 36))

        def zet_tekst(t):
            k[0] = t
            toon()
            self.straks()

        # lijstje om uit te kiezen: tekst of een van de icoontjes
        pop = Gtk.Popover()
        lijst = Gtk.Grid(column_spacing=4, row_spacing=4, margin=8)
        b = Gtk.Button(label=T('Tekst'), tooltip_text=T('Tekst op het schermpje'))
        lijst.attach(b, 0, 0, 1, 1)

        def naar_tekst(_):
            pop.popdown()
            naam = kern.icoon_van(k[0])
            if naam:
                zet_tekst(kern.ICONEN[naam][0])
            tekst.grab_focus()
        b.connect('clicked', naar_tekst)
        for n, (naam, _) in enumerate(kern.ICONEN.items()):
            b = Gtk.Button(image=Gtk.Image.new_from_pixbuf(plaatje(':' + naam, 68, 36)),
                           tooltip_text=kern.ICONEN[naam][0], relief=Gtk.ReliefStyle.NONE)
            b.connect('clicked', lambda _, naam=naam: (pop.popdown(), zet_tekst(':' + naam)))
            lijst.attach(b, (n + 1) % 4, (n + 1) // 4, 1, 1)
        lijst.show_all()
        pop.add(lijst)
        kies.set_popover(pop)

        def zet_extra():
            for w in extra.get_children():
                w.destroy()
            if k[1] == 'toets' and actie.get_active_id() != 'startmenu':
                def nieuw(c):
                    oud = kern.toetsnaam(k[2]).replace(' ', '')
                    k[2] = c
                    if not kern.icoon_van(k[0]) and k[0] in ('', oud):
                        zet_tekst(kern.toetsnaam(c).replace(' ', ''))
                    self.straks()
                extra.pack_start(self.toetsknop(k[2], nieuw), True, True, 0)
            elif k[1] == 'commando':
                e = Gtk.Entry(text=k[2], placeholder_text=T('bijvoorbeeld krita'))
                e.connect('changed', lambda e: (k.__setitem__(2, e.get_text()), self.straks()))
                extra.pack_start(e, True, True, 0)
            extra.show_all()

        def ander(c):
            soort = c.get_active_id()
            # het menu van het bureaublad is gewoon de Super-toets
            k[1], k[2] = ('toets', 'Super_L') if soort == 'startmenu' else (soort, '')
            zet_tekst(next(a[2] for a in kern.ACTIES if a[0] == soort))
            zet_extra()

        def getypt(e):
            if stil:
                return
            k[0] = e.get_text()
            im.set_from_pixbuf(plaatje(k[0], 68, 36))
            self.straks()
        actie.connect('changed', ander)
        tekst.connect('changed', getypt)
        self.acties.add_widget(actie)
        toon()
        zet_extra()
        for x, w in enumerate((Gtk.Label(label=plek, xalign=0), actie, extra) if plek else (kies, tekst, actie, extra)):
            g.attach(w, x, rij, 1, 1)

    def p_ring(self):
        s, g = self.sectie(None, T('De middelste ringknop wisselt tussen deze functies. Ledje 1 is het bovenste.'))
        ring = self.cfg['programmas'][self.prof]['ring']
        for x, t in enumerate(('', T('Functie'), T('Linksom'), T('Rechtsom'), T('Snelheid'))):
            g.attach(klein(t), x, 0, 1, 1)
        for i in range(4):
            self.ringrij(g, i, ring)
        return self.pagina(s)

    def ringrij(self, g, i, ring):
        g.attach(Gtk.Label(label=T('Ledje %d') % (i + 1), xalign=0), 0, i + 1, 1, 1)
        c = Gtk.ComboBoxText()
        c.append('uit', T('Uit'))
        for n, r in enumerate(RINGKEUZES):
            c.append(str(n), r[0])
        c.append('eigen', T('Eigen toetsen'))
        f = ring[i]
        c.set_active_id('uit' if not f else next(
            (str(n) for n, r in enumerate(RINGKEUZES) if r[1:3] == f[1:3]), 'eigen'))
        g.attach(c, 1, i + 1, 1, 1)

        def anders(w):
            k = w.get_active_id()
            if k == 'uit':
                if sum(1 for r in ring if r) < 2:       # minstens één functie blijft aan
                    GLib.idle_add(self.vul_vak, 1)
                    return
                ring[i] = None
            elif k == 'eigen':
                ring[i] = [T('Eigen toetsen')] + (ring[i] or RINGKEUZES[0])[1:]
            else:
                r = RINGKEUZES[int(k)]
                ring[i] = [r[0].split(' (')[0]] + r[1:]
            self.straks()
            vul()
        vakken = []

        def vul():
            for w in vakken:
                w.destroy()
            vakken.clear()
            f = ring[i]
            if not f:
                return
            for x in (1, 2):
                if c.get_active_id() == 'eigen':
                    w = self.toetsknop(f[x], lambda t, x=x: (f.__setitem__(x, t), self.straks()))
                else:
                    w = Gtk.Label(label=kern.toetsnaam(f[x]), xalign=0)
                vakken.append(w)
                g.attach(w, x + 1, i + 1, 1, 1)
            s = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1, 10, 1)
            s.set_size_request(120, -1)
            s.set_draw_value(False)
            s.set_value(11 - f[3])
            s.connect('value-changed', lambda s: (f.__setitem__(3, 11 - int(s.get_value())), self.straks()))
            vakken.append(s)
            g.attach(s, 4, i + 1, 1, 1)
            g.show_all()
        c.connect('changed', anders)
        vul()

    def p_scherm(self):
        prof = self.cfg['programmas'][self.prof]
        vink = None
        if self.prof != 'standaard':
            vink = self.eigen_vinkje(T('Eigen scherminstelling voor ') + prof['naam'], bool(prof.get('scherm')),
                                     lambda aan: prof.__setitem__('scherm', json.loads(json.dumps(
                                         self.cfg['scherm'])) if aan else None))
        sch = prof.get('scherm') or self.cfg['scherm']
        vrij = self.prof == 'standaard' or bool(prof.get('scherm'))
        pen = sch['modus'] == 'pen'

        def zet(sleutel, waarde):
            sch[sleutel] = waarde
            self.straks()
            GLib.idle_add(self.vul_vak, 3)

        def keuze(opties, nu, fn):
            c = Gtk.ComboBoxText(halign=Gtk.Align.START)
            for i, t in opties:
                c.append(i, t)
            c.set_active_id(nu)
            c.connect('changed', fn)
            return c

        if kern.CINTIQ:
            return self.pagina(vink, *self.scherm_cintiq(sch, vrij, zet, keuze))
        s1, g1 = self.sectie()
        rij = 0
        if self.prof == 'standaard':
            hand = self.cfg['linkshandig']
            c = keuze([('rechts', T('Rechtshandig: knoppen links')),
                       ('links', T('Linkshandig: knoppen rechts, tablet omgedraaid'))],
                      'links' if (kern.LINKS if hand is None else hand) else 'rechts',
                      lambda c: (self.cfg.__setitem__('linkshandig', c.get_active_id() == 'links'),
                                 self.straks(), GLib.idle_add(self.bouw)))
            self.regel(g1, rij, T('Stand'), c)
            rij += 1
        c = keuze([('pen', T('Pen: elke plek op het tablet hoort bij een plek op het scherm')),
                   ('muis', T('Muis: oppakken en schuiven'))], sch['modus'], lambda c: zet('modus', c.get_active_id()))
        c.set_sensitive(vrij)
        self.regel(g1, rij, T('Werking'), c)

        s2, g2 = self.sectie(T('Pen naar'))
        keuzes = kern.doelen() + ([] if kern.WAYLAND else [('deel', T('Deel van het scherm'))])
        if sch['doel'] not in dict(keuzes):
            keuzes.append((sch['doel'], sch['doel'] + T(' (niet aangesloten)')))
        c = keuze(keuzes, sch['doel'], lambda c: zet('doel', c.get_active_id()))
        b, h, x, y = kern.doelvlak('alles', sch['deel'])
        db, dh, dx, dy = kern.doelvlak(sch['doel'], sch['deel'])
        deel = sch['doel'] == 'deel'
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        v.pack_start(c, False, False, 0)
        v.pack_start(Sleepvlak((x, y, b, h), [((m[2], m[3], m[0], m[1]), naam) for _, naam, m in kern.monitoren()],
                               (dx, dy, db, dh),
                               (lambda n: zet('deel', [round(a) for a in n])) if deel else None, breedte=310), False, False, 0)
        if deel:
            v.pack_start(grijs(T('Sleep in de tekening om het deel te kiezen.'), max_width_chars=42), False, False, 0)
        v.set_sensitive(vrij and pen)
        g2.attach(v, 0, 0, 1, 1)

        s3, g3 = self.sectie(T('Tabletvlak'))
        vlak = [0, 0, 1, 1] if kern.WAYLAND else sch['vlak']
        tb, th = kern.TABLET

        def echt():
            l, t, r, o = (kern._wl().tabletvlak(db, dh, sch['verhouding']) if kern.WAYLAND
                          else kern.tabletvlak(vlak, db, dh, sch['verhouding']))
            return l * tb, t * th, (r - l) * tb, (o - t) * th
        hand = self.cfg['linkshandig']
        links = kern.LINKS if hand is None else hand
        smal, breed = tb * .13, tb * .33        # rand, en de kant met de knoppen
        kader = (-smal if links else -breed, -th * .24, tb + smal + breed, th * 1.48)
        knoppen = prof['knoppen'] or self.cfg['programmas']['standaard']['knoppen']
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        v.pack_start(Sleepvlak((0, 0, tb, th), [((0, 0, tb, th), '')], echt() if pen else None,
                               None if kern.WAYLAND else
                               lambda n: zet('vlak', [n[0] / tb, n[1] / th, (n[0] + n[2]) / tb, (n[1] + n[3]) / th]),
                               lambda: (vlak[0] * tb, vlak[1] * th, (vlak[2] - vlak[0]) * tb, (vlak[3] - vlak[1]) * th),
                               hoogte=190, breedte=310, kader=kader, onder=teken_tablet(knoppen, links)), False, False, 0)
        v.pack_start(grijs(T('Een kleiner deel van het tablet kiezen kan niet onder Wayland.') if kern.WAYLAND else
                           T('Sleep in het werkvlak om een kleiner deel van het tablet te gebruiken.'),
                           max_width_chars=42), False, False, 0)
        h2 = Gtk.Box(spacing=12)
        kn = Gtk.Button(label=T('Hele tablet'))
        kn.connect('clicked', lambda _: zet('vlak', [0, 0, 1, 1]))
        if not kern.WAYLAND:
            h2.pack_start(kn, False, False, 0)
        vh = Gtk.CheckButton(label=T('Verhouding van het scherm behouden'), active=sch['verhouding'])
        vh.connect('toggled', lambda c: zet('verhouding', c.get_active()))
        h2.pack_start(vh, False, False, 0)
        v.pack_start(h2, False, False, 0)
        v.set_sensitive(vrij and pen)
        g3.attach(v, 0, 0, 1, 1)

        s4 = self.schermwissel(sch, vrij, zet) if len(kern.doelen()) > 1 else None
        links_v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        for w in (s2, s4):
            if w:
                links_v.pack_start(w, False, False, 0)
        naast = Gtk.Box(spacing=24)
        naast.pack_start(links_v, False, False, 0)
        naast.pack_start(s3, False, False, 0)
        return self.pagina(vink, s1, naast)

    def schermwissel(self, sch, vrij, zet):
        alle = kern.doelen()
        s, g = self.sectie(T('Schermwissel'), T('De knop Schermwissel springt langs de schermen die aangevinkt zijn.'), 42)
        h3 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for d, naam in alle:
            k = Gtk.CheckButton(label=naam, active=not sch['wissel'] or d in sch['wissel'])

            def vink_om(c, d=d):
                nu = set(sch['wissel'] or [n for n, _ in alle])
                (nu.add if c.get_active() else nu.discard)(d)
                zet('wissel', [n for n, _ in alle if n in nu])
            k.connect('toggled', vink_om)
            h3.pack_start(k, False, False, 0)
        h3.set_sensitive(vrij)
        g.attach(h3, 0, 0, 1, 1)
        return s

    def scherm_cintiq(self, sch, vrij, zet, keuze):
        """De Companion: de pen hoort bij het eigen scherm, of bij een ander scherm dat je aansluit."""
        alle = kern.doelen()
        doel = kern.echt_doel(sch['doel'])
        s, g = self.sectie(T('Pen naar'), None if len(alle) > 1 else T(
            'De pen werkt op het ingebouwde scherm. Sluit je een tweede scherm aan, dan kun je hier kiezen '
            'voor welk scherm de pen is.'))
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, sensitive=vrij)
        if len(alle) > 1:
            v.pack_start(keuze(alle, doel, lambda c: zet('doel', c.get_active_id())), False, False, 0)
        v.pack_start(Companiontekening(kern.monitoren(), kern.ingebouwd(), doel, lambda d: zet('doel', d)),
                     False, False, 0)
        g.attach(v, 0, 0, 1, 1)
        return [s, self.schermwissel(sch, vrij, zet) if len(alle) > 1 else None]

    # --- pen
    def kijk_pen(self):
        """Kiest vanzelf de pen die bij het tablet komt."""
        if not self.get_mapped():
            return True     # in Systeeminstellingen op een andere pagina
        stand = self.lees_pen(False)
        if stand is False:
            return False
        if stand and stand[0] != self.pen and not getattr(self, 'tekent', False):
            self.kies_pen(stand[0])
        return True

    def lees_pen(self, vorige):
        """(serie, soort) van de pen bij het tablet, None als er geen is, False als X niets weet."""
        try:
            if self.pen_x is None:
                self.pen_x = display.Display()
                self.pen_id = kern.pen_apparaat(self.pen_x, kern.NAAM + kern.NAAM_PEN)
            return self.pen_id is not None and kern.pen_stand(self.pen_x, self.pen_id, vorige)
        except Exception:
            return False

    def kies_pen(self, serie):
        if serie == self.pen and serie is not None:
            return False
        self.pen = serie
        if serie in self.vergeten:          # hij is er weer: toch niet vergeten
            self.vergeten.discard(serie)
            self.straks()
        return self.vul_vak(2)

    def p_pen(self):
        lijst = [p for p in kern.pennen(self.cfg) if p[0] not in self.vergeten]
        if self.pen is None and not kern.WAYLAND:
            stand = self.lees_pen(True)
            self.pen = stand[0] if stand and stand[0] not in self.vergeten else None
        if self.pen is None and lijst:
            self.pen = lijst[0][0]
        uitleg = T('Houd een pen bij het tablet om hem te kiezen.') if not kern.WAYLAND else \
            T('Teken in het proefvlak om de pen te kiezen.')
        uitleg += ' ' + T('Peninstellingen gelden voor alle programma\'s.')
        s1, g1 = self.sectie(None, uitleg)
        if not self.pen:
            return self.pagina(s1, self.proefvlak())
        if self.pen not in dict(lijst):
            lijst.insert(0, (self.pen, kern.pen_naam(self.cfg, self.pen)))
        c = Gtk.ComboBoxText()
        for serie, naam in lijst:
            c.append(serie, naam)
        c.set_active_id(self.pen)
        c.connect('changed', lambda c: c.get_active_id() and self.kies_pen(c.get_active_id()))
        h = Gtk.Box(spacing=8)
        h.pack_start(c, False, False, 0)
        weg = Gtk.Button(label=T('Vergeten…'), tooltip_text=T('Deze pen uit de lijst halen'))
        weg.connect('clicked', self.vergeet_pen)

        eigen = self.cfg['pennen'].get(self.pen) or {'naam': '', 'knoppen': [None, None]}
        bureau = self.pen_bureau(self.pen)

        def bewaar_eigen():
            if eigen['naam'] or any(eigen['knoppen']):
                self.cfg['pennen'][self.pen] = eigen
            else:
                self.cfg['pennen'].pop(self.pen, None)
            self.straks()
        e = Gtk.Entry(text=eigen['naam'], max_length=40, halign=Gtk.Align.START, width_chars=20,
                      placeholder_text=kern.pen_naam({'pennen': {}}, self.pen))
        e.connect('changed', lambda e: (eigen.__setitem__('naam', e.get_text().strip()), bewaar_eigen()))
        for w in (Gtk.Label(label=T('Naam'), margin_start=12), e, weg):
            h.pack_start(w, False, False, 0)
        self.regel(g1, 0, T('Pen'), h)

        s2, g2 = self.sectie()
        g2.attach(Pentekening(), 1, 0, 1, 1)

        def gevoel(sleutel):
            s = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 6, 1)
            s.set_size_request(240, -1)
            s.set_draw_value(False)
            for i in range(7):
                s.add_mark(i, Gtk.PositionType.BOTTOM, None)
            s.set_value(kern.druk_stand(list(bureau.get_value(sleutel))) if bureau else 3)
            s.set_sensitive(bool(bureau))
            s.connect('value-changed', lambda s: (bureau.set_value(
                sleutel, GLib.Variant('ai', kern.DRUK[round(s.get_value())])), self.straks()))
            h = Gtk.Box(spacing=10)
            for w in (Gtk.Label(label=T('Zacht')), s, Gtk.Label(label=T('Stevig'))):
                h.pack_start(w, False, False, 0)
            return h
        self.regel(g2, 1, '1  ' + T('Punt'), gevoel('pressure-curve'))
        for i, titel in enumerate((T('Onderste knop'), T('Bovenste knop'))):
            self.regel(g2, i + 2, '%d  %s' % (i + 2, titel), self.penknop(i, eigen, bureau, bewaar_eigen))
        self.regel(g2, 4, '4  ' + T('Gum'), gevoel('eraser-pressure-curve'))
        if kern.WAYLAND:
            g2.attach(grijs(T('Toetsen en pannen op de penknoppen werken alleen onder X11.')), 1, 5, 1, 1)
        return self.pagina(s1, s2, self.proefvlak())

    def penknop(self, i, eigen, bureau, bewaar_eigen):
        h = Gtk.Box(spacing=8)
        c = Gtk.ComboBoxText()
        for waarde, oms in kern.PEN_GEWOON:
            c.append('gewoon:' + waarde, oms)
        if not kern.WAYLAND:
            for soort, oms, _ in kern.acties():
                if soort in kern.PEN_ACTIES:
                    c.append(soort, oms)
        k = eigen['knoppen'][i]
        c.set_active_id(k[0] if k else 'gewoon:' + (bureau.get_string(kern.PEN_SLEUTEL[i]) if bureau else 'default'))
        self.acties.add_widget(c)
        h.pack_start(c, False, False, 0)
        extra = Gtk.Box()
        self.extra.add_widget(extra)
        h.pack_start(extra, False, False, 0)

        def zet_extra():
            for w in extra.get_children():
                w.destroy()
            k = eigen['knoppen'][i]
            if k and k[0] == 'toets':
                extra.pack_start(self.toetsknop(k[1], lambda t: (k.__setitem__(1, t), bewaar_eigen())), True, True, 0)
            elif k and k[0] == 'commando':
                w = Gtk.Entry(text=k[1], placeholder_text=T('bijvoorbeeld krita'))
                w.connect('changed', lambda w: (k.__setitem__(1, w.get_text()), bewaar_eigen()))
                extra.pack_start(w, True, True, 0)
            extra.show_all()

        def ander(c):
            keuze = c.get_active_id()
            if keuze.startswith('gewoon:'):
                eigen['knoppen'][i] = None
                if bureau:
                    bureau.set_string(kern.PEN_SLEUTEL[i], keuze[7:])
            else:
                eigen['knoppen'][i] = [keuze, '']
                if bureau:
                    bureau.set_string(kern.PEN_SLEUTEL[i], 'default')
            bewaar_eigen()
            zet_extra()
        c.connect('changed', ander)
        zet_extra()
        return h

    def vergeet_pen(self, _):
        if not self.vraag(T('%s vergeten?') % kern.pen_naam(self.cfg, self.pen), T('Vergeten'),
                          T('De instellingen van deze pen gaan verloren zodra je op Toepassen drukt. Houd je hem later weer bij het tablet, '
                            'dan komt hij terug in de lijst.')):
            return
        bureau = self.pen_bureau(self.pen)
        if bureau:
            for sleutel in bureau.props.settings_schema.list_keys():
                bureau.reset(sleutel)
        self.cfg['pennen'].pop(self.pen, None)
        self.vergeten.add(self.pen)
        self.straks()
        self.pen = None
        GLib.idle_add(self.kies_pen, None)

    def druk_proef(self, gum):
        """Functie die de druk omrekent van de toegepaste naar de gekozen drukgevoeligheid, of None."""
        straks = self.pen_bureau(self.pen) if self.pen else None
        if not straks:
            return None
        sleutel = 'eraser-pressure-curve' if gum else 'pressure-curve'
        a, b = (list(x.get_value(sleutel)) for x in (kern.pen_bureaublad(self.pen), straks))
        return None if a == b else lambda druk: kern.druk_om(druk, a, b)

    def proefvlak(self):
        s, g = self.sectie(T('Probeer hier'), T(
            'De lijn wordt dikker als je harder drukt. Je probeert hier de gekozen instelling, ook als die nog niet is '
            'toegepast.'))
        p = Proefvlak(lambda serie: kern.WAYLAND and serie != self.pen and GLib.idle_add(self.kies_pen, serie),
                      self.druk_proef)
        p.connect('button-press-event', lambda *_: setattr(self, 'tekent', True))
        p.connect('button-release-event', lambda *_: setattr(self, 'tekent', False))
        p.connect('destroy', lambda *_: setattr(self, 'tekent', False))
        g.attach(p, 1, 0, 1, 1)
        p.druk.get_style_context().add_class('dim-label')
        b = Gtk.Button(label=T('Wissen'))
        b.connect('clicked', lambda _: p.wis())
        naast = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, valign=Gtk.Align.END)
        naast.pack_start(p.druk, False, False, 0)
        naast.pack_start(b, False, False, 0)
        g.attach(naast, 2, 0, 1, 1)
        l = Gtk.Label()
        self.labels.add_widget(l)
        g.attach(l, 0, 0, 1, 1)
        return s

    def p_menu(self):
        s, g = self.sectie(None, T('De acht vakken van het ronde menu, met de klok mee vanaf boven. '
                                              'Dit menu geldt voor alle programma\'s.'))
        for x, t in enumerate(('', T('Tekst'), T('Toetsen')) * 2):
            g.attach(klein(t), x, 0, 1, 1)
        for i, k in enumerate(self.cfg['menu']):
            x, rij = i // 4 * 3, i % 4 + 1
            e = Gtk.Entry(text=k[0], max_length=28, width_chars=16)
            e.connect('changed', lambda e, k=k: (k.__setitem__(0, e.get_text()), self.straks()))
            g.attach(Gtk.Label(label=str(i + 1), xalign=1, margin_start=16 if x else 0), x, rij, 1, 1)
            g.attach(e, x + 1, rij, 1, 1)
            b = self.toetsknop(k[1], lambda c, k=k: (k.__setitem__(1, c), self.straks()))
            b.set_size_request(130, -1)
            g.attach(b, x + 2, rij, 1, 1)
        return self.pagina(s)


    # --- gebaren
    def p_gebaren(self):
        """Gebaren met de vingers op de Companion. Cinnamon bewaart ze en voert ze uit."""
        b = self.gebaren
        if not b:
            return self.pagina()
        aan = b.get_boolean('enabled')
        s1, g1 = self.sectie(None, T('Gebaren met twee tot vijf vingers op het scherm. Ze gelden voor alle programma\'s.'))
        c = Gtk.ComboBoxText(halign=Gtk.Align.START)
        c.append('aan', T('Aan, en uit zolang de pen in de buurt is'))
        c.append('nooit', T('Nooit aan'))
        c.set_active_id('aan' if aan else 'nooit')
        c.connect('changed', lambda c: c.get_active_id() and (
            b.set_boolean('enabled', c.get_active_id() == 'aan'), self.straks(), GLib.idle_add(self.vul_vak, 5)))
        self.regel(g1, 0, T('Gebaren'), c)
        if not GLib.find_program_in_path('touchegg'):
            uitleg = T('Hiervoor is het pakket touchegg nodig. Installeer het met Programmabeheer.')
        elif aan:
            uitleg = T('Bij de pen reageert het scherm niet op je vingers of je hand. Dat komt terug als de pen weg is '
                       'en je hand van het scherm is.')
        else:
            uitleg = T('Met één vinger aanwijzen en tikken blijft gewoon werken.')
        g1.attach(grijs(uitleg, max_width_chars=60), 1, 1, 1, 1)

        s2, g2 = self.sectie(T('Wat elk gebaar doet'))
        s2.set_sensitive(aan)
        v = Gtk.ComboBoxText(halign=Gtk.Align.START)
        for n in range(2, 6):
            v.append(str(n), T('%d vingers') % n)
        v.set_active_id(str(self.vingers))
        v.connect('changed', lambda v: v.get_active_id() and (
            setattr(self, 'vingers', int(v.get_active_id())), GLib.idle_add(self.vul_vak, 5)))
        self.regel(g2, 0, T('Aantal vingers'), v)
        for rij, (soort, naam) in enumerate(GEBAAR_SOORTEN, 1):
            self.regel(g2, rij, naam, self.gebaar('%s-%d' % (soort, self.vingers)))
        return self.pagina(s1, s2)

    def gebaar(self, sleutel):
        """Keuze voor één gebaar. Cinnamon bewaart 'ACTIE::moment' of 'ACTIE::waarde::moment'."""
        delen = self.gebaren.get_string(sleutel).split('::')
        actie, moment = delen[0], delen[-1] if len(delen) > 1 else 'end'
        waarde = '::'.join(delen[1:-1])
        rij = Gtk.Box(spacing=8)
        c = Gtk.ComboBoxText()
        for i, t in GEBAAR_ACTIES + ([] if actie in dict(GEBAAR_ACTIES) else [(actie, actie)]):
            c.append(i or 'niets', gettext.dgettext('cinnamon', t))
        c.set_active_id(actie or 'niets')
        e = Gtk.Entry(text=waarde if actie == 'EXEC' else '', width_chars=22, no_show_all=True,
                      visible=actie == 'EXEC', placeholder_text=T('Opdracht'))

        def zet(*_):
            a = c.get_active_id()
            if a is None:
                return
            e.set_visible(a == 'EXEC')
            w = e.get_text().strip() if a == 'EXEC' else (waarde if a == actie else '') or '50' if 'ZOOM' in a else ''
            leeg = a == 'niets' or a == 'EXEC' and not w
            self.gebaren.set_string(sleutel, '' if leeg else '::'.join([a, w, moment] if w else [a, moment]))
            self.straks()
        c.connect('changed', zet)
        e.connect('changed', zet)
        rij.pack_start(c, False, False, 0)
        rij.pack_start(e, False, False, 0)
        return rij


class Instellingen(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title='Wacom Cintiq Companion' if kern.CINTIQ else 'Wacom Intuos4', default_width=740)
        self.set_icon_name('input-tablet')
        self.inhoud = Inhoud()
        self.add(self.inhoud)
        self.connect('delete-event', lambda *_: not self.inhoud.mag_dicht())
        self.show_all()


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='io.github.intuos4_linux.Instellingen')

    def do_activate(self):
        w = self.get_active_window() or Instellingen(self)
        w.present_with_time(Gdk.CURRENT_TIME)


if __name__ == '__main__':
    GLib.set_prgname('intuos4-instellingen')
    App().run()
