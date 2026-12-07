#!/bin/bash
# SPDX-FileCopyrightText: Copyright (c) 2026 misc-de
# SPDX-License-Identifier: MIT
# Installs PhoneBridge for the current user - nothing outside $HOME, and
# nothing on the phone: the app brings its agent along on every connection.
#
#   ./install.sh              program, launcher, icon, start at login
#   NO_AUTOSTART=1 ./install.sh   without starting at login
#   curl -fsSL https://raw.githubusercontent.com/misc-de/PhoneBridge/main/install.sh | bash
#                             straight from the web: fetches the sources first
set -e

# PHONEBRIDGE_VERSION is the commit being installed (the app's updater sets
# it); else it is asked of git or GitHub. It goes to VERSION, which the app
# compares with GitHub to offer updates.
version=$PHONEBRIDGE_VERSION
here=$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd)
if [ ! -f "$here/phonebridge/agent.py" ]; then
    command -v curl >/dev/null || { echo "missing: curl"; exit 1; }
    here=$(mktemp -d)
    trap 'rm -rf "$here"' EXIT
    echo "Downloading PhoneBridge …"
    if [ -z "$PHONEBRIDGE_SOURCE" ] && [ -z "$version" ]; then
        # the latest release; main only while there is none
        ref=$(curl -fsSL https://api.github.com/repos/misc-de/PhoneBridge/releases/latest 2>/dev/null \
              | grep -m1 -o '"tag_name": *"[A-Za-z0-9._+-]*"' | sed 's/.*"\([^"]*\)"$/\1/' || true)
        version=$(curl -fsSL "https://api.github.com/repos/misc-de/PhoneBridge/commits/${ref:-main}" 2>/dev/null \
                  | grep -m1 -o '"sha": *"[0-9a-f]\{40\}"' | grep -o '[0-9a-f]\{40\}' || true)
    fi
    curl -fsSL "${PHONEBRIDGE_SOURCE:-https://github.com/misc-de/PhoneBridge/archive/${version:-refs/heads/main}.tar.gz}" \
        | tar -xz -C "$here" --strip-components=1
elif [ -z "$version" ]; then
    version=$(git -C "$here" rev-parse HEAD 2>/dev/null || true)
fi
cd "$here"

[ "$(id -u)" -ne 0 ] || { echo "Not as root - this installs into your home."; exit 1; }
python3 -c "import gi; gi.require_version('Gtk','4.0'); gi.require_version('Adw','1'); gi.require_version('Secret','1'); import cairo" 2>/dev/null \
  || { echo "missing: GTK 4, libadwaita, libsecret and pycairo (Manjaro/Arch: pacman -S python-gobject libadwaita libsecret python-cairo)"; exit 1; }
command -v ssh >/dev/null || { echo "missing: ssh (openssh)"; exit 1; }

LOCAL=$HOME/.local
LIB=$LOCAL/lib/phonebridge
ID=io.github.miscde.PhoneBridge

rm -rf "$LIB/phonebridge"
install -d "$LIB/phonebridge" "$LOCAL/bin" "$LOCAL/share/applications"
install -m644 phonebridge/*.py "$LIB/phonebridge/"
install -Dm644 -t "$LIB/phonebridge/icons" phonebridge/icons/*.svg
echo "${version:-unknown}" > "$LIB/VERSION"
install -m755 bin/phonebridge "$LOCAL/bin/"
BIN=$LOCAL/bin/phonebridge
# every launcher with the full path: ~/.local/bin is not on every desktop's PATH
put() {     # put MODE SOURCE TARGET
    install -d "$(dirname "$3")"
    sed "s|@BIN@|$BIN|g; s|^Exec=phonebridge|Exec=$BIN|" "$2" > "$3.tmp"
    chmod "$1" "$3.tmp"
    mv -f "$3.tmp" "$3"
}
put 644 data/$ID.desktop "$LOCAL/share/applications/$ID.desktop"
# "Send to the phone" in the file managers that are there
SEND_NAME="Send to phone (PhoneBridge)"
case "${LANG:-}" in de*) SEND_NAME="An Phone senden (PhoneBridge)" ;; esac
has() { command -v "$1" >/dev/null 2>&1; }
put 644 data/$ID-sendto.desktop "$LOCAL/share/Thunar/sendto/$ID-sendto.desktop"
has nautilus && put 755 data/send-script "$LOCAL/share/nautilus/scripts/$SEND_NAME"
has caja && put 755 data/send-script "${XDG_CONFIG_HOME:-$HOME/.config}/caja/scripts/$SEND_NAME"
has nemo && put 644 data/$ID-send.nemo_action "$LOCAL/share/nemo/actions/$ID-send.nemo_action"
has dolphin && put 755 data/$ID-send-servicemenu.desktop "$LOCAL/share/kio/servicemenus/$ID-send.desktop"
{ has pcmanfm-qt || has pcmanfm; } && put 644 data/$ID-send-action.desktop \
    "$LOCAL/share/file-manager/actions/$ID-send.desktop"
# the app's icon in every size the theme asks for (the earlier SVG and
# sizes no longer shipped go)
rm -f "$LOCAL/share/icons/hicolor/scalable/apps/$ID.svg" \
      "$LOCAL"/share/icons/hicolor/*x*/apps/$ID.png
for png in data/icons/$ID-*.png; do
    size=${png##*-}; size=${size%.png}
    install -D -m644 "$png" "$LOCAL/share/icons/hicolor/${size}x${size}/apps/$ID.png"
done
gtk-update-icon-cache -q -t "$LOCAL/share/icons/hicolor" 2>/dev/null || true
update-desktop-database -q "$LOCAL/share/applications" 2>/dev/null || true
# tel:, sms: and callto: links on the desktop - unless another program has them
for scheme in tel sms callto; do
    if [ -z "$(xdg-mime query default x-scheme-handler/$scheme 2>/dev/null)" ]; then
        xdg-mime default $ID.desktop x-scheme-handler/$scheme 2>/dev/null || true
    fi
done

if [ -z "$NO_AUTOSTART" ]; then
    python3 -c "import sys; sys.path.insert(0, '$LIB'); from phonebridge import config; config.set_autostart(True, '$LOCAL/bin/phonebridge')"
fi

# A running instance keeps the old code - start it anew (the app's updater
# does that itself).
if [ -z "$PHONEBRIDGE_NO_RESTART" ] && pgrep -u "$(id -u)" -f "$LOCAL/bin/phonebridge" >/dev/null; then
    "$LOCAL/bin/phonebridge" --quit 2>/dev/null || true
    sleep 1
    setsid -f "$LOCAL/bin/phonebridge" --background >/dev/null 2>&1 < /dev/null
fi

echo "PhoneBridge installed. Start it from the menu or with: phonebridge"
