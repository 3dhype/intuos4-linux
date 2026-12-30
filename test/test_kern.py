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

    def test_icoontjes(self):
        for naam, (_, tekening) in k.ICONEN.items():
            im = k.oled_plaatje(':' + naam)
            self.assertEqual(im.tobytes(), k.icoon(tekening).tobytes(), naam)
            self.assertLessEqual(set(im.getdata()), {0, 255})
            self.assertTrue(any(im.getdata()), naam)
            rijen = tekening.split()
            self.assertEqual({len(r) for r in rijen}, {len(rijen[0])}, naam)      # rechthoekig
            self.assertLessEqual((len(rijen[0]), len(rijen)), (64, 32), naam)
        for a in k.ACTIES:
            if a[2].startswith(':'):
                self.assertIn(a[2][1:], k.ICONEN, a)
        self.assertNotEqual(k.oled_plaatje('Handje').tobytes(), k.oled_plaatje(':hand').tobytes())
        self.assertIsNone(k.icoon_van(':bestaatniet'))

    def test_oude_standaardnamen_houden_hun_icoontje(self):
        self.assertEqual(k.icoon_van(k.T('Instel-lingen')), 'info')
        self.assertEqual(k.icoon_van(k.T('Pannen')), 'hand')

    def test_menuknop_is_de_supertoets(self):
        self.assertEqual(k.omschrijving([':blad', 'toets', 'Super_L']),
                         next(a[1] for a in k.ACTIES if a[0] == 'startmenu'))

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
        self.t = SimpleNamespace(voor=True, herstel=mock.Mock(), pen_dichtbij=mock.Mock())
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


class Pennen(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        for naam, waarde in (('PENLOG', self.d.name + '/log.json'), ('xset', mock.Mock()), ('pen_stand', mock.Mock()),
                             ('pen_schema', lambda: None)):
            p = mock.patch.object(k, naam, waarde)
            p.start()
            self.addCleanup(p.stop)
        self.t = k.Intuos.__new__(k.Intuos)
        self.t.cfg, self.t.d, self.t.pen_id, self.t.pen_knoppen = k.standaard(), None, 8, None
        self.t.melding = mock.Mock()

    def pak(self, serie, soort='160802'):
        k.pen_stand.return_value = (serie, soort)
        self.t.pen_gewisseld()
        return [c.args[3] for c in k.xset.call_args_list[-2:]]

    def test_drukstand(self):
        self.assertEqual([k.druk_stand(c) for c in k.DRUK], list(range(7)))
        self.assertEqual(k.druk_stand([24, 1, 100, 76]), 4)

    def test_soortnaam(self):
        if os.path.exists(k.STIFTEN):
            self.assertEqual(k.pen_soort('802'), 'Grip Pen')
        self.assertEqual(k.pen_soort('fffffff'), '')

    def test_eigen_knoppen_per_pen(self):
        self.t.cfg['pennen'] = {'a1': {'naam': 'Mijn pen', 'knoppen': [['toets', 'Control_L+z'], ['menu', '']]},
                                'b2': {'naam': '', 'knoppen': [None, ['pan', '']]}}
        self.assertEqual(self.pak('a1'), ['key +Control_L +z', 'button +21'])
        self.assertEqual(self.pak('b2'), ['button +2', 'pan'])
        self.assertEqual(self.pak('c3'), ['button +2', 'button +3'])
        aantal = k.xset.call_count
        self.pak('c3')
        self.assertEqual(k.xset.call_count, aantal)         # zelfde knoppen: niets opnieuw zetten

    def test_log_en_melding_bij_een_andere_pen(self):
        self.pak('a1')
        self.t.melding.toon.assert_not_called()
        self.pak('b2', '802')
        self.t.melding.toon.assert_called_once()
        self.assertIn('Grip Pen b2' if os.path.exists(k.STIFTEN) else 'b2', self.t.melding.toon.call_args.args[0])
        log = k.pen_log()
        self.assertEqual((log['laatst'], log['pennen']['a1']['soort']), ('b2', '160802'))
        self.assertEqual([s for s, _ in k.pennen(self.t.cfg)], ['b2', 'a1'])

    def test_penknop_geeft_zijn_actie(self):
        self.t.cfg['pennen'] = {'a1': {'naam': '', 'knoppen': [None, ['menu', '']]}}
        self.pak('a1')
        self.t.actief, self.t.vers, self.t.toets = {}, False, mock.Mock()
        self.t.sein('pen1', True)
        self.t.sein('pen1', False)
        self.t.sein('pen0', True)
        self.assertEqual([c.args for c in self.t.toets.call_args_list],
                         [('menu', True, ''), ('menu', False, ''), ('niets', True, '')])

    def test_kapotte_peninstellingen_geven_standaard(self):
        c = k.standaard()
        c['pennen'] = {'a1': {'naam': 'x', 'knoppen': [['rm -rf', '']]}}
        with mock.patch.object(k, 'CONFIG', self.d.name + '/c.json'), mock.patch('builtins.print'):
            with open(k.CONFIG, 'w') as f:
                json.dump(c, f)
            self.assertEqual(k.laad(), k.standaard())



class Drukproef(unittest.TestCase):
    def test_omrekenen(self):
        zacht, recht, stevig = k.DRUK[0], k.DRUK[3], k.DRUK[6]
        for p in (0, .2, .5, .8, 1):
            self.assertEqual(k.druk_om(p, recht, recht), p)
            for a in k.DRUK:            # heen en terug komt op hetzelfde uit
                self.assertAlmostEqual(k.druk_om(k.druk_om(p, recht, a), a, recht), p, places=2)
        self.assertGreater(k.druk_om(.3, recht, zacht), .4)
        self.assertLess(k.druk_om(.3, recht, stevig), .2)


class Companion(unittest.TestCase):
    """De Cintiq Companion: acht knoppen zonder schermpjes, geen ring, pen op het eigen scherm."""
    EIGEN = ('LVDS-1', 'Ingebouwd', (1920, 1080, 0, 0))
    EXTRA = ('HDMI-1', 'Extra', (2560, 1440, 1920, 0))

    def setUp(self):
        self.x = []
        for naam, wat in (('CINTIQ', True), ('monitoren', lambda: [self.EIGEN, self.EXTRA]),
                          ('xset', lambda *a: self.x.append(a))):
            p = mock.patch.object(k, naam, wat)
            p.start()
            self.addCleanup(p.stop)
        t = self.t = k.Intuos.__new__(k.Intuos)
        t.cfg, t.app, t.gezet, t.pad, t.voor = k.standaard(), 'standaard', {}, '/bestaat/niet', True
        t.menu, t.modus, t.precisie = SimpleNamespace(keuzes=None), {}, False
        t.tijdelijk = t.muis = t.sch_nu = None

    def test_standaard_klopt_met_laad(self):
        knoppen = k.standaard()['programmas']['standaard']['knoppen']
        self.assertEqual(len(knoppen), 8)
        mag = {a[0] for a in k.acties()}
        self.assertFalse(mag & set(k.NIET_CINTIQ))
        for _, actie, waarde in knoppen:
            self.assertIn(actie, mag)
            for toets in waarde.split('+') if waarde else []:
                self.assertTrue(k.keysym(toets), toets)

    def test_knoppen_en_pen(self):
        with mock.patch('builtins.open', side_effect=AssertionError('er zijn geen schermpjes')):
            self.t.pas_toe()
        knop = {a[2]: a[3] for a in self.x if a[:2] == ('Pad pad', 'Button')}
        self.assertEqual(set(knop), {2, 3, 8, 9, 10, 11, 12, 13})
        self.assertEqual(knop[11], 'key +Control_L +KP_Add')        # cirkel boven
        self.assertEqual(knop[12], 'key +Control_L +z')             # cirkel links
        self.assertEqual(knop[2], 'key +' + k.SEIN[0])
        self.assertIn(('Pen stylus', 'Area', 400, 400, 59152, 33448), self.x)
        self.assertIn(('Pen stylus', 'MapToOutput', '1920x1080+0+0'), self.x)

    def test_schermwissel_begint_op_het_eigen_scherm(self):
        self.assertEqual([d for d, _ in k.doelen()], ['LVDS-1', 'HDMI-1'])
        self.assertEqual(self.t.doel(), 'LVDS-1')
        self.t.wissel_scherm()
        self.assertEqual(self.t.doel(), 'HDMI-1')
        self.assertIn(('Pen stylus', 'MapToOutput', '2560x1440+1920+0'), self.x)
        self.t.wissel_scherm()
        self.assertEqual(self.t.doel(), 'LVDS-1')

    def test_tweede_scherm_losgehaald(self):
        self.t.tijdelijk = 'HDMI-1'
        with mock.patch.object(k, 'monitoren', lambda: [self.EIGEN]):
            self.assertEqual(self.t.doel(), 'LVDS-1')

    def test_herkenning(self):
        lijst = ('Wacom ISDv5 30A Pen stylus      \tid: 10\ttype: STYLUS\n'
                 'Wacom ISDv5 30A Pad pad         \tid: 11\ttype: PAD\n'
                 'Wacom ISDv5 30C Finger touch    \tid: 12\ttype: TOUCH\n'
                 'Wacom ISDv5 30A Pen eraser      \tid: 14\ttype: ERASER\n')
        with mock.patch.object(k, 'oled_dir', lambda: '/x/0003:056A:030A.0004'), \
                mock.patch.object(k, 'WAYLAND', False), mock.patch.object(k, 'NAAM', ''), \
                mock.patch.object(k, 'PENNEN', []), \
                mock.patch.object(k.subprocess, 'run', return_value=SimpleNamespace(stdout=lijst)):
            self.assertTrue(k.vind_tablet(True))
            self.assertEqual(k.NAAM, 'Wacom ISDv5 30A ')
            self.assertEqual(k.PENNEN, ['Pen stylus', 'Pen eraser'])
            self.assertFalse(k.LINKS)
        self.assertEqual(self.x, [])


class Update(unittest.TestCase):
    """Na een update van het pakket start het achtergrondprogramma zichzelf opnieuw."""
    def draai(self, verander):
        map_ = tempfile.TemporaryDirectory()
        self.addCleanup(map_.cleanup)
        for n in ('intuos4.py', 'taal.py'):
            with open(os.path.join(map_.name, n), 'w') as f:
                f.write('# oud')
        keer = []
        lus = GLib.MainLoop()
        m = k.bewaak_update(lambda: keer.append(1), map_.name, wacht=200)
        if verander:
            def schrijf():
                pad = os.path.join(map_.name, 'intuos4.py')
                with open(pad, 'w') as f:
                    f.write('# nieuw')
                os.utime(pad, ns=(1, 1))
            GLib.timeout_add(50, schrijf)
            GLib.timeout_add(80, schrijf)       # dpkg schrijft vaker achter elkaar: toch één keer
        GLib.timeout_add(1500, lus.quit)
        lus.run()
        m.cancel()
        return keer

    def test_herstart_na_update(self):
        self.assertEqual(self.draai(True), [1])

    def test_niets_veranderd(self):
        self.assertEqual(self.draai(False), [])


class Vingerrust(unittest.TestCase):
    """Het aanraakscherm van de Companion staat stil bij de pen, en nooit midden in een aanraking."""
    def setUp(self):
        import intuos4
        test = self
        self.nu, self.raak, self.vast, self.fout = 0.0, [], False, None

        class Scherm:
            def active_keys(self):
                return test.raak

            def grab(self):
                if test.fout:
                    raise test.fout
                test.vast = True

            def close(self):
                test.vast = False
        self.r = intuos4.Vingerrust(Scherm, lambda: self.nu)
        p = mock.patch.object(intuos4.GLib, 'timeout_add', return_value=1)
        p.start()
        self.addCleanup(p.stop)

    def verder(self, sec):
        self.nu += sec
        if self.r.loopt:
            self.r.tik()

    def test_uit_bij_de_pen_en_daarna_weer_aan(self):
        self.r.zet(True, True)
        self.assertTrue(self.vast)
        self.r.zet(True, False)
        self.verder(.3)
        self.assertTrue(self.vast)
        self.verder(.4)
        self.assertFalse(self.vast)
        self.assertIsNone(self.r.loopt and self.r.tik() or None)

    def test_hand_op_het_scherm_houdt_het_stil(self):
        self.r.zet(True, True)
        self.r.zet(True, False)
        self.raak = [330]
        self.verder(5)
        self.assertTrue(self.vast)
        self.raak = []
        self.verder(.1)
        self.assertFalse(self.vast)

    def test_niet_vastpakken_tijdens_een_aanraking(self):
        self.raak = [330]
        self.r.zet(True, True)
        self.assertFalse(self.vast)
        self.raak = []
        self.verder(.05)
        self.assertTrue(self.vast)

    def test_pen_komt_snel_terug(self):
        self.r.zet(True, True)
        self.r.zet(True, False)
        self.verder(.3)
        self.r.zet(True, True)
        self.verder(5)
        self.assertTrue(self.vast)

    def test_nooit_aan_en_andere_gebruiker(self):
        self.r.zet(False, True)
        self.assertFalse(self.vast)
        self.r.zet(True, True)
        self.r.zet(False, True)
        self.assertFalse(self.vast)

    def test_geen_toegang(self):
        self.fout = PermissionError(13, 'geen toegang')
        with mock.patch('builtins.print'):
            self.r.zet(True, True)
        self.assertFalse(self.vast)
        self.assertIsNone(self.r.loopt)


class Themakleur(unittest.TestCase):
    def test_tint_houdt_de_kleur(self):
        import colorsys, kleur
        for k in ((.21, .66, .33), (.36, .44, .73), (.95, .95, .2), (0, 0, 0), (1, 1, 1), (.5, .5, .5)):
            uit = kleur.tint(k, .38, .56)
            h, l, s = colorsys.rgb_to_hls(*uit)
            self.assertTrue(.379 <= l <= .561)
            if colorsys.rgb_to_hls(*k)[2] > .1:
                self.assertAlmostEqual(h, colorsys.rgb_to_hls(*k)[0], 3)

    def test_geen_vast_blauw_meer(self):
        map_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src')
        for naam in os.listdir(map_):
            if naam.endswith('.py') and naam != 'kleur.py':
                with open(os.path.join(map_, naam)) as f:
                    self.assertNotRegex(f.read(), r'\.45, \.62, 1|\.21, \.32, \.56|\.3, \.5, \.95|\.2, \.45, \.8')


if __name__ == '__main__':
    unittest.main()
