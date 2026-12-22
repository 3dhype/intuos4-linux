# SPDX-License-Identifier: GPL-3.0-or-later
"""Taal van het programma: Nederlands als de computer dat is, anders Engels."""
import os

EN = {
    'programma bijgewerkt, opnieuw starten': 'program updated, restarting',
    'Knoppen, ring, pen en scherm van het Wacom-tablet': 'Buttons, ring, pen and screen of the Wacom tablet',
    'wacom, intuos, cintiq, tablet, pen, ring, knoppen': 'wacom, intuos, cintiq, tablet, pen, ring, buttons',
    'Tonen in Systeeminstellingen': 'Show in System Settings',
    'Zet deze instellingen ook als pagina bij Apparatuur in Systeeminstellingen. '
    'Je ziet het verschil als je Systeeminstellingen opnieuw opent.':
        'Also adds these settings as a page under Hardware in System Settings. '
        'You will see the change the next time you open System Settings.',
    # knoppen en schermpjes
    'Instel-lingen': 'Settings', 'Instellingen': 'Settings', 'Blad': 'Leaf', 'Raster': 'Grid', 'Lijst': 'List',
    'Menuvenster': 'Menu window', 'Menu van het bureaublad openen': 'Open the desktop menu', 'Icoontje': 'Icon',
    'Kies een icoontje of tekst': 'Choose an icon or text', 'Tekst op het schermpje': 'Text on the display',
    'Radiaal-menu': 'Radial menu', 'Precisie': 'Precision',
    'Scherm-wissel': 'Display toggle', 'Pannen': 'Pan', 'Pen / muis': 'Pen / mouse', 'Start': 'Run',
    'Middel-klik': 'Middle click', 'Rechts-klik': 'Right click', 'Dubbel-klik': 'Double click',
    # acties
    'Toets(en)…': 'Key(s)…', 'Programma starten…': 'Run program…', 'Knoppenoverzicht tonen': 'Show key overview',
    'Radiaalmenu': 'Radial menu', 'Precisiestand': 'Precision mode', 'Schermwissel': 'Display toggle',
    'Pen- of muismodus': 'Pen or mouse mode', 'Volgende ringfunctie': 'Next ring function',
    'Middelklik': 'Middle click', 'Rechtsklik': 'Right click', 'Dubbelklik': 'Double click',
    'Instellingenvenster openen': 'Open settings window', 'Niets': 'Nothing', 'Start ': 'Run ',
    # radiaalmenu
    'Kopiëren': 'Copy', 'Plakken': 'Paste', 'Opnieuw': 'Redo', 'Opslaan': 'Save', 'Alles selecteren': 'Select all',
    'Verwijderen': 'Delete', 'Ongedaan maken': 'Undo', 'Knippen': 'Cut', 'Sluiten': 'Close',
    # ring
    'Scrollen': 'Scroll', 'Zoomen': 'Zoom', 'Tabbladen': 'Tabs', 'Lagen': 'Layers', 'Penseelgrootte': 'Brush size',
    'Canvas draaien': 'Rotate canvas', 'Beeld draaien': 'Rotate view', 'Ongedaan / opnieuw': 'Undo / redo',
    'Voorwerp omlaag / omhoog': 'Lower / raise object', 'Zoomen (Ctrl + wiel)': 'Zoom (Ctrl + wheel)',
    'Zoomen (wiel)': 'Zoom (wheel)', 'Zoomen (Alt + wiel)': 'Zoom (Alt + wheel)',
    'Lagen (Page Up/Down)': 'Layers (Page Up/Down)', 'Lagen (Alt + [ ])': 'Layers (Alt + [ ])',
    'Penseelgrootte ([ ])': 'Brush size ([ ])', 'Ongedaan / opnieuw (Ctrl + Y)': 'Undo / redo (Ctrl + Y)',
    'Ongedaan / opnieuw (Ctrl + Shift + Z)': 'Undo / redo (Ctrl + Shift + Z)',
    'Canvas draaien (4 en 6)': 'Rotate canvas (4 and 6)', 'Beeld draaien (cijferblok)': 'Rotate view (numpad)',
    'Eigen toetsen': 'Custom keys', 'Uit': 'Off', 'Ledje %d': 'LED %d', 'Functie': 'Function',
    'Linksom': 'Counterclockwise', 'Rechtsom': 'Clockwise', 'Snelheid': 'Speed',
    'De middelste ringknop wisselt tussen deze functies. Ledje 1 is het bovenste.':
        'The button in the middle of the ring switches between these functions. LED 1 is the top one.',
    # toetsnamen
    'Spatie': 'Space', 'wiel omhoog': 'wheel up', 'wiel omlaag': 'wheel down', 'harder': 'louder', 'zachter': 'quieter',
    'Toetsen kiezen': 'Choose keys', 'Kies toetsen…': 'Choose keys…',
    # schermen
    'Scherm %d': 'Screen %d', 'Linker scherm': 'Left screen', 'Middelste scherm': 'Middle screen',
    'Rechter scherm': 'Right screen', 'Alle schermen': 'All screens', 'Deel van het scherm': 'Part of the screen',
    'Muismodus': 'Mouse mode', 'Stand': 'Orientation', 'Werking': 'Mode', 'Scherm': 'Screen',
    'Rechtshandig: knoppen links': 'Right-handed: keys on the left',
    'Linkshandig: knoppen rechts, tablet omgedraaid': 'Left-handed: keys on the right, tablet rotated',
    'Pen: elke plek op het tablet hoort bij een plek op het scherm':
        'Pen: each spot on the tablet matches a spot on the screen',
    'Muis: oppakken en schuiven': 'Mouse: lift and slide', ' (niet aangesloten)': ' (not connected)',
    'Sleep in de tekening om het deel te kiezen.': 'Drag in the drawing to choose the part.',
    'Tabletvlak': 'Tablet area', 'Hele tablet': 'Whole tablet',
    'Sleep in het werkvlak om een kleiner deel van het tablet te gebruiken.':
        'Drag in the work area to use a smaller part of the tablet.',
    'Verhouding van het scherm behouden': 'Keep screen proportions',
    'Eigen scherminstelling voor ': 'Custom screen settings for ',
    # instellingenvenster
    'Alle programma\'s': 'All programs', 'Instellingen voor': 'Settings for', 'Programma toevoegen': 'Add program',
    'Dit programma verwijderen': 'Remove this program', 'Knoppen': 'Keys',
    'Standaard herstellen…': 'Restore defaults…',
    'Annuleren': 'Cancel', 'Toevoegen': 'Add',
    'De instellingen voor %s verwijderen?': 'Delete the settings for %s?',
    'Alle Wacom-instellingen terugzetten naar de standaard?': 'Restore all Wacom settings to their defaults?',
    'Terugzetten': 'Restore', 'Eigen knoppen voor ': 'Custom keys for ', 'Schermpje': 'Display', 'Tekst': 'Text',
    'Actie': 'Action', 'bijvoorbeeld krita': 'for example krita',
    'Na een streepje of spatie mag de tekst naar de tweede regel':
        'The text can wrap to a second line after a hyphen or space',
    'De acht vakken van het ronde menu, met de klok mee vanaf boven. Dit menu geldt voor alle programma\'s.':
        'The eight slots of the radial menu, clockwise from the top. This menu is used in all programs.',

    # pen
    'Standaard': 'Default', 'Terug': 'Back', 'Vooruit': 'Forward', 'Naam': 'Name', 'Zacht': 'Soft', 'Stevig': 'Firm',
    'Punt': 'Tip', 'Onderste knop': 'Lower button', 'Bovenste knop': 'Upper button', 'Gum': 'Eraser',
    'Vergeten': 'Forget', 'Deze pen uit de lijst halen': 'Remove this pen from the list',
    'Houd een pen bij het tablet om hem te kiezen.': 'Hold a pen near the tablet to select it.',
    'Teken in het proefvlak om de pen te kiezen.': 'Draw in the test area to select the pen.',
    'Peninstellingen gelden voor alle programma\'s.': 'Pen settings apply to all programs.',
    'Toetsen en pannen op de penknoppen werken alleen onder X11.': 'Keys and panning on the pen buttons only work on X11.',
    'Pen': 'Pen', 'Probeer hier': 'Try it here', 'Wissen': 'Clear', 'Druk': 'Pressure',
    # Cintiq Companion
    'Inzoomen': 'Zoom in', 'Uitzoomen': 'Zoom out', 'Tweede knop': 'Second button', 'Derde knop': 'Third button',
    'Cirkel boven': 'Circle up', 'Cirkel rechts': 'Circle right', 'Cirkel onder': 'Circle down',
    'Cirkel links': 'Circle left', 'Ingebouwd scherm': 'Built-in screen', 'Knop': 'Button',
    'De Cintiq Companion werkt alleen onder X11.': 'The Cintiq Companion only works on X11.',
    'De middelste knop van de cirkel is een Windows-toets. Die opent het menu van het bureaublad en is hier niet '
    'in te stellen.':
        'The centre button of the circle is a Windows key. It opens the desktop menu and cannot be changed here.',
    'De pen werkt op het ingebouwde scherm. Sluit je een tweede scherm aan, dan kun je hier kiezen voor welk scherm '
    'de pen is.':
        'The pen works on the built-in screen. Connect a second screen to choose here which screen the pen uses.',
    # gebaren op de Companion
    'aanraakscherm:': 'touchscreen:', 'Gebaren': 'Gestures', 'Nooit aan': 'Never on',
    'Veeg naar links': 'Swipe left', 'Veeg naar rechts': 'Swipe right', 'Veeg omhoog': 'Swipe up',
    'Veeg omlaag': 'Swipe down', 'Knijp naar elkaar': 'Pinch in', 'Spreid uit elkaar': 'Pinch out', 'Tik': 'Tap',
    'Gebaren met twee tot vijf vingers op het scherm. Ze gelden voor alle programma\'s.':
        'Gestures with two to five fingers on the screen. They apply to all programs.',
    'Aan, en uit zolang de pen in de buurt is': 'On, and off while the pen is near',
    'Hiervoor is het pakket touchegg nodig. Installeer het met Programmabeheer.':
        'This needs the touchegg package. Install it with the Software Manager.',
    'Bij de pen reageert het scherm niet op je vingers of je hand. Dat komt terug als de pen weg is en je hand van '
    'het scherm is.':
        'Near the pen, the screen ignores your fingers and hand. Touch returns once the pen is away and your hand is '
        'off the screen.',
    'Met één vinger aanwijzen en tikken blijft gewoon werken.': 'Pointing and tapping with one finger keeps working.',
    'Opdracht': 'Command', 'Wat elk gebaar doet': 'What each gesture does', '%d vingers': '%d fingers', 'Aantal vingers': 'Number of fingers',
    # indeling
    'Druk op de toets of combinatie': 'Press the key or combination',
    'Voor alleen Shift, Ctrl of Alt: druk die in en laat los.': 'For just Shift, Ctrl or Alt: press it and let go.',
    'Kies een programma dat nu open is': 'Choose a program that is open now',
    'Daarna kun je knoppen, ring en scherm voor dit programma apart instellen. Staat het er niet bij, open het dan eerst.':
        'You can then set keys, ring and screen separately for this program. Not in the list? Open it first.',
    'Daarna gelden voor dit programma weer de instellingen van Alle programma\'s.':
        'This program will then use the settings of All programs again.',
    'Je eigen knoppen, ringfuncties, programma\'s, schermkeuze en pennamen gaan verloren zodra je op Toepassen drukt.':
        'Your own keys, ring functions, programs, screen choices and pen names will be lost once you press Apply.',
    'Nu gelden de instellingen van Alle programma\'s.': 'The settings of All programs apply now.',
    'ring': 'ring', 'Helderheid van de schermpjes': 'Brightness of the displays', 'Donker': 'Dark', 'Licht': 'Bright',
    'Pen naar': 'Pen goes to',
    'De knop Schermwissel springt langs de schermen die aangevinkt zijn.':
        'The Display toggle key cycles through the screens that are checked.',
    'Vergeten…': 'Forget…', '%s vergeten?': 'Forget %s?',
    'De instellingen van deze pen gaan verloren zodra je op Toepassen drukt. Houd je hem later weer bij het tablet, dan komt hij terug in de lijst.':
        'The settings of this pen will be lost once you press Apply. Hold it near the tablet again later and it will be back in the list.',
    'De lijn wordt dikker als je harder drukt. Je probeert hier de gekozen instelling, ook als die nog niet is '
    'toegepast.':
        'The line gets thicker as you press harder. This tries out the chosen setting, even before you apply it.',
    'Toepassen': 'Apply', 'Niet toepassen': 'Discard', 'Nog niet toegepast': 'Not applied yet',
    'Wijzigingen toepassen?': 'Apply changes?',
    'Je hebt instellingen veranderd die nog niet zijn toegepast.':
        'You changed settings that have not been applied yet.',
    'Toetsen': 'Keys',
    # meldingen
    '(boven naar beneden)': '(top to bottom)',
    'Een kleiner deel van het tablet kiezen kan niet onder Wayland.':
        'Choosing a smaller part of the tablet is not possible on Wayland.',
    '<span size="x-large">Precisie werkt niet onder Wayland</span>':
        '<span size="x-large">Precision mode does not work on Wayland</span>',
    # logboek
    'instellingen onleesbaar, standaard gebruikt:': 'settings unreadable, using defaults:',
    'logind niet bereikbaar:': 'cannot reach logind:', 'wakker uit slaapstand': 'woke up from suspend',
    'gebruiker terug': 'user is back', 'andere gebruiker actief': 'another user is active',
    'intuos4 draait al': 'intuos4 is already running', 'tablet ingesteld': 'tablet configured', 'instellingen herladen': 'settings reloaded',
    'schrijven': 'writing', 'toets onbekend:': 'unknown key:',
    'geen toegang tot uinput, knoppen kunnen geen toetsen sturen:': 'no access to uinput, keys cannot send keystrokes:',
    'geen toegang tot het tablet:': 'no access to the tablet:',
}


def is_nederlands(omgeving):
    """Kijkt naar dezelfde variabelen als andere programma's."""
    taal = omgeving.get('LC_ALL') or omgeving.get('LC_MESSAGES') or omgeving.get('LANG') or ''
    if taal.split('.')[0] not in ('', 'C', 'POSIX'):
        taal = (omgeving.get('LANGUAGE') or taal).split(':')[0]
    return taal.lower().startswith('nl')


NEDERLANDS = is_nederlands(os.environ)


def T(tekst):
    """De tekst in de taal van de computer."""
    return tekst if NEDERLANDS else EN.get(tekst, tekst)
