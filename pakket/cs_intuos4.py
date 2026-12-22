#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Pagina "Wacom Intuos4" in Systeeminstellingen van Cinnamon (onder Hardware).

Systeeminstellingen laadt alle cs_*.py in één programma. Een fout bij het importeren
laat het hele programma vallen, dus hier mag bij het importeren niets misgaan: alles
wat kan mislukken staat in Module, waar Cinnamon fouten zelf opvangt en dan alleen
deze pagina overslaat.
"""
import importlib
import json
import os
import sys

MAP = '/usr/share/intuos4-linux'
CONFIG = os.path.expanduser('~/.config/intuos4.json')
GEDEELD = ('taal', 'instellingen')     # deze namen heeft magicmouse-linux ook


def laad(*namen):
    """Importeert bestanden uit MAP. Daarna gaan MAP en de gedeelde namen weer weg, zodat
    andere modules met dezelfde bestandsnamen hun eigen versie krijgen. intuos4 en
    wayland blijven staan: intuos4.py laadt wayland pas later."""
    sys.path.insert(0, MAP)
    try:
        return [importlib.import_module(n) for n in namen]
    finally:
        sys.path[:] = [p for p in sys.path if p != MAP]
        for n in GEDEELD:
            if (getattr(sys.modules.get(n), '__file__', None) or '').startswith(MAP + '/'):
                del sys.modules[n]


class Module:
    name = 'intuos4'
    category = 'hardware'

    def __init__(self, content_box):
        from SettingsWidgets import SidePage
        T = laad('taal')[0].T
        self.comment = T('Knoppen, ring, pen en scherm van het Wacom-tablet')
        self.sidePage = SidePage('Wacom Intuos4', 'input-tablet', T('wacom, intuos, cintiq, tablet, pen, ring, knoppen'),
                                 content_box, module=self)

    def _loadCheck(self):
        """Cinnamon toont de pagina alleen als dit True geeft: de keuze "Tonen in Systeeminstellingen"."""
        try:
            with open(CONFIG) as f:
                return json.load(f).get('systeem') is not False
        except (OSError, ValueError, AttributeError):
            return True

    def on_module_selected(self):
        if self.loaded:
            return
        from gi.repository import Gtk
        inst, = laad('instellingen')
        if inst.kern.WAYLAND:
            laad('wayland')
        inhoud = inst.Inhoud(los=False)
        rol = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        rol.add(inhoud)
        rol.expand = True       # Systeeminstellingen laat het dan de hele pagina vullen
        self.sidePage.add_widget(rol)
