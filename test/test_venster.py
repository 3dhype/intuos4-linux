# SPDX-License-Identifier: GPL-3.0-or-later
"""Toetst het proefvlak en de knop Toepassen. Heeft een scherm nodig."""
import json, os, sys, tempfile, unittest
from unittest import mock
os.environ['GSETTINGS_BACKEND'] = 'memory'       # nooit de echte peninstellingen aanraken
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))


@unittest.skipUnless(os.environ.get('DISPLAY'), 'geen scherm')
class Proefvlak(unittest.TestCase):
    def test_tekenen_geeft_geen_fouten(self):
        import instellingen as n
        from gi.repository import Gdk, Gtk
        fouten, gezien = [], []
        oud = sys.excepthook
        sys.excepthook = lambda *a: fouten.append(a[1])
        self.addCleanup(setattr, sys, 'excepthook', oud)
        w = Gtk.OffscreenWindow()
        p = n.Proefvlak(gezien.append)
        w.add(p)
        w.show_all()

        def ev(soort, x):
            e = Gdk.Event.new(soort)
            e.x, e.y, e.window = x, 50, p.get_window()
            return e
        p.emit('motion-notify-event', ev(Gdk.EventType.MOTION_NOTIFY, 5))      # zweven, niet tekenen
        p.emit('button-press-event', ev(Gdk.EventType.BUTTON_PRESS, 10))
        for x in range(10, 400, 3):
            p.emit('motion-notify-event', ev(Gdk.EventType.MOTION_NOTIFY, x))
        p.emit('button-release-event', ev(Gdk.EventType.BUTTON_RELEASE, 400))
        while Gtk.events_pending():
            Gtk.main_iteration()
        self.assertEqual(fouten, [])
        self.assertIn('50%', p.druk.get_text())
        self.assertIsNone(p.vorig)
        w.destroy()



@unittest.skipUnless(os.environ.get('DISPLAY'), 'geen scherm')
class Toepassen(unittest.TestCase):
    PEN = 'abc123'

    def setUp(self):
        import instellingen as n
        from gi.repository import Gtk
        self.n, self.Gtk = n, Gtk
        map_ = tempfile.TemporaryDirectory()
        self.addCleanup(map_.cleanup)
        cfg = n.kern.standaard()
        cfg['pennen'][self.PEN] = {'naam': 'Proef', 'knoppen': [None, None]}
        for naam, bestand, inhoud in (('CONFIG', 'cfg.json', cfg),
                                      ('PENLOG', 'log.json', {'pennen': {self.PEN: {'soort': '0'}}, 'laatst': self.PEN})):
            pad = os.path.join(map_.name, bestand)
            with open(pad, 'w') as f:
                json.dump(inhoud, f)
            p = mock.patch.object(n.kern, naam, pad)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(n.Inhoud, 'lees_pen', lambda *_: None)
        p.start()
        self.addCleanup(p.stop)
        self.w = n.Inhoud()
        self.addCleanup(self.w.destroy)
        self.w.pen = None
        self.w.kies_pen(self.PEN)

    def opgeslagen(self):
        with open(self.n.kern.CONFIG) as f:
            return json.load(f)

    def test_pas_na_toepassen(self):
        w = self.w
        self.assertFalse(w.gewijzigd())
        w.cfg['helderheid'] = 3
        w.kijk_stand()
        self.assertTrue(w.toepas.get_sensitive())
        self.assertNotEqual(self.opgeslagen()['helderheid'], 3)
        w.toepas.clicked()
        self.assertEqual(self.opgeslagen()['helderheid'], 3)
        self.assertFalse(w.toepas.get_sensitive())

    def test_keuze_systeeminstellingen(self):
        """Het vinkje bepaalt of Cinnamon de pagina laat zien."""
        import importlib.util
        pad = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pakket', 'cs_intuos4.py')
        spec = importlib.util.spec_from_file_location('cs_intuos4', pad)
        cs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cs)
        cs.CONFIG = self.n.kern.CONFIG
        toont = lambda: cs.Module._loadCheck(None)
        self.assertTrue(self.w.systeem.get_active())
        self.assertTrue(toont())
        for aan in (False, True):
            self.w.systeem.set_active(aan)
            self.assertNotEqual(toont(), aan)       # wacht op Toepassen
            self.w.bewaar()
            self.assertEqual(toont(), aan)
            self.assertEqual(self.n.kern.laad()['systeem'], aan)
        with open(cs.CONFIG, 'w') as f:
            f.write('{kapot')
        self.assertTrue(toont())

    def test_terugdraaien_is_geen_wijziging(self):
        oud = self.w.cfg['helderheid']
        self.w.cfg['helderheid'] = 3
        self.assertTrue(self.w.gewijzigd())
        self.w.cfg['helderheid'] = oud
        self.assertFalse(self.w.gewijzigd())

    def test_pen_wacht_op_toepassen(self):
        k = self.n.kern
        if not k.pen_schema():
            self.skipTest('geen peninstellingen op dit bureaublad')
        echt = lambda: k.pen_bureaublad(self.PEN).get_string(k.PEN_SLEUTEL[0])
        self.w.pen_bureau(self.PEN).set_string(k.PEN_SLEUTEL[0], 'back')
        self.assertTrue(self.w.gewijzigd())
        self.assertNotEqual(echt(), 'back')
        self.w.bewaar()
        self.assertEqual(echt(), 'back')
        self.assertFalse(self.w.gewijzigd())

    def test_proefvlak_gebruikt_gekozen_druk_zonder_toepassen(self):
        k, GLib = self.n.kern, self.n.GLib
        if not k.pen_schema():
            self.skipTest('geen peninstellingen op dit bureaublad')
        self.assertIsNone(self.w.druk_proef(False))
        self.w.pen_bureau(self.PEN).set_value('pressure-curve', GLib.Variant('ai', k.DRUK[6]))
        self.assertLess(self.w.druk_proef(False)(.5), .5)
        self.assertIsNone(self.w.druk_proef(True))          # de gum is niet veranderd
        self.assertTrue(self.w.gewijzigd())
        self.w.bewaar()
        self.assertIsNone(self.w.druk_proef(False))         # nu doet het tablet het zelf

    def test_pen_vergeten_wacht_op_toepassen(self):
        k = self.n.kern
        with mock.patch.object(self.w, 'vraag', return_value=True):
            self.w.vergeet_pen(None)
        self.assertIn(self.PEN, k.pen_log()['pennen'])
        self.assertIn(self.PEN, self.opgeslagen()['pennen'])
        self.w.bewaar()
        self.assertNotIn(self.PEN, k.pen_log()['pennen'])
        self.assertNotIn(self.PEN, self.opgeslagen()['pennen'])

    def test_sluiten(self):
        R = self.Gtk.ResponseType
        self.assertTrue(self.w.mag_dicht())
        self.w.cfg['helderheid'] = 3
        for keus, dicht, waarde in ((R.CANCEL, False, False), (R.NO, True, False), (R.YES, True, True)):
            with mock.patch.object(self.Gtk.MessageDialog, 'run', return_value=keus, create=True):
                self.assertEqual(self.w.mag_dicht(), dicht)
            self.assertEqual(self.opgeslagen()['helderheid'] == 3, waarde)



@unittest.skipUnless(os.environ.get('DISPLAY'), 'geen scherm')
class Gebaren(Toepassen):
    """Het tabblad Gebaren van de Companion, met de instellingen van Cinnamon in het geheugen."""
    def setUp(self):
        import instellingen as n
        if not n.Gio.SettingsSchemaSource.get_default().lookup(n.kern.GEBAREN, True):
            self.skipTest('geen Cinnamon')
        p = mock.patch.object(n.kern, 'CINTIQ', True)
        p.start()
        self.addCleanup(p.stop)
        # na het sluiten van het venster, en voordat CINTIQ terugspringt
        self.addCleanup(self.uitlopen)
        super().setUp()
        self.echt = n.kern.gebaren()
        for k in self.echt.props.settings_schema.list_keys():
            self.echt.reset(k)

    def uitlopen(self):
        """Laat wachtende timers van het venster aflopen."""
        klaar = []
        self.n.GLib.timeout_add(100, lambda: klaar.append(1))
        while not klaar:
            self.Gtk.main_iteration()

    def rij(self, sleutel):
        r = self.w.gebaar(sleutel)
        self.addCleanup(r.destroy)
        return r.get_children()

    def test_gebaar_kiezen(self):
        keuze, opdracht = self.rij('swipe-left-3')
        keuze.set_active_id('CLOSE')
        self.assertTrue(self.w.gewijzigd())
        self.assertNotEqual(self.echt.get_string('swipe-left-3'), 'CLOSE::end')
        self.w.bewaar()
        self.assertEqual(self.echt.get_string('swipe-left-3'), 'CLOSE::end')
        self.assertFalse(self.w.gewijzigd())
        for actie, tekst, goed in (('EXEC', '', ''), ('EXEC', 'xed --new-window', 'EXEC::xed --new-window::end'),
                                   ('ZOOM_IN', '', 'ZOOM_IN::50::end'), ('niets', '', '')):
            keuze.set_active_id(actie)
            opdracht.set_text(tekst)
            self.w.bewaar()
            self.assertEqual(self.echt.get_string('swipe-left-3'), goed)

    def test_moment_en_onbekende_actie_blijven_staan(self):
        self.echt.set_string('tap-2', 'NIEUW::start')
        keuze, _ = self.rij('tap-2')
        self.assertEqual(keuze.get_active_id(), 'NIEUW')
        keuze.set_active_id('CLOSE')
        self.assertEqual(self.w.gebaren.get_string('tap-2'), 'CLOSE::start')

    def test_nooit_aan(self):
        self.w.gebaren.set_boolean('enabled', True)
        self.w.bewaar()
        self.w.vul_vak(5)
        self.w.vul_vak(5)
        self.assertFalse(self.w.gewijzigd())        # opnieuw opbouwen verandert niets
        self.w.gebaren.set_boolean('enabled', False)
        self.w.vul_vak(5)
        self.assertTrue(self.echt.get_boolean('enabled'))
        self.w.bewaar()
        self.assertFalse(self.echt.get_boolean('enabled'))

    def test_alle_gebaren_bestaan(self):
        n = self.n
        bestaat = set(self.echt.props.settings_schema.list_keys())
        self.assertLessEqual({'%s-%d' % (s, i) for s, _ in n.GEBAAR_SOORTEN for i in range(2, 6)}, bestaat)


@unittest.skipUnless(os.environ.get('DISPLAY'), 'geen scherm')
class Companion(unittest.TestCase):
    EIGEN, LOS = ('LVDS-1', 'Eigen', (1920, 1080, 0, 0)), ('HDMI-1', 'Los', (1200, 1920, 1920, 0))

    def test_tekenen_en_scherm_aanklikken(self):
        import cairo, instellingen as n
        from types import SimpleNamespace as Klik
        keus = []
        t = n.Companiontekening([self.EIGEN, self.LOS], 'LVDS-1', 'LVDS-1', keus.append)
        beeld = cairo.ImageSurface(cairo.FORMAT_ARGB32, 700, 400)
        t.teken(None, cairo.Context(beeld))
        n.Knoppentekening().teken(None, cairo.Context(beeld))
        for d, _, _, (x, y, b, h) in t.vakken:
            self.assertGreaterEqual(y, 0)
            t.klik(None, Klik(x=x + b / 2, y=y + h / 2))
        self.assertEqual(keus, ['HDMI-1'])          # het scherm dat al gekozen is doet niets


if __name__ == '__main__':
    unittest.main()
