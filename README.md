# intuos4-linux

**Nederlands** · [English](README.en.md)

Laat de knoppen, de ring en de OLED-schermpjes van de **Wacom Intuos4** op Linux werken zoals op Windows. Werkt ook op
de **Wacom Cintiq Companion** (de eerste, DTH-W1300).

![Knoppen instellen](afbeeldingen/knoppen.png)

## Wat het kan

- **Knoppen:** toetsen, programma's starten, muisklikken, een radiaalmenu of de precisiestand. De tekst staat op de
  OLED-schermpjes.
- **Ring:** vier functies, elk met zijn eigen ledje.
- **Pen:** drukgevoeligheid en de twee penknoppen, apart voor elke pen. Pak je een andere pen, dan herkent
  het programma hem en gelden zijn eigen instellingen.
- **Scherm:** alle schermen, één scherm of een deel; pen- of muismodus; links- of rechtshandig.
- **Per programma:** met voorinstellingen voor Krita, GIMP, Photopea, Inkscape en Blender.
- **Herstel:** na slaapstand, wisselen van gebruiker en opnieuw aansluiten.
- **Taal:** Nederlands op een Nederlandse computer, anders Engels.

![Scherm instellen](afbeeldingen/scherm.png)

![Pen instellen](afbeeldingen/pen.png)

Op de Cintiq Companion:

![Knoppen van de Companion](afbeeldingen/companion-knoppen.png)

![Scherm van de Companion](afbeeldingen/companion-scherm.png)

## Wat je nodig hebt

- Een Intuos4 M, L, XL of Wireless met kabel. Alleen getest met de L (PTK-840).
- Of een Cintiq Companion (DTH-W1300), alleen onder X11. Die heeft acht instelbare knoppen, zonder schermpjes en ring.
- Debian, Ubuntu of Linux Mint. Alleen getest op Linux Mint 22 met Cinnamon.
- Onder **X11** werkt alles. Voor **Wayland**: zie hieronder.

## Installeren

Download de `.deb` bij [Releases](../../releases) en installeer hem in de map waar hij staat:

```bash
sudo apt install ./intuos4-linux_1.8.14_all.deb
```

Log daarna uit en weer in. De instellingen staan in het menu als **Wacom-instellingen**.

Verwijderen:

```bash
sudo apt remove intuos4-linux
```

## Wayland

Gemaakt voor Cinnamon en daar deels getest (6.6, met de Intuos4 L). De precisiestand en een zelf getekend deel van het
scherm of het tablet kunnen daar niet. Op GNOME gelden de instellingen voor alle programma's; op andere bureaubladen werkt de
schermtoewijzing niet.

## Rechten

Het pakket geeft gewone gebruikers toegang tot de schermpjes en het ringlampje van het tablet. De ingelogde gebruiker
krijgt ook toegang tot `/dev/uinput`, dat alleen voor Wayland nodig is. Elk programma van die gebruiker kan dan toetsen
nabootsen, zoals dat onder X11 altijd al kan.

## Zelf bouwen

```bash
./controleer.sh     # syntaxis en tests
./maak-deb.sh       # maakt uit/intuos4-linux_<versie>_all.deb
```

## Licentie

[GPL-3.0 of later](LICENSE). Dit project is niet van Wacom en wordt er niet door ondersteund. Gemaakt met hulp van Claude.
