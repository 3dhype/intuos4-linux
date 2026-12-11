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


class Toetsen(unittest.TestCase):
    def setUp(self):
        t = self.t = w.IntuosWayland.__new__(w.IntuosWayland)
        self.log = []
        t.uit = SimpleNamespace(write=lambda s, c, v: self.log.append((c, v)), syn=lambda: None)
        t.vast, t.ogen, t.ring, t.pan_aan, t.pen_y, t.app = {}, [], w.Ring(), False, None, 'standaard'
        namen = {'Control_L': e.KEY_LEFTCTRL, 'z': e.KEY_Z, 'space': e.KEY_SPACE}
        p = mock.patch.object(w, 'toetscode', lambda n: namen.get(n, 0))
        p.start()
        self.addCleanup(p.stop)

    def test_combinatie(self):
        self.t.stuur('Control_L+z')
        self.assertEqual(self.log, [(e.KEY_LEFTCTRL, 1), (e.KEY_Z, 1), (e.KEY_Z, 0), (e.KEY_LEFTCTRL, 0)])

    def test_zoomen_houdt_ctrl_vast_tijdens_het_wiel(self):
        self.t.stuur('Control_L+w4')
        self.assertEqual(self.log, [(e.KEY_LEFTCTRL, 1), (e.REL_WHEEL, 1), (e.REL_WHEEL_HI_RES, 120), (e.KEY_LEFTCTRL, 0)])

    def test_onbekende_toets_stuurt_niets(self):
        with mock.patch('builtins.print'):
            self.t.stuur('Control_L+bestaatniet')
        self.assertEqual(self.log, [])

    def test_vasthouden_blijft_niet_hangen(self):
        self.t.houd('Control_L', True)
        self.t.sluit()
        self.assertEqual(self.log, [(e.KEY_LEFTCTRL, 1), (e.KEY_LEFTCTRL, 0)])
        self.t.houd('Control_L', False)
        self.assertEqual(len(self.log), 2)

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
