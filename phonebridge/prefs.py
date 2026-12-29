# SPDX-FileCopyrightText: Copyright (c) 2026 misc-de
# SPDX-License-Identifier: MIT
"""PhoneBridge's own settings - what it does on this PC, not the phone's
settings (those are the Settings page): calls at the PC, the webcam and the
photo backup for the phone chosen in the window, and for all phones the
notifications, the clipboard, how often a phone with its display off is
asked, the start at login, updates and the language.
Main menu → PhoneBridge settings (Ctrl+,)."""

from gi.repository import Adw, GLib, Gtk

from . import config, i18n
from .connection import PING_CHOICES, PING_EVERY_DARK
from .i18n import _
from .settings_spec import phone_model


class CallAudioGroup(Adw.PreferencesGroup):
    """The call's sound on the PC - where the phone has the nodes for it
    (the FLX1 with its patched audio plugin)."""

    def __init__(self, app):
        self.intro = GLib.markup_escape_text(_(
            "During a call, “Sound on the PC” in the call bar puts the caller on the "
            "PC's speakers and the PC's microphone on the line; the phone's microphone "
            "is muted meanwhile."))
        super().__init__(title=_("Calls at the PC"), description=self.intro)
        self.app = app
        self.dev = None
        self._updating = False
        self._test_tick = 0
        self.echo = Adw.SwitchRow(title=_("Echo cancellation"),
                                  subtitle=_("Needed with speakers, not with a headset"))
        self.echo.connect("notify::active", self._on_setting)
        self.gain = Adw.SpinRow.new_with_range(1.0, 8.0, 0.5)
        self.gain.set_title(_("Caller's volume"))
        self.gain.set_subtitle(_("The phone delivers the caller quietly"))
        self.gain.set_digits(1)
        self.gain.connect("notify::value", self._on_setting)
        self.auto = Adw.SwitchRow(title=_("Always take calls to the PC"),
                                  subtitle=_("As soon as a call is connected"))
        self.auto.connect("notify::active", self._on_setting)
        self.test = Adw.ActionRow(
            title=_("Test the sound path"),
            subtitle=_("Without a call: the PC's microphone on the phone's speaker, the "
                       "phone's microphone on the PC. Keep them apart, or it whistles."))
        self.test_levels = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2,
                                   valign=Gtk.Align.CENTER, width_request=90)
        self.test_in = Gtk.LevelBar(tooltip_text=_("Phone's microphone"))
        self.test_out = Gtk.LevelBar(tooltip_text=_("Your microphone"))
        self.test_levels.append(self.test_in)
        self.test_levels.append(self.test_out)
        self.test_button = Gtk.Button(valign=Gtk.Align.CENTER)
        self.test_button.connect("clicked", self._on_test)
        self.test.add_suffix(self.test_levels)
        self.test.add_suffix(self.test_button)
        self.rows = (self.echo, self.gain, self.auto, self.test)
        for row in self.rows:
            self.add(row)

    def set_device(self, dev):
        self.dev = dev
        self.update()

    def update(self):
        dev = self.dev
        cfg = self.app.cfg
        # shown while connected; without PipeWire on the phone (or its call
        # audio nodes) it says why, and nothing can be switched
        problem = self.app.call_audio_problem(dev)
        self.set_visible(dev is not None and dev.online)
        self.set_description(self.intro if problem is None else GLib.markup_escape_text(
            _("Not possible right now: %s") % problem))
        self._updating = True
        try:
            for row in self.rows:
                row.set_sensitive(problem is None)
            self.echo.set_active(bool(cfg["call_audio_echo"]))
            self.gain.set_value(float(cfg["call_audio_gain"]))
            self.auto.set_active(bool(cfg["call_audio_auto"]))
        finally:
            self._updating = False
        audio = self.app.pc_audio.get(dev.id) if dev is not None else None
        testing = audio is not None and getattr(audio, "test", False)
        in_call = bool(dev is not None and self.app.calls.get(dev.id))
        self.test_button.set_label(_("Stop") if testing else _("Test"))
        self.test_button.set_sensitive(testing or (audio is None and not in_call))
        self.test_levels.set_visible(testing)
        if testing and not self._test_tick:
            self._test_tick = GLib.timeout_add(100, self._test_levels)

    def _test_levels(self):
        audio = self.app.pc_audio.get(self.dev.id) if self.dev is not None else None
        if audio is None or not getattr(audio, "test", False):
            self._test_tick = 0
            return False
        self.test_in.set_value(min(1.0, audio.level_in))
        self.test_out.set_value(min(1.0, audio.level_out))
        return True

    def _on_test(self, *args):
        audio = self.app.pc_audio.get(self.dev.id) if self.dev is not None else None
        self.app.set_pc_audio(self.dev, audio is None, test=True)

    def _on_setting(self, *args):
        if self._updating:
            return
        cfg = self.app.cfg
        cfg["call_audio_echo"] = self.echo.get_active()
        cfg["call_audio_gain"] = self.gain.get_value()
        cfg["call_audio_auto"] = self.auto.get_active()
        config.save(cfg)
        for audio in self.app.pc_audio.values():
            audio.gain = cfg["call_audio_gain"]     # takes effect at once


class PrefsDialog(Adw.PreferencesDialog):
    def __init__(self, app):
        super().__init__(title=_("PhoneBridge settings"), search_enabled=False)
        self.app = app
        self.dev = None
        self._bound = []            # (action, handler) to let go of with the window
        self.switches = {}          # action name -> its switch

        # -- the phone chosen in the window ------------------------------------------
        from .backup import BackupGroup
        from .webcam_ui import WebcamGroup
        self.phone_page = Adw.PreferencesPage(title=_("This phone"), name="phone",
                                              icon_name="phone-symbolic")
        self.intro = Adw.PreferencesGroup()
        self.phone_page.add(self.intro)
        self.call_audio = CallAudioGroup(app)
        self.webcam = WebcamGroup(app)
        self.backup = BackupGroup(app)
        for group in (self.call_audio, self.webcam, self.backup):
            self.phone_page.add(group)
        self.add(self.phone_page)

        # -- every phone -----------------------------------------------------------
        page = Adw.PreferencesPage(title=_("General"), name="general",
                                   icon_name="emblem-system-symbolic")
        notes = Adw.PreferencesGroup(title=_("Notifications"))
        notes.add(self._switch("notify", _("Notify about new messages"),
                               _("New messages, calls and voice messages")))
        notes.add(self._switch("phone-notifications", _("Show the phone's notifications"),
                               _("Those of the phone's other apps, on this desktop too")))
        self.twice = self._switch("phone-notifications-twice",
                                  _("Also of apps open on this PC"),
                                  _("Else a messenger open here notifies twice"))
        notes.add(self.twice)
        page.add(notes)
        self.hidden = Adw.PreferencesGroup(
            title=_("Phone apps hidden here"),
            description=_("Their notifications stay on the phone."))
        self.hidden.rows_ = []
        page.add(self.hidden)
        clip = Adw.PreferencesGroup(title=_("Clipboard"))
        clip.add(self._switch("clipboard-sync", _("Share the clipboard with the phone"),
                              _("Both ways, by itself - passwords pass through "
                                "clipboards")))
        page.add(clip)
        link = Adw.PreferencesGroup(
            title=_("Connection"),
            description=_("PhoneBridge asks the phone regularly whether it is still there. "
                          "Messages and calls do not wait for that."))
        self.ping_dark = Adw.ComboRow(
            title=_("While the phone's display is off"),
            subtitle=_("Asking less often saves the phone's battery, but a lost "
                       "connection is noticed later"),
            model=Gtk.StringList.new([
                _("Every 20 seconds"), _("Every minute"), _("Every 2 minutes"),
                _("Every 5 minutes"), _("Every 10 minutes")]))      # PING_CHOICES
        every = app.cfg["ping_dark"]
        self.ping_dark.set_selected(PING_CHOICES.index(
            every if every in PING_CHOICES else PING_EVERY_DARK))
        self.ping_dark.connect("notify::selected", lambda row, _p: app.set_ping_dark(
            PING_CHOICES[row.get_selected()]))
        link.add(self.ping_dark)
        page.add(link)
        general = Adw.PreferencesGroup(title=_("PhoneBridge"))
        general.add(self._switch("autostart", _("Start at login"),
                                 _("The panel icon, without the window")))
        general.add(self._switch("updates", _("Look for updates"),
                                 _("Releases on GitHub, every six hours")))
        self.language = Adw.ComboRow(title=_("Language"), model=Gtk.StringList.new(
            [_(label) if code == "system" else label for code, label in i18n.LANGUAGES]))
        codes = [code for code, _label in i18n.LANGUAGES]
        current = app.cfg.get("language", "system")
        self.language.set_selected(codes.index(current) if current in codes else 0)
        self.language.connect("notify::selected", self._on_language)
        general.add(self.language)
        page.add(general)
        self.add(page)
        self._twice_follows()
        self.hidden_apps_changed()

    def _switch(self, name, title, subtitle):
        """A switch for one of the app's on/off actions (the same as before
        in the main menu) - in step with it both ways."""
        action = self.app.lookup_action(name)
        row = Adw.SwitchRow(title=title, subtitle=subtitle,
                            active=action.get_state().get_boolean())

        def toggled(r, _p):
            if r.get_active() != action.get_state().get_boolean():
                action.change_state(GLib.Variant("b", r.get_active()))
                # refused (autostart in a sandbox without the portal): back
                r.set_active(action.get_state().get_boolean())
            if name == "phone-notifications":
                self._twice_follows()

        row.connect("notify::active", toggled)
        handler = action.connect("notify::state",
                                 lambda a, _p: row.set_active(a.get_state().get_boolean()))
        self._bound.append((action, handler))
        self.switches[name] = row
        return row

    def _twice_follows(self):
        on = self.app.lookup_action("phone-notifications").get_state().get_boolean()
        self.twice.set_sensitive(on)

    def release(self):
        """The window goes (a new language): the actions stay."""
        for action, handler in self._bound:
            action.disconnect(handler)
        self._bound = []

    def _on_language(self, *args):
        code = i18n.LANGUAGES[self.language.get_selected()][0]
        if code != self.app.cfg.get("language"):
            # the window is built anew in the new language - not from inside
            # this row's own signal
            GLib.idle_add(lambda: self.app.activate_action(
                "language", GLib.Variant("s", code)) and False)

    def hidden_apps_changed(self):
        for row in self.hidden.rows_:
            self.hidden.remove(row)
        self.hidden.rows_ = []
        for name in sorted(self.app.cfg.get("phone_notifications_hidden", []),
                           key=str.casefold):
            row = Adw.ActionRow(title=GLib.markup_escape_text(name))
            button = Gtk.Button(label=_("Show again"), valign=Gtk.Align.CENTER)
            button.connect("clicked", lambda b, n=name: self.app.activate_action(
                "phone-show-app", GLib.Variant("s", n)))
            row.add_suffix(button)
            self.hidden.add(row)
            self.hidden.rows_.append(row)
        self.hidden.set_visible(bool(self.hidden.rows_))

    # -- the phone -------------------------------------------------------------------
    def set_device(self, dev):
        self.dev = dev
        for group in (self.call_audio, self.webcam, self.backup):
            group.set_device(dev)
        self._show_phone()

    def device_changed(self):
        for group in (self.call_audio, self.webcam, self.backup):
            group.update()
        self._show_phone()

    def _show_phone(self):
        dev = self.dev
        if dev is None:
            self.intro.set_title(_("No phone set up"))
            self.intro.set_description("")
            return
        self.intro.set_title(GLib.markup_escape_text(dev.name))
        self.intro.set_description(GLib.markup_escape_text(
            (_(phone_model(dev)) + " · " if dev.hello else "")
            + _("What PhoneBridge does with this phone here. The phone's own settings "
                "are on the Settings page.")))
