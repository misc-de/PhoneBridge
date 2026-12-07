# SPDX-FileCopyrightText: Copyright (c) 2026 misc-de
# SPDX-License-Identifier: MIT
"""The Volla Phone Plinius' own desktop, shown on the PC in a VNC viewer.

The Plinius brings its desktop for another screen itself (plinius-desktop):
a screen of its own in the phone's session, with a bar, shown by wayvnc on
port 5900 once a viewer has logged in with the phone's user and PIN. Phosh
goes on as it is on the phone, and the desktop draws with the phone's
graphics chip. It is switched on in the phone's Settings (Remote Access ›
Desktop over VNC); the phone's firewall lets the phone itself in and the
networks chosen there.

PhoneBridge comes in as for RDP: the phone's sshd forwards no ports, so a
port on 127.0.0.1 here takes the viewer's connections and each goes on as
an ssh of its own that runs RELAY (rdp_phone.py) to the phone's port. The
viewer is TigerVNC's; it asks for the login itself and wayvnc checks it -
PhoneBridge never sees the PIN. Closing the viewer ends the session."""

import shutil
import shlex
import socket
import subprocess
import threading
import time

from gi.repository import GLib, GObject

from .connection import ssh_argv

PORT = 5900
CLIENTS = ("vncviewer", "xtigervncviewer")


def client():
    """The VNC viewer here (TigerVNC's), or None."""
    return next((c for c in CLIENTS if shutil.which(c)), None)


def install_hint(release="/etc/os-release"):
    from . import deps
    return {"arch": "sudo pacman -S tigervnc",
            "debian": "sudo apt install tigervnc-viewer",
            "fedora": "sudo dnf install tigervnc",
            "suse": "sudo zypper install tigervnc"}.get(deps.distro(release))


def client_argv(viewer, port):
    """TigerVNC's command line: "host::port" is a port, not a display."""
    return [viewer, "127.0.0.1::%d" % port]


def reason(code, err):
    """Why the viewer ended: None when it was closed, else its last words."""
    if code == 0:
        return None
    lines = [ln.strip() for ln in err.splitlines() if ln.strip()]
    return lines[-1] if lines else "the VNC viewer ended (%d)" % code


class VncDesktop(GObject.Object):
    """One session in the viewer. start() once; "state" tells "starting" and
    "client" (the viewer is up); "stopped" carries why it ended (None when
    stop() was asked for or the viewer was closed). As rdp.Desktop for the
    app and the overview; a VNC desktop's size and cores are the phone's
    business (size, cores: None), and its port is never left open."""

    kind = "vnc"

    __gsignals__ = {"state": (GObject.SignalFlags.RUN_FIRST, None, (str,)),
                    "stopped": (GObject.SignalFlags.RUN_FIRST, None, (object,))}

    def __init__(self, device, client_argv=None, port=PORT):
        super().__init__()
        self.info, self.password, self.name = dict(device.info), device.password, device.name
        self.port = port                        # the phone's VNC port
        self.client_argv = client_argv          # the tests' viewer
        self.size = None
        self.cores = None
        self.open = False
        self.client = None
        self.listener = None
        self.local_port = None
        self.relays = []
        self.running = False
        self.since = None                       # when the viewer opened

    def _env(self):
        if self.password is None:
            return None
        from .secrets import ssh_env
        return ssh_env(self.password)

    def start(self):
        self.listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.listener.bind(("127.0.0.1", 0))
        self.listener.listen(4)
        self.local_port = self.listener.getsockname()[1]
        self.running = True
        self.emit("state", "starting")
        threading.Thread(target=self._accept, args=(self.listener,), daemon=True).start()
        argv = (list(self.client_argv) + ["127.0.0.1::%d" % self.local_port]
                if self.client_argv else client_argv(client() or CLIENTS[0], self.local_port))
        try:
            self.client = subprocess.Popen(argv, stdin=subprocess.DEVNULL,
                                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        except OSError as e:
            self.stop(str(e))
            return False
        self.since = time.time()
        self.emit("state", "client")
        threading.Thread(target=self._client_ended, args=(self.client,), daemon=True).start()
        return True

    def _accept(self, listener):
        """Every connection of the viewer: an ssh to the phone's port."""
        from .rdp import _relay
        command = "python3 -c %s %d" % (shlex.quote(_relay()), self.port)
        while True:
            try:
                conn, _addr = listener.accept()
            except OSError:
                return              # closed: the session ended
            try:
                relay = subprocess.Popen(
                    ssh_argv(self.info, command, low_delay=True,
                             password=self.password is not None),
                    stdin=conn.fileno(), stdout=conn.fileno(), stderr=subprocess.DEVNULL,
                    env=self._env())
            except OSError:
                conn.close()
                continue
            conn.close()            # ssh has it now
            self.relays.append(relay)

    def _client_ended(self, proc):
        err = proc.stderr.read().decode("utf-8", "replace")
        code = proc.wait()
        GLib.idle_add(self._client_gone, proc, code, err)

    def _client_gone(self, proc, code, err):
        if proc is self.client and self.running:
            self.stop(reason(code, err))
        return False

    def stop(self, why=None):
        if self.client is not None and self.client.poll() is None:
            self.client.terminate()
        self.client = None
        if self.listener is not None:
            try:
                self.listener.close()
            except OSError:
                pass
            self.listener = None
        for relay in self.relays:
            if relay.poll() is None:
                relay.terminate()
        self.relays = []
        was = self.running
        self.running = False
        if was or why is not None:
            self.emit("stopped", why)
