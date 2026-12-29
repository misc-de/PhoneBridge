# SPDX-FileCopyrightText: Copyright (c) 2026 misc-de
# SPDX-License-Identifier: MIT
"""The pages at work against the agent running here and a stand-in
evolution-data-server: contacts and appointments added, changed and
deleted through their editors, the devices dialog, the call bar, the panel
menu, VoiceBox's messages. Dialogs are answered by the test; the window is
never shown and nothing is played."""

import datetime as dt
import json
import os
import sqlite3
import time
import unittest
from unittest import mock

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk  # noqa: E402

from phonebridge import config, connection, i18n  # noqa: E402

from .support import ANNA, Home, run_loop_until  # noqa: E402


def _list_rows(listbox):
    """The rows of a Gtk.ListBox, in order."""
    n = 0
    while (row := listbox.get_row_at_index(n)) is not None:
        yield row
        n += 1


def _descendants(widget):
    """Every widget below one, depth first."""
    stack = [widget]
    while stack:
        w = stack.pop()
        yield w
        child = w.get_first_child()
        while child is not None:
            stack.append(child)
            child = child.get_next_sibling()

HAVE_DISPLAY = bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


class Answer:
    """Answers the next alert dialogs: each entry is a response id, or a
    function(dialog) returning one (to fill in the dialog's fields first)."""

    def __init__(self):
        self.queue = []
        self.seen = []

    def present(self, dialog, parent=None):
        self.seen.append(dialog.get_heading())
        answer = self.queue.pop(0) if self.queue else "cancel"
        if callable(answer):
            answer = answer(dialog)
        GLib.idle_add(lambda: dialog.emit("response", answer) and False)


def entry_rows(widget):
    out, stack = [], [widget]
    while stack:
        w = stack.pop(0)
        if isinstance(w, Adw.EntryRow):
            out.append(w)
        c = w.get_first_child()
        while c is not None:
            stack.append(c)
            c = c.get_next_sibling()
    return out


@unittest.skipUnless(HAVE_DISPLAY and Gtk.init_check(), "no display")
class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from phonebridge.app import PhoneBridgeApp
        from .fake_eds import FakeEDS
        cls.eds = FakeEDS()
        cls.addClassCleanup(cls.eds.close)       # also when setting up fails
        cls.home = Home()
        cls.addClassCleanup(cls.home.cleanup)
        cls.home.store.add(ANNA, "Hello", member_alias="Anna")
        cls.vb = os.path.join(cls.home.dir, "voicebox")
        os.makedirs(os.path.join(cls.vb, "messages"))
        with open(os.path.join(cls.vb, "messages", "20261007-080000.json"), "w") as f:
            json.dump({"number": ANNA, "name": "Anna", "time": time.time() - 60,
                       "duration": 7.0, "new": True, "box": "global", "missed": False}, f)
        with open(os.path.join(cls.vb, "messages", "20261007-080000.wav"), "wb") as f:
            f.write(b"RIFF....WAVEfake")
        # Dora (made up in a test) called and wrote; an appointment names her
        calls_db = os.path.join(cls.home.dir, "records.db")
        db = sqlite3.connect(calls_db)
        db.execute("CREATE TABLE calls (id INTEGER PRIMARY KEY, target TEXT, inbound INTEGER,"
                   " start BLOB, answered BLOB, end BLOB, protocol TEXT)")
        db.execute("INSERT INTO calls VALUES (1, '+4915550000004', 1, '2026-10-06T06:00:00Z',"
                   " '2026-10-06T06:00:05Z', '2026-10-06T06:02:05Z', 'tel')")
        db.commit()
        db.close()
        cls.home.store.add("+4915550000004", "See you on Friday", member_alias="Dora")
        cls.answer = Answer()
        cls.patches = [
            mock.patch.dict(os.environ, dict(cls.home.env(), PHONEBRIDGE_VOICEBOX=cls.vb,
                                             PHONEBRIDGE_SIP_KEYFILE=os.path.join(
                                                 cls.home.dir, "calls", "sip-account.cfg"),
                                             PHONEBRIDGE_CALLS_DB=calls_db,
                                             XDG_CACHE_HOME=os.path.join(cls.home.dir, "c"))),
            mock.patch.object(config, "CONFIG_DIR", cls.home.config),
            mock.patch.object(config, "AUTOSTART", os.path.join(cls.home.dir, "auto.desktop")),
            mock.patch.object(Adw.AlertDialog, "present",
                              lambda dialog, parent=None: cls.answer.present(dialog, parent)),
        ]
        for p in cls.patches:
            p.start()
        config.save(dict(config.DEFAULTS, language="en", devices=[
            {"id": "test", "name": "Testphone", "host": "phone", "user": "me"}]))
        cls.notified = []
        cls.app = PhoneBridgeApp()
        # test_app's app is still on the bus under the real id
        cls.app.set_application_id("io.github.miscde.PhoneBridge.TestPages")
        cls.app.send_notification = lambda nid, n: cls.notified.append(nid)
        cls.app.withdraw_notification = lambda nid: None
        cls.app.register(None)
        cls.dev = cls.app.devices["test"]
        assert run_loop_until(lambda: cls.dev.online and "test" in cls.app.voicebox, 20)
        from phonebridge.window import MainWindow
        cls.app.window = cls.win = MainWindow(cls.app)
        # showing the window is presenting it - not in a test
        cls.app.show_window = lambda page=None: (page and cls.win.show_page(page)) or cls.win

    @classmethod
    def tearDownClass(cls):
        cls.win.destroy()
        cls.app.do_shutdown()
        for p in cls.patches:
            p.stop()
        i18n.setup("en")

    def wait(self, predicate, timeout=15):
        self.assertTrue(run_loop_until(predicate, timeout))

    # -- contacts --------------------------------------------------------------------
    def test_contacts_add_change_delete(self):
        page = self.win.contacts
        page.load(force=True)
        self.wait(lambda: page.sources)
        editor_holder = {}
        orig = Adw.Dialog.present

        def capture(dialog, parent=None):
            editor_holder["d"] = dialog
        with mock.patch.object(Adw.Dialog, "present", capture):
            page.edit(None, number="0155 50000003")
        editor = editor_holder["d"]
        self.assertFalse(editor.save.get_sensitive())        # a name is needed
        editor.given.set_text("Carla")
        editor.family.set_text("Newman")
        editor.birthday.set_text("1.5.1985")
        self.assertTrue(editor.save.get_sensitive())
        editor.birthday.set_text("nonsense")
        self.assertFalse(editor.save.get_sensitive())
        editor.birthday.set_text("01.05.1985")
        editor.emails.add("carla@example.org", None)
        editor._save()
        self.wait(lambda: any("Carla" in v for v in self.eds.contacts.values()))
        self.wait(lambda: any(c["name"] == "Carla Newman" for c in page.contacts))
        carla = next(c for c in page.contacts if c["name"] == "Carla Newman")
        self.assertEqual(carla["birthday"], "1985-05-01")
        self.assertEqual(carla["phones"][0]["value"], "0155 50000003")
        self.assertIs(page.find_number("+4915550000003"), carla)
        self.assertTrue(page.list.get_row_at_index(0).matches("carla"))
        self.assertTrue(page.list.get_row_at_index(0).matches("50000003"))

        page._show(carla)
        self.assertTrue(page.edit_button.get_sensitive())
        with mock.patch.object(Adw.Dialog, "present", capture):
            page.edit(carla)
        editor = editor_holder["d"]
        editor.org.set_text("Work")
        editor._drop_photo()
        editor._save()
        self.wait(lambda: any(c.get("org") == "Work" for c in page.contacts))

        self.answer.queue.append("delete")
        page.delete(next(c for c in page.contacts if c["org"] == "Work"))
        self.wait(lambda: not self.eds.contacts)
        self.wait(lambda: not page.contacts)
        Adw.Dialog.present = orig

    # -- appointments -------------------------------------------------------------------
    def test_contact_from_a_picture(self):
        """A click on a person's picture: their contact - or a new one."""
        from phonebridge.messages import person_avatar
        from phonebridge.widgets import _contact_tip
        page = self.win.contacts
        page.load(force=True)
        self.wait(lambda: page.sources)
        dialogs = []
        with mock.patch.object(Adw.Dialog, "present", lambda d, parent=None: dialogs.append(d)):
            page.edit(None, number="0155 50000004")
            dialogs[0].given.set_text("Dora")
            dialogs[0]._save()
            self.wait(lambda: any(c["name"] == "Dora" for c in page.contacts))
            page._show(None)
            self.win.show_page("overview")

            self.app.open_contact("+4915550000004")
            self.assertEqual(self.win.current_page(), "contacts")
            self.assertEqual(page.current["name"], "Dora")
            self.assertEqual(page.list.get_selected_row().contact["name"], "Dora")

            self.app.open_contact("+4915550000077")       # nobody: a new contact
            self.assertEqual(len(dialogs), 2)
            self.assertEqual(dialogs[1].phones.values()[0][0], "+4915550000077")

            # the contacts not there yet: opened once they are
            page._have = None
            self.app.open_contact("+4915550000004")
            self.assertEqual(page._pending_number, "+4915550000004")
            page._show(None)
            page.load(force=True)
            self.wait(lambda: page.current and page.current["name"] == "Dora")
            self.assertEqual(len(dialogs), 2)

        # beside her: her call, her message, the appointment naming her
        import datetime as dt
        start = dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=2)
        f = lambda t: t.strftime("%Y%m%dT%H%M%SZ")  # noqa: E731
        self.eds.events["dora-1"] = (
            "BEGIN:VEVENT\r\nUID:dora-1\r\nSUMMARY:Coffee with Dora\r\nDTSTART:%s\r\n"
            "DTEND:%s\r\nEND:VEVENT\r\n" % (f(start), f(start + dt.timedelta(hours=1))))
        self.addCleanup(self.eds.events.pop, "dora-1", None)
        self.app.refresh_threads(self.dev)
        self.wait(lambda: any(t["thread"] == "+4915550000004"
                              for t in self.app.threads.get("test", [])))
        page._show(next(c for c in page.contacts if c["name"] == "Dora"))
        self.wait(lambda: page.activity_clamp.get_visible())
        # the scrolling inside the breakpoint bin - outside, it never scrolled
        self.assertIsInstance(page.detail.get_child(), Adw.BreakpointBin)
        self.assertIsInstance(page.detail.get_child().get_child(), Gtk.ScrolledWindow)
        rows = []
        child = page.activity.get_first_child()
        while child is not None:
            rows += [r.get_title() for r in _rows(child)]
            child = child.get_next_sibling()
        self.assertIn("Last contact", rows)
        self.assertIn("See you on Friday", rows)
        self.assertIn("Coffee with Dora", rows)
        self.assertEqual(len([r for r in rows if r.startswith(("Today", "Yesterday", "2026"))]),
                         1)                                  # the call
        launched = []
        with mock.patch.object(Gtk.UriLauncher, "launch",
                               lambda launcher, *a: launched.append(launcher.get_uri())):
            page.write_email(" dora+test@example.org ")
        self.assertEqual(launched, ["mailto:dora%2Btest@example.org"])

        # pictures that open a contact; a group's does not
        thread = {"thread": "+4915550000004", "title": "Dora"}
        avatar = person_avatar(self.app, self.dev, thread, 40)
        self.assertTrue(avatar.get_has_tooltip())
        group = person_avatar(self.app, self.dev, {"thread": "+491,+492", "title": "G"}, 40)
        self.assertFalse(group.get_has_tooltip())

        class Tip:
            def set_text(self, t):
                self.text = t
        t = Tip()
        self.assertTrue(_contact_tip(self.app, "+4915550000004", t))
        self.assertEqual(t.text, "Open contact")
        _contact_tip(self.app, "+4915550000099", t)
        self.assertEqual(t.text, "Add to contacts")
        self.assertFalse(_contact_tip(self.app, None, t))

        self.answer.queue.append("delete")
        page.delete(next(c for c in page.contacts if c["name"] == "Dora"))
        self.wait(lambda: not any(c["name"] == "Dora" for c in page.contacts))

    def test_appointments_add_and_delete(self):
        page = self.win.calendar
        page.load(force=True)
        self.wait(lambda: page.sources)
        holder = {}
        with mock.patch.object(Adw.Dialog, "present",
                               lambda d, parent=None: holder.update(d=d)):
            page.edit(None)
        editor = holder["d"]
        self.assertFalse(editor.save.get_sensitive())        # a title is needed
        editor.summary.set_text("Dentist")
        tomorrow = dt.date.today() + dt.timedelta(days=1)
        editor.start_date.set_date(tomorrow)
        editor.start_time.set_time(10, 0)
        editor._on_start()
        self.assertEqual(editor.end_date.get_date(), tomorrow)  # the end follows
        editor.end_time.set_time(9, 0)
        editor._check()
        self.assertFalse(editor.save.get_sensitive())        # ends before it starts
        editor.end_time.set_time(11, 0)
        editor._check()
        editor.location.set_text("Practice")
        editor._save()
        self.wait(lambda: any("Dentist" in v for v in self.eds.events.values()))
        self.wait(lambda: any(e["summary"] == "Dentist" for e in page.events))
        page.select(tomorrow)
        page._fill()
        self.assertEqual(page.agenda_stack.get_visible_child_name(), "agenda")
        ev = next(e for e in page.events if e["summary"] == "Dentist")
        self.assertEqual(ev["location"], "Practice")
        self.assertEqual(time.localtime(ev["start"]).tm_hour, 10)

        self.answer.queue.append("delete")
        page.show_event(ev)                                   # details: delete ...
        self.answer.queue.append("all")                       # ... confirmed
        self.wait(lambda: not self.eds.events)

    def test_calendar_toggle(self):
        page = self.win.calendar
        page.load(force=True)
        self.wait(lambda: page.cal_list.get_row_at_index(0))
        row = page.cal_list.get_row_at_index(0)
        row.set_active(False)
        self.assertIn("cal-personal", self.app.cfg["hidden_calendars"])
        row.set_active(True)
        self.assertNotIn("cal-personal", self.app.cfg["hidden_calendars"])

    # -- devices ------------------------------------------------------------------------
    def test_devices_dialog(self):
        from phonebridge.devices import DevicesDialog
        dialog = DevicesDialog(self.app)
        self.assertEqual(len(dialog.rows), 1)

        def fill(d):
            name, host, user, port = entry_rows(d.get_extra_child())
            name.set_text("Second one")
            host.set_text("phone")
            port.set_text("2222")
            return "save"
        self.answer.queue.append(fill)
        dialog.edit(None)
        self.wait(lambda: len(self.app.cfg["devices"]) == 2)
        added = self.app.cfg["devices"][1]
        self.assertEqual((added["id"], added["port"], added["user"]), ("second-one", 2222, "furios"))
        self.answer.queue.append("remove")
        dialog.remove(added)
        self.wait(lambda: len(self.app.cfg["devices"]) == 1)
        self.assertEqual(len(dialog.rows), 1)
        dialog.close()

    # -- calls, the panel menu, VoiceBox ----------------------------------------------
    def test_call_bar(self):
        bar = self.win.callbar
        call = {"path": "/c1", "state": "incoming", "number": ANNA, "name": "Anna",
                "avatar": None}
        self.app._on_calls(self.dev, [call])
        self.assertTrue(bar.get_reveal_child())
        self.assertTrue(bar.answer.get_visible())
        self.assertEqual(bar.who.get_label(), "Anna")
        self.assertIn("call-%s-/c1" % self.dev.id, self.notified)
        labels = [i.get("label") for i in self.app.menu_items()]
        self.assertIn("Answer", labels)
        self.app._on_calls(self.dev, [dict(call, state="active")])
        self.assertFalse(bar.answer.get_visible())
        self.assertIsNotNone(self.app.calls["test"][0].get("since"))
        self.app._on_calls(self.dev, [])
        self.assertFalse(bar.get_reveal_child())

    def test_tray_items(self):
        sent = []
        with mock.patch.object(self.dev, "request",
                               lambda cmd, args=None, cb=None: sent.append(cmd)):
            for item in ("show", "messages", "phone", "compose", "ring"):
                self.app.on_tray_item(item)
        self.assertIn("ring", sent)
        self.assertEqual(self.win.current_page(), "messages")
        self.answer.queue.clear()

    def test_calls_in_day_sections(self):
        page = self.win.phone
        now = time.time()
        old_calls = page.calls
        call = dict(number="+4915550000009", name="", inbound=True, answered=True,
                    duration=5)
        page.calls = [dict(call, start=now), dict(call, start=now - 1),
                      dict(call, start=now - 400 * 86400)]
        try:
            page._refill()
            headings = []
            child = page.column.get_first_child()
            while child is not None:
                if isinstance(child, Gtk.Label):
                    headings.append(child.get_label())
                child = child.get_next_sibling()
            # today's calls at the top (or yesterday's, a second after midnight)
            self.assertIn(headings[0], ("Today", "Yesterday"))
            self.assertEqual(headings[-1], "Older")
            self.assertEqual(len(headings), len(set(headings)))     # each once
            starts = [r.call["start"] for r in page.rows()]
            self.assertEqual(starts, sorted(starts, reverse=True))
        finally:
            page.calls = old_calls
            page._refill()

    def test_conversations_in_day_sections(self):
        page = self.win.messages
        rows = []
        i = 0
        while (row := page.list.get_row_at_index(i)) is not None:
            rows.append(row)
            i += 1
        self.assertTrue(rows)
        times = [(r.thread.get("last") or {}).get("time") or 0 for r in rows]
        self.assertEqual(times, sorted(times, reverse=True))
        self.assertIsNotNone(rows[0].get_header())
        for before, row in zip(rows, rows[1:]):
            self.assertEqual(row.get_header() is not None,
                             row.day_group != before.day_group)

    def test_voicebox_in_the_calls(self):
        page = self.win.phone
        page.calls = []
        page._refill()
        row = page.rows()[0]
        self.assertEqual(row.call["voicebox"]["id"], "20261007-080000")
        self.assertTrue(row.call["voicebox"]["new"])
        self.assertEqual(self.app.new_voicemails(), 1)
        played = []
        fake = mock.Mock()
        fake.get_ended.return_value = False
        with mock.patch.object(Gtk.MediaFile, "new_for_filename",
                               lambda path: played.append(path) or fake):
            page.toggle_play("20261007-080000")
            self.wait(lambda: played)
        self.assertTrue(played[0].endswith("test-20261007-080000.wav"))
        self.wait(lambda: self.app.new_voicemails() == 0)    # heard
        page.toggle_play("20261007-080000")                   # stop
        self.assertIsNone(page.playing)
        self.answer.queue.append("delete")
        page.delete_voicemail({"id": "20261007-080000"}, "Anna")
        self.wait(lambda: not self.app.voicemails("test"))
        self.assertFalse(os.path.exists(os.path.join(self.vb, "messages",
                                                     "20261007-080000.json")))


    def test_sip_account(self):
        page = self.win.settings
        page.panel_list.select_row(self.panel_rows()["apps"])     # where the accounts are
        holder = {}
        with mock.patch.object(Adw.Dialog, "present", lambda d, parent=None: holder.update(d=d)):
            page.edit_sip(None)
        editor = holder["d"]
        self.assertFalse(editor.save.get_sensitive())        # server, user, password needed
        editor.host.set_text("voip.example.net")
        editor.user.set_text("me")
        editor.password.set_text("geheim")
        editor.name.set_text("Private")
        editor.protocol.set_selected(2)                       # TLS
        self.assertTrue(editor.save.get_sensitive())
        self.answer.queue.append("ok")
        with mock.patch.object(self.dev, "request", lambda c, a, cb: cb(None, "denied")):
            editor._save()                                    # refused: the editor stays
        self.assertEqual(self.answer.seen[-1], "Not saved")
        self.assertTrue(editor.save.get_sensitive())
        editor._save()
        self.wait(lambda: page.sip_group.rows_)
        row = page.sip_group.rows_[0]
        self.assertEqual(row.get_title(), "Private")
        self.assertIn("TLS", row.get_subtitle())
        self.wait(lambda: any(line["id"] == "sip:me@voip.example.net"
                              for line in self.app.lines.get("test", [])))
        self.answer.queue.append("remove")
        page.delete_sip({"id": "me@voip.example.net", "display_name": "Private",
                         "user": "me", "host": "voip.example.net"})
        self.wait(lambda: not page.sip_group.rows_)
        page.load(force=True)                                   # the accounts with the rest
        with mock.patch.object(type(self.dev), "online", False, create=True):
            page.load_sip()                                     # not while the phone is away

    # -- the phone's settings follow the phone; PhoneBridge's own in a dialog ----------
    def panel_rows(self):
        return {row.panel["id"]: row for row in self.win.settings.panel_rows()}

    def test_settings_follow_the_phone(self):
        page = self.win.settings
        rows = self.panel_rows()
        self.assertFalse({"pc", "webcam", "backup"} & set(rows))   # in the dialog now
        # the test's "phone" is this PC with nothing to go by: another Phosh phone,
        # with GNOME Settings' panels and Phosh Mobile Settings' below
        self.assertIn("display", rows)
        self.assertIn("m-lockscreen", rows)
        self.assertNotIn("p-ai", rows)
        self.assertEqual(page.side_title.get_subtitle(), "Phosh phone")
        hello = self.dev.hello
        self.addCleanup(lambda: (setattr(self.dev, "hello", hello), page.device_changed()))
        self.dev.hello = dict(hello, phone={"kind": "plinius", "model": "Volla Phone Plinius"})
        page.device_changed()
        rows = self.panel_rows()
        self.assertIn("p-ai", rows)
        self.assertNotIn("display", rows)
        self.assertEqual(page.side_title.get_subtitle(), "Volla Phone Plinius")
        # the sections are named as on the phone
        page.panel_list.invalidate_headers()
        headers = [row.get_header().get_label() for row in rows.values()
                   if isinstance(row.get_header(), Gtk.Label)]
        self.assertEqual(headers, ["Connections", "Phone", "Apps", "Security", "System",
                                   "Mobile Settings"])
        page.panel_list.select_row(rows["p-ai"])
        self.assertEqual(page.nav.get_visible_page().get_title(), "AI")
        self.assertEqual(page.content.get_title(), "AI")
        # a row with an arrow opens its subpage
        button = next(i for g in page.built["p-ai"][1] for i in g.items
                    if getattr(i, "nav_page", None))
        button.widget.activate()
        self.assertEqual(page.nav.get_visible_page().get_title(), "Assistant Button")
        # the FLX1 has GNOME's list: back to the first panel
        self.dev.hello = dict(hello, phone={"kind": "flx1", "model": "FuriLabs FLX1s"})
        page.device_changed()
        rows = self.panel_rows()
        self.assertNotIn("p-ai", rows)
        self.assertIs(page.panel_list.get_selected_row(), rows["quick"])
        self.assertEqual(page.side_title.get_subtitle(), "FuriLabs FLX1s")
        page.panel_list.invalidate_headers()
        self.assertTrue(isinstance(rows["wifi"].get_header(), Gtk.Separator))
        self.assertIsNone(rows["network"].get_header())
        self.assertTrue(isinstance(rows["display"].get_header(), Gtk.Separator))
        self.assertIsNone(rows["power"].get_header())            # same block as Displays
        self.assertTrue(isinstance(rows["apps"].get_header(), Gtk.Separator))   # the next block
        self.assertIn(page.quick.groups[0], list(_descendants(page)))

    def test_settings_show_what_the_phone_has(self):
        page = self.win.settings
        page.values.clear()                     # the phone's answer, not one from before
        page.load(force=True)
        self.wait(lambda: "@panels *" in page.values
                  and "org.gnome.desktop.interface color-scheme" in page.values)
        rows = self.panel_rows()
        # this PC has GNOME's schemas, but no Phosh compositor or FuriOS
        self.assertTrue(rows["appearance"].get_visible())
        self.assertFalse(rows["m-compositor"].get_visible())
        page.panel_list.select_row(rows["appearance"])
        dark = next(r for r in page.rows if r.key == "color-scheme")
        self.assertTrue(dark.widget.get_visible())
        dark.widget.set_active(not dark.widget.get_active())
        self.wait(lambda: page.values[dark.id]["value"] == (
            "prefer-dark" if dark.widget.get_active() else "default"))
        # a subpage without anything the phone has goes, and so does its group
        page.panel_list.select_row(rows["privacy"])
        groups = page.built["privacy"][1]
        history = next(i for i in groups[0].items if i.widget.get_title() == "File History &amp; Trash")
        self.assertTrue(history.widget.get_visible())
        self.assertTrue(groups[1].get_visible())                 # Devices: the cameras
        for key in page.values:
            if key.startswith(("org.gnome.desktop.privacy ", "io.furios.camera ")):
                page.values[key] = None
        page._refresh(groups)
        self.assertFalse(history.widget.get_visible())
        self.assertFalse(groups[1].get_visible())
        # a panel built once is kept; one that has nothing left gives way to the first
        built = page.built["privacy"][0]
        page.panel_list.select_row(rows["appearance"])
        page.panel_list.select_row(rows["privacy"])
        self.assertIs(page.nav.get_visible_page(), built)
        page.values = {k: None for k in page.values}
        page._show_panels()
        self.assertFalse(rows["privacy"].get_visible())
        self.assertIs(page.panel_list.get_selected_row(), rows["quick"])
        # a row that needs a feature of the hardware
        req = {"requires": ("io.furios.gesture", "glove-mode-supported")}
        self.assertFalse(page._required(req))
        page.values["io.furios.gesture glove-mode-supported"] = {"value": True}
        self.assertTrue(page._required(req))
        # the search over every key sits in the header
        holder = {}
        with mock.patch.object(Adw.Dialog, "present", lambda d, parent=None: holder.update(d=d)):
            page.search_button.emit("clicked")
        self.assertIn("d", holder)

    def test_setting_a_value(self):
        from phonebridge.phone_settings import SettingRow
        page = self.win.settings
        row = SettingRow(page, "switch", "org.example.app", "flag", "Flag", None,
                         {"path": "/org/example/"})
        sent, toasts = [], []
        with mock.patch.object(self.dev, "request",
                               lambda c, a, cb=None: sent.append((a, cb))), \
                mock.patch.object(self.app, "toast", toasts.append):
            with mock.patch.object(type(self.dev), "online", False, create=True):
                page.set_value(row)                    # not while the phone is away
            self.assertEqual(sent, [])
            page.set_value(row)
            args, done = sent[0]
            self.assertEqual(args, {"schema": "org.example.app", "key": "flag",
                                    "value": False, "path": "/org/example/"})
            done(None, "denied")
            self.assertEqual(len(toasts), 1)
            done({"value": True, "range": ["type", []]}, None)
            self.assertTrue(row.widget.get_active())
            self.assertTrue(row.widget.get_visible())
            with mock.patch.object(page, "dev", None):
                done({"value": False, "range": ["type", []]}, None)   # another phone now
            self.assertTrue(row.widget.get_active())

    def test_every_key_of_the_phone(self):
        from phonebridge.phone_settings import SettingsBrowser
        browser = SettingsBrowser(self.app, self.dev)
        browser.search.set_text("co")
        browser._on_search()
        browser._on_search()                                  # the earlier one dropped
        GLib.source_remove(browser._search_source)
        self.assertFalse(browser._run_search())               # too short to ask
        self.assertFalse(browser.list.get_visible())
        browser.search.set_text("color-scheme")
        browser._run_search()
        self.wait(lambda: browser.list.get_row_at_index(0) is not None)
        row = next(r for r in _list_rows(browser.list)
                   if r.info["schema"] == "org.gnome.desktop.interface")
        bodies = []

        def change(dialog):
            bodies.append(dialog.get_body())
            dialog.get_extra_child().set_text("'prefer-light'")
            return "save"
        self.answer.queue.append(change)
        browser._on_row(browser.list, row)
        self.wait(lambda: any(r.info["text"] == "'prefer-light'"
                              for r in _list_rows(browser.list)))
        self.assertIn("Allowed: 'default'", bodies[0])
        row = next(r for r in _list_rows(browser.list)
                   if r.info["schema"] == "org.gnome.desktop.interface")
        self.answer.queue.append("reset")                    # back to the default
        browser._on_row(browser.list, row)
        self.wait(lambda: any(r.info["schema"] == "org.gnome.desktop.interface"
                              and r.info["default"] for r in _list_rows(browser.list)))
        browser._changed(None, "denied")                      # an error says so
        self.assertEqual(self.answer.seen[-1], "Not saved")
        # a range, and a key with neither summary nor description
        self.answer.queue.append(lambda d: bodies.append(d.get_body()) or "cancel")
        browser._on_row(None, mock.Mock(info=dict(row.info, range=["range", [1, 9]],
                                                  description="", summary="")))
        self.wait(lambda: len(bodies) == 2)
        self.assertIn("From 1 to 9", bodies[1])
        with mock.patch.object(self.dev, "request", lambda c, a, cb: cb(None, "gone")):
            browser._run_search()
        self.assertEqual(browser.hint.get_label(), "gone")
        answers = []
        with mock.patch.object(self.dev, "request", lambda c, a, cb: answers.append(cb)):
            browser._run_search()
            browser._run_search()
        answers[0]([], None)                                  # overtaken: ignored
        self.assertEqual(browser.hint.get_label(), "gone")
        answers[1]([], None)
        self.assertEqual(browser.hint.get_label(), "Nothing found.")
        answers[1]([dict(row.info, default=True)] * 200, None)
        self.assertEqual(browser.hint.get_label(), "Only the first 200 hits.")

    def test_notifications_per_app(self):
        page = self.win.settings
        page.panel_list.select_row(self.panel_rows()["notifications"])
        apps = [{"name": "Chats", "installed": True, "path": "/x/", "values": {
                    "enable": True, "show-banners": True, "enable-sound-alerts": True,
                    "show-in-lock-screen": False, "details-in-lock-screen": False,
                    "force-expanded": False}},
                {"name": "Gone", "installed": False, "path": "/y/", "values": {}}]
        page._got_apps(apps, None)
        self.assertEqual(len(page.apps_group.app_rows), 1)
        page.apps_group.app_rows[0].activate()
        sub = page.nav.get_visible_page()
        self.assertEqual(sub.get_title(), "Chats")
        switches = {w.get_subtitle(): w for w in _descendants(sub)
                    if isinstance(w, Adw.SwitchRow)}
        self.assertEqual(len(switches), 6)
        sent = []
        with mock.patch.object(self.dev, "request", lambda c, a, cb=None: sent.append(a)):
            switches["Show notifications on lock screen"].set_active(True)
        self.assertEqual(sent[0]["key"], "show-in-lock-screen")
        self.assertTrue(apps[0]["values"]["show-in-lock-screen"])
        page._set_app(apps[0], "show-in-lock-screen", True)   # no change, nothing sent
        self.assertEqual(len(sent), 1)
        # read again: the rows are the phone's new answer
        page._got_apps(apps[:1] + [dict(apps[0], name="Calls", path="/z/")], None)
        self.assertEqual([r.get_title() for r in page.apps_group.app_rows], ["Chats", "Calls"])
        page.load(force=True)

    def test_main_menu(self):
        actions = []
        menu = self.win._menu()
        for i in range(menu.get_n_items()):
            section = menu.get_item_link(i, "section")
            for j in range(section.get_n_items()):
                value = section.get_item_attribute_value(j, "action", None)
                actions.append(value.get_string() if value else None)
        self.assertIn("app.preferences", actions)
        for gone in ("app.notify", "app.autostart", "app.updates", "app.clipboard-sync"):
            self.assertNotIn(gone, actions)
        self.assertEqual(self.app.get_accels_for_action("app.preferences"), ["<Control>comma"])

    def test_bridge_settings(self):
        from phonebridge.prefs import PrefsDialog
        presented = []
        with mock.patch.object(PrefsDialog, "present",
                               lambda d, parent=None: presented.append(parent)):
            prefs = self.app.show_prefs("general")
            self.assertIs(self.win.show_prefs("phone"), prefs)     # one dialog, kept
        self.assertEqual(presented, [self.win, self.win])
        self.assertEqual(prefs.get_visible_page_name(), "phone")
        self.assertIsNone(self.win.prefs_page())                  # never really shown
        # the phone's page: what was on the settings page before
        for group in (prefs.call_audio, prefs.webcam, prefs.backup):
            self.assertIs(group.dev, self.dev)
        self.assertEqual(prefs.intro.get_title(), "Testphone")
        self.assertIn("Phosh phone · ", prefs.intro.get_description())
        self.win.device_changed(self.dev)
        self.app._pc_audio_changed(self.dev)
        self.assertTrue(prefs.call_audio.get_visible())

        # switches in step with the app's actions, both ways
        switch = prefs.switches.get
        notify = switch("notify")
        before = self.app.cfg["notify"]
        self.assertEqual(notify.get_active(), before)
        notify.set_active(not before)
        self.assertEqual(self.app.cfg["notify"], not before)
        self.app.activate_action("notify", None)                  # from elsewhere
        self.assertEqual(notify.get_active(), before)
        twice = switch("phone-notifications-twice")
        phone_notes = switch("phone-notifications")
        phone_notes.set_active(False)
        self.assertFalse(self.app.cfg["phone_notifications"])
        self.assertFalse(twice.get_sensitive())
        phone_notes.set_active(True)
        self.assertTrue(twice.get_sensitive())
        # refused (a sandbox without the portal): the switch goes back
        autostart = switch("autostart")
        was = autostart.get_active()
        with mock.patch.object(config, "set_autostart",
                               side_effect=GLib.Error("no portal")):
            autostart.set_active(not was)
        self.assertEqual(autostart.get_active(), was)

        # how often a phone with its display off is asked: kept, and in effect at once
        self.assertEqual(connection.PING_CHOICES[prefs.ping_dark.get_selected()],
                         config.DEFAULTS["ping_dark"])
        self.assertEqual(config.DEFAULTS["ping_dark"], connection.PING_EVERY_DARK)
        labels = prefs.ping_dark.get_model()
        self.assertEqual([labels.get_string(i) for i in range(labels.get_n_items())],
                         ["Every 20 seconds", "Every minute", "Every 2 minutes",
                          "Every 5 minutes", "Every 10 minutes"])
        self.assertEqual(connection.PING_CHOICES, (20, 60, 120, 300, 600))
        with mock.patch.object(self.dev, "set_ping_dark") as told:
            prefs.ping_dark.set_selected(4)
        told.assert_called_once_with(600)
        self.assertEqual(config.load()["ping_dark"], 600)
        prefs.ping_dark.set_selected(3)

        # apps hidden here: listed, and shown again from there
        self.assertFalse(prefs.hidden.get_visible())
        self.app.activate_action("phone-hide-app", GLib.Variant("(ssu)", ("Delta Chat", "test", 7)))
        self.assertEqual([r.get_title() for r in prefs.hidden.rows_], ["Delta Chat"])
        self.assertTrue(prefs.hidden.get_visible())
        button = prefs.hidden.rows_[0].get_first_child()
        while not isinstance(button, Gtk.Button):
            button = button.get_first_child() if not button.get_next_sibling() \
                else button.get_next_sibling()
        button.emit("clicked")
        self.assertEqual(self.app.cfg["phone_notifications_hidden"], [])
        self.assertFalse(prefs.hidden.get_visible())

        # toasts go into the dialog while it is shown, else into the window
        with mock.patch.object(self.win, "get_visible_dialog", return_value=prefs), \
                mock.patch.object(prefs, "add_toast") as into_dialog:
            self.win.toast("hello")
            self.assertEqual(self.win.prefs_page(), "phone")
        into_dialog.assert_called_once()
        # another language: asked for after the row's signal, not from inside it
        asked = []
        with mock.patch.object(self.app, "activate_action",
                               lambda name, value: asked.append((name, value.unpack()))):
            prefs.language.set_selected(2)                        # Deutsch
            self.wait(lambda: asked)
            prefs.language.set_selected(1)                        # English: as it is
            run_loop_until(lambda: False, 0.2)
        self.assertEqual(asked, [("language", "de")])

    def test_calls_at_the_pc_settings(self):
        from phonebridge.prefs import CallAudioGroup
        group = CallAudioGroup(self.app)
        group.set_device(self.dev)
        cfg = self.app.cfg
        self.addCleanup(cfg.update, {k: cfg[k] for k in (
            "call_audio_echo", "call_audio_gain", "call_audio_auto")})
        # changed here: kept, and a call's sound on the PC louder at once
        running = mock.Mock(test=False, gain=1.0)
        with mock.patch.dict(self.app.pc_audio, {"test": running}):
            group.echo.set_active(not cfg["call_audio_echo"])
            group.gain.set_value(3.5)
            group.auto.set_active(True)
            self.assertEqual(running.gain, 3.5)
        self.assertEqual(config.load()["call_audio_gain"], 3.5)
        self.assertTrue(config.load()["call_audio_auto"])
        # the test of the sound path: on, its levels shown, off
        asked = []
        with mock.patch.object(self.app, "set_pc_audio",
                               lambda dev, on, test=False: asked.append((on, test))):
            group._on_test()
            testing = mock.Mock(test=True, level_in=0.4, level_out=2.0)
            with mock.patch.dict(self.app.pc_audio, {"test": testing}):
                group._on_test()
                group.update()
                self.assertEqual(group.test_button.get_label(), "Stop")
                self.assertTrue(group._test_tick)
                self.assertTrue(group._test_levels())
                self.assertEqual(group.test_out.get_value(), 1.0)     # at most full
            self.assertFalse(group._test_levels())                    # ended: the tick too
        self.assertEqual(asked, [(True, True), (False, True)])
        self.assertEqual(group._test_tick, 0)

    def test_bridge_settings_let_go_with_the_window(self):
        from phonebridge.prefs import PrefsDialog
        prefs = PrefsDialog(self.app)
        self.assertTrue(prefs._bound)
        prefs.set_device(None)
        self.assertEqual(prefs.intro.get_title(), "No phone set up")
        prefs.release()
        self.assertEqual(prefs._bound, [])
        self.app.activate_action("notify", None)                  # nothing left to call
        self.app.activate_action("notify", None)


class Widgets(unittest.TestCase):
    def test_parse_date(self):
        from phonebridge.widgets import parse_date
        self.assertEqual(parse_date("7.10.2026"), dt.date(2026, 10, 7))
        self.assertEqual(parse_date("2026-10-07"), dt.date(2026, 10, 7))
        self.assertEqual(parse_date("07.10.26"), dt.date(2026, 10, 7))
        self.assertEqual(parse_date("24.12."), dt.date(dt.date.today().year, 12, 24))
        # without a year: this year's, 29 February too when it has one
        year = dt.date.today().year
        leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
        self.assertEqual(parse_date("29.02."), dt.date(year, 2, 29) if leap else None)
        self.assertIsNone(parse_date("morgen"))

    def test_day_title(self):
        from phonebridge.widgets import day_title
        today = dt.date(2026, 10, 7)
        self.assertEqual(day_title(today, today), "Today, 7 October")
        self.assertEqual(day_title(dt.date(2026, 10, 8), today), "Tomorrow, 8 October")
        self.assertEqual(day_title(dt.date(2026, 10, 10), today), "Saturday, 10 October")
        self.assertEqual(day_title(dt.date(2027, 1, 1), today), "Friday, 1 January 2027")

    @unittest.skipUnless(HAVE_DISPLAY and Gtk.init_check(), "no display")
    def test_date_and_time(self):
        from phonebridge.widgets import DateButton, TimeEntry
        b = DateButton(dt.date(2026, 10, 7))
        changed = []
        b.connect("changed", lambda *a: changed.append(1))
        b.calendar.select_day(GLib.DateTime.new_local(2026, 10, 9, 0, 0, 0))
        self.assertEqual(b.get_date(), dt.date(2026, 10, 9))
        self.assertEqual(changed, [1])
        t = TimeEntry(9, 30)
        self.assertEqual(t.get_time(), (9, 30))


if __name__ == "__main__":
    unittest.main()


def _rows(widget):
    """The Adw.ActionRows below a widget."""
    out, stack = [], [widget]
    while stack:
        w = stack.pop()
        if isinstance(w, Adw.ActionRow):
            out.append(w)
            continue
        child = w.get_first_child()
        while child is not None:
            stack.append(child)
            child = child.get_next_sibling()
    return out
