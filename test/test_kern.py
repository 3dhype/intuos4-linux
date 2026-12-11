# SPDX-License-Identifier: GPL-3.0-or-later
"""Toetst de logica zonder tablet en zonder iets op het scherm te zetten."""
import json, os, sys, tempfile, unittest
from types import SimpleNamespace
from unittest import mock
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import intuos4 as k
from gi.repository import GLib

TWEE = [('DP-2', 'Linker scherm', (1920, 1200, 0, 0)), ('DP-0', 'Rechter scherm', (1920, 1200, 1920, 0))]


class Schermpjes(unittest.TestCase):
    def test_maat_en_scherpte(self):
        for links in (False, True):
            with mock.patch.object(k, 'LINKS', links):
                for tekst, *_ in k.KNOPPEN + [['', '', ''], ['Een veel te lange tekst', '', '']]:
                    raw = k.oled_beeld(tekst)
                    self.assertEqual(len(raw), 1024)
                    self.assertLessEqual({v for b in raw for v in (b & 15, b >> 4)}, {0, 15})

    def test_linkshandig_is_180_graden_gedraaid(self):
        def beeld(raw):
            im = {}
            for n, b in enumerate(raw):
                x, y = 63 - n % 64, n // 64 * 2
                im[x, y], im[x, y + 1] = b & 15, b >> 4
            return im
        with mock.patch.object(k, 'LINKS', False):
            recht = beeld(k.oled_beeld('Radiaal-menu'))
        with mock.patch.object(k, 'LINKS', True):
            om = beeld(k.oled_beeld('Radiaal-menu'))
        self.assertTrue(any(recht.values()))
        self.assertEqual(om, {(63 - x, 31 - y): v for (x, y), v in recht.items()})

    def test_volgorde(self):
        for links, eerste in ((False, 0), (True, 7)):
            with mock.patch.object(k, 'LINKS', links):
                self.assertEqual(k.volgorde()[0], eerste)

    def test_breken(self):
        br = lambda t: len(t) * 7
        self.assertEqual(k.breek('Ctrl', br), 'Ctrl')
        self.assertEqual(k.breek('Radiaal-menu', br), 'Radiaal-\nmenu')
        self.assertEqual(k.breek('Alles selecteren', br), 'Alles\nselecteren')


class Toewijzing(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(k, 'monitoren', lambda: TWEE)
        p.start()
        self.addCleanup(p.stop)

    def test_doelen(self):
        deel = [480, 300, 960, 600]
        self.assertEqual(k.doelvlak('alles', deel), (3840, 1200, 0, 0))
        self.assertEqual(k.doelvlak('DP-0', deel), (1920, 1200, 1920, 0))
        self.assertEqual(k.doelvlak('deel', deel), (960, 600, 480, 300))
        self.assertEqual(k.doelvlak('weg', deel), (3840, 1200, 0, 0))
        self.assertEqual(k.doelvlak('deel', [9000, 9000, 900, 900]), (50, 50, 3790, 1150))

    def test_verhouding(self):
        self.assertEqual(k.tabletvlak([0, 0, 1, 1], 3840, 1200, True), (0, 0, 1, .5))
        self.assertEqual(k.tabletvlak([0, 0, 1, 1], 3840, 1200, False), (0, 0, 1, 1))
        l, t, r, o = k.tabletvlak([0, 0, 1, 1], 800, 800, True)
        self.assertAlmostEqual((r - l) * k.TABLET[0], (o - t) * k.TABLET[1])


class Instellingen(unittest.TestCase):
    def lees(self, inhoud):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(k, 'CONFIG', d + '/c.json'), \
                mock.patch('builtins.print'):
            if inhoud is not None:
                with open(k.CONFIG, 'w') as f:
                    f.write(inhoud)
            return k.laad()

    def test_geen_of_kapot_bestand_geeft_standaard(self):
        for c in (None, '', 'kapot{', '[]', '{"menu": []}'):
            self.assertEqual(self.lees(c), k.standaard())

    def test_heen_en_terug(self):
        self.assertEqual(self.lees(json.dumps(k.standaard())), k.standaard())

    def test_oud_bestand_wordt_aangevuld(self):
        c = k.standaard()
        del c['scherm'], c['linkshandig']
        self.assertEqual(self.lees(json.dumps(c)), k.standaard())

    def test_standaard_is_een_kopie(self):
        k.standaard()['menu'][0][0] = 'x'
        self.assertNotEqual(k.MENU[0][0], 'x')

    def test_alle_toetsen_en_acties_bestaan(self):
        c = k.standaard()
        soorten = {a[0] for a in k.ACTIES}
        for p in c['programmas'].values():
            for f in p['ring']:
                for combi in f[1:3]:
                    for t in combi.split('+'):
                        self.assertTrue(t in ('w4', 'w5') or k.keysym(t), t)
            for _, actie, waarde in p['knoppen'] or []:
                self.assertIn(actie, soorten)
        self.assertTrue(all(k.keysym(s) for s in k.SEIN))


class Sessie(unittest.TestCase):
    def setUp(self):
        self.t = SimpleNamespace(voor=True, herstel=mock.Mock())
        p = mock.patch('builtins.print')
        p.start()
        self.addCleanup(p.stop)

    def test_alleen_herstel_na_het_wakker_worden(self):
        k.Intuos.slaap(self.t, 0, 0, 0, 0, 0, GLib.Variant('(b)', (True,)))
        self.t.herstel.assert_not_called()
        k.Intuos.slaap(self.t, 0, 0, 0, 0, 0, GLib.Variant('(b)', (False,)))
        self.t.herstel.assert_called_once()

    def test_alleen_herstel_als_gebruiker_terug_is(self):
        for actief, keer in ((False, 0), (False, 0), (True, 1), (True, 1)):
            k.Intuos.sessie(self.t, 0, 0, 0, 0, 0, GLib.Variant('(sa{sv}as)', ('x', {'Active': GLib.Variant('b', actief)}, [])))
            self.assertEqual((self.t.voor, self.t.herstel.call_count), (actief, keer))


class Verversen(unittest.TestCase):
    def test_eerste_knopdruk_na_herstel_stuurt_beeldjes_opnieuw(self):
        t = k.Intuos.__new__(k.Intuos)
        t.gezet = {'map': 1, 'licht': 9, ('tekst', 0): 'x', ('knop', 0): 'y'}
        t.vers, t.actief, t.pas_toe, t.toets = True, {}, mock.Mock(), mock.Mock()
        with mock.patch.object(k.GLib, 'idle_add', lambda f: f()):
            t.sein('ring', True)
            t.sein('ring', True)
        t.pas_toe.assert_called_once()
        self.assertEqual(t.gezet, {'map': 1, ('knop', 0): 'y'})


if __name__ == '__main__':
    unittest.main()
