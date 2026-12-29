# SPDX-FileCopyrightText: Copyright (c) 2026 misc-de
# SPDX-License-Identifier: MIT
"""The phone's settings as its own Settings app lays them out, so that the
page looks like the phone: the Volla Phone Plinius has GNOME Settings with
its own panels and sections (PLINIUS), the FLX1 and other Phosh phones
GNOME Settings as GNOME ships it (GNOME). Both have Phosh Mobile Settings
besides, its panels follow under a heading of their own. Every panel of the
phone's Settings app is here. Most rows are GSettings keys; a schema
"@object" is a setting the agent reads and sets otherwise (D-Bus services,
SIM cards, sound devices ...: agent.read_settings). What cannot be set from
the PC has a row that opens the panel on the phone, and panels this file
does not know yet are listed under "More on the Phone".
Each label is the phone's own wording. PhoneBridge's own settings (calls at
the PC, webcam, photo backup ...) are in its preferences (prefs.py).

A panel: {"id", "title", "icon", "groups"} and maybe "special" (a part
that is not a row: "quick", "notify_apps", "sip", "bluetooth", "more").
Groups:
((title, description, rows), ...). A row: (kind, schema, key, label,
extra, options)
  switch  extra None for a boolean, or (value when on, value when off);
          options "invert": the switch says the opposite of the key,
          "not_off": on for any value but the one when off
  choice  extra ((value, label), ...)
  enum    extra {value: label} for the values of an enum key (or a string
          key with choices); options "only": just the values named here
  spin    extra (lowest, highest, step, digits); options "unit"
  scale   extra (lowest, highest) - a slider
  flag    extra: one value of a string list (flags or a plain list) - the
          switch adds or removes it
  entry   a text
  info    what the phone says, not to be changed; extra {value: label} or None
  open    opens a panel of the Settings app on the phone: schema "@panels",
          key the panel's id
  page    a row with an arrow to a subpage: schema and key None, extra its
          groups; options "subtitle"
options "subtitle", "among" (schema, key) a list a flag's value must be in,
"requires" (schema, key) that must be true for the row
to show - e.g. a FuriOS feature the hardware has - and "path" for a
relocatable schema. A key the phone does not have hides its row, a group
or subpage without rows goes with it, and so does a panel."""

from .i18n import N_

PHONES = ("flx1", "plinius", "phosh")
PHONE_NAMES = {"flx1": "FuriLabs FLX1", "plinius": "Volla Phone Plinius",
               "phosh": N_("Phosh phone")}

# One app's notifications (Notifications → an app), as GNOME Settings has
# them: (group title, ((key, label, subtitle), ...))
APP_NOTIFICATION_KEYS = (
    (None, (("enable", N_("Notifications"), N_("Show in notifications list")),
            ("enable-sound-alerts", N_("Sound"), N_("Allow notification sounds from app")))),
    (N_("Banners"), (("show-banners", N_("Show Banners"), N_("Show notifications above apps")),
                     ("force-expanded", N_("Show Content"),
                      N_("Include message details in notification banners")))),
    (N_("Lock Screen"), (("show-in-lock-screen", N_("Show Banners"),
                          N_("Show notifications on lock screen")),
                         ("details-in-lock-screen", N_("Show Content"),
                          N_("Include message details on lock screen")))),
)


def sw(schema, key, label, extra=None, **opts):
    return ("switch", schema, key, label, extra, opts)


def flag(schema, key, label, value, **opts):
    return ("flag", schema, key, label, value, opts)


def enum(schema, key, label, values, **opts):
    return ("enum", schema, key, label, values, opts)


def choice(schema, key, label, values, **opts):
    return ("choice", schema, key, label, values, opts)


def spin(schema, key, label, low, high, step=1, digits=0, **opts):
    return ("spin", schema, key, label, (low, high, step, digits), opts)


def scale(schema, key, label, low, high, **opts):
    return ("scale", schema, key, label, (low, high), opts)


def entry(schema, key, label, **opts):
    return ("entry", schema, key, label, None, opts)


def page(label, groups, **opts):
    return ("page", None, None, label, groups, opts)


def info(schema, key, label, values=None, **opts):
    return ("info", schema, key, label, values, opts)


def opens(panel, label, **opts):
    return ("open", "@panels", panel, label, None, opts)


def on_phone(panel, what):
    """The last group of a panel: the rest of it, on the phone itself."""
    return (None, None, (opens(panel, N_("Open on the Phone"), subtitle=what),))


# -- values ---------------------------------------------------------------------
BLANK_DELAYS = ((60, "1 min"), (120, "2 min"), (180, "3 min"), (240, "4 min"), (300, "5 min"),
                (480, "8 min"), (600, "10 min"), (720, "12 min"), (900, "15 min"),
                (0, N_("Never")))
LOCK_DELAYS = ((0, N_("Screen Turns Off")), (30, "30 s"), (60, "1 min"), (120, "2 min"),
               (180, "3 min"), (300, "5 min"), (1800, "30 min"), (3600, "1 h"))
PLINIUS_LOCK_DELAYS = ((0, N_("Screen Turns Off")), (5, "5 s"), (10, "10 s"), (15, "15 s"),
                       (30, "30 s"), (60, "1 min"), (120, "2 min"), (180, "3 min"),
                       (300, "5 min"), (1800, "30 min"), (3600, "1 h"))
SUSPEND_DELAYS = ((60, "1 min"), (120, "2 min"), (300, "5 min"), (600, "10 min"),
                  (900, "15 min"), (1800, "30 min"), (3600, "1 h"))
TEXT_SIZES = ((1.0, "100 %"), (1.1, "110 %"), (1.25, "125 %"), (1.5, "150 %"),
              (1.75, "175 %"), (2.0, "200 %"))
WEEKDAYS = {"default": N_("Locale Default"), "monday": N_("Monday"),
            "tuesday": N_("Tuesday"), "wednesday": N_("Wednesday"),
            "thursday": N_("Thursday"), "friday": N_("Friday"),
            "saturday": N_("Saturday"), "sunday": N_("Sunday")}
ACCENTS = {"blue": N_("Blue"), "teal": N_("Teal"), "green": N_("Green"),
           "yellow": N_("Yellow"), "orange": N_("Orange"), "red": N_("Red"),
           "pink": N_("Pink"), "purple": N_("Purple"), "slate": N_("Slate")}
UNITS = {"minutes": N_("minutes"), "hours": N_("hours"), "days": N_("days")}
# the assistant button of the Plinius (plinius-assist)
BUTTON_ACTIONS = {"none": N_("Nothing"), "assistant": N_("Voice Assistant"),
                  "torch": N_("Torch"), "screenshot": N_("Screenshot"),
                  "camera": N_("Camera"), "silent": N_("Silent Mode"),
                  "lock": N_("Lock Screen"), "custom": N_("Custom")}

# -- groups both layouts have ------------------------------------------------------
NIGHT_LIGHT = page(N_("Night Light"), (
    (None, N_("Night light makes the screen color warmer. This can help to prevent eye "
              "strain and sleeplessness."), (
        sw("org.gnome.settings-daemon.plugins.color", "night-light-enabled", N_("Night Light")),
        sw("org.gnome.settings-daemon.plugins.color", "night-light-schedule-automatic",
           N_("Sunset to Sunrise"), subtitle=N_("Else from the times below")),
        spin("org.gnome.settings-daemon.plugins.color", "night-light-schedule-from",
             N_("From"), 0, 23.99, 0.25, 2, unit=N_("hours")),
        spin("org.gnome.settings-daemon.plugins.color", "night-light-schedule-to",
             N_("To"), 0, 23.99, 0.25, 2, unit=N_("hours")),
        spin("org.gnome.settings-daemon.plugins.color", "night-light-temperature",
             N_("Color Temperature"), 1700, 4700, 100, unit="K"),
    )),
))
PROXY = page(N_("Proxy"), (
    (None, None, (
        enum("org.gnome.system.proxy", "mode", N_("Network Proxy"), {
            "none": N_("Off"), "auto": N_("Automatic"), "manual": N_("Manual")}),
        entry("org.gnome.system.proxy", "autoconfig-url", N_("Configuration URL")),
    )),
    (N_("HTTP Proxy"), None, (
        entry("org.gnome.system.proxy.http", "host", N_("Host")),
        spin("org.gnome.system.proxy.http", "port", N_("Port"), 0, 65535),
    )),
    (N_("HTTPS Proxy"), None, (
        entry("org.gnome.system.proxy.https", "host", N_("Host")),
        spin("org.gnome.system.proxy.https", "port", N_("Port"), 0, 65535),
    )),
    (N_("FTP Proxy"), None, (
        entry("org.gnome.system.proxy.ftp", "host", N_("Host")),
        spin("org.gnome.system.proxy.ftp", "port", N_("Port"), 0, 65535),
    )),
    (N_("SOCKS Proxy"), None, (
        entry("org.gnome.system.proxy.socks", "host", N_("Host")),
        spin("org.gnome.system.proxy.socks", "port", N_("Port"), 0, 65535),
    )),
))
STYLE = (
    sw("org.gnome.desktop.interface", "color-scheme", N_("Dark"), ("prefer-dark", "default")),
    enum("org.gnome.desktop.interface", "accent-color", N_("Accent Color"), ACCENTS),
)
NOTIFICATIONS = (
    (None, None, (
        sw("org.gnome.desktop.notifications", "show-banners", N_("Do Not Disturb"),
           invert=True),
        sw("org.gnome.desktop.notifications", "show-in-lock-screen",
           N_("Lock Screen Notifications")),
    )),
)
SEARCH = (
    (None, None, (
        sw("org.gnome.desktop.search-providers", "disable-external", N_("App Search"),
           invert=True, subtitle=N_("Include app-provided search results")),
    )),
)
WELLBEING = (
    (N_("Screen Time"), None, (
        sw("org.gnome.desktop.screen-time-limits", "history-enabled",
           N_("Screen Time Recording")),
    )),
    (N_("Screen Limits"), None, (
        sw("org.gnome.desktop.screen-time-limits", "daily-limit-enabled",
           N_("Screen Time Limit")),
        spin("org.gnome.desktop.screen-time-limits", "daily-limit-seconds", N_("Daily Limit"),
             60, 86400, 300, unit=N_("seconds")),
        sw("org.gnome.desktop.screen-time-limits", "grayscale", N_("Grayscale"),
           subtitle=N_("Black and white screen for screen limits")),
    )),
    (N_("Break Reminders"), None, (
        flag("org.gnome.desktop.break-reminders", "selected-breaks", N_("Eyesight Reminders"),
             "eyesight", subtitle=N_("Reminders to look away from the screen")),
        flag("org.gnome.desktop.break-reminders", "selected-breaks", N_("Movement Reminders"),
             "movement", subtitle=N_("Reminders to move around")),
        sw("org.gnome.desktop.break-reminders.movement", "play-sound", N_("Sounds"),
           subtitle=N_("Play a sound when a break ends")),
    )),
)
LOCATION = page(N_("Location"), (
    (None, None, (
        sw("org.gnome.system.location", "enabled", N_("Automatic Device Location"),
           subtitle=N_("Use sources like GPS and cellular to determine device location")),
        enum("org.gnome.system.location", "max-accuracy-level", N_("At Most"), {
            "country": N_("Country"), "city": N_("City"),
            "neighborhood": N_("Neighborhood"), "street": N_("Street"),
            "exact": N_("Exact")}),
    )),
))
FILE_HISTORY = page(N_("File History & Trash"), (
    (N_("File History"), None, (
        sw("org.gnome.desktop.privacy", "remember-recent-files", N_("File History")),
        choice("org.gnome.desktop.privacy", "recent-files-max-age", N_("File History Duration"),
               ((1, N_("1 day")), (7, N_("7 days")), (30, N_("30 days")),
                (-1, N_("Forever")))),
        sw("org.gnome.desktop.privacy", "remember-app-usage", N_("App Usage")),
    )),
    (N_("Trash & Temporary Files"), None, (
        sw("org.gnome.desktop.privacy", "remove-old-trash-files",
           N_("Automatically Empty Trash")),
        sw("org.gnome.desktop.privacy", "remove-old-temp-files",
           N_("Automatically Delete Temporary Files")),
        choice("org.gnome.desktop.privacy", "old-files-age", N_("Automatic Deletion Period"),
               ((0, N_("1 hour")), (1, N_("1 day")), (2, N_("2 days")), (3, N_("3 days")),
                (7, N_("7 days")), (14, N_("14 days")), (30, N_("30 days")))),
    )),
))
DIAGNOSTICS = page(N_("Diagnostics"), (
    (N_("Problem Reporting"), None, (
        sw("org.gnome.desktop.privacy", "report-technical-problems",
           N_("Automatic Problem Reporting")),
    )),
))
CAMERAS = page(N_("Cameras"), (
    (None, None, (
        sw("org.gnome.desktop.privacy", "disable-camera", N_("Camera Access"), invert=True,
           subtitle=N_("Allow permitted apps to use cameras")),
        sw("org.gnome.desktop.privacy", "disable-microphone", N_("Microphone Access"),
           invert=True),
        sw("io.furios.camera", "camera-background",
           N_("Camera may keep running in the background")),
    )),
))
DATE_TIME = page(N_("Date & Time"), (
    (None, None, (
        info("@system", "timezone", N_("Time Zone")),
        sw("org.gnome.desktop.datetime", "automatic-timezone", N_("Automatic Time Zone"),
           subtitle=N_("Requires location services enabled and internet access")),
        enum("org.gnome.desktop.interface", "clock-format", N_("Time Format"),
             {"24h": N_("24-hour"), "12h": N_("AM / PM")}),
        enum("org.gnome.desktop.calendar", "week-start-day", N_("First Day of the Week"),
             WEEKDAYS),
    )),
    (N_("Clock & Calendar"), N_("Control how the time and date is shown in the top bar"), (
        sw("org.gnome.desktop.interface", "clock-show-weekday", N_("Week Day")),
        sw("org.gnome.desktop.interface", "clock-show-date", N_("Date")),
        sw("org.gnome.desktop.interface", "clock-show-seconds", N_("Seconds")),
        sw("org.gnome.desktop.calendar", "show-weekdate", N_("Week Numbers"),
           subtitle=N_("Shown in the dropdown calendar")),
    )),
))
REMOTE_DESKTOP = page(N_("Remote Desktop"), (
    (None, None, (
        sw("org.gnome.desktop.remote-desktop.rdp", "enable", N_("Desktop Sharing")),
        sw("org.gnome.desktop.remote-desktop.rdp", "view-only", N_("Remote Control"),
           invert=True, subtitle=N_("Allows desktop shares to control the screen")),
    )),
))
ACCESSIBILITY = (
    (None, None, (
        sw("org.gnome.desktop.a11y", "always-show-universal-access-status",
           N_("Always Show Accessibility Menu"),
           subtitle=N_("Display the accessibility menu in the top bar")),
    )),
    (None, None, (
        page(N_("Seeing"), (
            (N_("Screen Reader"), None, (
                sw("org.gnome.desktop.a11y.applications", "screen-reader-enabled",
                   N_("Screen Reader")),
            )),
            (None, None, (
                sw("org.gnome.desktop.a11y.interface", "high-contrast", N_("High Contrast")),
                sw("org.gnome.desktop.a11y.interface", "show-status-shapes",
                   N_("On/Off Shapes")),
                sw("org.gnome.desktop.a11y.interface", "reduced-motion", N_("Reduced Motion"),
                   ("reduce", "no-preference")),
                choice("org.gnome.desktop.interface", "text-scaling-factor", N_("Text Size"),
                       TEXT_SIZES),
                sw("org.gnome.desktop.interface", "overlay-scrolling",
                   N_("Always Show Scrollbars"), invert=True),
            )),
        )),
        page(N_("Hearing"), (
            (None, None, (
                sw("org.gnome.desktop.sound", "allow-volume-above-100-percent",
                   N_("Overamplification"),
                   subtitle=N_("Allow volume to exceed 100%, with reduced sound quality")),
            )),
            (N_("Visual Alerts"), None, (
                sw("org.gnome.desktop.wm.preferences", "visual-bell", N_("Visual Alerts")),
            )),
        )),
        page(N_("Typing"), (
            (None, None, (
                sw("org.gnome.desktop.a11y.applications", "screen-keyboard-enabled",
                   N_("Screen Keyboard")),
            )),
            (N_("Text Cursor"), None, (
                sw("org.gnome.desktop.interface", "cursor-blink", N_("Cursor Blinking")),
            )),
        )),
        page(N_("Zoom"), (
            (None, None, (
                sw("org.gnome.desktop.a11y.applications", "screen-magnifier-enabled",
                   N_("Desktop Zoom")),
                spin("org.gnome.desktop.a11y.magnifier", "mag-factor",
                     N_("Magnification Factor"), 1, 20, 0.25, 2),
            )),
        )),
    )),
    on_phone("universal-access", None),
)
# apps' own settings: rows to them on the Apps panel, as GNOME Settings
# lists the apps there
APPS = page(N_("Calls"), (
    (None, None, (
        sw("org.gnome.Calls", "auto-use-default-origins",
           N_("Call over the default line by itself")),
        flag("org.gnome.Calls", "autoload-plugins", N_("Mobile network calls"), "ofono"),
        flag("org.gnome.Calls", "autoload-plugins", N_("Internet calls (SIP)"), "sip"),
        sw("org.gnome.Calls", "always-allow-sdes",
           N_("SIP: allow the unsafe key exchange (SDES)")),
    )),
)), page(N_("Chats"), (
    (None, None, (
        sw("sm.puri.Chatty", "request-sms-delivery-reports", N_("Ask for delivery reports")),
        sw("sm.puri.Chatty", "return-sends-message", N_("Enter sends")),
        sw("sm.puri.Chatty", "convert-emoticons", N_("Turn :-) into emoji")),
        sw("sm.puri.Chatty", "indicate-unknown-contacts", N_("Mark unknown senders")),
        sw("sm.puri.Chatty", "render-attachments", N_("Show attachments")),
        sw("sm.puri.Chatty", "strip-url-tracking-id", N_("Remove tracking from links")),
        sw("sm.puri.Chatty", "clear-out-stuck-sms", N_("Clear out stuck SMS")),
    )),
    (N_("Chat accounts"), None, (
        sw("sm.puri.Chatty", "send-receipts", N_("Send read receipts")),
        sw("sm.puri.Chatty", "send-typing", N_("Show when I am typing")),
        sw("sm.puri.Chatty", "message-carbons", N_("Messages on all my devices (carbons)")),
        sw("sm.puri.Chatty", "mam-enabled", N_("Load the history from the server")),
        sw("sm.puri.Chatty", "experimental-features", N_("Experimental features")),
    )),
)), page(N_("Contacts"), (
    (None, None, (
        sw("org.gnome.Contacts", "sort-on-surname", N_("Sort by last name")),
    )),
)), page(N_("Calendar"), (
    (None, None, (
        enum("org.gnome.calendar", "active-view", N_("View"), {
            "month": N_("Month"), "week": N_("Week"), "agenda": N_("Agenda")}),
    )),
    (N_("Reminders"), None, (
        sw("org.gnome.evolution-data-server.calendar", "notify-enable-display",
           N_("Show reminders")),
        sw("org.gnome.evolution-data-server.calendar", "notify-enable-audio",
           N_("Play a sound")),
        sw("org.gnome.evolution-data-server.calendar", "notify-past-events",
           N_("Also for events already past")),
    )),
    (N_("Birthdays and anniversaries"), None, (
        sw("org.gnome.evolution-data-server.calendar", "contacts-reminder-enabled",
           N_("Remind me")),
        spin("org.gnome.evolution-data-server.calendar", "contacts-reminder-interval",
             N_("This long before"), 1, 999),
        enum("org.gnome.evolution-data-server.calendar", "contacts-reminder-units",
             N_("Unit"), UNITS),
    )),
    (N_("Default reminder for all events"), None, (
        sw("org.gnome.evolution-data-server.calendar", "defall-reminder-enabled",
           N_("Remind me")),
        spin("org.gnome.evolution-data-server.calendar", "defall-reminder-interval",
             N_("This long before"), 1, 999),
        enum("org.gnome.evolution-data-server.calendar", "defall-reminder-units",
             N_("Unit"), UNITS),
    )),
))
DEFAULT_APPS = page(N_("Default Apps"), (
    (N_("Removable Media"), None, (
        sw("org.gnome.desktop.media-handling", "autorun-never", N_("Media Autostart"),
           invert=True, subtitle=N_("Start apps or prompt when media is connected")),
    )),
))
APPLICATIONS = (
    (None, None, (DEFAULT_APPS,)),
    (N_("App Settings"), None, APPS),
)

# -- what is no GSettings key -------------------------------------------------------
WIFI = (
    (None, None, (
        sw("@wifi", "enabled", N_("Wi-Fi")),
        info("@wifi", "network", N_("Connected to")),
        info("@wifi", "signal", N_("Signal")),
    )),
    on_phone("wifi", N_("Choose and forget networks, hidden networks, hotspot")),
)
TECHNOLOGIES = {"gsm": "2G", "edge": "2G", "umts": "3G", "hspa": "3G", "lte": "4G (LTE)",
                "nr": "5G"}
NETWORK_MODES = {"gsm": N_("Only 2G"), "umts": "3G, 2G", "lte": "4G, 3G, 2G",
                 "nr": "5G, 4G, 3G, 2G"}
REGISTRATION = {"registered": N_("Registered"), "roaming": N_("Roaming"),
                "searching": N_("Searching …"), "denied": N_("Refused by the network"),
                "unregistered": N_("Not registered"), "unknown": N_("Unknown")}


def _sim(schema, title):
    return (title, None, (
        info(schema, "network", N_("Network")),
        info(schema, "status", N_("Status"), REGISTRATION),
        info(schema, "technology", N_("Technology"), TECHNOLOGIES),
        info(schema, "strength", N_("Signal")),
        enum(schema, "TechnologyPreference", N_("Network Mode"), NETWORK_MODES),
        sw(schema, "RoamingAllowed", N_("Data Roaming"),
           subtitle=N_("Use mobile data when roaming")),
    ))


MOBILE = (
    (None, None, (sw("@mobile", "data", N_("Mobile Data")),)),
    _sim("@sim1", N_("SIM 1")),
    _sim("@sim2", N_("SIM 2")),
    on_phone("wwan", N_("Choose the network, access points, SIM lock, eSIM, MMS, data limit")),
)
BLUETOOTH = (
    (None, None, (sw("@bluetooth", "enabled", N_("Bluetooth")),)),
    (N_("Share Audio"), None, (
        enum("org.plinius.auracast", "quality", N_("Quality"), {
            "standard": N_("Standard"), "high": N_("High")}),
        sw("org.plinius.auracast", "public", N_("Without a Password"),
           subtitle=N_("Anyone in range can listen")),
    )),
    on_phone("bluetooth", N_("Pair and remove devices, which of them may read the contacts")),
)
SOUND = (
    (N_("Output"), None, (
        enum("@sound", "output", N_("Output Device"), {}),
        sw("org.gnome.desktop.sound", "allow-volume-above-100-percent", N_("Overamplification"),
           subtitle=N_("Allow volume to exceed 100%, with reduced sound quality")),
    )),
    (N_("Input"), None, (
        enum("@sound", "input", N_("Input Device"), {}),
        scale("@sound", "input-volume", N_("Input Volume"), 0, 1),
    )),
    (N_("Volume Levels"), None, (
        scale("@sound", "role-multimedia", N_("Media"), 0, 1),
        scale("@sound", "role-ringtone", N_("Ringtones"), 0, 1),
        scale("@sound", "role-phone", N_("Calls"), 0, 1),
        scale("@sound", "role-notification", N_("Notifications"), 0, 1),
        scale("@sound", "role-alarm", N_("Alarm Clock"), 0, 1),
        scale("@sound", "role-alert", N_("Alerts"), 0, 1),
    )),
    on_phone("sound", N_("Balance, testing the speakers, alert sound")),
)
MOUSE = (
    (N_("Mouse"), None, (
        sw("org.gnome.desktop.peripherals.mouse", "left-handed", N_("Left-Handed")),
        scale("org.gnome.desktop.peripherals.mouse", "speed", N_("Pointer Speed"), -1, 1),
        sw("org.gnome.desktop.peripherals.mouse", "natural-scroll", N_("Natural Scrolling")),
    )),
    (N_("Touchpad"), None, (
        sw("org.gnome.desktop.peripherals.touchpad", "tap-to-click", N_("Tap to Click")),
        scale("org.gnome.desktop.peripherals.touchpad", "speed", N_("Touchpad Speed"), -1, 1),
        sw("org.gnome.desktop.peripherals.touchpad", "natural-scroll",
           N_("Natural Scrolling")),
        sw("org.gnome.desktop.peripherals.touchpad", "disable-while-typing",
           N_("Disable Touchpad While Typing")),
    )),
    on_phone("mouse", N_("Try the mouse and touchpad settings")),
)
ABOUT = page(N_("About"), (
    (None, None, (
        info("@system", "name", N_("Device Name")),
        info("@system", "model", N_("Model")),
        info("@system", "memory", N_("Memory")),
        info("@system", "storage", N_("Storage")),
        info("@system", "os", N_("Operating System")),
        info("@system", "kernel", N_("Kernel")),
    )),
))
REGION = page(N_("Region & Language"), (
    (None, None, (
        info("@system", "language", N_("Language")),
        info("@system", "formats", N_("Formats")),
    )),
))

# -- GNOME Settings on the Volla Phone Plinius ---------------------------------------
P = {}
P["p-network"] = {"title": N_("Network & VPN"), "icon": "preferences-system-network-symbolic",
                  "groups": (
    (None, None, (
        page(N_("DNS Filter"), (
            (None, None, (sw("@dnsfilter", "Enabled", N_("DNS Filter")),)),
            (N_("What Is Filtered"), None, (
                sw("@dnsfilter", "SharedClients", N_("Hotspot and USB Devices"),
                   subtitle=N_("Devices that use the phone's hotspot or its USB connection")),
                sw("@dnsfilter", "RedirectDns", N_("Apps with a Fixed DNS Server"),
                   subtitle=N_("Questions to another server (like 8.8.8.8) are answered by "
                               "the filter")),
                sw("@dnsfilter", "BlockEncryptedDns", N_("Refuse DNS over TLS"),
                   subtitle=N_("Apps and devices then use plain DNS, which the filter sees")),
            )),
            (N_("Filter Lists"), None, (
                choice("@dnsfilter", "UpdateInterval", N_("Update"), (
                    (0, N_("Never")), (6, N_("Every 6 hours")), (12, N_("Every 12 hours")),
                    (24, N_("Every day")), (72, N_("Every 3 days")), (168, N_("Every week")))),
                sw("@dnsfilter", "UpdateOnMobileData", N_("Also over Mobile Data")),
            )),
            (N_("Query Log"), None, (
                sw("@dnsfilter", "KeepLog", N_("Keep after Restart")),
            )),
        )),
        PROXY,
    )),
    on_phone("network", N_("VPN, wired connections, the DNS filter's lists, rules and log")),
)}
P["p-devices"] = {"title": N_("Connected Devices"), "icon": "computer-symbolic", "groups": (
    (None, None, (
        page(N_("USB"), (
            (None, None, (
                sw("@usb", "Enabled", N_("USB"),
                   subtitle=N_("Computers and devices plugged into the phone can use USB")),
            )),
            (N_("Use USB For"), N_("Sharing only while a computer is connected and the phone is "
                                   "unlocked. Unplugging ends it, so nothing is shared with the "
                                   "next computer by itself."), (
                flag("@usb", "Functions", N_("File Sharing"), "mtp",
                     among=("@usb", "AvailableFunctions"),
                     subtitle=N_("The computer sees the files of your home folder (MTP)")),
                flag("@usb", "Functions", N_("Network"), "ncm",
                     among=("@usb", "AvailableFunctions"),
                     subtitle=N_("A network between the phone and the computer (NCM)")),
                flag("@usb", "Functions", N_("Internet for the Computer"), "gateway",
                     among=("@usb", "AvailableFunctions"),
                     subtitle=N_("The computer goes online through the phone, includes "
                                 "Network")),
                flag("@usb", "Functions", N_("Webcam"), "webcam",
                     among=("@usb", "AvailableFunctions"),
                     subtitle=N_("The computer gets a picture of the phone's camera")),
            )),
            (N_("When Plugging In"), None, (
                sw("@usb", "NetworkOnConnect", N_("Network Right Away"),
                   subtitle=N_("Network with every computer, also while the phone is locked. "
                               "Meant for development.")),
                sw("@usb", "SupplyPowerOnConnect", N_("Power the Connected Device")),
            )),
        )),
        page(N_("Mouse & Touchpad"), MOUSE),
    )),
    (N_("On the Phone"), None, (
        opens("usb", N_("USB")),
        opens("streaming", N_("Streaming"),
              subtitle=N_("TVs and speakers, picture and sound of the mirrored screen")),
        opens("printers", N_("Printers")),
        opens("wacom", N_("Graphics Tablet")),
    )),
)}
P["p-remote"] = {"title": N_("Remote Access"),
                 "icon": "preferences-desktop-remote-desktop-symbolic", "groups": (
    (None, None, (
        page(N_("Desktop over VNC"), (
            (None, None, (
                enum("org.plinius.desktop", "bar-position", N_("Taskbar"), {
                    "top": N_("Top"), "bottom": N_("Bottom")},
                    subtitle=N_("Apps button and open windows, at the top or bottom edge")),
            )),
        ), subtitle=N_("A VNC viewer on another computer gets a desktop with this "
                       "phone's apps")),
        page(N_("File Sharing"), (
            (N_("Security"), None, (
                sw("org.gnome.desktop.file-sharing", "require-password",
                   N_("Require Password"), ("always", "never"),
                   subtitle=N_("Computers sign in as “guest”")),
            )),
        ), subtitle=N_("Share files with other devices on the current network")),
    )),
    on_phone("desktop-vnc", N_("Switch on Desktop over VNC, File Sharing and Secure Shell")),
)}
P["p-nfc"] = {"title": N_("NFC"), "icon": "plinius-nfc-symbolic", "groups": (
    (None, None, (
        sw("@nfc", "enabled", N_("NFC"),
           subtitle=N_("Reads NFC tags and talks to cards and terminals held to the back of "
                       "the phone. It only looks for them while the screen is on.")),
        page(N_("Contact Card"), (
            (N_("Shared Details"), N_("The name always goes out. Anyone who reads the card "
                                      "gets these details."), (
                flag("org.plinius.cardshare", "fields", N_("Phone Numbers"), "phone"),
                flag("org.plinius.cardshare", "fields", N_("Email Addresses"), "email"),
                flag("org.plinius.cardshare", "fields", N_("Organization and Job Title"),
                     "organization"),
                flag("org.plinius.cardshare", "fields", N_("Addresses"), "address"),
                flag("org.plinius.cardshare", "fields", N_("Websites"), "website"),
                flag("org.plinius.cardshare", "fields", N_("Birthday"), "birthday"),
                flag("org.plinius.cardshare", "fields", N_("Notes"), "note"),
                flag("org.plinius.cardshare", "fields", N_("Photo"), "photo",
                     subtitle=N_("Only over NFC, never in the QR code")),
            )),
            (None, N_("NFC and the QR code stop by themselves after this time, or when the "
                      "card was read over NFC."), (
                spin("org.plinius.cardshare", "seconds", N_("Seconds to Share or Receive"),
                     10, 300, 10),
            )),
        )),
    )),
    on_phone("nfc", N_("Choose the contact of the contact card")),
)}
P["p-sharing"] = {"title": N_("Sharing"), "icon": "preferences-system-sharing-symbolic",
                  "groups": (on_phone("sharing", N_("Media Sharing")),)}
P["p-display"] = {"title": N_("Display"), "icon": "preferences-desktop-display-symbolic",
                  "groups": (
    (None, None, (
        sw("org.gnome.settings-daemon.peripherals.touchscreen", "orientation-lock",
           N_("Auto Rotate"), invert=True),
        choice("@sensors", "OrientationSettleTime", N_("Rotation Speed"),
               ((250, N_("Fast")), (500, N_("Normal")), (1000, N_("Slow"))),
               subtitle=N_("How long the phone must be held turned before the screen follows")),
        enum("org.plinius.display", "notch", N_("Notch"), {
            "auto": N_("Automatic"), "none": N_("None"), "left": N_("Left"),
            "center": N_("Center"), "right": N_("Right")},
            subtitle=N_("Top bar icons make room for the camera")),
        NIGHT_LIGHT,
    )),
    (N_("Brightness and Screen Off"), None, (
        sw("org.gnome.settings-daemon.plugins.power", "ambient-enabled",
           N_("Automatic Screen Brightness"),
           subtitle=N_("Adjust screen brightness to the surrounding light")),
        sw("org.gnome.settings-daemon.plugins.power", "idle-dim", N_("Dim Screen"),
           subtitle=N_("Reduce screen brightness when the device is inactive")),
        choice("org.gnome.desktop.session", "idle-delay", N_("Blank Screen Delay"),
               BLANK_DELAYS),
        sw("org.plinius.display", "always-on-display", N_("Always-On Display"),
           subtitle=N_("Time and notifications on the dark screen at low power, not "
                       "during calls")),
    )),
    (N_("Wake Up"), N_("The screen also comes on without the power button. Not while the phone "
                       "is in a pocket."), (
        sw("@wake", "DoubleTap", N_("Double Tap"), requires=("@wake", "HasDoubleTap"),
           subtitle=N_("Tap the dark screen twice")),
        sw("@wake", "Tilt", N_("Tilt"), requires=("@wake", "HasTilt"),
           subtitle=N_("Pick the phone up from lying flat")),
        sw("@wake", "PickUpBrighten", N_("Brighten When Picked Up"),
           requires=("@wake", "HasTilt"),
           subtitle=N_("A dimmed screen gets bright again, the always-on display ends, a dark "
                       "one stays off")),
    )),
    (N_("Touch Screen"), None, (
        sw("@wake", "GloveMode", N_("Higher Sensitivity"), requires=("@wake", "HasGloveMode"),
           subtitle=N_("For gloves and screen protectors")),
        sw("org.plinius.assistant-button", "cover", N_("Flip Cover"),
           subtitle=N_("Closing the cover turns the screen off, opening it turns the screen "
                       "on")),
    )),
    (N_("External Display"), None, (
        enum("org.plinius.desktop", "monitor-mode", N_("What the Monitor Shows"), {
            "desktop": N_("A Desktop of Its Own"), "mirror": N_("The Phone's Screen")}),
    )),
    on_phone("display", N_("Brightness, scale, refresh rate, desktop and resolution of an "
                           "external display")),
)}
P["p-sound"] = {"title": N_("Sound"), "icon": "audio-volume-high-symbolic", "groups": SOUND}
P["p-feedback"] = {"title": N_("Sounds and Vibration"), "icon": "plinius-vibration-symbolic",
                   "groups": (
    (None, None, (
        enum("org.sigxcpu.feedbackd", "profile", N_("Ring profile"), {
            "full": N_("Sound and vibration"), "quiet": N_("Vibration only"),
            "silent": N_("Silent")}),
    )),
    on_phone("feedback", N_("Ringtone, sound and vibration of calls, messages, email and "
                            "alarms, sounds of your own")),
)}
P["p-appearance"] = {"title": N_("Appearance"), "icon": "preferences-desktop-appearance-symbolic",
                     "groups": (
    (None, None, (
        page(N_("Style"), ((None, None, STYLE),)),
        page(N_("Background"), (
            (N_("Animation"), None, (
                enum("org.plinius.ambient", "effect", N_("Effect"), {
                    "none": N_("None"), "snow": N_("Snow"), "dust": N_("Dust in the Light"),
                    "fireflies": N_("Fireflies"), "rain": N_("Rain"),
                    "balls": N_("Rolling Balls"), "water": N_("Water")}, only=True),
                enum("org.plinius.ambient", "density", N_("Amount"), {
                    "low": N_("Low"), "medium": N_("Medium"), "high": N_("High")}),
            )),
        ), special="background", has=("org.gnome.desktop.background", "picture-uri")),
    )),
    (N_("App Overview"), None, (
        sw("org.plinius.display", "app-grid-app-names", N_("App Names"),
           subtitle=N_("Names under the app icons")),
        sw("org.plinius.display", "app-grid-folder-dock", N_("Folders at the Bottom")),
        sw("org.plinius.display", "overview-running-apps", N_("Open Apps at the Bottom"),
           ("bottom", "top")),
        sw("org.plinius.display", "overview-shake", N_("Wobble When Shaken"),
           subtitle=N_("App icons, folders and open apps swing when the phone is shaken")),
        flag("mobi.phosh.shell", "app-filter-mode", N_("Mobile Apps Button"), "adaptive"),
    )),
    on_phone("background", N_("An accent color of your own")),
)}
P["p-speech"] = {"title": N_("Speech Output"), "icon": "plinius-speech-symbolic", "groups": (
    (N_("Speech Rate"), N_("The voice and the speech rate apply to everything the phone "
                           "says."), (
        scale("org.plinius.speech", "rate", N_("Speech Rate"), 0.5, 2.0),
    )),
    (N_("Announcements"), None, (
        sw("org.plinius.speech", "announce-callers", N_("Announce Callers"),
           subtitle=N_("In a Bluetooth headset or headphones, the phone says who is calling "
                       "after the first ring")),
    )),
    on_phone("speech", N_("Choose, download and hear the voices")),
)}
P["p-battery"] = {"title": N_("Battery"), "icon": "battery-symbolic", "groups": (
    (N_("General"), None, (
        sw("org.gnome.desktop.interface", "show-battery-percentage",
           N_("Show Battery Percentage")),
    )),
    (N_("Power Saving"), None, (
        sw("org.gnome.settings-daemon.plugins.power", "power-saver-profile-on-low-battery",
           N_("Automatic Power Saver"),
           subtitle=N_("Turn on power saver mode when battery power is low")),
    )),
    (N_("While Saving Power"), N_("Applies as long as the power saver is on. Afterwards "
                                  "everything is as before."), (
        sw("org.pocketarch.power-saver", "always-on-display-off",
           N_("Turn Off Always-On Display"), subtitle=N_("The screen goes fully dark instead")),
        sw("org.pocketarch.power-saver", "live-background-off",
           N_("Turn Off Animated Background"),
           subtitle=N_("No effects, videos or 360° photos, only the background picture")),
        sw("org.pocketarch.power-saver", "low-refresh-rate", N_("Limit Refresh Rate to 60 Hz"),
           subtitle=N_("Movements look less smooth")),
        sw("org.pocketarch.power-saver", "no-5g", N_("LTE Instead of 5G"),
           subtitle=N_("Mobile data drops out briefly when switching")),
    )),
    (N_("Charging"), None, (
        sw("@charge", "Limit", N_("Limit Charging"), requires=("@charge", "HasLimit"),
           subtitle=N_("Stops before the battery is full, so it lasts longer")),
        sw("@charge", "FastCharge", N_("Fast Charging"), requires=("@charge", "HasFastCharge"),
           subtitle=N_("Charges faster with a suitable charger. The battery gets warmer.")),
        sw("@charge", "ReverseCharge", N_("Battery Share"),
           requires=("@charge", "HasReverseCharge"),
           subtitle=N_("Charges earbuds or a watch on the back of the phone")),
    )),
    on_phone("power", N_("Battery usage and condition, charging")),
)}
P["p-keyboard"] = {"title": N_("Keyboard & Buttons"),
                   "icon": "preferences-desktop-keyboard-symbolic", "groups": (
    (N_("On-Screen Keyboard"), None, (
        sw("org.plinius.dictate", "enabled", N_("Microphone Key")),
        sw("org.plinius.dictate", "apply-corrections", N_("Apply Spoken Corrections"),
           subtitle=N_("“Two cucumbers, no, two peppers” becomes “two peppers”")),
        enum("org.plinius.keyboard", "style", N_("Style"), {
            "glass": N_("Glass"), "original": N_("Original")}),
        sw("org.plinius.keyboard", "word-suggestions", N_("Word Suggestions"),
           subtitle=N_("Suggests words while typing: the most common ones and those you "
                       "type often")),
    )),
    (N_("Input Source Switching"), None, (
        sw("org.gnome.desktop.input-sources", "per-window",
           N_("Switch input sources individually for each window")),
    )),
    on_phone("keyboard", N_("Input sources, shortcuts, speech model, learned words")),
)}
P["p-apps"] = {"title": N_("Apps"), "icon": "preferences-desktop-apps-symbolic",
               "groups": APPLICATIONS + (
    on_phone("applications", N_("Find, install and remove apps, web apps, what each app may "
                                "do")),), "special": "sip"}
P["p-android"] = {"title": N_("Android"), "icon": "plinius-android-symbolic", "groups": (
    on_phone("android", N_("Set up Android, app stores, Google services, storage")),)}
P["p-ai"] = {"title": N_("AI"), "icon": "plinius-ai-symbolic", "groups": (
    (None, None, (
        page(N_("Assistant Button"), (
            (None, N_("“Custom” runs a program or script of your choice."), (
                enum("org.plinius.assistant-button", "short-press", N_("Short Press"),
                     BUTTON_ACTIONS),
                entry("org.plinius.assistant-button", "short-press-command",
                      N_("Command or Script Path (Short Press)")),
                enum("org.plinius.assistant-button", "double-press", N_("Double Press"),
                     BUTTON_ACTIONS),
                entry("org.plinius.assistant-button", "double-press-command",
                      N_("Command or Script Path (Double Press)")),
                enum("org.plinius.assistant-button", "long-press", N_("Long Press"),
                     BUTTON_ACTIONS),
                entry("org.plinius.assistant-button", "long-press-command",
                      N_("Command or Script Path (Long Press)")),
            )),
        ), subtitle=N_("Choose what the assistant button does")),
    )),
    (N_("Conversation"), None, (
        sw("org.plinius.ai", "follow-up-listening", N_("Wait for Follow-up Questions")),
        enum("org.plinius.ai", "address", N_("Form of Address"), {
            "auto": N_("Automatic"), "formal": N_("Formal"), "informal": N_("Informal")},
            subtitle=N_("Automatic answers the way you speak")),
        enum("org.plinius.ai", "language", N_("Language"), {
            "auto": N_("Automatic"), "de": "Deutsch", "en": "English", "fr": "Français",
            "es": "Español"},
            subtitle=N_("Automatic answers in the language you speak")),
        enum("org.plinius.ai", "read-messages", N_("Read Out New Messages"), {
            "off": N_("Off"), "headset": N_("Only with a Headset"), "always": N_("Always")}),
        sw("org.plinius.ai", "lock-screen", N_("On the Lock Screen"),
           subtitle=N_("Time, timer, torch and music also while the phone is locked; "
                       "contacts, calls and appointments only after unlocking")),
    )),
    (N_("Access to Your Data"), None, (
        flag("org.plinius.ai", "data-access", N_("Contacts"), "contacts"),
        flag("org.plinius.ai", "data-access", N_("Calls"), "calls"),
        flag("org.plinius.ai", "data-access", N_("Messages"), "messages"),
        flag("org.plinius.ai", "data-access", N_("Email"), "email"),
        flag("org.plinius.ai", "data-access", N_("Calendar"), "calendar"),
        flag("org.plinius.ai", "data-access", N_("Notifications"), "notifications"),
        flag("org.plinius.ai", "data-access", N_("Music and Podcasts"), "media"),
        flag("org.plinius.ai", "data-access", N_("Files and Photos"), "files"),
    )),
    (N_("Online Sources"), None, (
        flag("org.plinius.ai", "online-sources", N_("Weather"), "weather",
             subtitle=N_("Open-Meteo, with the place you name or the phone's location "
                         "rounded to about a kilometer")),
    )),
    on_phone("ai", N_("Switch the voice assistant on, language models")),
)}
P["p-notifications"] = {"title": N_("Notifications"),
                        "icon": "preferences-system-notifications-symbolic",
                        "groups": NOTIFICATIONS + (on_phone("notifications", None),),
                        "special": "notify_apps"}
P["p-search"] = {"title": N_("Search"), "icon": "preferences-system-search-symbolic",
                 "groups": (
    (N_("Home Screen"), None, (
        sw("org.plinius.display", "notch-search", N_("Search from the Notch"),
           subtitle=N_("Tap the camera notch to search apps, settings, contacts and more")),
        sw("org.plinius.display", "app-grid-search", N_("Search in the App Overview"),
           subtitle=N_("Search field above the apps")),
    )),
) + SEARCH + (on_phone("search", N_("Which apps and folders are searched, their order")),)}
P["p-health"] = {"title": N_("Health"), "icon": "plinius-health-symbolic", "groups": (
    (None, None, (
        page(N_("Screen Time"), WELLBEING),
        page(N_("Steps"), (
            (None, None, (
                sw("org.plinius.steps", "count", N_("Count Steps"),
                   subtitle=N_("Counted by the motion sensor, also while the phone sleeps. The "
                               "steps stay on this phone.")),
                spin("org.plinius.steps", "goal", N_("Daily Goal"), 1000, 50000, 500),
            )),
        )),
    )),
    on_phone("health", N_("Screen time and steps of the last days")),
)}
P["p-lock"] = {"title": N_("Lock & Unlock"), "icon": "system-lock-screen-symbolic",
               "groups": (
    (N_("Screen Lock"), None, (
        sw("org.gnome.desktop.screensaver", "lock-enabled", N_("Automatic Screen Lock"),
           subtitle=N_("Locks the screen after it blanks")),
        choice("org.gnome.desktop.screensaver", "lock-delay",
               N_("Automatic Screen Lock Delay"), PLINIUS_LOCK_DELAYS),
        sw("org.gnome.desktop.notifications", "show-in-lock-screen",
           N_("Lock Screen Notifications")),
        sw("org.gnome.desktop.privacy", "usb-protection", N_("Forbid New USB Devices")),
    )),
    (None, None, (
        sw("mobi.phosh.shell.lockscreen", "shuffle-keypad", N_("Scramble PIN Keypad"),
           subtitle=N_("The digits of the lock screen in a new order each time, so nobody "
                       "learns the PIN from where the finger taps.")),
        sw("org.plinius.display", "lockscreen-camera", N_("Camera on Lock Screen")),
    )),
    on_phone("lock", N_("PIN, pattern, fingerprint, face, wait after wrong PINs")),
)}
P["p-privacy"] = {"title": N_("Privacy"), "icon": "preferences-system-privacy-symbolic",
                  "groups": (
    (N_("System"), None, (LOCATION, FILE_HISTORY, DIAGNOSTICS)),
    (N_("Devices"), None, (CAMERAS,)),
    on_phone("privacy", N_("Permissions of the apps, encrypted calls, automatic connections, "
                           "protected content")),
)}
P["p-security"] = {"title": N_("Security"), "icon": "security-high-symbolic", "groups": (
    on_phone("security", N_("Encryption, access control, the start of the system, known "
                            "vulnerabilities")),
)}
P["p-accounts"] = {"title": N_("Accounts"), "icon": "system-users-symbolic", "groups": (
    (N_("On the Phone"), None, (
        opens("users", N_("Local Accounts"),
              subtitle=N_("Name, picture and PIN, other accounts, reset the phone")),
        opens("online-accounts", N_("Online Accounts"),
              subtitle=N_("Mail, calendar, contacts and files of online services")),
    )),
)}
P["accessibility"] = {"title": N_("Accessibility"),
                      "icon": "preferences-desktop-accessibility-symbolic",
                      "groups": ACCESSIBILITY}
P["p-system"] = {"title": N_("System"), "icon": "preferences-system-symbolic", "groups": (
    (None, None, (ABOUT, DATE_TIME, REGION)),
    (N_("On the Phone"), None, (
        opens("updates", N_("Updates")),
        opens("system", N_("System"),
              subtitle=N_("Language, time zone, Secure Shell, memory and swap, self-test")),
    )),
)}
P["p-wifi"] = {"title": N_("Wi-Fi"), "icon": "network-wireless-symbolic", "groups": WIFI}
P["p-mobile"] = {"title": N_("Mobile Network"), "icon": "network-cellular-symbolic",
                 "groups": MOBILE}
P["p-bluetooth"] = {"title": N_("Bluetooth"), "icon": "bluetooth-symbolic",
                    "groups": BLUETOOTH, "special": "bluetooth"}
P["p-more"] = {"title": N_("More on the Phone"), "icon": "view-more-symbolic", "groups": (),
               "special": "more"}

# -- GNOME Settings as GNOME ships it (the FLX1, other Phosh phones) -----------------
G = {}
G["network"] = {"title": N_("Network"), "icon": "preferences-system-network-symbolic",
                "groups": ((N_("Proxy"), None, (PROXY,)),)}
G["display"] = {"title": N_("Displays"), "icon": "preferences-desktop-display-symbolic",
                "groups": (
    (None, None, (
        sw("org.gnome.settings-daemon.peripherals.touchscreen", "orientation-lock",
           N_("Auto Rotate"), invert=True),
        NIGHT_LIGHT,
    )),
    # FuriOS on the FLX1: its own gestures and sensors
    (N_("Gestures and sensors"), None, (
        sw("io.furios.gesture", "wake-sensor-enabled", N_("Wake by tapping")),
        sw("io.furios.gesture", "tilt-sensor-enabled", N_("Wake by lifting")),
        sw("io.furios.gesture", "glove-mode-enabled", N_("Glove mode"),
           requires=("io.furios.gesture", "glove-mode-supported")),
        sw("io.furios.gesture", "palm-rejection-enabled", N_("Ignore the palm of the hand"),
           requires=("io.furios.gesture", "palm-rejection-supported")),
    )),
)}
G["power"] = {"title": N_("Power"), "icon": "battery-symbolic", "groups": (
    (N_("General"), None, (
        sw("org.gnome.desktop.interface", "show-battery-percentage",
           N_("Show Battery Percentage"),
           subtitle=N_("Show exact charge level in the top bar")),
    )),
    (N_("Power Saving"), None, (
        sw("org.gnome.settings-daemon.plugins.power", "ambient-enabled",
           N_("Automatic Screen Brightness"),
           subtitle=N_("Adjust screen brightness to the surrounding light")),
        sw("org.gnome.settings-daemon.plugins.power", "idle-dim", N_("Dim Screen"),
           subtitle=N_("Reduce screen brightness when the device is inactive")),
        sw("org.gnome.settings-daemon.plugins.power", "power-saver-profile-on-low-battery",
           N_("Automatic Power Saver"),
           subtitle=N_("Turn on power saver mode when battery power is low")),
        choice("org.gnome.desktop.session", "idle-delay", N_("Blank Screen Delay"),
               BLANK_DELAYS),
    )),
    (N_("Automatic Suspend"), None, (
        sw("org.gnome.settings-daemon.plugins.power", "sleep-inactive-battery-type",
           N_("On Battery Power"), ("suspend", "nothing")),
        choice("org.gnome.settings-daemon.plugins.power", "sleep-inactive-battery-timeout",
               N_("Delay"), SUSPEND_DELAYS),
        sw("org.gnome.settings-daemon.plugins.power", "sleep-inactive-ac-type",
           N_("When Plugged In"), ("suspend", "nothing")),
        choice("org.gnome.settings-daemon.plugins.power", "sleep-inactive-ac-timeout",
               N_("Delay"), SUSPEND_DELAYS),
    )),
)}
G["multitasking"] = {"title": N_("Multitasking"),
                     "icon": "preferences-desktop-multitasking-symbolic", "groups": (
    (N_("Screen Edges"), None, (
        sw("org.gnome.desktop.interface", "enable-hot-corners", N_("Hot Corner")),
        sw("org.gnome.mutter", "edge-tiling", N_("Window Resize")),
    )),
    (N_("Workspaces"), None, (
        sw("org.gnome.mutter", "dynamic-workspaces", N_("Dynamic Workspaces"),
           subtitle=N_("Automatically removes empty workspaces")),
        spin("org.gnome.desktop.wm.preferences", "num-workspaces",
             N_("Number of Workspaces"), 1, 36),
    )),
)}
G["appearance"] = {"title": N_("Appearance"), "icon": "preferences-desktop-appearance-symbolic",
                   "groups": ((N_("Style"), None, STYLE), (None, None, (
                       page(N_("Background"), (), special="background",
                            has=("org.gnome.desktop.background", "picture-uri")),)))}
G["apps"] = {"title": N_("Apps"), "icon": "preferences-desktop-apps-symbolic",
             "groups": APPLICATIONS, "special": "sip"}
G["notifications"] = {"title": N_("Notifications"),
                      "icon": "preferences-system-notifications-symbolic",
                      "groups": NOTIFICATIONS, "special": "notify_apps"}
G["search"] = {"title": N_("Search"), "icon": "preferences-system-search-symbolic",
               "groups": SEARCH}
G["wellbeing"] = {"title": N_("Wellbeing"), "icon": "preferences-system-time-symbolic",
                  "groups": WELLBEING}
G["keyboard"] = {"title": N_("Keyboard"), "icon": "preferences-desktop-keyboard-symbolic",
                 "groups": P["p-keyboard"]["groups"][1:2]}
G["privacy"] = {"title": N_("Privacy & Security"), "icon": "preferences-system-privacy-symbolic",
                "groups": (
    (N_("System"), None, (
        page(N_("Screen Lock"), (
            (None, N_("Automatically locking the screen prevents others from accessing the "
                      "device while you're away"), (
                choice("org.gnome.desktop.session", "idle-delay", N_("Blank Screen Delay"),
                       BLANK_DELAYS),
                sw("org.gnome.desktop.screensaver", "lock-enabled",
                   N_("Automatic Screen Lock"),
                   subtitle=N_("Locks the screen after it blanks")),
                choice("org.gnome.desktop.screensaver", "lock-delay",
                       N_("Automatic Screen Lock Delay"), LOCK_DELAYS),
                sw("org.gnome.desktop.notifications", "show-in-lock-screen",
                   N_("Lock Screen Notifications")),
                sw("org.gnome.desktop.privacy", "usb-protection",
                   N_("Forbid New USB Devices")),
            )),
        )),
        LOCATION, FILE_HISTORY, DIAGNOSTICS,
    )),
    (N_("Devices"), None, (CAMERAS,)),
)}
G["system"] = {"title": N_("System"), "icon": "preferences-system-symbolic", "groups": (
    (None, None, (ABOUT, DATE_TIME, REGION, REMOTE_DESKTOP)),
)}
G["wifi"] = {"title": N_("Wi-Fi"), "icon": "network-wireless-symbolic", "groups": WIFI}
G["wwan"] = {"title": N_("Mobile Network"), "icon": "network-cellular-symbolic",
             "groups": MOBILE}
G["bluetooth"] = {"title": N_("Bluetooth"), "icon": "bluetooth-symbolic",
                  "groups": BLUETOOTH, "special": "bluetooth"}
G["sound"] = {"title": N_("Sound"), "icon": "audio-volume-high-symbolic", "groups": SOUND}
G["mouse"] = {"title": N_("Mouse & Touchpad"), "icon": "input-mouse-symbolic", "groups": MOUSE}
G["online-accounts"] = {"title": N_("Online Accounts"), "icon": "system-users-symbolic",
                        "groups": (on_phone("online-accounts", N_(
                            "Mail, calendar, contacts and files of online services")),)}
G["sharing"] = {"title": N_("Sharing"), "icon": "preferences-system-sharing-symbolic",
                "groups": (on_phone("sharing", None),)}
G["printers"] = {"title": N_("Printers"), "icon": "printer-symbolic",
                 "groups": (on_phone("printers", None),)}
G["more"] = {"title": N_("More on the Phone"), "icon": "view-more-symbolic", "groups": (),
             "special": "more"}
# the rest of these panels is on the phone, too
for _pid, _panel_id in (("network", "network"), ("display", "display"), ("power", "power"),
                        ("multitasking", "multitasking"), ("appearance", "background"),
                        ("apps", "applications"), ("notifications", "notifications"),
                        ("search", "search"), ("wellbeing", "wellbeing"),
                        ("keyboard", "keyboard"), ("privacy", "privacy"),
                        ("system", "system")):
    G[_pid]["groups"] += (on_phone(_panel_id, None),)

# -- Phosh Mobile Settings (every Phosh phone) ---------------------------------------
M = {}
M["m-topbar"] = {"title": N_("Top Bar"), "icon": "focus-top-bar-symbolic", "groups": (
    (N_("UI Elements"), None, (
        sw("org.gnome.desktop.interface", "show-battery-percentage",
           N_("Show battery percentage"),
           subtitle=N_("Show exact charge level in the top bar")),
        sw("mobi.phosh.shell", "shell-layout", N_("Avoid notches"), ("device", "none"),
           subtitle=N_("Don't place UI elements beneath notches and display cutouts")),
    )),
)}
M["m-overview"] = {"title": N_("Overview"), "icon": "view-app-grid-symbolic", "groups": (
    (N_("App Filtering and Hiding"), None, (
        flag("mobi.phosh.shell", "app-filter-mode", N_("Set Application Filter Mode"),
             "adaptive", subtitle=N_("Show only mobile apps in the overview")),
    )),
    (N_("Background"), None, (
        sw("org.gnome.desktop.background", "picture-options", N_("Use wallpaper"),
           ("zoom", "none"), not_off=True,
           subtitle=N_("Whether to show a colorful wallpaper")),
    )),
)}
M["m-feedback"] = {"title": N_("Feedback"), "icon": "audio-volume-high-symbolic", "groups": (
    (N_("Feedback Settings"), None, (
        enum("org.sigxcpu.feedbackd", "profile", N_("Feedback profile"), {
            "full": N_("Full"), "quiet": N_("Quiet"), "silent": N_("Silent")},
            subtitle=N_("The global maximum feedback profile")),
        sw("org.sigxcpu.feedbackd", "prefer-flash", N_("Prefer flash"),
           subtitle=N_("Prefer camera flash over status LED when available")),
        sw("mobi.phosh.shell", "quick-silent", N_("Silence by volume button press")),
        scale("org.sigxcpu.feedbackd", "max-haptic-strength", N_("Haptic strength"), 0.0, 1.0),
    )),
    (N_("Screen Wakeup"), None, (
        flag("mobi.phosh.shell.notifications", "wakeup-screen-triggers",
             N_("For every notification"), "any"),
        flag("mobi.phosh.shell.notifications", "wakeup-screen-triggers",
             N_("For urgent notifications"), "urgency"),
        enum("mobi.phosh.shell.notifications", "wakeup-screen-urgency",
             N_("Notification urgency that lights up the screen"), {
                 "low": N_("low"), "normal": N_("normal"), "critical": N_("critical")}),
    )),
)}
M["m-compositor"] = {"title": N_("Compositor"), "icon": "video-display-symbolic", "groups": (
    (N_("Scale down all applications"), N_("Forcibly scale down all applications. Only use "
                                           "this as a last resort."), (
        sw("sm.puri.phoc", "scale-to-fit", N_("Scale down all apps")),
    )),
)}
M["m-lockscreen"] = {"title": N_("Lockscreen"), "icon": "system-lock-screen-symbolic",
                     "groups": (
    (N_("Locking and unlocking"), None, (
        sw("mobi.phosh.shell.lockscreen", "shuffle-keypad", N_("Shuffle keypad"),
           subtitle=N_("Whether to shuffle the numbers on the keypad")),
        sw("mobi.phosh.shell.lockscreen", "require-unlock",
           N_("Require authentication to unlock"),
           subtitle=N_("Require typing PIN or password to unlock the device")),
        spin("org.gnome.desktop.screensaver", "lock-delay", N_("Automatic screen lock delay"),
             0, 3600, 1, subtitle=N_("Seconds from screen blank to screen lock")),
    )),
    (N_("Background"), None, (
        sw("org.gnome.desktop.screensaver", "picture-options", N_("Use wallpaper"),
           ("zoom", "none"), not_off=True,
           subtitle=N_("Whether to show a colorful wallpaper")),
    )),
    (N_("Widgets"), N_("Additional widgets for the lock screen"), (
        flag("mobi.phosh.shell.plugins", "lock-screen", N_("Upcoming events"),
             "upcoming-events"),
        spin("mobi.phosh.plugins.upcoming-events", "days", N_("Days ahead"), 1, 31),
        sw("mobi.phosh.plugins.upcoming-events", "skip-empty",
           N_("Leave out days without events")),
        flag("mobi.phosh.shell.plugins", "lock-screen", N_("Tickets"), "ticket-box"),
        flag("mobi.phosh.shell.plugins", "lock-screen", N_("Emergency information"),
             "emergency-info"),
    )),
)}
M["m-osk"] = {"title": N_("On Screen Keyboard"), "icon": "input-keyboard-symbolic", "groups": (
    (None, None, (
        sw("org.gnome.desktop.a11y.applications", "screen-keyboard-enabled",
           N_("Enable On Screen Keyboard"),
           subtitle=N_("Whether to show the on screen keyboard when needed")),
        choice("mobi.phosh.shell", "osk-unfold-delay", N_("Unfold long-press"),
               ((0.5, N_("short")), (1.0, N_("normal")), (2.0, N_("long")))),
        sw("mobi.phosh.osk", "ignore-hw-keyboards", N_("Ignore hardware keyboard"),
           subtitle=N_("Whether to show the on screen keyboard when a physical keyboard is "
                       "present")),
        flag("mobi.phosh.osk", "osk-features", N_("Key indicator popup"), "key-indicator",
             subtitle=N_("Whether to show a popover indicating the currently pressed key")),
    )),
    (None, None, (
        spin("sm.puri.Squeekboard", "scale-in-vertical-screen-orientation",
             N_("Keyboard height in portrait mode"), 0.5, 2.0, 0.01, 2),
        spin("sm.puri.Squeekboard", "scale-in-horizontal-screen-orientation",
             N_("Keyboard height in landscape mode"), 0.5, 2.0, 0.01, 2),
    )),
    (N_("Scaling"), None, (
        flag("mobi.phosh.osk", "scaling", N_("Add empty space below keys"),
             "bottom-dead-zone"),
    )),
    (N_("Text Completion"), None, (
        flag("mobi.phosh.osk", "completion-mode", N_("Opportunistic word completion"), "hint",
             subtitle=N_("Enable word completion when the app indicates it is useful")),
        flag("mobi.phosh.osk", "completion-mode", N_("Toggle via OSK menu"), "manual",
             subtitle=N_("Allow to toggle word completion via the keyboard's menu button")),
    )),
)}
M["m-alerts"] = {"title": N_("Emergency Alerts"), "icon": "dialog-warning-symbolic",
                 "groups": (
    (None, None, (
        sw("mobi.phosh.shell.cell-broadcast", "enabled", N_("Cell broadcast warnings")),
    )),
)}
M["m-sensors"] = {"title": N_("Sensors"), "icon": "find-location-symbolic", "groups": (
    (N_("High Contrast"), None, (
        sw("mobi.phosh.shell", "automatic-high-contrast", N_("Automatic High Contrast"),
           subtitle=N_("Controlled by the Ambient Light Sensor")),
        spin("mobi.phosh.shell", "automatic-high-contrast-threshold",
             N_("Light intensity threshold"), 0, 1500, 10, unit="lux"),
    )),
)}
M["m-features"] = {"title": N_("Experimental features"), "icon": "applications-science-symbolic",
                   "groups": (
    (N_("Experimental Features"), N_("Features not yet deemed fully stable"), (
        sw("mobi.phosh.shell.emergency-calls", "enabled", N_("Emergency Calls")),
        sw("mobi.phosh.shell", "enable-suspend", N_("Enable suspend via the system menu")),
    )),
)}

QUICK = {"title": N_("Quick settings"), "icon": "emblem-system-symbolic", "special": "quick",
         "groups": ()}
PANELS = {"quick": QUICK}
for _source in (P, G, M):
    for _pid, _panel in _source.items():
        _panel["id"] = _pid
        PANELS[_pid] = _panel
PANELS["quick"]["id"] = "quick"

MOBILE_SETTINGS = (N_("Mobile Settings"), tuple(M))
# hubs of the phone's list that are nothing but rows to the panels above
HUBS = {"connected-devices", "accounts", "assistant", "steps", "wellbeing"}
PLINIUS = (
    (None, ("quick",)),
    (N_("Connections"), ("p-wifi", "p-mobile", "p-bluetooth", "p-network", "p-devices",
                         "p-remote", "p-nfc", "p-sharing")),
    (N_("Phone"), ("p-display", "p-appearance", "p-sound", "p-feedback", "p-speech",
                   "p-battery", "p-keyboard")),
    (N_("Apps"), ("p-apps", "p-android", "p-ai", "p-notifications", "p-search", "p-health")),
    (N_("Security"), ("p-lock", "p-privacy", "p-security", "p-accounts")),
    (N_("System"), ("accessibility", "p-system", "p-more")),
    MOBILE_SETTINGS,
)
# GNOME's list has no headings, only lines between its blocks
GNOME = (
    (None, ("quick",)),
    ("", ("wifi", "network", "wwan", "bluetooth")),
    ("", ("display", "sound", "power", "multitasking", "appearance")),
    ("", ("apps", "notifications", "search", "online-accounts", "sharing", "wellbeing")),
    ("", ("mouse", "keyboard", "printers")),
    ("", ("accessibility", "privacy", "system", "more")),
    MOBILE_SETTINGS,
)


def layout(kind):
    """The panel list for a phone's kind: ((section title, (panel id, ...)), ...);
    a section title "" is a line, None nothing."""
    return PLINIUS if kind == "plinius" else GNOME


def phone_kind(dev):
    """What phone `dev` is, as its agent said (cmd_hello): a key of
    PHONE_NAMES; "phosh" for one not known or not yet connected."""
    kind = (((getattr(dev, "hello", None) or {}).get("phone")) or {}).get("kind")
    return kind if kind in PHONES else "phosh"


def phone_model(dev):
    """The phone's model as its agent named it, else the name of its kind."""
    model = (((getattr(dev, "hello", None) or {}).get("phone")) or {}).get("model")
    return model or PHONE_NAMES[phone_kind(dev)]


def schema_names(schema):
    """The names a schema has had: Phosh 0.59 moved its settings from
    sm.puri.phosh to mobi.phosh.shell, its plugins' to mobi.phosh.plugins.
    The new name first; a phone with an older Phosh has the other."""
    for new, old in (("mobi.phosh.plugins.", "sm.puri.phosh.plugins."),
                     ("mobi.phosh.shell", "sm.puri.phosh")):
        if schema.startswith(new):
            return [schema, old + schema[len(new):]]
    return [schema]


def key_id(schema, key, path=None):
    """How gsettings.get names a key in its answer."""
    return " ".join([schema, key] + ([path] if path else []))


def _keys(groups, out):
    for _title, _desc, rows in groups:
        for kind, schema, key, label, extra, opts in rows:
            if kind == "page":
                _keys(extra, out)
                if opts.get("has") and list(opts["has"]) not in out:
                    out.append(list(opts["has"]))
                continue
            for name in schema_names(schema):
                entry_ = [name, key] + ([opts["path"]] if opts.get("path") else [])
                if entry_ not in out:
                    out.append(entry_)
            for req in (opts.get("requires"), opts.get("among")):
                for name in schema_names(req[0]) if req else ():
                    if [name, req[1]] not in out:
                        out.append([name, req[1]])
    return out


def keys_of(sections):
    """[schema, key(, path)] of every row, subpage and requirement of a
    layout's panels, under each name of their schemas."""
    out = []
    for _title, ids in sections:
        for pid in ids:
            _keys(PANELS[pid].get("groups", ()), out)
    return out


def panels_opened(sections):
    """The panels of the phone's Settings app a layout has a row for."""
    return {key for schema, key, *_path in keys_of(sections) if schema == "@panels"}
