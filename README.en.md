# intuos4-linux

[Nederlands](README.md) · **English**

Makes the ExpressKeys, touch ring and OLED key displays of the **Wacom Intuos4** work on Linux, much like the Windows
driver does. It also works on the **Wacom Cintiq Companion** (the first one, DTH-W1300). The program
is in Dutch on Dutch systems and in English everywhere else.

![Key settings](afbeeldingen/keys-icons-en.png)

## Features

- **Keys:** keystrokes, launching programs, mouse clicks, a radial menu or precision mode, labelled on the OLED displays
  with text or an icon. Click the display to choose: Wacom's "i" and hand, a grid, list or menu window, or the
  Linux Mint, Tux, Debian or Cinnamon logo. The "Open the desktop menu" action presses the Super key.
- **Touch ring:** four functions, each with its own LED.
- **Pen:** pressure feel and the two side buttons, separately for each pen. Pick up another pen and it is
  recognised and gets its own settings.
- **Mapping:** all screens, one screen or part of one; pen or mouse mode; left- or right-handed.
- **Gestures (Cintiq Companion only):** choose what [each gesture](#gestures-on-the-cintiq-companion) with two to five
  fingers does. They turn off by themselves near the pen.
- **Per application:** presets for Krita, GIMP, Photopea, Inkscape and Blender.
- **Recovery:** after suspend, user switching and reconnecting.
- **System Settings:** on Linux Mint and other systems with Cinnamon, you choose whether the settings also appear
  [in System Settings](#separate-window-or-in-system-settings).

![Screen settings](afbeeldingen/screen-en.png)

![Pen settings](afbeeldingen/pen-en.png)

On the Cintiq Companion:

![Companion buttons](afbeeldingen/companion-keys-en.png)

![Companion screen](afbeeldingen/companion-screen-en.png)

## Requirements

- An Intuos4 M, L, XL, or Wireless over USB. Only tested with the L (PTK-840).
- Or a Cintiq Companion (DTH-W1300), on X11 only. It has eight configurable buttons, no displays and no ring.
- Debian, Ubuntu or Linux Mint. Only tested with Cinnamon: the Intuos4 on Linux Mint 22, the Companion on LMDE 7.
- Everything works on **X11**. For **Wayland**, see below.

## Install

Download the `.deb` from [Releases](../../releases), then run this in the folder it is in:

```bash
sudo apt install ./intuos4-linux_1.12.0_all.deb
```

All you need is an internet connection: `apt` fetches whatever is missing, which on Linux Mint is usually just
`python3-evdev`. No driver from Wacom is needed; the program uses the Wacom support already in Linux.

Log out and back in. The settings are in the menu as **Wacom settings**.

Install a new version the same way. If you already have 1.10.1 or newer, there is no need to log out afterwards.

To remove it:

```bash
sudo apt remove intuos4-linux
```

## Gestures on the Cintiq Companion

In the **Gestures** tab you choose what swiping, pinching in or out and tapping do, separately for two, three, four and
five fingers. For example: switch workspaces, show all windows, turn the volume down or run a command of your own.

![Companion gestures](afbeeldingen/companion-gestures-en.png)

- **On, and off while the pen is near:** near the pen, the screen ignores your fingers and hand. Touch returns once the
  pen is away and your hand is off the screen.
- **Never on:** no gestures. Pointing and tapping with one finger keeps working.

Then click **Apply**. The gestures apply to all programs and are the same ones Cinnamon itself uses. They need Cinnamon
and `touchegg`:

```bash
sudo apt install touchegg
```

## Separate window or in System Settings

The settings are always in the menu as **Wacom settings**. If you use Cinnamon, you can also have them added to your
computer's System Settings. The **Show in System Settings** checkbox at the bottom of the window controls this:

- **On** (default): "Wacom Intuos4" gets its own page under Hardware, next to Cinnamon's own "Graphics Tablet".
- **Off**: only the separate window.

Then click **Apply** and reopen System Settings. The choice is per user and does not change how the tablet works.

![The Show in System Settings checkbox](afbeeldingen/system-settings-en.png)

This is meant for Linux Mint, LMDE, Debian and Ubuntu with Cinnamon, and was tested on Linux Mint 22. On other desktops,
such as GNOME, KDE, Xfce and MATE, the checkbox is not there and you use the separate window.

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

The package lets regular users write to the tablet's displays and ring LED. On the Cintiq Companion, the logged-in user
also gets access to the touchscreen, so it can be paused near the pen. Programs run by that user can then read or block
touches.

The logged-in user also gets access to `/dev/uinput`, which is only needed on Wayland. Any program run by that user can
then simulate key presses, as is always possible on X11.

## Building

```bash
./controleer.sh     # syntax check and tests
./maak-deb.sh       # builds uit/intuos4-linux_<version>_all.deb
```

## Also by 3dhype

- [magicmouse-linux](https://github.com/3dhype/magicmouse-linux/blob/main/README.en.md): speed, scrolling and battery of the Apple Magic Mouse
- [airpods-linux](https://github.com/3dhype/airpods-linux/blob/main/README.en.md): battery, noise control and pausing for Apple AirPods

## License

[GPL-3.0 or later](LICENSE). Not made or endorsed by Wacom. Made with help from Claude.
