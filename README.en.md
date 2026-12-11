# intuos4-linux

[Nederlands](README.md) · **English**

Makes the ExpressKeys, touch ring and OLED key displays of the **Wacom Intuos4** work on Linux, much like the Windows
driver does. The settings window is in Dutch.

![Key settings](afbeeldingen/knoppen.png)

## Features

- **Keys:** keystrokes, launching programs, mouse clicks, a radial menu or precision mode, labelled on the OLED displays.
- **Touch ring:** four functions, each with its own LED.
- **Mapping:** all screens, one screen or part of one; pen or mouse mode; left- or right-handed.
- **Per application:** presets for Krita, GIMP, Photopea, Inkscape and Blender.
- **Recovery:** after suspend, user switching and reconnecting.

## Requirements

- An Intuos4 M, L, XL, or Wireless over USB. Only tested with the L (PTK-840).
- Debian, Ubuntu or Linux Mint. Only tested on Linux Mint 22 with Cinnamon.
- Everything works on **X11**. **Wayland** support targets Cinnamon and is untested in a real session.

## Install

Download the `.deb` from [Releases](../../releases), then run this in the folder it is in:

```bash
sudo apt install ./intuos4-linux_1.2.1_all.deb
```

Log out and back in. The settings are in the menu as **Intuos4 settings**.

## Permissions

The package lets regular users write to the tablet's displays and ring LED. The logged-in user also gets access to
`/dev/uinput`, which is only needed on Wayland. Any program run by that user can then simulate key presses, as is always
possible on X11.

## License

[GPL-3.0 or later](LICENSE). Not made or endorsed by Wacom. Made with help from Claude.
