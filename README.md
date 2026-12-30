# intuos4-linux

**Nederlands** · [English](README.en.md)

Laat de knoppen, de ring en de OLED-schermpjes van de **Wacom Intuos4** op Linux werken zoals op Windows. Werkt ook op
de **Wacom Cintiq Companion** (de eerste, DTH-W1300).

![Knoppen instellen](afbeeldingen/knoppen-icoontjes.png)

## Wat het kan

- **Knoppen:** toetsen, programma's starten, muisklikken, een radiaalmenu of de precisiestand. Op de OLED-schermpjes
  staat de tekst of een icoontje. Klik op het schermpje om te kiezen: de i en het handje van Wacom, een raster,
  lijst of menuvenster, of het logo van Linux Mint, Tux, Debian of Cinnamon. De actie "Menu van het bureaublad
  openen" drukt de Super-toets in.
- **Ring:** vier functies, elk met zijn eigen ledje.
- **Pen:** drukgevoeligheid en de twee penknoppen, apart voor elke pen. Pak je een andere pen, dan herkent
  het programma hem en gelden zijn eigen instellingen.
- **Scherm:** alle schermen, één scherm of een deel; pen- of muismodus; links- of rechtshandig.
- **Gebaren (alleen Cintiq Companion):** kies [per gebaar](#gebaren-op-de-cintiq-companion) met twee tot vijf vingers
  wat het doet. Bij de pen staan ze vanzelf uit.
- **Per programma:** met voorinstellingen voor Krita, GIMP, Photopea, Inkscape en Blender.
- **Herstel:** na slaapstand, wisselen van gebruiker en opnieuw aansluiten.
- **Systeeminstellingen:** op Linux Mint en andere systemen met Cinnamon kies je zelf of de instellingen ook
  [in Systeeminstellingen](#los-venster-of-in-systeeminstellingen) staan.
- **Taal:** Nederlands op een Nederlandse computer, anders Engels.

![Scherm instellen](afbeeldingen/scherm.png)

![Pen instellen](afbeeldingen/pen.png)

Op de Cintiq Companion:

![Knoppen van de Companion](afbeeldingen/companion-knoppen.png)

![Scherm van de Companion](afbeeldingen/companion-scherm.png)

## Wat je nodig hebt

- Een Intuos4 M, L, XL of Wireless met kabel. Alleen getest met de L (PTK-840).
- Of een Cintiq Companion (DTH-W1300), alleen onder X11. Die heeft acht instelbare knoppen, zonder schermpjes en ring.
- Debian, Ubuntu of Linux Mint. Alleen getest met Cinnamon: de Intuos4 op Linux Mint 22, de Companion op LMDE 7.
- Onder **X11** werkt alles. Voor **Wayland**: zie hieronder.

## Installeren

Download de `.deb` bij [Releases](../../releases) en installeer hem in de map waar hij staat:

```bash
sudo apt install ./intuos4-linux_1.13.0_all.deb
```

Je hebt alleen internet nodig: `apt` haalt zelf op wat ontbreekt, op Linux Mint meestal alleen `python3-evdev`. Een
stuurprogramma van Wacom is niet nodig; het programma gebruikt de Wacom-ondersteuning die al in Linux zit.

Log daarna uit en weer in. De instellingen staan in het menu als **Wacom-instellingen**.

Een nieuwe versie installeer je op dezelfde manier. Heb je al 1.10.1 of nieuwer, dan hoef je daarna niet uit te loggen.

Verwijderen:

```bash
sudo apt remove intuos4-linux
```

## Gebaren op de Cintiq Companion

In het tabblad **Gebaren** kies je wat vegen, knijpen, spreiden en tikken doen, apart voor twee, drie, vier en vijf
vingers. Bijvoorbeeld van werkblad wisselen, alle vensters tonen, het geluid zachter zetten of een eigen opdracht starten.

![Gebaren van de Companion](afbeeldingen/companion-gebaren.png)

- **Aan, en uit zolang de pen in de buurt is:** bij de pen reageert het scherm niet op je vingers of je hand. Dat komt
  terug als de pen weg is en je hand van het scherm is.
- **Nooit aan:** geen gebaren. Met één vinger aanwijzen en tikken blijft gewoon werken.

Klik daarna op **Toepassen**. De gebaren gelden voor alle programma's en zijn dezelfde als die van Cinnamon zelf. Je hebt
er Cinnamon en `touchegg` voor nodig:

```bash
sudo apt install touchegg
```

## Los venster of in Systeeminstellingen

De instellingen staan altijd in het menu als **Wacom-instellingen**. Gebruik je Cinnamon, dan kun je ze daarnaast laten
opnemen in de Systeeminstellingen van je computer. Je kiest dat met het vinkje **Tonen in Systeeminstellingen**
onderaan het venster:

- **Aan** (standaard): "Wacom Intuos4" is een eigen pagina onder Apparatuur, naast "Grafische tablet" van Cinnamon zelf.
- **Uit**: alleen het losse venster.

Klik daarna op **Toepassen** en open Systeeminstellingen opnieuw. De keuze geldt per gebruiker en verandert niets aan hoe
het tablet werkt.

![Het vinkje Tonen in Systeeminstellingen](afbeeldingen/systeeminstellingen.png)

Dit is bedoeld voor Linux Mint, LMDE, Debian en Ubuntu met Cinnamon, en getest op Linux Mint 22. Op andere bureaubladen,
zoals GNOME, KDE, Xfce en MATE, is het vinkje er niet en gebruik je het losse venster.

## Wayland

Gemaakt voor Cinnamon en daar getest (6.6, met de Intuos4 L). De knoppen, de ring, de schermpjes en het radiaalmenu
werken. Scrollen, zoomen en pannen gebeuren op de plek van de pen.

Wat onder Wayland niet of nog niet goed gaat:

- De precisiestand en een kleiner deel van het scherm of het tablet kiezen kunnen niet.
- In programma's op basis van Chromium, zoals Chrome en Electron-apps, tekent Cinnamon geen pencursor. Het programma laat
  daar de muiscursor met de pen meelopen. Zolang je met de pen drukt, staat die stil.
- Vensters verslepen met de pen kan na een tijdje misgaan: het venster springt dan weg. Dit lijkt een fout in Cinnamon.
  Afmelden en weer aanmelden helpt.

Op GNOME gelden de instellingen voor alle programma's; op andere bureaubladen werkt de schermtoewijzing niet. Wil je
alles gebruiken, kies dan bij het aanmelden de gewone Cinnamon-sessie (X11).

## Rechten

Het pakket geeft gewone gebruikers toegang tot de schermpjes en het ringlampje van het tablet. Op de Cintiq Companion
krijgt de ingelogde gebruiker ook toegang tot het aanraakscherm, om dat bij de pen stil te zetten. Programma's van die
gebruiker kunnen dan aanrakingen lezen of blokkeren.

De ingelogde gebruiker krijgt verder toegang tot `/dev/uinput`, dat alleen voor Wayland nodig is. Elk programma van die
gebruiker kan dan toetsen nabootsen, zoals dat onder X11 altijd al kan.

## Zelf bouwen

```bash
./controleer.sh     # syntaxis en tests
./maak-deb.sh       # maakt uit/intuos4-linux_<versie>_all.deb
```

## Ook van 3dhype

- [magicmouse-linux](https://github.com/3dhype/magicmouse-linux): snelheid, scrollen en accu van de Apple Magic Mouse
- [airpods-linux](https://github.com/3dhype/airpods-linux): accu, ruisonderdrukking en pauzeren voor Apple AirPods

## Licentie

[GPL-3.0 of later](LICENSE). Dit project is niet van Wacom en wordt er niet door ondersteund. Gemaakt met hulp van Claude.
