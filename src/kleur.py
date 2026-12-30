# SPDX-License-Identifier: GPL-3.0-or-later
"""De accentkleur van het thema, voor wat we zelf tekenen: groen bij een groen Mint-thema, blauw bij een blauw."""
import colorsys

BLAUW = (.27, .45, .85)         # als het thema geen accentkleur noemt


def tint(kleur, laag, hoog):
    """Dezelfde kleur, met de lichtheid tussen laag en hoog zodat hij overal te zien is."""
    h, l, s = colorsys.rgb_to_hls(*kleur)
    return colorsys.hls_to_rgb(h, min(max(l, laag), hoog), s)


def thema():
    """Accentkleur van het thema dat nu aanstaat; wordt bij elke tekening opnieuw gelezen."""
    from gi.repository import Gdk, Gtk
    scherm = Gdk.Screen.get_default()
    if not scherm:
        return BLAUW
    st = Gtk.StyleContext()
    st.set_screen(scherm)
    gevonden, k = st.lookup_color('theme_selected_bg_color')
    return (k.red, k.green, k.blue) if gevonden else BLAUW


def bol():
    """Achter witte cijfers."""
    return tint(thema(), .38, .56)


def lijn():
    """Lijnen en randen, op een lichte en een donkere achtergrond."""
    return tint(thema(), .5, .64)


def vlak():
    """Gevuld vlak achter witte tekst."""
    return tint(thema(), .28, .36)
