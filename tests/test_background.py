# SPDX-FileCopyrightText: Copyright (c) 2026 misc-de
# SPDX-License-Identifier: MIT
"""The phone's background: what the agent lists and sets (GSettings in
memory, the ambient schema compiled here), and the tiles to choose from."""

import base64
import os
import shutil
import subprocess
import tempfile
import types
import unittest
from unittest import mock

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Adw, GdkPixbuf, Gio, GLib, Gtk  # noqa: E402

from phonebridge import agent, background, files  # noqa: E402

HAVE_DISPLAY = bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
AMBIENT = """<schemalist><schema id="org.plinius.ambient" path="/org/plinius/ambient/">
<key name="panorama-enabled" type="b"><default>false</default></key>
<key name="panorama" type="s"><default>''</default></key>
<key name="video-enabled" type="b"><default>false</default></key>
<key name="video" type="s"><default>''</default></key></schema></schemalist>"""
PAPERS = """<?xml version="1.0"?><!DOCTYPE wallpapers SYSTEM "gnome-wp-list.dtd"><wallpapers>
<wallpaper deleted="false"><name>Day</name><filename>%(d)s/day.png</filename>
<filename-dark>%(d)s/night.png</filename-dark><options>stretched</options></wallpaper>
<wallpaper deleted="true"><name>Old</name><filename>%(d)s/night.png</filename></wallpaper>
<wallpaper><name>Gone</name><filename>/nonexistent.png</filename></wallpaper></wallpapers>"""
XMP = (b"\xff\xd8\0<x:xmpmeta xmlns='http://ns.google.com/photos/1.0/panorama/'>"
       b"equirectangular</x:xmpmeta>")


def picture(path, width=40, height=20):
    pb = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, width, height)
    pb.fill(0x3366ccff)
    pb.savev(path, "png", [], [])
    return path


def uri(path):
    return Gio.File.new_for_path(path).get_uri()


@unittest.skipUnless(shutil.which("glib-compile-schemas")
                     and agent._schema_key("org.gnome.desktop.background", "picture-uri")[1],
                     "GNOME's schemas are not here")
class Agent(unittest.TestCase):
    ambient = True

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data, self.system = (os.path.join(tmp.name, n) for n in ("data", "system"))
        self.folder = os.path.join(self.data, "backgrounds")
        for d in ("360", "video"):
            os.makedirs(os.path.join(self.folder, d))
        papers = os.path.join(self.system, "gnome-background-properties")
        os.makedirs(papers)
        for name in ("day.png", "night.png"):
            picture(os.path.join(self.system, name))
        with open(os.path.join(papers, "a.xml"), "w") as f:
            f.write(PAPERS % {"d": self.system})
        with open(os.path.join(papers, "b.xml"), "w") as f:
            f.write("<broken")
        source = Gio.SettingsSchemaSource.get_default()
        if self.ambient:
            with open(os.path.join(tmp.name, "a.gschema.xml"), "w") as f:
                f.write(AMBIENT)
            subprocess.run(["glib-compile-schemas", tmp.name], check=True)
            source = Gio.SettingsSchemaSource.new_from_directory(tmp.name, source, True)
        backend = Gio.memory_settings_backend_new()

        def schema_key(schema, key):
            s = source.lookup(schema, True)
            return (s, s.get_key(key)) if s is not None and s.has_key(key) else (None, None)

        for name, stand_in in (
                ("_schema_key", schema_key),
                ("_settings", lambda s, path=None: Gio.Settings.new_full(
                    source.lookup(s, True), backend, path))):
            p = mock.patch.object(agent, name, stand_in)
            p.start()
            self.addCleanup(p.stop)
        for name, value in (("get_user_data_dir", self.data),
                            ("get_system_data_dirs", [self.system]),
                            ("get_user_special_dir", os.path.join(tmp.name, "Pictures")),
                            ("get_user_cache_dir", os.path.join(tmp.name, "cache"))):
            p = mock.patch.object(agent.GLib, name, lambda *a, value=value: value)
            p.start()
            self.addCleanup(p.stop)
        self.tmp = tmp.name

    def own(self, name, content=None):
        path = os.path.join(self.folder, name)
        if content is None:
            return picture(path)
        with open(path, "wb") as f:
            f.write(content)
        return path

    def list(self):
        return agent.cmd_background_list(None, {})

    def set(self, **args):
        return agent.cmd_background_set(None, args)["current"]

    def value(self, key, schema="org.gnome.desktop.background"):
        return agent._gs_value(schema, key)


class Backgrounds(Agent):
    def test_list(self):
        self.own("mine.png")
        self.own("sphere.jpg", XMP)
        self.own("360/a.jpg", b"x")
        self.own("video/clip.mp4", b"x")
        self.own("video/moving.gif", b"x")
        self.own("video/notes.txt", b"x")
        self.own(".hidden.png", b"x")
        self.set(kind="picture", path=os.path.join(self.system, "day.png"))
        got = self.list()
        self.assertEqual(got["kinds"], ["picture", "panorama", "video"])
        self.assertEqual(
            sorted((i["kind"], i["name"], i["own"]) for i in got["items"]),
            [("panorama", "a.jpg", True), ("panorama", "sphere.jpg", True),
             ("picture", "Day", False), ("picture", "mine.png", True),
             ("video", "clip.mp4", True), ("video", "moving.gif", True)])

    def test_pictures(self):
        mine, day = self.own("mine.png"), os.path.join(self.system, "day.png")
        self.assertEqual(self.set(kind="picture", path=day), {"kind": "picture", "path": day})
        for schema in agent.PICTURE_SCHEMAS:                # the lock screen, too
            self.assertEqual(self.value("picture-uri", schema), uri(day))
            self.assertEqual(self.value("picture-options", schema), "stretched")
        self.assertEqual(self.value("picture-uri-dark"),
                         uri(os.path.join(self.system, "night.png")))
        self.set(kind="picture", path=mine)
        self.assertEqual(self.value("picture-uri-dark"), uri(mine))
        self.assertEqual(self.value("picture-options"), "zoom")
        with self.assertRaisesRegex(RuntimeError, "gone"):
            self.set(kind="picture", path=mine + "x")
        with self.assertRaises(RuntimeError):
            self.set(kind="hologram", path=mine)

    def test_photo_and_video_exclude_each_other(self):
        sphere, clip = self.own("360/a.jpg", XMP), self.own("video/clip.mp4", b"x")
        self.assertEqual(self.set(kind="panorama", path=sphere)["kind"], "panorama")
        self.assertEqual(self.set(kind="video", path=clip), {"kind": "video", "path": clip})
        self.assertFalse(self.value("panorama-enabled", agent.AMBIENT))
        self.assertEqual(self.set(kind="picture", path=self.own("mine.png"))["kind"], "picture")
        self.assertFalse(self.value("video-enabled", agent.AMBIENT))

    def test_color(self):
        mine = self.own("mine.png")
        self.set(kind="picture", path=mine)
        agent.cmd_background_set(None, {"color": "#1793d1"})
        for schema in agent.PICTURE_SCHEMAS:
            self.assertEqual(self.value("primary-color", schema), "#1793d1")
        self.assertEqual(self.list()["current"]["kind"], "picture")     # the picture stays
        self.assertEqual(self.set(kind="color")["kind"], "color")
        self.assertEqual(self.set(kind="picture"), {"kind": "picture", "path": mine})
        self.set(kind="color")
        os.remove(mine)                                     # nothing to go back to
        self.set(kind="picture")
        self.assertNotEqual(self.value("picture-uri"), uri(mine))
        with self.assertRaises(RuntimeError):
            self.set(color="red; }")

    def test_remove(self):
        mine, clip = self.own("mine.png"), self.own("video/clip.mp4", b"x")
        self.set(kind="picture", path=mine)
        self.set(kind="video", path=clip)
        agent.cmd_background_remove(None, {"path": clip})
        self.assertFalse(os.path.exists(clip))
        self.assertEqual(self.value("video", agent.AMBIENT), "")
        self.assertEqual(self.list()["current"], {"kind": "picture", "path": mine})
        self.set(kind="color")
        agent.cmd_background_remove(None, {"path": mine})
        self.assertNotEqual(self.value("picture-uri"), uri(mine))
        self.assertEqual(self.value("picture-options"), "none")
        # nothing outside of the copies, not through a link either
        day = os.path.join(self.system, "day.png")
        os.symlink(self.system, os.path.join(self.folder, "link"))
        for path in (day, os.path.join(self.folder, "link", "day.png"),
                     os.path.join(self.folder, "..", "..", "system", "day.png")):
            with self.assertRaises(RuntimeError):
                agent.cmd_background_remove(None, {"path": path})
        self.assertTrue(os.path.exists(day))

    def test_place(self):
        self.own("video/clip.mp4", b"x")
        got = agent.cmd_background_place(None, {"kind": "video", "name": "clip.mp4"})
        self.assertEqual(got["path"], os.path.join(self.folder, "video", "clip (2).mp4"))
        for args in ({"kind": "video", "name": "../x"}, {"kind": "no", "name": "x"}):
            with self.assertRaises(RuntimeError):
                agent.cmd_background_place(None, args)

    def test_thumbnails(self):
        mine, clip = self.own("mine.png"), self.own("video/clip.mp4", b"x")
        jpeg = b"\xff\xd8jpeg"
        with mock.patch.object(agent.subprocess, "run",
                               return_value=types.SimpleNamespace(stdout=jpeg)) as run:
            got = agent.cmd_background_thumbs(None, {"items": [
                {"kind": "picture", "path": mine}, {"kind": "video", "path": clip},
                {"kind": "picture", "path": mine + "x"}]})
            self.assertTrue(base64.b64decode(got[mine]).startswith(b"\x89PNG"))
            self.assertEqual(base64.b64decode(got[clip]), jpeg)
            self.assertIsNone(got[mine + "x"])
            run.return_value.stdout = b""                   # nothing decodes it
            self.assertIsNone(agent.video_frame(clip))
            run.side_effect = subprocess.TimeoutExpired("gst", 15)
            self.assertIsNone(agent.video_frame(clip))
            # the one the phone's Settings made comes first
            st = os.stat(clip)
            name = agent.hashlib.sha1(("%s\n%d\n%d\n288x216" % (
                clip, st.st_size, st.st_mtime)).encode()).hexdigest()
            kept = os.path.join(self.tmp, "cache", "plinius-control-center", "video-thumbnails")
            os.makedirs(kept)
            with open(os.path.join(kept, name + ".png"), "wb") as f:
                f.write(b"kept")
            self.assertEqual(agent.video_frame(clip), b"kept")
        self.assertIsNone(agent.video_frame(clip + "x"))


class WithoutAmbient(Agent):
    ambient = False

    def test_pictures_only(self):
        clip = self.own("video/clip.mp4", b"x")
        self.assertEqual(self.list()["kinds"], ["picture"])
        self.assertNotIn("video", [i["kind"] for i in self.list()["items"]])
        with self.assertRaises(RuntimeError):
            self.set(kind="video", path=clip)


class Kinds(unittest.TestCase):
    def test_kind_of(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, content, kind in (
                    ("a.jpg", b"\xff\xd8", "picture"), ("b.jpg", XMP, "panorama"),
                    ("c.mp4", b"", "video"), ("d.gif", b"", "video"), ("e.txt", b"", None)):
                with open(os.path.join(tmp, name), "wb") as f:
                    f.write(content)
                self.assertEqual(background.kind_of(f.name), kind, name)
                self.assertEqual(agent.is_panorama(f.name), kind == "panorama")
        self.assertFalse(background.is_panorama("/nonexistent"))


@unittest.skipUnless(HAVE_DISPLAY and Gtk.init_check(), "no display")
class Chooser(unittest.TestCase):
    ITEMS = [{"kind": k, "path": "/p/" + n, "name": n, "own": o, "version": "1"} for k, n, o in (
        ("picture", "mine", True), ("panorama", "sphere", True), ("video", "clip", True),
        ("picture", "Day", False), ("picture", "Night", False))]

    def setUp(self):
        self.asked, self.toasts = [], []
        self.dev = types.SimpleNamespace(
            id="t", online=True, info={}, password=None,
            request=lambda cmd, args, cb=None: self.asked.append((cmd, args, cb)))
        page = types.SimpleNamespace(dev=self.dev, app=mock.Mock(toast=self.toasts.append))
        self.page = page
        self.chooser = background.BackgroundChooser(page, Adw.PreferencesPage())
        self.chooser.load()
        self.answer("background.list", self.data())

    def data(self, kind="picture", path="/p/Day", items=None):
        return {"kinds": ["picture", "panorama", "video"], "color": "#1793d1",
                "current": {"kind": kind, "path": path},
                "items": self.ITEMS if items is None else items}

    def answer(self, cmd, result, error=None):
        n = next(i for i in range(len(self.asked) - 1, -1, -1) if self.asked[i][0] == cmd)
        self.asked.pop(n)[2](result, error)

    def checked(self):
        return [t.item["name"] for sid in self.chooser.sections
                for t in self.chooser.tiles(sid) if t.check.get_visible()]

    def test_sections_and_the_current_one(self):
        self.assertEqual({sid: [t.item["name"] for t in self.chooser.tiles(sid)]
                          for sid in self.chooser.sections},
                         {"own": ["mine"], "panorama": ["sphere"], "video": ["clip"],
                          "picture": ["Day", "Night"]})
        self.assertEqual(self.checked(), ["Day"])
        clip = self.chooser.tiles("video")[0]
        clip.get_parent().emit("child-activated", clip)
        self.assertEqual(self.asked[-1][:2], (
            "background.set", {"kind": "video", "path": "/p/clip"}))
        self.answer("background.set", self.data("video", "/p/clip"))
        self.assertEqual(self.checked(), ["clip"])
        self.assertIs(self.chooser.tiles("video")[0], clip)     # not built anew
        self.chooser.choose(self.ITEMS[0])
        self.answer("background.set", None, "gone")
        self.assertEqual((len(self.toasts), self.checked()), (1, ["clip"]))

    def test_thumbnails_come_in_batches_and_stay(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(picture(os.path.join(tmp, "a.png")), "rb") as f:
                png = base64.b64encode(f.read()).decode()
        _cmd, args, _cb = self.asked[-1]
        self.assertEqual(len(args["items"]), background.THUMBS_AT_ONCE)
        self.answer("background.thumbs", {"/p/mine": png, "/p/sphere": "AAAA", "/p/clip": None})
        mine, clip = self.chooser.tiles("own")[0], self.chooser.tiles("video")[0]
        self.assertIsNotNone(mine.picture.get_paintable())
        self.assertFalse(mine.placeholder.get_visible())
        self.assertTrue(clip.placeholder.get_visible())
        self.assertEqual(self.asked[-1][1]["items"], [{"kind": "picture", "path": "/p/Night"}])
        self.answer("background.thumbs", {})
        n = len(self.asked)
        self.chooser.show(self.data())
        self.assertEqual(len(self.asked), n)                    # all known
        self.chooser.reset()                                    # another phone
        self.assertEqual(self.chooser.tiles("own"), [])
        self.assertEqual(self.chooser.textures, {})

    def test_color(self):
        self.assertFalse(self.chooser.color_only.get_active())
        self.chooser.color_only.set_active(True)
        self.assertEqual(self.asked[-1][:2], ("background.set", {"kind": "color"}))
        self.answer("background.set", self.data("color", None))
        self.assertEqual(self.checked(), [])
        self.chooser.color_only.set_active(False)
        self.assertEqual(self.asked[-1][1], {"kind": "picture"})
        rgba = self.chooser.color.get_rgba()
        self.assertAlmostEqual(rgba.blue, 0xd1 / 255, 3)
        rgba.parse("#102030")
        self.chooser.color.set_rgba(rgba)
        self.assertEqual(self.asked[-1][1], {"color": "#102030"})

    def test_remove_asks_first(self):
        dialogs = []
        with mock.patch.object(Adw.Dialog, "present", lambda d, parent=None: dialogs.append(d)):
            self.chooser.ask_remove(self.ITEMS[0])
        n = len(self.asked)
        dialogs[0].emit("response", "cancel")
        self.assertEqual(len(self.asked), n)
        dialogs[0].emit("response", "remove")
        self.assertEqual(self.asked[-1][:2], (
            "background.remove", {"kind": "picture", "path": "/p/mine"}))

    def send(self, *paths, error=None):
        class Transfer:
            def __init__(self, dev, kind, remote, local):
                sent.append((kind, remote, local))

            def connect(self, signal, cb):
                self.cb = cb

            def start(self):
                self.cb(self, error)
        sent = []
        with mock.patch.object(files, "Transfer", Transfer):
            self.chooser.send(list(paths))
            while any(a[0] == "background.place" for a in self.asked):
                cmd, args, cb = next(a for a in self.asked if a[0] == "background.place")
                self.assertFalse(self.chooser.add.get_sensitive())
                self.answer("background.place", {"path": "/b/%(kind)s/%(name)s" % args})
        self.assertTrue(self.chooser.add.get_sensitive())
        return sent

    def test_from_this_pc(self):
        self.assertEqual(self.send("/x/new.mp4"), [("upload", "/b/video/new.mp4", "/x/new.mp4")])
        self.assertEqual(self.asked[-1][:2], (
            "background.set", {"kind": "video", "path": "/b/video/new.mp4"}))
        self.assertEqual(len(self.send("/x/a.png", "/x/b.png")), 2)
        self.assertEqual(self.asked[-1][0], "background.list")      # several: only added
        self.assertEqual(self.send("/x/notes.txt"), [])
        self.assertIn("notes.txt", self.toasts[-1])
        self.send("/x/new.mp4", error="no space")
        self.assertIn("no space", self.toasts[-1])
        n = len(self.toasts)
        self.send("/x/new.mp4", error="cancelled")
        self.assertEqual(len(self.toasts), n)
        # a phone without 360° photos shows them flat, one without videos has none
        self.chooser.data["kinds"] = ["picture"]
        with mock.patch.object(background, "kind_of", return_value="panorama"):
            self.assertEqual(self.send("/x/s.jpg")[0][1], "/b/picture/s.jpg")
        self.assertEqual(self.send("/x/new.mp4"), [])
        self.dev.online = False
        self.assertEqual(self.send("/x/new.png"), [])

    def test_place_refused(self):
        self.chooser.send(["/x/a.png"])
        self.answer("background.place", None, "denied")
        self.assertIn("denied", self.toasts[-1])
        self.assertTrue(self.chooser.add.get_sensitive())

    def test_choosing_files(self):
        store = Gio.ListStore(item_type=Gio.File)
        store.append(Gio.File.new_for_path("/x/a.png"))
        dialog = types.SimpleNamespace(open_multiple_finish=lambda res: store)
        with mock.patch.object(Gtk.FileDialog, "open_multiple",
                               lambda self, parent, c, cb: cb(dialog, None)), \
                mock.patch.object(self.chooser, "send") as send:
            self.chooser.add.emit("activated")
            send.assert_called_once_with(["/x/a.png"])

            def dismissed(res):
                raise GLib.Error("dismissed")
            dialog.open_multiple_finish = dismissed
            self.chooser.ask_add()
            send.assert_called_once()

    def test_on_the_settings_page(self):
        from phonebridge.phone_settings import PhoneSettingsPage
        self.dev.hello = {"phone": {"kind": "plinius", "model": "Volla Phone Plinius"}}
        self.dev.name, self.dev.status = "Phone", {}
        page = PhoneSettingsPage(mock.Mock(toast=self.toasts.append, ringing=set()))
        with mock.patch.object(page, "get_mapped", return_value=False):
            page.set_device(self.dev)
        page.load(force=True)
        have = {"org.gnome.desktop.background picture-uri": {
            "value": "", "writable": True, "range": ["type", []]}}
        self.answer("gsettings.get", have)
        self.answer("settings.get", {})
        row = next(r for r in page.panel_rows() if r.panel["id"] == "p-appearance")
        self.assertTrue(row.get_visible())
        page.panel_list.select_row(row)
        item = next(i for g in page.built["p-appearance"][1] for i in g.items
                    if getattr(i, "has", None))
        self.assertTrue(item.widget.get_visible())
        item.nav_page.emit("showing")
        self.assertEqual(self.asked[-1][0], "background.list")
        self.answer("background.list", self.data())
        self.dev.online = False
        page.device_changed()
        self.assertFalse(page.background.top.get_sensitive())
        self.dev.online = True
        with mock.patch.object(page, "get_mapped", return_value=False):
            page.set_device(self.dev)                       # as another phone
        self.assertEqual(page.background.tiles("own"), [])
        page.load()
        self.assertIn("background.list", [a[0] for a in self.asked])
        page.set_device(None)                               # GNOME's list: built anew
        self.assertIsNone(page.background)


if __name__ == "__main__":
    unittest.main()
