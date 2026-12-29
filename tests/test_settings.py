# SPDX-FileCopyrightText: Copyright (c) 2026 misc-de
# SPDX-License-Identifier: MIT
"""The settings page's rows (settings_spec) and the agent's GSettings
commands, relocatable schemas included. Writes go to GSettings' memory
backend (run-tests.sh), never to a real dconf."""

import os
import shutil
import tempfile
import unittest
from unittest import mock

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import GLib, Gtk  # noqa: E402

from phonebridge import agent  # noqa: E402
from phonebridge.settings_spec import (GNOME, PANELS, PHONES, PLINIUS, keys_of,  # noqa: E402
                                       layout, phone_kind, phone_model, schema_names)


HAVE_DISPLAY = bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
KINDS = {"switch", "choice", "enum", "spin", "scale", "flag", "entry", "page", "info", "open"}


def rows_of(groups):
    """Every row of some groups, those on subpages too."""
    for _title, _desc, rows in groups:
        for row in rows:
            yield row
            if row[0] == "page":
                yield from rows_of(row[4])


class Spec(unittest.TestCase):
    def test_well_formed(self):
        for pid, panel in PANELS.items():
            self.assertEqual(panel["id"], pid)
            self.assertTrue(panel["title"] and panel["icon"], pid)
            for row in rows_of(panel["groups"]):
                self.assertEqual(len(row), 6, row)
                self.assertIn(row[0], KINDS, row)
                if row[0] == "switch" and row[4] is not None:
                    self.assertEqual(len(row[4]), 2, row)
                if row[5].get("not_off"):
                    self.assertIsNotNone(row[4], row)
                if row[0] == "page":
                    self.assertIsNone(row[1], row)

    def test_layouts(self):
        for sections in (PLINIUS, GNOME):
            ids = [pid for _title, pids in sections for pid in pids]
            self.assertEqual(len(ids), len(set(ids)))
            self.assertTrue(all(pid in PANELS for pid in ids))
            self.assertEqual(ids[0], "quick")
            # Phosh Mobile Settings at the end, on every phone
            self.assertEqual(sections[-1][0], "Mobile Settings")
        # the Plinius's sections are named as on the phone, GNOME's are lines
        self.assertEqual([t for t, _ids in PLINIUS[1:-1]],
                         ["Connections", "Phone", "Apps", "Security", "System"])
        self.assertTrue(all(t == "" for t, _ids in GNOME[1:-1]))
        self.assertIs(layout("plinius"), PLINIUS)
        self.assertIs(layout("flx1"), GNOME)
        self.assertIs(layout("phosh"), GNOME)
        # PhoneBridge's own settings are not among the phone's
        self.assertFalse({"pc", "backup", "webcam"} & set(PANELS))

    def test_kind_and_model_of_a_device(self):
        dev = mock.Mock(hello=None)
        self.assertEqual(phone_kind(dev), "phosh")        # not connected yet
        self.assertEqual(phone_model(dev), "Phosh phone")
        self.assertEqual(phone_kind(None), "phosh")
        dev.hello = {"phone": {"kind": "plinius", "model": ""}}
        self.assertEqual(phone_kind(dev), "plinius")
        self.assertEqual(phone_model(dev), "Volla Phone Plinius")
        dev.hello = {"phone": {"kind": "flx1", "model": "FuriLabs FLX1s"}}
        self.assertEqual(phone_model(dev), "FuriLabs FLX1s")
        dev.hello = {"phone": {"kind": "toaster", "model": "Brand X"}}
        self.assertEqual(phone_kind(dev), "phosh")        # a kind this side does not know
        self.assertEqual(phone_model(dev), "Brand X")
        self.assertIn(PHONES[0], ("flx1", "plinius", "phosh"))

    def test_schema_names(self):
        """Phosh 0.59 renamed its schemas: the new name first, then the old."""
        self.assertEqual(schema_names("mobi.phosh.shell"), ["mobi.phosh.shell", "sm.puri.phosh"])
        self.assertEqual(schema_names("mobi.phosh.shell.lockscreen"),
                         ["mobi.phosh.shell.lockscreen", "sm.puri.phosh.lockscreen"])
        self.assertEqual(schema_names("mobi.phosh.plugins.upcoming-events"),
                         ["mobi.phosh.plugins.upcoming-events",
                          "sm.puri.phosh.plugins.upcoming-events"])
        self.assertEqual(schema_names("mobi.phosh.osk"), ["mobi.phosh.osk"])

    def test_keys_of_with_requirements_and_old_names(self):
        keys = keys_of(GNOME)
        self.assertIn(["io.furios.gesture", "glove-mode-supported"], keys)
        self.assertIn(["mobi.phosh.shell.lockscreen", "shuffle-keypad"], keys)
        self.assertIn(["sm.puri.phosh.lockscreen", "shuffle-keypad"], keys)
        # subpages' keys too, every key once
        self.assertIn(["org.gnome.system.proxy.http", "port"], keys)
        self.assertEqual(len(keys), len({" ".join(k) for k in keys}))
        self.assertIn(["org.plinius.ai", "data-access"], keys_of(PLINIUS))
        self.assertNotIn(["org.plinius.ai", "data-access"], keys)


class WhichPhone(unittest.TestCase):
    """agent.phone_kind on made-up system trees."""

    def tree(self, files):
        root = tempfile.mkdtemp(prefix="phonebridge-sysroot-")
        self.addCleanup(shutil.rmtree, root, True)
        for path, content in files.items():
            full = os.path.join(root, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w") as f:
                f.write(content)
        patch = mock.patch.dict(os.environ, {"PHONEBRIDGE_SYSROOT": root})
        patch.start()
        self.addCleanup(patch.stop)

    def test_plinius(self):
        self.tree({"usr/share/plinius/device.conf": "[Device]\n",
                   "etc/os-release": 'ID=archarm\nPRETTY_NAME="Arch Linux ARM"\n',
                   "sys/firmware/devicetree/base/model": "MT6878\0"})
        self.assertEqual(agent.phone_kind(), ("plinius", "Volla Phone Plinius"))

    def test_flx1_by_its_system(self):
        self.tree({"etc/os-release": 'NAME="FuriOS"\nID=furios\nID_LIKE=debian\n'})
        self.assertEqual(agent.phone_kind(), ("flx1", "FuriLabs FLX1"))

    def test_flx1s_by_its_model(self):
        self.tree({"usr/lib/os-release": "ID=debian\n",
                   "sys/firmware/devicetree/base/model": "FuriLabs FLX1s\0"})
        self.assertEqual(agent.phone_kind(), ("flx1", "FuriLabs FLX1s"))

    def test_another_phosh_phone(self):
        self.tree({"etc/os-release": "ID=postmarketos\n# a comment\nPRETTY_NAME='pmOS'\n",
                   "sys/firmware/devicetree/base/model": "PINE64 PinePhone\0"})
        self.assertEqual(agent.phone_kind(), ("phosh", "PINE64 PinePhone"))
        os.remove(os.path.join(os.environ["PHONEBRIDGE_SYSROOT"],
                               "sys/firmware/devicetree/base/model"))
        self.assertEqual(agent.phone_kind(), ("phosh", "pmOS"))

    def test_nothing_to_go_by(self):
        self.tree({})
        self.assertEqual(agent.phone_kind(), ("phosh", ""))

    def test_hello_says_it(self):
        self.tree({"usr/share/plinius/device.conf": ""})
        fake = mock.Mock(last_sms_id=0, modem=None)
        with mock.patch.object(agent, "pipewire_state", return_value=(False, False)), \
                mock.patch.object(agent, "call_audio_nodes", return_value=False):
            hello = agent.cmd_hello(fake, {})
        self.assertEqual(hello["phone"], {"kind": "plinius", "model": "Volla Phone Plinius"})


@unittest.skipUnless(os.environ.get("GSETTINGS_BACKEND") == "memory",
                     "only with the memory backend")
class AgentCommands(unittest.TestCase):
    def test_get_set_reset(self):
        got = agent.cmd_gs_get(None, {"keys": [["org.gnome.desktop.interface", "color-scheme"],
                                               ["no.such", "key"]]})
        self.assertIsNotNone(got["org.gnome.desktop.interface color-scheme"])
        self.assertIsNone(got["no.such key"])
        out = agent.cmd_gs_set(None, {"schema": "org.gnome.desktop.interface",
                                      "key": "color-scheme", "value": "prefer-dark"})
        self.assertEqual(out["value"], "prefer-dark")
        with self.assertRaises(RuntimeError):
            agent.cmd_gs_set(None, {"schema": "org.gnome.desktop.interface",
                                    "key": "color-scheme", "value": "purple"})
        out = agent.cmd_gs_reset(None, {"schema": "org.gnome.desktop.interface",
                                        "key": "color-scheme"})
        self.assertTrue(out["default"])

    def test_relocatable_needs_a_path(self):
        schema = "org.gnome.desktop.notifications.application"
        if agent._schema_key(schema, "enable")[1] is None:
            self.skipTest("no GNOME notification schemas here")
        path = "/org/gnome/desktop/notifications/application/phonebridge-test/"
        self.assertIsNone(agent._describe(schema, "enable"))
        got = agent.cmd_gs_get(None, {"keys": [[schema, "enable", path]]})
        self.assertTrue(got["%s enable %s" % (schema, path)]["value"])
        out = agent.cmd_gs_set(None, {"schema": schema, "key": "enable", "path": path,
                                      "value": False})
        self.assertFalse(out["value"])

    def test_numbers_are_converted(self):
        out = agent.cmd_gs_set(None, {"schema": "org.gnome.desktop.session",
                                      "key": "idle-delay", "value": 300.0})
        self.assertEqual(out["value"], 300)


@unittest.skipUnless(HAVE_DISPLAY and Gtk.init_check(), "no display")
class Rows(unittest.TestCase):
    def row(self, *spec):
        from phonebridge.phone_settings import SettingRow
        page = mock.Mock(updating=False)
        return SettingRow(page, *spec), page

    def test_invert(self):
        row, page = self.row("switch", "org.gnome.desktop.privacy", "disable-camera",
                             "Apps may use the camera", None, {"invert": True})
        page.updating = True
        row.show({"value": True, "range": ["type", []]})
        self.assertFalse(row.widget.get_active())
        page.updating = False
        row.widget.set_active(True)
        page.set_value.assert_called_with(row)
        self.assertFalse(row.value(None))

    def test_flag_adds_and_removes(self):
        row, page = self.row("flag", "sm.puri.phosh.plugins", "lock-screen", "Upcoming",
                             "upcoming-events", {})
        info = {"value": ["ticket-box"], "range": ["type", []]}
        page.updating = True
        row.show(info)
        self.assertFalse(row.widget.get_active())
        row.widget.set_active(True)
        self.assertEqual(row.value(info), ["ticket-box", "upcoming-events"])
        info["value"] = ["ticket-box", "upcoming-events"]
        row.widget.set_active(False)
        self.assertEqual(row.value(info), ["ticket-box"])

    def test_choice_keeps_a_foreign_value(self):
        row, page = self.row("choice", "org.gnome.desktop.session", "idle-delay", "Off after",
                             ((60, "1 min"), (0, "Never")), {})
        page.updating = True
        row.show({"value": 420, "range": ["type", []]})
        self.assertEqual(row.value(None), 420)
        self.assertEqual(row.values, [60, 420, 0])

    def test_enum_from_the_schema(self):
        row, page = self.row("enum", "org.sigxcpu.feedbackd", "profile", "Profile",
                             {"full": "Loud"}, {})
        page.updating = True
        row.show({"value": "quiet", "range": ["enum", ["full", "quiet", "silent"]]})
        self.assertEqual(row.values, ["full", "quiet", "silent"])
        self.assertEqual(row.value(None), "quiet")

    def test_enum_only_the_values_named(self):
        row, page = self.row("enum", "org.plinius.ambient", "effect", "Effect",
                             {"none": "None", "snow": "Snow"}, {"only": True})
        page.updating = True
        row.show({"value": "snow", "range": ["enum", ["none", "snow", "panorama"]]})
        self.assertEqual(row.values, ["none", "snow"])
        # set on the phone itself: kept, so the row shows it
        row.show({"value": "panorama", "range": ["enum", ["none", "snow", "panorama"]]})
        self.assertEqual(row.values, ["none", "snow", "panorama"])
        self.assertEqual(row.value(None), "panorama")

    def test_missing_key_or_feature_hides(self):
        row, page = self.row("switch", "io.furios.gesture", "glove-mode-enabled", "Glove",
                             None, {"requires": ("io.furios.gesture", "glove-mode-supported")})
        row.show(None)
        self.assertFalse(row.widget.get_visible())
        row.show({"value": False, "range": ["type", []]}, required=False)
        self.assertFalse(row.widget.get_visible())
        row.show({"value": False, "range": ["type", []]}, required=True)
        self.assertTrue(row.widget.get_visible())

    def test_switch_between_two_values(self):
        row, page = self.row("switch", "org.gnome.desktop.background", "picture-options",
                             "Wallpaper", ("zoom", "none"), {"not_off": True})
        page.updating = True
        row.show({"value": "spanned", "range": ["type", []]})
        self.assertTrue(row.widget.get_active())           # anything but "none" is on
        row.show({"value": "none", "range": ["type", []]})
        self.assertFalse(row.widget.get_active())
        self.assertEqual(row.value(None), "none")
        row.widget.set_active(True)
        self.assertEqual(row.value(None), "zoom")

    def test_choice_keeps_a_foreign_text(self):
        row, page = self.row("choice", "org.gnome.desktop.interface", "clock-format", "Clock",
                             (("24h", "24-hour"), ("12h", "AM / PM")), {})
        page.updating = True
        row.show({"value": "dozen", "range": ["type", []]})
        self.assertEqual(row.values, ["24h", "12h", "dozen"])

    def test_spin_waits_for_the_last_change(self):
        row, page = self.row("spin", "sm.puri.phosh.lockscreen", "lock-delay", "Lock after",
                             (0, 600, 5, 0), {"unit": "seconds"})
        self.assertEqual(row.widget.get_subtitle(), "seconds")
        page.updating = True
        row.show({"value": 30, "range": ["type", []]})
        self.assertEqual(row.value(None), 30)
        self.assertEqual(row._source, 0)                    # shown, not sent
        page.updating = False
        row.widget.set_value(35)
        first = row._source
        row.widget.set_value(40)
        self.assertNotEqual(row._source, first)              # the earlier one dropped
        GLib.source_remove(row._source)
        self.assertFalse(row._fire())
        page.set_value.assert_called_once_with(row)
        self.assertEqual(row._source, 0)

    def test_scale_and_entry(self):
        row, page = self.row("scale", "org.gnome.desktop.a11y.magnifier", "mag-factor",
                             "Magnification", (1.0, 20.0), {})
        page.updating = True
        row.show({"value": 2.5, "range": ["type", []]})
        self.assertEqual(row.value(None), 2.5)
        row, page = self.row("entry", "org.plinius.assist", "command", "Command & more",
                             None, {"subtitle": "Run <this>"})   # an entry has no subtitle
        self.assertEqual(row.widget.get_title(), "Command &amp; more")
        page.updating = True
        row.show({"value": "plinius-assist", "range": ["type", []]})
        self.assertEqual(row.value(None), "plinius-assist")

    def test_subpage_row(self):
        from phonebridge.phone_settings import SubPage
        page = mock.Mock()
        page.page_of.return_value = ("nav", ["group"])
        sub = SubPage(page, "Date & Time", (), {"subtitle": "Zone & clock",
                                                 "icon": "preferences-system-time-symbolic"})
        self.assertEqual(sub.widget.get_title(), "Date &amp; Time")
        self.assertEqual(sub.widget.get_subtitle(), "Zone &amp; clock")
        page.page_of.assert_called_once_with("Date & Time", (), None)
        sub.widget.emit("activated")
        page.nav.push.assert_called_once_with("nav")


if __name__ == "__main__":
    unittest.main()
