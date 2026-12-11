# SPDX-License-Identifier: GPL-3.0-or-later
"""Toetst het proefvlak met nagebootste penbewegingen. Heeft een scherm nodig."""
import os, sys, unittest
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


if __name__ == '__main__':
    unittest.main()
