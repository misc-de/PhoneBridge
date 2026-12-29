# SPDX-FileCopyrightText: Copyright (c) 2026 misc-de
# SPDX-License-Identifier: MIT
"""What the phone's Settings show besides GSettings: the agent's "@objects"
(D-Bus services, SIM cards, sound, Bluetooth), the list of its panels, and
the settings page's rows for them. Every bus is a stand-in: nothing here
reaches this PC's own Bluetooth, sound or network."""

import os
import tempfile
import types
import unittest
from unittest import mock

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import GLib, Gtk  # noqa: E402

from phonebridge import agent  # noqa: E402
from phonebridge.settings_spec import (GNOME, HUBS, PLINIUS, keys_of,  # noqa: E402
                                       panels_opened)

HAVE_DISPLAY = bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
RFKILL = "org.gnome.SettingsDaemon.Rfkill"


class Phone:
    """A phone's buses: properties by interface, and what was called."""

    def __init__(self):
        self.system, self.session = "system", "session"
        self.props = {}             # (path, interface) -> {property: value}
        self.sent = []
        self.data = None
        self.wifi_state = None

    def mobile_data(self):
        return self.data

    def wifi(self):
        return self.wifi_state

    def call(self, conn, name, path, iface, method, args=None, reply=None, timeout=5000):
        args = args.unpack() if args is not None else ()
        if method in ("GetAll", "GetProperties"):
            key = (path, args[0] if method == "GetAll" else iface)
            if key not in self.props:
                raise agent.DBusFailure("%s is not there" % (key,))
            return (dict(self.props[key]),)
        if method == "Get":
            try:
                return (self.props[(path, args[0])][args[1]],)
            except KeyError:
                raise agent.DBusFailure("no such property")
        if method == "GetModems":
            return ([(p, {}) for p in ("/ril_1", "/ril_0")],)
        if method == "GetManagedObjects":
            return (self.objects,)
        if method == "GetEnabled":
            return (True,)
        self.sent.append((conn, path, iface, method) + args)
        return ()


class AgentSettings(unittest.TestCase):
    def setUp(self):
        self.phone = Phone()
        agent._allowed_cache.clear()
        self.addCleanup(agent._allowed_cache.clear)
        patch = mock.patch.object(agent, "call", self.phone.call)
        patch.start()
        self.addCleanup(patch.stop)

    def get(self, *keys):
        got = agent.cmd_settings_get(self.phone, {"keys": [list(k) for k in keys]})
        return [got["%s %s" % k] for k in keys]

    def set(self, name, key, value):
        return agent.cmd_settings_set(self.phone, {"schema": name, "key": key, "value": value})

    def test_properties_of_a_service(self):
        self.phone.props[("/org/plinius/Wake", "org.plinius.Wake")] = {
            "DoubleTap": True, "HasDoubleTap": True}
        tap, has, no, other = self.get(("@wake", "DoubleTap"), ("@wake", "HasDoubleTap"),
                                       ("@wake", "Nothing"), ("@usb", "Enabled"))
        self.assertEqual((tap["value"], tap["writable"]), (True, True))
        self.assertFalse(has["writable"])
        self.assertIsNone(no)
        self.assertIsNone(other)                    # no such service here
        self.assertEqual(self.get(("@nonsense", "x")), [None])
        self.assertFalse(self.set("@wake", "DoubleTap", False)["value"])
        self.assertEqual(self.phone.sent[-1][3:], ("Set", "org.plinius.Wake", "DoubleTap", False))
        with self.assertRaisesRegex(RuntimeError, "only be changed on the phone"):
            self.set("@wake", "HasDoubleTap", False)
        with self.assertRaisesRegex(RuntimeError, "no such setting"):
            self.set("@wake", "Nothing", False)

    def test_a_number_from_the_pc_gets_the_services_type(self):
        self.phone.props[("/net/hadess/SensorProxy", "org.plinius.SensorProxyBridge")] = {
            "OrientationSettleTime": 500}
        real, seen = agent.set_prop, []
        with mock.patch.object(agent, "set_prop", lambda *a: seen.append(a[-1]) or real(*a)):
            self.set("@sensors", "OrientationSettleTime", 250.0)
        self.assertEqual(seen[0].get_type_string(), "u")
        self.assertEqual(self.phone.sent[-1][-1], 250)

    def test_what_polkit_refuses_is_only_shown(self):
        self.phone.props[("/org/plinius/Charge", "org.plinius.Charge")] = {"Limit": False}
        self.phone.wifi_state = {"enabled": True, "ssid": "Testnet", "signal": 57}
        with mock.patch.dict(os.environ, {"FAKE_PKCHECK": "1"}):
            limit, wifi, net, signal = self.get(("@charge", "Limit"), ("@wifi", "enabled"),
                                                ("@wifi", "network"), ("@wifi", "signal"))
            self.assertFalse(limit["writable"])
            self.assertFalse(wifi["writable"])
            for name, key in (("@charge", "Limit"), ("@wifi", "enabled")):
                with self.assertRaises(RuntimeError):
                    self.set(name, key, True)
        self.assertEqual(self.phone.sent, [])
        self.assertEqual((net["value"], signal["value"]), ("Testnet", "57 %"))
        agent._allowed_cache.clear()                # allowed: another phone
        self.assertTrue(self.get(("@charge", "Limit"))[0]["writable"])
        with mock.patch.object(agent, "cmd_wifi") as switch:
            self.set("@wifi", "enabled", False)
        switch.assert_called_once_with(self.phone, {"on": False})

    def test_without_an_answer_of_polkit(self):
        import subprocess
        with mock.patch.object(agent.subprocess, "run", side_effect=FileNotFoundError):
            self.assertTrue(agent.allowed("a"))     # no polkit: nobody to refuse it
        with mock.patch.object(agent.subprocess, "run",
                               side_effect=subprocess.TimeoutExpired("pkcheck", 5)):
            self.assertFalse(agent.allowed("b"))
        self.assertTrue(agent.allowed("b"))         # asked again, not kept

    def test_usb_functions(self):
        self.phone.props[("/org/plinius/Usb", "org.plinius.Usb")] = {
            "Functions": [], "AvailableFunctions": ["mtp", "ncm"], "Enabled": True}
        self.assertEqual(self.set("@usb", "Functions", ["mtp"])["value"], ["mtp"])
        self.assertEqual(self.phone.sent[-1][3:], ("SetFunctions", ["mtp"]))

    def sim(self):
        self.phone.props.update({
            ("/ril_0", "org.ofono.SimManager"): {"Present": False},
            ("/ril_1", "org.ofono.SimManager"): {"Present": True},
            ("/ril_1", "org.ofono.NetworkRegistration"): {
                "Name": "Telco", "Status": "registered", "Technology": "nr", "Strength": 40},
            ("/ril_1", "org.ofono.ConnectionManager"): {"RoamingAllowed": False},
            ("/ril_1", "org.ofono.RadioSettings"): {
                "TechnologyPreference": "nr", "AvailableTechnologies": ["gsm", "lte"]}})

    def test_sim_cards(self):
        self.sim()
        empty, name, strength, mode = self.get(
            ("@sim1", "network"), ("@sim2", "network"), ("@sim2", "strength"),
            ("@sim2", "TechnologyPreference"))
        self.assertIsNone(empty)                    # that slot is empty
        self.assertEqual((name["value"], strength["value"]), ("Telco", "40 %"))
        # what is set shows even if the modem does not list it
        self.assertEqual(mode["range"], ["enum", ["gsm", "lte", "nr"]])
        self.set("@sim2", "TechnologyPreference", "lte")
        self.assertEqual(self.phone.sent[-1][1:], (
            "/ril_1", "org.ofono.RadioSettings", "SetProperty", "TechnologyPreference", "lte"))
        self.set("@sim2", "RoamingAllowed", True)
        self.assertEqual(self.phone.sent[-1][2:], (
            "org.ofono.ConnectionManager", "SetProperty", "RoamingAllowed", True))
        with self.assertRaisesRegex(RuntimeError, "out of range"):
            self.set("@sim2", "TechnologyPreference", "9g")
        # a modem that is off has none of it
        for iface in ("NetworkRegistration", "ConnectionManager", "RadioSettings"):
            del self.phone.props[("/ril_1", "org.ofono." + iface)]
        self.assertEqual(self.get(("@sim2", "network")), [None])

    def test_mobile_data(self):
        self.assertEqual(self.get(("@mobile", "data")), [None])
        self.phone.data = True
        self.assertTrue(self.get(("@mobile", "data"))[0]["value"])
        with mock.patch.object(agent, "cmd_data") as switch:
            self.set("@mobile", "data", False)
        switch.assert_called_once_with(self.phone, {"on": False})

    def test_bluetooth_switch(self):
        self.assertEqual(self.get(("@bluetooth", "enabled")), [None])
        adapter = ("/org/bluez/hci0", "org.bluez.Adapter1")
        self.phone.props[adapter] = {"Powered": False}
        self.set("@bluetooth", "enabled", True)
        self.assertEqual(self.phone.sent[-1][3:], ("Set", adapter[1], "Powered", True))
        # with GNOME's switch, which is an airplane mode: the other way round
        self.phone.props[("/org/gnome/SettingsDaemon/Rfkill", RFKILL)] = {
            "BluetoothHasAirplaneMode": True, "BluetoothAirplaneMode": True}
        self.assertFalse(self.get(("@bluetooth", "enabled"))[0]["value"])
        self.set("@bluetooth", "enabled", True)
        self.assertEqual(self.phone.sent[-1][3:], ("Set", RFKILL, "BluetoothAirplaneMode", False))

    def test_bluetooth_devices(self):
        self.phone.objects = {
            "/org/bluez/hci0": {"org.bluez.Adapter1": {}},
            "/d/new": {agent.BT_DEVICE: {"Alias": "Stranger", "Paired": False}},
            "/d/a": {agent.BT_DEVICE: {"Alias": "Speaker", "Paired": True, "Connected": False}},
            "/d/b": {agent.BT_DEVICE: {"Alias": "Watch", "Paired": True, "Connected": True},
                     "org.bluez.Battery1": {"Percentage": 80}}}
        got = agent.cmd_bluetooth_devices(self.phone, {})
        self.assertEqual([(d["name"], d["connected"], d["battery"]) for d in got],
                         [("Watch", True, 80), ("Speaker", False, None)])
        agent.cmd_bluetooth_connect(self.phone, {"path": "/d/a", "on": True})
        self.assertEqual(self.phone.sent[-1][1:], ("/d/a", agent.BT_DEVICE, "Connect"))
        agent.cmd_bluetooth_connect(self.phone, {"path": "/d/b", "on": False})
        self.assertEqual(self.phone.sent[-1][3], "Disconnect")
        with self.assertRaises(RuntimeError):       # only what is paired
            agent.cmd_bluetooth_connect(self.phone, {"path": "/d/new", "on": True})
        with mock.patch.object(agent, "bluetooth_devices", side_effect=RuntimeError):
            self.assertEqual(agent.cmd_bluetooth_devices(self.phone, {}), [])

    def test_sound(self):
        def node(name, text, level=65536, **props):
            return {"name": name, "description": text, "properties": props,
                    "volume": {"l": {"value": level // 2}, "r": {"value": level}}}
        nodes = {"sinks": [node("speaker", "Speaker"), node("ear", "Earpiece"),
                           node("eq", "Equalizer", **{"plinius.hidden": "true"}),
                           node(agent.ROLE_SINK + "alarm", "Alarm", 32768)],
                 "sources": [node("mic", "Microphone", 45875), node("speaker.monitor", "M"),
                             node("m2", "M2", **{"device.class": "monitor"}),
                             node("plinius-microphone-ask", "Microphone")]}
        defaults = {"get-default-sink": "speaker\n", "get-default-source": "mic\n"}
        with mock.patch.object(agent, "_pactl", nodes.get), \
                mock.patch.object(agent, "run", lambda *a, **k: defaults[a[1]]), \
                mock.patch.object(agent, "run_checked") as pactl:
            out, mic, level, alarm = self.get(("@sound", "output"), ("@sound", "input"),
                                              ("@sound", "input-volume"), ("@sound", "role-alarm"))
            self.assertEqual(out["range"][1], ["speaker", "ear"])
            self.assertEqual(out["labels"]["ear"], "Earpiece")
            self.assertEqual(mic["range"][1], ["mic"])
            self.assertEqual((level["value"], alarm["value"]), (0.7, 0.5))
            self.set("@sound", "output", "ear")
            self.set("@sound", "input", "mic")
            self.set("@sound", "input-volume", 0.25)
            self.set("@sound", "role-alarm", 7)
            self.assertEqual([c.args[1:] for c in pactl.call_args_list], [
                ("set-default-sink", "ear"), ("set-default-source", "mic"),
                ("set-source-volume", "@DEFAULT_SOURCE@", "25%"),
                ("set-sink-volume", agent.ROLE_SINK + "alarm", "100%")])
            defaults["get-default-sink"] = "gone\n"
            self.assertEqual(self.get(("@sound", "output")), [None])
        self.assertEqual(agent._pactl("sinks"), [])         # the stand-in knows no JSON
        with mock.patch.object(agent, "run", return_value="{"):
            self.assertEqual(agent._pactl("sinks"), [])
        self.assertIsNone(agent._node_volume({}))

    def test_nfc(self):
        self.assertTrue(self.get(("@nfc", "enabled"))[0]["value"])
        self.set("@nfc", "enabled", False)
        self.assertEqual(self.phone.sent[-1][3:], ("SetEnabled", False))

    def test_system(self):
        self.phone.props[("/org/freedesktop/timedate1", "org.freedesktop.timedate1")] = {
            "Timezone": "Europe/Berlin"}
        self.phone.props[("/org/freedesktop/locale1", "org.freedesktop.locale1")] = {
            "Locale": ["LANG=en_US.UTF-8", "LC_TIME=en_GB.UTF-8", "LC_PAPER=x"]}
        with mock.patch.object(agent, "_read_text", lambda p: "MemTotal: 12000000 kB\n"
                               if p == "/proc/meminfo" else ""):
            zone, lang, formats, memory, storage, model = self.get(*[
                ("@system", k) for k in ("timezone", "language", "formats", "memory",
                                         "storage", "model")])
        self.assertEqual((zone["value"], lang["value"], formats["value"], memory["value"]),
                         ("Europe/Berlin", "en_US.UTF-8", "en_GB.UTF-8", "12.3 GB"))
        self.assertRegex(storage["value"], r"^[\d.]+ GB / [\d.]+ GB$")
        self.assertIsNone(model)                    # nothing to go by: no row

    def test_panels(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        apps = os.path.join(root.name, "usr/share/applications")
        os.makedirs(apps)
        with open(os.path.join(apps, "gnome-brand-new-panel.desktop"), "w") as f:
            f.write("[Desktop Entry]\nName=Brand New\nIcon=new-symbolic\n")
        with mock.patch.dict(os.environ, {"PHONEBRIDGE_SYSROOT": root.name}):
            wifi, new, gone, every = self.get(*[
                ("@panels", p) for p in ("wifi", "brand-new", "printers", "*")])
            self.assertTrue(wifi["value"])
            self.assertEqual((new["title"], new["icon"]), ("Brand New", "new-symbolic"))
            self.assertIsNone(gone)
            self.assertIn({"id": "brand-new", "title": "Brand New", "icon": "new-symbolic"},
                          every["value"])
            agent.cmd_settings_open(self.phone, {"panel": "brand-new"})
            self.assertEqual(self.phone.sent[-1][3:], (
                "ActivateAction", "launch-panel", [("brand-new", [])], {}))
            for bad in ("printers", "*", None):
                with self.assertRaises(RuntimeError):
                    agent.cmd_settings_open(self.phone, {"panel": bad})
        with mock.patch.object(agent.subprocess, "run", side_effect=FileNotFoundError):
            self.assertEqual(agent._panels(self.phone), {})     # no Settings app

    def test_which_pocketarch_phone(self):
        for package, name in (("ctwo-device-0.1-37", "Motorola Edge 50 Ultra"),
                              ("vienna-device-0.1-5", "Motorola Edge 50 Neo"),
                              ("plinius-device-0.5-134", "Volla Phone Plinius")):
            with tempfile.TemporaryDirectory() as root:
                os.makedirs(os.path.join(root, "var/lib/pacman/local", package))
                os.makedirs(os.path.join(root, "usr/share/plinius"))
                open(os.path.join(root, "usr/share/plinius/device.conf"), "w").close()
                with mock.patch.dict(os.environ, {"PHONEBRIDGE_SYSROOT": root}):
                    self.assertEqual(agent.phone_kind(), ("plinius", name))


class Layout(unittest.TestCase):
    def test_every_panel_of_the_phones_is_there(self):
        """The panels PocketArch's Settings list (29 December 2026)."""
        phone = set("""accounts connected-devices health lock security applications android ai
            assistant background bluetooth desktop-vnc display keyboard mouse nfc network wifi
            notifications online-accounts power printers privacy search sharing sound speech
            feedback steps streaming system universal-access updates usb users wacom wellbeing
            wwan""".split())
        self.assertEqual(phone - panels_opened(PLINIUS) - HUBS, set())
        gnome = set("""wifi network wwan bluetooth display sound power multitasking background
            applications notifications search online-accounts sharing wellbeing mouse keyboard
            printers universal-access privacy system""".split())
        self.assertEqual(gnome - panels_opened(GNOME), set())

    def test_keys_ask_for_what_a_flag_must_be_among(self):
        self.assertIn(["@usb", "AvailableFunctions"], keys_of(PLINIUS))


@unittest.skipUnless(HAVE_DISPLAY and Gtk.init_check(), "no display")
class Page(unittest.TestCase):
    def setUp(self):
        from phonebridge.phone_settings import PhoneSettingsPage
        self.asked, self.toasts = [], []
        self.dev = types.SimpleNamespace(
            id="t", name="Phone", online=True, status={}, info={},
            hello={"phone": {"kind": "plinius", "model": "Volla Phone Plinius"}},
            request=lambda cmd, args, cb=None: self.asked.append((cmd, args, cb)))
        app = mock.Mock(toast=self.toasts.append, ringing=set())
        self.page = PhoneSettingsPage(app)
        with mock.patch.object(self.page, "get_mapped", return_value=False):
            self.page.set_device(self.dev)

    def answer(self, cmd, result, error=None):
        cb = next(cb for c, _a, cb in reversed(self.asked) if c == cmd)
        cb(result, error)

    def setting(self, value, writable=True, **more):
        return dict({"value": value, "writable": writable, "range": ["type", []]}, **more)

    def load(self, **values):
        self.page.load(force=True)
        self.answer("gsettings.get", {})
        self.answer("settings.get", {k.replace("__", " ").replace("_", "@", 1): v
                                     for k, v in values.items()})

    def shown(self):
        return [r.panel["id"] for r in self.page.panel_rows() if r.get_visible()]

    def rows(self, pid):
        self.page.panel_list.select_row(next(r for r in self.page.panel_rows()
                                             if r.panel["id"] == pid))
        return {r.id: r for r in self.page.rows}

    def test_panels_stay_until_all_is_known(self):
        self.page.load(force=True)
        by_cmd = {c: a["keys"] for c, a, _cb in self.asked if "keys" in (a or {})}
        self.assertTrue(all(k[0][0] != "@" for k in by_cmd["gsettings.get"]))
        self.assertTrue(all(k[0][0] == "@" for k in by_cmd["settings.get"]))
        self.answer("gsettings.get", {})
        self.assertIn("p-wifi", self.shown())
        self.answer("settings.get", {"@panels wifi": self.setting(True)})
        self.assertIn("p-wifi", self.shown())
        self.assertNotIn("p-android", self.shown())
        self.assertNotIn("p-more", self.shown())

    def test_one_message_if_the_phone_does_not_answer(self):
        self.page.load(force=True)
        self.answer("gsettings.get", None, "gone")
        self.answer("settings.get", None, "gone")
        self.assertEqual(len(self.toasts), 1)
        n = len(self.asked)
        self.page.load()                            # asked again the next time
        self.assertGreater(len(self.asked), n)

    def test_locked_and_information_rows(self):
        self.load(_wifi__enabled=self.setting(True, False), _wifi__network=self.setting("Home"),
                  _sim1__status=self.setting("roaming", False))
        rows = self.rows("p-wifi")
        switch = rows["@wifi enabled"]
        self.assertTrue(switch.widget.get_active())
        self.assertFalse(switch.widget.get_sensitive())
        self.assertIn("on the phone", switch.widget.get_tooltip_text())
        self.assertIn("on the phone", switch.widget.get_subtitle())
        self.assertEqual(rows["@wifi network"].label.get_label(), "Home")
        self.assertFalse(rows["@wifi signal"].widget.get_visible())
        self.assertFalse(rows["@wifi network"].label.get_wrap())        # "57 %" in one line
        self.assertEqual(self.rows("p-mobile")["@sim1 status"].label.get_label(), "Roaming")
        # away and back: a locked row stays locked
        self.dev.online = False
        self.page.device_changed()
        self.dev.online = True
        with mock.patch.object(self.page, "get_mapped", return_value=False):
            self.page.device_changed()
        self.assertFalse(switch.widget.get_sensitive())
        self.assertTrue(rows["@wifi network"].widget.get_sensitive())

    def test_wifi_off_asks_first(self):
        self.load(_wifi__enabled=self.setting(True))
        switch = self.rows("p-wifi")["@wifi enabled"]
        with mock.patch("phonebridge.phone_settings.confirm_wifi_off") as ask:
            switch.widget.set_active(False)
            self.assertNotEqual(self.asked[-1][0], "settings.set")
            _parent, go, cancel = ask.call_args.args
        cancel()
        self.assertTrue(switch.widget.get_active())
        with mock.patch("phonebridge.phone_settings.confirm_wifi_off") as ask:
            switch.widget.set_active(False)
            ask.call_args.args[1]()
        self.assertEqual(self.asked[-1][:2], ("settings.set", {
            "schema": "@wifi", "key": "enabled", "value": False}))
        self.answer("settings.set", None, "no")
        self.assertTrue(switch.widget.get_active())
        self.assertEqual(len(self.toasts), 1)

    def test_usb_functions_share_one_list(self):
        self.load(_usb__Functions=self.setting(["mtp"]),
                  _usb__AvailableFunctions=self.setting(["mtp", "ncm"], False))
        self.rows("p-devices")
        flags = {r.extra: r for r in self.page.rows if r.id == "@usb Functions"}
        self.assertTrue(flags["mtp"].widget.get_active())
        self.assertTrue(flags["ncm"].widget.get_visible())
        self.assertFalse(flags["webcam"].widget.get_visible())      # this phone has none
        flags["ncm"].widget.set_active(True)
        self.assertEqual(self.asked[-1][1]["value"], ["mtp", "ncm"])
        self.answer("settings.set", self.setting(["ncm"]))
        self.assertFalse(flags["mtp"].widget.get_active())

    def test_sound_devices_have_the_phones_names(self):
        self.load(_sound__output={"value": "b", "writable": True, "range": ["enum", ["a", "b"]],
                                  "labels": {"a": "Speaker", "b": "Earpiece"}})
        row = self.rows("p-sound")["@sound output"]
        self.assertEqual(row.widget.get_selected_item().get_string(), "Earpiece")

    def test_open_on_the_phone(self):
        self.load(_panels__wifi=self.setting(True))
        self.rows("p-wifi")["@panels wifi"].widget.activate()
        self.assertEqual(self.asked[-1][:2], ("settings.open", {"panel": "wifi"}))
        self.answer("settings.open", True)
        self.assertIn("Phone", self.toasts[-1])
        self.answer("settings.open", None, "locked away")
        self.assertIn("locked away", self.toasts[-1])
        self.dev.online = False
        n = len(self.asked)
        self.page.open_on_phone("wifi")
        self.assertEqual(len(self.asked), n)

    def test_a_panel_nobody_knows_yet(self):
        every = [{"id": i, "title": t, "icon": ""} for i, t in (
            ("wifi", "Wi-Fi"), ("accounts", "Accounts"), ("brand-new", "Bells & Whistles"))]
        self.page.load(force=True)
        self.answer("gsettings.get", {})
        self.answer("settings.get", {"@panels *": self.setting(every)})
        self.assertIn("p-more", self.shown())
        self.rows("p-more")
        rows = self.page.more_group.rows_
        self.assertEqual([r.get_title() for r in rows], ["Bells &amp; Whistles"])
        rows[0].activate()
        self.assertEqual(self.asked[-1][:2], ("settings.open", {"panel": "brand-new"}))
        self.page._show_more()                      # built anew, not twice
        self.assertEqual(len(self.page.more_group.rows_), 1)

    def test_bluetooth_devices(self):
        self.load(_bluetooth__enabled=self.setting(True))
        self.rows("p-bluetooth")
        watch = {"path": "/d/b", "name": "Watch", "connected": True, "battery": 80}
        car = {"path": "/d/a", "name": "Car", "connected": False, "battery": None}
        self.answer("bluetooth.devices", [watch, car])
        first, second = self.page.bt_group.rows_
        self.assertIn("80 %", first.get_subtitle())
        self.assertEqual(second.get_subtitle(), "Not connected")
        second.set_active(True)
        self.assertEqual(self.asked[-1][:2], ("bluetooth.connect", {"path": "/d/a", "on": True}))
        self.assertFalse(second.get_sensitive())
        self.answer("bluetooth.connect", [dict(car, connected=True), watch])
        self.assertEqual(self.page.bt_group.rows_[0].get_subtitle(), "Connected")
        self.page.bt_group.rows_[0].set_active(False)
        self.answer("bluetooth.connect", None, "busy")
        self.assertEqual(self.asked[-1][0], "bluetooth.devices")    # as it really is
        self.answer("bluetooth.devices", [])
        self.assertFalse(self.page.bt_group.get_visible())

    def test_quick_wifi_switch_only_where_it_may(self):
        self.dev.status = {"wifi": {"enabled": True, "ssid": "Home", "signal": 5, "fixed": True}}
        self.page.quick.update()
        self.assertFalse(self.page.quick.wifi_switch.get_sensitive())
        self.dev.status["wifi"]["fixed"] = False
        self.page.quick.update()
        self.assertTrue(self.page.quick.wifi_switch.get_sensitive())
        self.assertEqual(self.page.quick.wifi_switch.get_subtitle(), "")


if __name__ == "__main__":
    unittest.main()
