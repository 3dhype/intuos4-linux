# SPDX-License-Identifier: GPL-3.0-or-later
"""Toetst de Wayland-kant zonder tablet, uinput of bureaublad."""
import os, sys, unittest
from types import SimpleNamespace
from unittest import mock
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import intuos4 as k
import wayland as w
from evdev import ecodes as e

STAAT = (1, [(('DP-1', 'DEL', 'U24', 'A'), [('m', 1920, 1200, 60., 1., [], {'is-current': True}), ('n', 800, 600, 60., 1., [], {})], {}),
             (('DP-2', 'DEL', 'U24', 'B'), [('m', 3840, 2160, 60., 2., [], {'is-current': True})], {})],
         [(0, 0, 1., 1, True, [('DP-1', 'DEL', 'U24', 'A')], {}), (1200, 0, 2., 0, False, [('DP-2', 'DEL', 'U24', 'B')], {})], {})


class Ring(unittest.TestCase):
    def loop(self, *standen):
        r = w.Ring()
        return [r.stapjes(s) for s in standen]

    def test_aanraken_en_loslaten_doet_niets(self):
        self.assertEqual(self.loop(40, 0, 10, 0), [0, 0, 0, 0])

    def test_draaien(self):
        self.assertEqual(self.loop(10, 11, 13, 12), [0, 1, 2, -1])

    def test_over_de_nul_heen(self):
        self.assertEqual(self.loop(71, 1, 70), [0, 2, -3])


class Scherm(unittest.TestCase):
    def test_gedraaid_en_geschaald(self):
        s = w.lees_staat(STAAT)
        self.assertEqual(s['DP-1'][3], (1200, 1920, 0, 0))
        self.assertEqual(s['DP-2'], ('DEL', 'U24', 'B', (1920, 1080, 1200, 0)))

    def test_traag_bureaublad_houdt_het_laatste_antwoord(self):
        with mock.patch.multiple(w, _staat={}, _staat_tijd=-99):
            with mock.patch.object(w, 'roep', lambda *a, **b: STAAT):
                self.assertEqual(len(w.staat()), 2)
            w._staat_tijd = -99
            with mock.patch.object(w, 'roep', lambda *a, **b: None):
                self.assertEqual(len(w.staat()), 2)

    def test_antwoord_van_cinnamon(self):
        self.assertEqual(w.lees_eval((True, '"krita"')), 'krita')
        for fout in (None, (False, 'x'), (True, ''), (True, '{')):
            self.assertIsNone(w.lees_eval(fout))


class Cursor(unittest.TestCase):
    """De muis en de pen hebben elk een eigen cursor; de laatst bewogen cursor telt."""
    def setUp(self):
        self.muis = (960, 600)
        for wat in (mock.patch.multiple(w, _pen=None, _muis=None, _bewoog=False),
                    mock.patch.object(w, 'muisplek', lambda: self.muis)):
            wat.start()
            self.addCleanup(wat.stop)

    def pen(self, plek):
        w._pen, w._bewoog = plek, True

    def test_zonder_pen_telt_de_muis(self):
        self.assertEqual(w.cursor(), (960, 600))

    def test_pen_en_daarna_de_muis(self):
        w.cursor()
        self.pen((3000, 100))
        self.assertEqual(w.cursor(), (3000, 100))
        self.assertEqual(w.cursor(), (3000, 100))
        self.muis = (10, 10)
        self.assertEqual(w.cursor(), (10, 10))
        self.pen((3000, 200))
        self.assertEqual(w.cursor(), (3000, 200))

    def test_verhouding(self):
        with mock.patch.object(k, 'TABLET', (65024, 40640)):
            self.assertEqual(w.tabletvlak(3840, 1200, True), (0, 0, 1, .5))
            self.assertEqual(w.tabletvlak(1200, 1500, True), (0, 0, .5, 1))
            self.assertEqual(w.tabletvlak(3840, 1200, False), (0, 0, 1, 1))

    def test_penplek(self):
        b, h = k.TABLET
        vlak, scherm = (0, 0, 1, .5), (3840, 1200, 0, 0)
        with mock.patch.object(k, 'LINKS', False):
            self.assertEqual(w.penplek(0, 0, vlak, scherm), (0, 0))
            self.assertEqual(w.penplek(b, h // 2, vlak, scherm), (3839, 1199))
            self.assertEqual(w.penplek(b, h, vlak, scherm), (3839, 1199))
        with mock.patch.object(k, 'LINKS', True):
            self.assertEqual(w.penplek(b, h, vlak, scherm), (0, 0))
            self.assertEqual(w.penplek(0, h // 2, vlak, (1920, 1200, 1920, 0)), (3839, 1199))


RAND = w.rand       # de tests hieronder vervangen hem


class Toetsen(unittest.TestCase):
    terug = (3839, 900)

    def setUp(self):
        for wat in (mock.patch.multiple(w, _pen=None, _muis=None, _bewoog=False),
                    mock.patch.object(w, 'muisplek', lambda: (960, 600)),
                    mock.patch.object(w, 'echte_muis', lambda: False), mock.patch.object(w, 'rand', lambda: (3839, 900)),
                    mock.patch.object(w, 'zet_muis', self.zet)):
            wat.start()
            self.addCleanup(wat.stop)
        t = self.t = w.IntuosWayland.__new__(w.IntuosWayland)
        self.log = []
        t.uit = SimpleNamespace(write=lambda s, c, v: self.log.append((c, v)), syn=lambda: None)
        t.pen_xy, t.pen_vlak, t.muis_bij = [None, None], None, None
        t.thuis, t.klok, t.pen_bij, t.pen_was = None, None, True, True
        t.lijst, t.mee, t.punt_neer, t.erfenis = [], False, False, False
        t.volger = SimpleNamespace(write=lambda s, c, v: self.log.append(('volg', c, v)), syn=lambda: None)
        self.addCleanup(lambda: t.klok and w.GLib.source_remove(t.klok))
        t.vast, t.ogen, t.ring, t.pan_aan, t.pen_y, t.app = {}, [], w.Ring(), False, None, 'standaard'
        namen = {'Control_L': e.KEY_LEFTCTRL, 'z': e.KEY_Z, 'space': e.KEY_SPACE}
        p = mock.patch.object(w, 'toetscode', lambda n: namen.get(n, 0))
        p.start()
        self.addCleanup(p.stop)

    def zet(self, *plek):
        self.log.append(('muis', plek))
        w._muis = plek
        return True

    def test_wiel_gaat_naar_de_pen(self):
        self.t.pen_vlak = (0, 0, 1, 1), (3840, 1200, 0, 0)
        with mock.patch.object(k, 'LINKS', False):
            for soort, code, waarde in ((e.EV_ABS, e.ABS_X, 0), (e.EV_ABS, e.ABS_Y, 0), (e.EV_SYN, 0, 0)):
                self.t.lees_pen(soort, code, waarde)
        self.t.stuur('w4')
        duw, wiel = [(e.REL_X, -1), (e.REL_X, 1)], [(e.REL_WHEEL, 1), (e.REL_WHEEL_HI_RES, 120)]
        self.assertEqual(self.log, [('muis', (0, 0))] + duw + wiel)
        self.log.clear()
        with mock.patch.object(w, 'muisplek', lambda: (0, 0)):
            self.t.stuur('w4')                  # de muiscursor staat er al
            self.assertEqual(self.log, wiel)
            self.log.clear()
            self.t.pan_aan = True
            self.assertTrue(self.t.zet_terug())     # nog bezig, later opnieuw proberen
            self.t.pan_aan = False
            w.GLib.source_remove(self.t.klok)
            self.assertFalse(self.t.zet_terug())
        self.assertEqual(self.log, [('muis', self.terug)] + duw)

    def test_met_muis_gaat_de_cursor_terug(self):
        self.terug = (960, 600)
        with mock.patch.object(w, 'echte_muis', lambda: True):
            self.test_wiel_gaat_naar_de_pen()

    def test_pen_weg_dan_neemt_de_muis_het_over(self):
        self.t.pen_vlak = (0, 0, 1, 1), (3840, 1200, 0, 0)
        b, h = k.TABLET
        with mock.patch.object(k, 'LINKS', False):
            for x, y, tool in ((b, 0, None), (0, 0, 0), (b, h, 1)):     # bij het optillen meldt het tablet plek 0, 0
                for soort, code, waarde in ((e.EV_ABS, e.ABS_X, x), (e.EV_ABS, e.ABS_Y, y),
                                            (e.EV_KEY, e.BTN_TOOL_PEN, tool), (e.EV_SYN, 0, 0)):
                    if waarde is not None:
                        self.t.lees_pen(soort, code, waarde)
        self.assertEqual([p for s, p in self.log if s == 'muis'], [(3839, 0)])     # nog niet: dat wist de pencursor
        w.GLib.source_remove(self.t.klok)
        self.assertFalse(self.t.zet_terug())
        self.assertEqual([p for s, p in self.log if s == 'muis'], [(3839, 0), self.terug])
        self.assertEqual(w._pen, (3839, 1199))

    def test_pen_kort_terug_dan_blijft_de_cursor(self):
        w._pen = (10, 10)
        for bij in (False, True, False):
            self.t.pen_bij = bij
            self.t.wissel_cursor()
        self.log.clear()
        w.GLib.source_remove(self.t.klok)
        self.assertFalse(self.t.zet_terug())
        self.assertEqual(self.log, [])

    def test_muis_loopt_mee_boven_chromium(self):
        self.t.lijst = [[0, 0, 3840, 1200, 7], [100, 100, 500, 500, 8], [300, 300, 50, 50, 7]]
        with mock.patch.dict(w._chromium, {7: False, 8: True}, clear=True), \
                mock.patch.object(w, 'muisplek', lambda: w._muis), \
                mock.patch.object(w, 'bureaubladvlak', lambda: (0, 0, 3840, 1200)):
            self.t.volg_pen((50, 50))               # ander programma
            self.t.volg_pen((310, 310))             # ander venster ligt eroverheen
            self.t.volg_pen((150, 200))             # de cursor van dat venster staat er nog
            self.assertEqual(self.log, [])
            for bij in (0, 1):
                self.t.lees_pen(e.EV_KEY, e.BTN_TOOL_PEN, bij)
                self.t.lees_pen(e.EV_SYN, 0, 0)
            self.assertFalse(self.t.erfenis)
            self.t.volg_pen((4000, 50))             # buiten alle vensters, zoals het paneel
            self.log.clear()
            self.t.volg_pen((150, 200))
            x, y = [v for _, _, v in self.log]
            self.assertEqual((x * 3840 // w.VOLGMAAT, y * 1200 // w.VOLGMAAT), (150, 200))
            self.t.thuis = self.terug
            w._pen = (150, 200)
            self.assertFalse(self.t.zet_terug())    # blijft bij de pen
            self.t.volg_pen((150, 200))             # pen ligt stil
            self.t.punt_neer = True
            self.t.volg_pen((160, 200))             # slepen: niet storen
            self.assertEqual(len(self.log), 2)
            self.t.punt_neer = False
            self.log.clear()
            self.t.volg_pen((50, 50))               # weer uit het venster
            w.GLib.source_remove(self.t.klok)
            self.assertFalse(self.t.zet_terug())
            self.assertEqual([p for p in self.log if p[0] == 'muis'], [('muis', self.terug)])

    def test_chromium_herkennen(self):
        with mock.patch.dict(w._chromium, clear=True), mock.patch('os.readlink', lambda p: '/opt/app/app'), \
                mock.patch('os.path.exists', lambda p: p == '/opt/app/chrome_100_percent.pak'):
            self.assertTrue(w.chromium(5))
            self.assertFalse(w.chromium(0))
        self.assertFalse(w.chromium(os.getpid()))

    def test_hoek_rechtsonder(self):
        staat = {1: (0, 0, 0, (1920, 1200, 0, 0)), 2: (0, 0, 0, (1920, 1200, 1920, 0))}
        with mock.patch.object(w, 'staat', lambda: staat):
            self.assertEqual(RAND(), (3839, 1199))

    def test_muis_in_gebruik_blijft_staan(self):
        w._muis, self.t.thuis = (0, 0), (5, 5)
        self.assertFalse(self.t.zet_terug())
        self.assertEqual(self.log, [])

    def test_combinatie(self):
        self.t.stuur('Control_L+z')
        self.assertEqual(self.log, [(e.KEY_LEFTCTRL, 1), (e.KEY_Z, 1), (e.KEY_Z, 0), (e.KEY_LEFTCTRL, 0)])

    def test_zoomen_houdt_ctrl_vast_tijdens_het_wiel(self):
        self.t.stuur('Control_L+w4')
        self.assertEqual(self.log, [(e.KEY_LEFTCTRL, 1), (w.LEEG, 1), (w.LEEG, 0), (e.REL_WHEEL, 1),
                                    (e.REL_WHEEL_HI_RES, 120), (e.KEY_LEFTCTRL, 0)])

    def test_onbekende_toets_stuurt_niets(self):
        with mock.patch('builtins.print'):
            self.t.stuur('Control_L+bestaatniet')
        self.assertEqual(self.log, [])

    def test_vasthouden_blijft_niet_hangen(self):
        self.t.houd('Control_L', True)
        self.t.sluit()
        self.assertEqual(self.log, [(e.KEY_LEFTCTRL, 1), (w.LEEG, 1), (w.LEEG, 0), (e.KEY_LEFTCTRL, 0)])
        self.t.houd('Control_L', False)
        self.assertEqual(len(self.log), 4)

    def test_pannen_in_tekenprogramma(self):
        self.t.app = 'krita'
        self.t.pan(True)
        self.t.pan(False)
        self.assertEqual(self.log, [(e.KEY_SPACE, 1), (e.KEY_SPACE, 0)])

    def test_pannen_scrollt_met_de_pen(self):
        self.t.pan(True)
        self.t.lees_pen(e.EV_ABS, e.ABS_Y, 10000)
        self.t.lees_pen(e.EV_ABS, e.ABS_Y, 10000 + k.TABLET[1] // 30)
        self.t.pan(False)
        self.t.lees_pen(e.EV_ABS, e.ABS_Y, 30000)
        self.assertEqual([c for c, _ in self.log], [e.REL_WHEEL, e.REL_WHEEL_HI_RES])

    def test_knoppen(self):
        seinen = []
        self.t.sein = lambda *a: seinen.append(a)
        for links in (False, True):
            with mock.patch.object(k, 'LINKS', links):
                self.t.lees_pad(e.EV_KEY, e.BTN_0 + 1, 1)
        self.t.lees_pad(e.EV_KEY, e.BTN_0, 1)
        self.t.lees_pad(e.EV_KEY, e.BTN_0, 2)
        for s in (5, 7, 6):
            self.t.lees_pad(e.EV_ABS, e.ABS_WHEEL, s)
        self.assertEqual(seinen, [(0, True), (7, True), ('ring', True), ('rechts', True), ('rechts', True), ('links', True)])


if __name__ == '__main__':
    unittest.main()
