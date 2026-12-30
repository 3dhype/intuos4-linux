#!/bin/sh
# Bouwt intuos4-linux_<versie>_all.deb in de map uit/
set -eu
VERSIE=1.13.0     # ook bijwerken: pakket/changelog en CHANGELOG.md
BEHEERDER='3dhype <noreply@example.invalid>'
cd "$(dirname "$0")"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
chmod 755 "$D"
L=$D/usr/share/intuos4-linux
install -Dm755 -t "$L" src/intuos4.py src/instellingen.py src/wayland.py src/taal.py src/kleur.py
install -d "$D/usr/bin" "$D/DEBIAN"
printf '#!/bin/sh\nexec /usr/bin/python3 -u /usr/share/intuos4-linux/intuos4.py "$@"\n' > "$D/usr/bin/intuos4-daemon"
printf '#!/bin/sh\nexec /usr/bin/python3 /usr/share/intuos4-linux/instellingen.py "$@"\n' > "$D/usr/bin/intuos4-instellingen"
chmod 755 "$D"/usr/bin/*
install -Dm644 pakket/71-intuos4-linux.rules "$D/usr/lib/udev/rules.d/71-intuos4-linux.rules"
install -Dm644 pakket/intuos4-linux-autostart.desktop "$D/etc/xdg/autostart/intuos4-linux.desktop"
install -Dm644 pakket/intuos4-instellingen.desktop "$D/usr/share/applications/intuos4-instellingen.desktop"
install -Dm644 pakket/cs_intuos4.py "$D/usr/share/cinnamon/cinnamon-settings/modules/cs_intuos4.py"
install -d "$D/usr/lib/modules-load.d"
echo uinput > "$D/usr/lib/modules-load.d/intuos4-linux.conf"
chmod 644 "$D/usr/lib/modules-load.d/intuos4-linux.conf"
install -Dm644 pakket/copyright "$D/usr/share/doc/intuos4-linux/copyright"
gzip -9nc pakket/changelog > "$D/usr/share/doc/intuos4-linux/changelog.gz"
chmod 644 "$D/usr/share/doc/intuos4-linux/changelog.gz"
echo /etc/xdg/autostart/intuos4-linux.desktop > "$D/DEBIAN/conffiles"
cat > "$D/DEBIAN/control" <<C
Package: intuos4-linux
Version: $VERSIE
Architecture: all
Maintainer: $BEHEERDER
Installed-Size: $(du -sk "$D/usr" | cut -f1)
Depends: python3 (>= 3.8), python3-gi, python3-gi-cairo, gir1.2-gtk-3.0, python3-pil, python3-xlib, python3-evdev, xserver-xorg-input-wacom, fonts-dejavu-core, udev
Suggests: touchegg
Section: utils
Priority: optional
Description: keys, ring and OLED displays for Wacom Intuos4 and Companion
 Makes the ExpressKeys, touch ring, ring LEDs and OLED key displays of the
 Wacom Intuos4 work on Linux, much like the Windows driver does. Comes
 with a settings window in English and Dutch for keys, ring, radial menu
 and screen mapping, also per application. Also supports the buttons and
 pen of the Cintiq Companion (DTH-W1300). Not made or endorsed by Wacom.
C
cat > "$D/DEBIAN/postinst" <<'C'
#!/bin/sh
set -e
if [ "$1" = configure ] && command -v udevadm >/dev/null; then
    udevadm control --reload || true
    udevadm trigger --subsystem-match=hid --action=change || true
    udevadm trigger --subsystem-match=input --property-match=ID_VENDOR_ID=056a --action=change || true
    modprobe uinput 2>/dev/null || true
    udevadm trigger --subsystem-match=misc --sysname-match=uinput --action=change || true
fi
C
cat > "$D/DEBIAN/postrm" <<'C'
#!/bin/sh
set -e
if command -v udevadm >/dev/null; then
    udevadm control --reload || true
fi
C
chmod 755 "$D/DEBIAN/postinst" "$D/DEBIAN/postrm"
mkdir -p uit
dpkg-deb --root-owner-group -b "$D" "uit/intuos4-linux_${VERSIE}_all.deb"
