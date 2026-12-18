# intuos4-linux

[Nederlands](README.md) · **English**

Makes the ExpressKeys, touch ring and OLED key displays of the **Wacom Intuos4** work on Linux, much like the Windows
driver does. It also works on the **Wacom Cintiq Companion** (the first one, DTH-W1300). The program is in Dutch on Dutch systems and in English everywhere else.

![Key settings](afbeeldingen/keys-icons-en.png)

## Features

- **Keys:** keystrokes, launching programs, mouse clicks, a radial menu or precision mode, labelled on the OLED displays
  with text or a Wacom-style icon: an "i" for settings and a hand for panning.
- **Touch ring:** four functions, each with its own LED.
- **Pen:** pressure feel and the two side buttons, separately for each pen. Pick up another pen and it is
  recognised and gets its own settings.
- **Mapping:** all screens, one screen or part of one; pen or mouse mode; left- or right-handed.
- **Per application:** presets for Krita, GIMP, Photopea, Inkscape and Blender.
- **Recovery:** after suspend, user switching and reconnecting.

![Screen settings](afbeeldingen/screen-en.png)

![Pen settings](afbeeldingen/pen-en.png)

On the Cintiq Companion:

![Companion buttons](afbeeldingen/companion-keys-en.png)

![Companion screen](afbeeldingen/companion-screen-en.png)

## Requirements

- An Intuos4 M, L, XL, or Wireless over USB. Only tested with the L (PTK-840).
- Or a Cintiq Companion (DTH-W1300), on X11 only. It has eight configurable buttons, no displays and no ring.
- Debian, Ubuntu or Linux Mint. Only tested on Linux Mint 22 with Cinnamon.
- Everything works on **X11**. For **Wayland**, see below.

## Install

Download the `.deb` from [Releases](../../releases), then run this in the folder it is in:

```bash
sudo apt install ./intuos4-linux_1.8.14_all.deb
```

All you need is an internet connection: `apt` fetches whatever is missing, which on Linux Mint is usually just
`python3-evdev`. No driver from Wacom is needed; the program uses the Wacom support already in Linux.

Log out and back in. The settings are in the menu as **Wacom settings**.

To remove it:

```bash
sudo apt remove intuos4-linux
```

## Wayland

Made for Cinnamon and tested there (6.6, Intuos4 L). The keys, ring, displays and radial menu work. Scrolling, zooming
and panning happen where the pen is.

What does not work, or not yet well, on Wayland:

- Precision mode and choosing a smaller part of the screen or tablet are not available.
- In Chromium-based programs, such as Chrome and Electron apps, Cinnamon draws no pen cursor. The program makes the
  mouse cursor follow the pen there instead. While you press with the pen, it stays still.
- Dragging windows with the pen may break after a while: the window jumps away. This looks like a Cinnamon bug; logging
  out and back in helps.

On GNOME the settings apply to all programs; on other desktops screen mapping does not work. To use everything, choose
the regular Cinnamon session (X11) when you log in.

## Permissions

The package lets regular users write to the tablet's displays and ring LED. The logged-in user also gets access to
`/dev/uinput`, which is only needed on Wayland. Any program run by that user can then simulate key presses, as is always
possible on X11.

## Building

```bash
./controleer.sh     # syntax check and tests
./maak-deb.sh       # builds uit/intuos4-linux_<version>_all.deb
```

## License

[GPL-3.0 or later](LICENSE). Not made or endorsed by Wacom. Made with help from Claude.
