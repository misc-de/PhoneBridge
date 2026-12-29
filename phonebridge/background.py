# SPDX-FileCopyrightText: Copyright (c) 2026 misc-de
# SPDX-License-Identifier: MIT
"""The phone's background, chosen here: the pictures, 360° photos and videos
the phone's Settings offer (Appearance → Background), as tiles; new ones go
to the phone from this PC; and the color that shows without any of them.

The agent lists and sets them (background.*). 360° photos and videos need
pocketarch-ambient on the phone; without it there are only pictures."""

import base64
import os

from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango

from . import files, text
from .i18n import N_, _

TILE_WIDTH, TILE_HEIGHT = 176, 132      # three in a row of the page
THUMBS_AT_ONCE = 4              # decoding one takes the phone a moment
SECTIONS = (("own", N_("Own Pictures")), ("panorama", N_("360° Photos")),
            ("video", N_("Videos")), ("picture", N_("Default Pictures")))
GPANO_NS = b"http://ns.google.com/photos/1.0/panorama/"


def is_panorama(path):
    """A 360° photo by its XMP, as 360° cameras write it (the phone's
    Settings look for the same)."""
    try:
        with open(path, "rb") as f:
            head = f.read(512 * 1024)
    except OSError:
        return False
    start = head.find(b"<x:xmpmeta")
    end = head.find(b"</x:xmpmeta>", start)
    return 0 <= start < end and GPANO_NS in head[start:end] \
        and b"equirectangular" in head[start:end]


def kind_of(path):
    """"picture", "panorama" or "video" (an animated GIF is one, too); None
    for what is no background."""
    mime = Gio.content_type_get_mime_type(Gio.content_type_guess(path, None)[0]) or ""
    if mime.startswith("video/") or mime == "image/gif":
        return "video"
    if mime.startswith("image/"):
        return "panorama" if is_panorama(path) else "picture"
    return None


class Tile(Gtk.FlowBoxChild):
    def __init__(self, chooser, item):
        super().__init__()
        self.item = item
        self.set_tooltip_text(item["name"])
        self.update_property([Gtk.AccessibleProperty.LABEL], [item["name"]])
        self.picture = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, can_shrink=True)
        # until its picture comes, and where the phone makes none
        self.placeholder = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6,
                                   valign=Gtk.Align.CENTER, margin_start=6, margin_end=6)
        self.placeholder.append(Gtk.Image(
            icon_name="video-x-generic-symbolic" if item["kind"] == "video"
            else "image-x-generic-symbolic", pixel_size=32))
        self.placeholder.append(Gtk.Label(label=item["name"], max_width_chars=14,
                                          ellipsize=Pango.EllipsizeMode.MIDDLE,
                                          css_classes=["caption"]))
        # every tile of one size, whatever its picture's
        frame = Gtk.Box(width_request=TILE_WIDTH, height_request=TILE_HEIGHT)
        box = Gtk.Overlay(child=frame, overflow=Gtk.Overflow.HIDDEN, css_classes=["card"])
        box.add_overlay(self.picture)
        box.add_overlay(self.placeholder)
        self.check = Gtk.Image(icon_name="object-select-symbolic", halign=Gtk.Align.END,
                               valign=Gtk.Align.END, margin_end=6, margin_bottom=6,
                               css_classes=["background-check"])
        box.add_overlay(self.check)
        if item["own"]:
            remove = Gtk.Button(icon_name="user-trash-symbolic", halign=Gtk.Align.END,
                                valign=Gtk.Align.START, margin_end=6, margin_top=6,
                                tooltip_text=_("Remove"), css_classes=["osd", "circular"])
            remove.connect("clicked", lambda *a: chooser.ask_remove(item))
            box.add_overlay(remove)
        self.set_child(box)

    def set_texture(self, texture):
        self.picture.set_paintable(texture)
        self.placeholder.set_visible(texture is None)


class BackgroundChooser:
    """The groups on top of the Background page."""

    def __init__(self, page, prefs):
        self.page, self.app = page, page.app
        self.data = None
        self.textures = {}          # (path, version) -> texture, None: there is none
        self.sending = 0
        self.updating = False
        self._serial = 0
        self.top = Adw.PreferencesGroup()
        self.color_only = Adw.SwitchRow(
            title=_("Color Only"), subtitle=_("No picture, no 360° photo and no video"))
        self.color_only.connect("notify::active", self._on_color_only)
        self.top.add(self.color_only)
        self.color = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog(with_alpha=False),
                                           valign=Gtk.Align.CENTER)
        self.color.connect("notify::rgba", self._on_color)
        row = Adw.ActionRow(title=_("Background Color"), activatable_widget=self.color)
        row.add_suffix(self.color)
        self.top.add(row)
        self.add = Adw.ButtonRow(title=_("Add from this PC …"),
                                 start_icon_name="list-add-symbolic")
        self.add.connect("activated", lambda *a: self.ask_add())
        self.top.add(self.add)
        prefs.add(self.top)
        self.sections = {}
        for sid, title in SECTIONS:
            group = Adw.PreferencesGroup(title=GLib.markup_escape_text(_(title)), visible=False)
            group.flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True,
                                     column_spacing=6, row_spacing=6, max_children_per_line=3,
                                     halign=Gtk.Align.START,
                                     activate_on_single_click=True)
            group.flow.connect("child-activated", lambda f, tile: self.choose(tile.item))
            group.add(group.flow)
            prefs.add(group)
            self.sections[sid] = group
        self.set_online(page.dev is not None and page.dev.online)

    # -- the phone -------------------------------------------------------------------
    def set_online(self, online):
        for group in (self.top, *self.sections.values()):
            group.set_sensitive(online)

    def reset(self):
        """Another phone: nothing of the one before stays."""
        self._serial += 1
        self.textures = {}
        self.sending = 0
        self._show_sending()
        self.show({"items": [], "current": {}, "kinds": [], "color": None})

    def _request(self, cmd, args):
        """A command that answers with the list as it is now."""
        dev = self.page.dev
        if dev is None or not dev.online:
            return

        def done(result, error):
            if dev is not self.page.dev:
                return
            if error is not None:
                self.app.toast(text.error(error))
                if self.data is not None:
                    self.show(self.data)        # as it still is
            else:
                self.show(result)

        dev.request(cmd, args, done)

    def load(self):
        self._request("background.list", {})

    def show(self, data):
        self.data = data
        current = data["current"]
        self.updating = True
        self.color_only.set_active(current.get("kind") == "color")
        rgba = Gdk.RGBA()
        if data.get("color") and rgba.parse(data["color"]):
            self.color.set_rgba(rgba)
        self.updating = False
        for sid, group in self.sections.items():
            items = [i for i in data["items"] if sid == (
                "own" if i["kind"] == "picture" and i["own"] else i["kind"])]
            tiles = self.tiles(sid)
            if [t.item for t in tiles] != items:
                group.flow.remove_all()
                tiles = [Tile(self, i) for i in items]
                for tile in tiles:
                    group.flow.append(tile)
                    tile.set_texture(self.textures.get(self._key(tile.item)))
            for tile in tiles:
                tile.check.set_visible(tile.item["kind"] == current.get("kind")
                                       and tile.item["path"] == current.get("path"))
            group.set_visible(bool(items))
        self._serial += 1
        self._ask_thumbs(self._serial)

    def tiles(self, sid):
        out, n = [], 0
        while (tile := self.sections[sid].flow.get_child_at_index(n)) is not None:
            out.append(tile)
            n += 1
        return out

    @staticmethod
    def _key(item):
        return item["path"], item["version"]

    def _ask_thumbs(self, serial):
        dev = self.page.dev
        missing = [t for sid in self.sections for t in self.tiles(sid)
                   if self._key(t.item) not in self.textures][:THUMBS_AT_ONCE]
        if not missing or dev is None or not dev.online:
            return

        def done(result, error):
            if serial != self._serial or error is not None:
                return
            for tile in missing:
                data = result.get(tile.item["path"])
                try:
                    texture = Gdk.Texture.new_from_bytes(
                        GLib.Bytes.new(base64.b64decode(data))) if data else None
                except (GLib.Error, ValueError):
                    texture = None
                self.textures[self._key(tile.item)] = texture
                tile.set_texture(texture)
            self._ask_thumbs(serial)

        dev.request("background.thumbs", {"items": [
            {"kind": t.item["kind"], "path": t.item["path"]} for t in missing]}, done)

    # -- choosing ----------------------------------------------------------------------
    def choose(self, item):
        self._request("background.set", {"kind": item["kind"], "path": item["path"]})

    def _on_color_only(self, row, _pspec):
        if not self.updating:
            self._request("background.set", {"kind": "color" if row.get_active() else "picture"})

    def _on_color(self, button, _pspec):
        if not self.updating:
            c = button.get_rgba()
            self._request("background.set", {"color": "#%02x%02x%02x" % tuple(
                round(v * 255) for v in (c.red, c.green, c.blue))})

    def ask_remove(self, item):
        dialog = Adw.AlertDialog(heading=_("Remove %s?") % item["name"],
                                 body=_("The phone's copy for the background is deleted."))
        dialog.add_response("cancel", _("Cancel"))
        dialog.add_response("remove", _("Remove"))
        dialog.set_response_appearance("remove", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_close_response("cancel")
        dialog.connect("response", lambda d, r: r == "remove" and self._request(
            "background.remove", {"kind": item["kind"], "path": item["path"]}))
        dialog.present(self.top)

    # -- from this PC --------------------------------------------------------------------
    def ask_add(self):
        kinds = (self.data or {}).get("kinds") or ["picture"]
        only = Gtk.FileFilter(name=_("Pictures and videos") if "video" in kinds
                              else _("Pictures"))
        only.add_mime_type("image/*")
        if "video" in kinds:
            only.add_mime_type("video/*")
        dialog = Gtk.FileDialog(title=_("Add from this PC"), modal=True, default_filter=only)

        def chosen(d, res):
            try:
                model = d.open_multiple_finish(res)
            except GLib.Error:
                return
            picked = [model.get_item(i).get_path() for i in range(model.get_n_items())]
            self.send([p for p in picked if p])

        dialog.open_multiple(self.top.get_root(), None, chosen)

    def send(self, paths):
        """Copies them to the phone, where its Settings keep theirs; a
        single one becomes the background."""
        dev = self.page.dev
        if dev is None or not dev.online:
            return
        kinds = (self.data or {}).get("kinds") or ["picture"]
        for local in paths:
            kind, name = kind_of(local), os.path.basename(local)
            if kind == "panorama" and kind not in kinds:
                kind = "picture"            # this phone shows it flat
            if kind not in kinds:
                self.app.toast(_("%s cannot be this phone's background") % name)
                continue
            self._send_one(dev, local, kind, name, len(paths) == 1)

    def _send_one(self, dev, local, kind, name, use):
        self.sending += 1
        self._show_sending()

        def finished(error, path=None):
            if dev is not self.page.dev:
                return
            self.sending -= 1
            self._show_sending()
            if error is not None:
                if error != "cancelled":
                    self.app.toast(_("Upload of %s failed: %s") % (name, text.error(error)))
            elif use:
                self._request("background.set", {"kind": kind, "path": path})
            else:
                self.load()

        def got(result, error):
            if error is not None:
                finished(error)
                return
            t = files.Transfer(dev, "upload", result["path"], local)
            t.connect("finished", lambda t, error: finished(error, result["path"]))
            t.start()

        dev.request("background.place", {"kind": kind, "name": name}, got)

    def _show_sending(self):
        self.add.set_sensitive(not self.sending)
        self.add.set_title(_("Copying to the phone …") if self.sending
                           else _("Add from this PC …"))
