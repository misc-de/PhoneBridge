# SPDX-FileCopyrightText: Copyright (c) 2026 misc-de
# SPDX-License-Identifier: MIT
"""The Volla Phone Plinius' own desktop over VNC. An echo server on this
machine stands for the phone's VNC port, reached through the stand-in ssh
and the relay; the viewer is a small script that sends through
PhoneBridge's port and reads the echo."""

import os
import shutil
import socket
import sys
import tempfile
import textwrap
import threading
import unittest
from unittest import mock

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk  # noqa: E402

from phonebridge import agent, config, vnc  # noqa: E402

from .support import Home, run_loop_until  # noqa: E402

HAVE_DISPLAY = bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def echo_server(test):
    """A port that sends back what comes in: the phone's wayvnc here."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(4)
    test.addCleanup(server.close)

    def serve():
        while True:
            try:
                conn, _addr = server.accept()
            except OSError:
                return
            with conn:
                while True:
                    data = conn.recv(65536)
                    if not data:
                        break
                    conn.sendall(data)

    threading.Thread(target=serve, daemon=True).start()
    return server.getsockname()[1]


def fake_viewer(folder):
    """A stand-in for vncviewer: takes "127.0.0.1::PORT" as TigerVNC does,
    sends "ping" there and writes its argument and the echo to files."""
    path = os.path.join(folder, "viewer.py")
    with open(path, "w") as f:
        f.write(textwrap.dedent("""
            import socket, sys
            open(%r, "w").write(sys.argv[1])
            host, port = sys.argv[1].split("::")
            s = socket.create_connection((host, int(port)), 10)
            s.sendall(b"ping")
            got = b""
            while len(got) < 4:
                got += s.recv(10)
            open(%r, "wb").write(got)
        """ % (os.path.join(folder, "arg"), os.path.join(folder, "echo"))))
    return [sys.executable, path]


def fake_systemctl(folder, active):
    """systemctl for the agent: "is-active" as given, and a log of the calls."""
    path = os.path.join(folder, "systemctl")
    log = os.path.join(folder, "calls")
    with open(path, "w") as f:
        f.write("#!/bin/sh\necho \"$*\" >> %s\n" % log
                + "case \"$*\" in *is-active*) [ -e %s ] ;; *enable*) touch %s ;; esac\n"
                % (active, active))
    os.chmod(path, 0o755)
    return path, log


class Pieces(unittest.TestCase):
    def test_client_argv(self):
        # TigerVNC: "host::port" is a port, "host:n" a display
        self.assertEqual(vnc.client_argv("vncviewer", 4567), ["vncviewer", "127.0.0.1::4567"])

    def test_reason(self):
        self.assertIsNone(vnc.reason(0, "anything"))
        self.assertEqual(vnc.reason(1, "\nCConn: connecting\n Authentication failure \n\n"),
                         "Authentication failure")
        self.assertEqual(vnc.reason(3, ""), "the VNC viewer ended (3)")

    def test_install_hint(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        release = os.path.join(d, "os-release")
        for line, hint in (("ID=arch", "sudo pacman -S tigervnc"),
                           ("ID=debian", "sudo apt install tigervnc-viewer"),
                           ("ID=fedora", "sudo dnf install tigervnc"),
                           ("ID=gentoo", None)):
            with open(release, "w") as f:
                f.write(line + "\n")
            self.assertEqual(vnc.install_hint(release), hint)

    def test_client(self):
        with mock.patch.object(shutil, "which", lambda c: "/usr/bin/" + c
                               if c == "xtigervncviewer" else None):
            self.assertEqual(vnc.client(), "xtigervncviewer")
        with mock.patch.object(shutil, "which", lambda c: None):
            self.assertIsNone(vnc.client())


class OnThePhone(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.session = os.path.join(self.dir, "plinius-desktop-session")
        self.active = os.path.join(self.dir, "active")
        self.systemctl, self.log = fake_systemctl(self.dir, self.active)
        env = mock.patch.dict(os.environ, {"PHONEBRIDGE_PLINIUS_DESKTOP": self.session,
                                           "PHONEBRIDGE_SYSTEMCTL": self.systemctl})
        env.start()
        self.addCleanup(env.stop)

    def test_not_a_plinius(self):
        self.assertEqual(agent.vnc_check(), {"plinius_desktop": False, "vnc_on": False})
        self.assertFalse(os.path.exists(self.log))          # not even asked

    def test_installed_off_then_switched_on(self):
        open(self.session, "w").close()
        self.assertEqual(agent.vnc_check(), {"plinius_desktop": True, "vnc_on": False})
        self.assertEqual(agent.cmd_desktop_vnc_on(None, {}),
                         {"plinius_desktop": True, "vnc_on": True})
        calls = open(self.log).read().splitlines()
        self.assertIn("--user enable --now plinius-desktop.socket", calls)
        self.assertIn("--user is-active --quiet plinius-desktop.socket", calls)

    def test_switching_on_fails(self):
        open(self.session, "w").close()
        with open(self.systemctl, "w") as f:
            f.write("#!/bin/sh\necho 'Unit plinius-desktop.socket not found.' >&2\nexit 5\n")
        with self.assertRaisesRegex(RuntimeError, "not found"):
            agent.cmd_desktop_vnc_on(None, {})

    def test_desktop_check_tells_both(self):
        with mock.patch.object(agent, "desktop_check", lambda: {"gnome_shell": False}):
            found = agent.cmd_desktop_check(None, {})
        self.assertEqual(found, {"gnome_shell": False, "plinius_desktop": False,
                                 "vnc_on": False})


class Session(unittest.TestCase):
    def dev(self):
        return mock.Mock(info={"id": "t", "host": "phone", "user": "me"}, password=None,
                         name="Testphone")

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)

    def test_through_the_relay_and_back(self):
        session = vnc.VncDesktop(self.dev(), client_argv=fake_viewer(self.dir),
                                 port=echo_server(self))
        states, stopped = [], []
        session.connect("state", lambda s, st: states.append(st))
        session.connect("stopped", lambda s, r: stopped.append(r))
        self.assertTrue(session.start())
        self.assertEqual(states, ["starting", "client"])
        self.assertIsNotNone(session.since)
        self.assertTrue(run_loop_until(lambda: stopped, 30))
        self.assertEqual(stopped, [None])                   # the viewer ended: the session too
        self.assertEqual(open(os.path.join(self.dir, "echo"), "rb").read(), b"ping")
        self.assertEqual(open(os.path.join(self.dir, "arg")).read(),
                         "127.0.0.1::%d" % session.local_port)
        self.assertIsNone(session.listener)
        self.assertEqual((session.kind, session.size, session.cores, session.open),
                         ("vnc", None, None, False))

    def test_the_viewer_s_error_is_the_reason(self):
        session = vnc.VncDesktop(self.dev(), client_argv=[
            sys.executable, "-c", "import sys; sys.stderr.write('Authentication failure\\n'); "
            "sys.exit(1)"])
        stopped = []
        session.connect("stopped", lambda s, r: stopped.append(r))
        session.start()
        self.assertTrue(run_loop_until(lambda: stopped, 30))
        self.assertEqual(stopped, ["Authentication failure"])

    def test_no_viewer(self):
        session = vnc.VncDesktop(self.dev(), client_argv=[os.path.join(self.dir, "none")])
        stopped = []
        session.connect("stopped", lambda s, r: stopped.append(r))
        self.assertFalse(session.start())
        self.assertEqual(len(stopped), 1)
        self.assertIn("Errno 2", stopped[0])

    def test_ssh_with_a_password(self):
        dev = self.dev()
        dev.password = "pw"
        with mock.patch("phonebridge.secrets.ssh_env", lambda pw: {"PW_FOR": pw}):
            self.assertEqual(vnc.VncDesktop(dev)._env(), {"PW_FOR": "pw"})
        self.assertIsNone(vnc.VncDesktop(self.dev())._env())

    def test_relays_end_with_the_session(self):
        # a viewer that stays connected: its relay runs until the session ends
        viewer = [sys.executable, "-c", textwrap.dedent("""
            import socket, sys, time
            host, port = sys.argv[1].split("::")
            s = socket.create_connection((host, int(port)), 10)
            s.sendall(b"ping")
            time.sleep(60)
        """)]
        session = vnc.VncDesktop(self.dev(), client_argv=viewer, port=echo_server(self))
        session.start()
        self.assertTrue(run_loop_until(lambda: session.relays, 20))
        relay = session.relays[0]
        session.stop()
        self.assertTrue(run_loop_until(lambda: relay.poll() is not None, 10))
        self.assertEqual(session.relays, [])

    def test_a_relay_that_cannot_start_drops_the_connection(self):
        session = vnc.VncDesktop(self.dev(), client_argv=[
            sys.executable, "-c", "import time; time.sleep(60)"])
        self.addCleanup(session.stop)
        with mock.patch("phonebridge.vnc.ssh_argv",
                        lambda *a, **k: [os.path.join(self.dir, "no-ssh")]):
            session.start()
            conn = socket.create_connection(("127.0.0.1", session.local_port), 10)
            self.addCleanup(conn.close)
            conn.settimeout(10)
            self.assertEqual(conn.recv(10), b"")            # closed, not left hanging
        self.assertEqual(session.relays, [])

    def test_stop_ends_the_viewer(self):
        session = vnc.VncDesktop(self.dev(), client_argv=[
            sys.executable, "-c", "import time; time.sleep(60)"])
        stopped = []
        session.connect("stopped", lambda s, r: stopped.append(r))
        session.start()
        viewer = session.client
        session.stop()
        self.assertTrue(run_loop_until(lambda: viewer.poll() is not None, 10))
        self.assertEqual(stopped, [None])
        session.stop()                                      # twice: nothing more
        self.assertEqual(stopped, [None])


@unittest.skipUnless(HAVE_DISPLAY and Gtk.init_check(), "no display")
class InTheApp(unittest.TestCase):
    def test_panel_on_a_plinius(self):
        from phonebridge.app import PhoneBridgeApp
        from phonebridge.rdp_ui import DesktopPanel
        home = Home()
        self.addCleanup(home.cleanup)
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        session_file = os.path.join(d, "plinius-desktop-session")
        open(session_file, "w").close()
        active = os.path.join(d, "active")
        systemctl, log = fake_systemctl(d, active)
        for p in (mock.patch.dict(os.environ, home.env()),
                  mock.patch.dict(os.environ, {"PHONEBRIDGE_PLINIUS_DESKTOP": session_file,
                                               "PHONEBRIDGE_SYSTEMCTL": systemctl}),
                  mock.patch.object(config, "CONFIG_DIR", home.config),
                  mock.patch.object(vnc, "client", lambda: "vncviewer")):
            p.start()
            self.addCleanup(p.stop)
        config.save(dict(config.DEFAULTS, language="en", devices=[
            {"id": "test", "name": "Testphone", "host": "phone", "user": "me"}]))
        app = PhoneBridgeApp()
        app.set_application_id("io.github.miscde.PhoneBridge.TestVnc")
        app.send_notification = lambda *a: None
        told = []
        app.tell = app.toast = told.append
        app._vnc_extra = {"client_argv": fake_viewer(d), "port": echo_server(self)}
        app.register(None)
        self.addCleanup(app.do_shutdown)
        dev = app.devices["test"]
        self.assertTrue(run_loop_until(lambda: dev.online, 20))

        panel = DesktopPanel(app)
        panel.set_device(dev)
        self.assertTrue(run_loop_until(lambda: panel.check is not None, 20))
        self.assertFalse(panel.is_vnc())                    # this "phone" is no Plinius
        self.assertTrue(panel.size.get_visible())
        dev.hello = dict(dev.hello or {}, phone={"kind": "plinius", "model": "Plinius"})
        panel.update()
        self.assertTrue(panel.is_vnc())
        self.assertEqual(panel.group.get_title(), "Desktop over VNC")
        self.assertFalse(panel.size.get_visible())
        self.assertFalse(panel.needs.get_visible())
        self.assertTrue(panel.vnc_needs.get_visible())
        self.assertEqual(panel.vnc_met(), {"plinius_desktop": True, "vnc_on": False,
                                           "vnc_client": True})
        self.assertTrue(panel.button.get_sensitive())       # off is no hindrance: it asks
        heading, body, command = panel.instructions("vnc_on")
        self.assertEqual(command, "ssh -t me@phone 'systemctl --user enable --now "
                                  "plinius-desktop.socket'")
        heading, body, command = panel.instructions("plinius_desktop")
        self.assertEqual(command, "ssh -t me@phone 'sudo pacman -S plinius-desktop'")
        heading, body, command = panel.instructions("vnc_client")
        self.assertIn("TigerVNC", body)

        # off on the phone: it asks, then switches it on and starts
        with mock.patch.object(Adw.AlertDialog, "present", lambda d, p=None: None):
            dialog = panel._on_button()
        self.assertNotIn("test", app.rdp_sessions)
        dialog.emit("response", "cancel")
        self.assertFalse(os.path.exists(active))
        dialog.emit("response", "go")
        self.assertTrue(run_loop_until(lambda: os.path.exists(os.path.join(d, "echo")), 30))
        self.assertTrue(panel.vnc_met()["vnc_on"])
        self.assertIn("--user enable --now plinius-desktop.socket", open(log).read())
        self.assertEqual(open(os.path.join(d, "echo"), "rb").read(), b"ping")
        self.assertTrue(run_loop_until(lambda: "test" not in app.rdp_sessions, 30))
        self.assertEqual(panel.button.get_label(), "Start")

        # on: starts at once; the overview shows it as a VNC desktop
        from phonebridge.overview import OverviewPage
        overview = OverviewPage(app)
        overview.set_device(dev)
        app._vnc_extra = {"client_argv": [sys.executable, "-c", "import time; time.sleep(60)"]}
        self.assertIsNone(panel._on_button())
        session = app.rdp_sessions["test"]
        self.assertEqual(session.kind, "vnc")
        self.assertEqual(session.state_text, "Running - closing the viewer ends it")
        self.assertEqual(panel.state_row.get_subtitle(), "Log in as “me” with the phone's PIN")
        self.assertEqual(panel.button.get_label(), "End")
        self.assertTrue(overview.rdp_info.get_visible())
        self.assertEqual(overview.rdp_title.get_label(), "VNC desktop")
        self.assertEqual(overview.rdp_state.get_label(), "Running")
        self.assertTrue(overview.rdp_lines.get_label().startswith("since "))
        self.assertFalse(overview.rdp_warning.get_visible())
        panel._on_button()                                  # End
        self.assertNotIn("test", app.rdp_sessions)
        self.assertFalse(overview.rdp_info.get_visible())

        # switching on fails: told, nothing started
        os.remove(active)
        panel.check = dict(panel.check, vnc_on=False)
        with open(systemctl, "w") as f:
            f.write("#!/bin/sh\necho 'Unit plinius-desktop.socket not found.' >&2\nexit 5\n")
        panel._switch_on(dev)
        self.assertTrue(run_loop_until(lambda: told, 20))
        self.assertIn("could not be switched on", told[-1])
        self.assertNotIn("test", app.rdp_sessions)
