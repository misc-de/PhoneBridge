# SPDX-FileCopyrightText: Copyright (c) 2026 misc-de
# SPDX-License-Identifier: MIT
"""The phone's settings as its own Settings app lays them out, so that the
page looks like the phone: the Volla Phone Plinius has GNOME Settings with
its own panels and sections (PLINIUS), the FLX1 and other Phosh phones
GNOME Settings as GNOME ships it (GNOME). Both have Phosh Mobile Settings
besides, its panels follow under a heading of their own. Only what is a
GSettings key is here - Wi-Fi, Bluetooth, accounts and the like are not.
Each label is the phone's own wording. PhoneBridge's own settings (calls at
the PC, webcam, photo backup ...) are in its preferences (prefs.py).

A panel: {"id", "title", "icon", "groups"} and maybe "special" (a part
that is not a row: "quick", "notify_apps", "sip"). Groups:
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
  page    a row with an arrow to a subpage: schema and key None, extra its
          groups; options "subtitle"
options "subtitle", "requires" (schema, key) that must be true for the row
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

# -- GNOME Settings on the Volla Phone Plinius ---------------------------------------
P = {}
P["p-network"] = {"title": N_("Network & VPN"), "icon": "preferences-system-network-symbolic",
                  "groups": ((N_("Proxy"), None, (PROXY,)),)}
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
)}
P["p-nfc"] = {"title": N_("NFC"), "icon": "plinius-nfc-symbolic", "groups": (
    (None, None, (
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
)}
P["p-display"] = {"title": N_("Display"), "icon": "preferences-desktop-display-symbolic",
                  "groups": (
    (None, None, (
        sw("org.gnome.settings-daemon.peripherals.touchscreen", "orientation-lock",
           N_("Auto Rotate"), invert=True),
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
        )),
    )),
    (N_("App Overview"), None, (
        sw("org.plinius.display", "app-grid-app-names", N_("App Names")),
        sw("org.plinius.display", "app-grid-folder-dock", N_("Folders at the Bottom")),
        sw("org.plinius.display", "overview-running-apps", N_("Open Apps at the Bottom"),
           ("bottom", "top")),
        flag("mobi.phosh.shell", "app-filter-mode", N_("Mobile Apps Button"), "adaptive"),
    )),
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
)}
P["p-keyboard"] = {"title": N_("Keyboard & Buttons"),
                   "icon": "preferences-desktop-keyboard-symbolic", "groups": (
    (N_("On-Screen Keyboard"), None, (
        sw("org.plinius.dictate", "enabled", N_("Microphone Key")),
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
)}
P["p-apps"] = {"title": N_("Apps"), "icon": "preferences-desktop-apps-symbolic",
               "groups": APPLICATIONS, "special": "sip"}
P["p-ai"] = {"title": N_("AI"), "icon": "plinius-ai-symbolic", "groups": (
    (None, None, (
        page(N_("Wake Word"), (
            (None, None, (
                sw("org.plinius.wakeword", "enabled", N_("Wake Word"),
                   subtitle=N_("The microphone listens all the time while the screen is on, "
                               "the phone charges or a car kit is connected; nothing is "
                               "recorded or sent")),
            )),
            (N_("Words"), N_("Two or three words you rarely say otherwise."), (
                entry("org.plinius.wakeword", "phrase", N_("Say")),
            )),
        )),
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
)}
P["p-notifications"] = {"title": N_("Notifications"),
                        "icon": "preferences-system-notifications-symbolic",
                        "groups": NOTIFICATIONS, "special": "notify_apps"}
P["p-search"] = {"title": N_("Search"), "icon": "preferences-system-search-symbolic",
                 "groups": (
    (N_("Home Screen"), None, (
        sw("org.plinius.display", "notch-search", N_("Search from the Notch"),
           subtitle=N_("Tap the camera notch to search apps, settings, contacts and more")),
        sw("org.plinius.display", "app-grid-search", N_("Search in the App Overview"),
           subtitle=N_("Search field above the apps")),
    )),
) + SEARCH}
P["p-wellbeing"] = {"title": N_("Wellbeing"), "icon": "preferences-system-time-symbolic",
                    "groups": WELLBEING}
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
    )),
)}
P["p-privacy"] = {"title": N_("Privacy"), "icon": "preferences-system-privacy-symbolic",
                  "groups": (
    (N_("System"), None, (LOCATION, FILE_HISTORY, DIAGNOSTICS)),
    (N_("Devices"), None, (CAMERAS,)),
)}
P["accessibility"] = {"title": N_("Accessibility"),
                      "icon": "preferences-desktop-accessibility-symbolic",
                      "groups": ACCESSIBILITY}
P["p-system"] = {"title": N_("System"), "icon": "preferences-system-symbolic", "groups": (
    (None, None, (DATE_TIME,)),
)}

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
                   "groups": ((N_("Style"), None, STYLE),)}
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
    (None, None, (DATE_TIME, REMOTE_DESKTOP)),
)}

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
PLINIUS = (
    (None, ("quick",)),
    (N_("Connections"), ("p-network", "p-remote", "p-nfc")),
    (N_("Phone"), ("p-display", "p-appearance", "p-speech", "p-battery", "p-keyboard")),
    (N_("Apps"), ("p-apps", "p-ai", "p-notifications", "p-search", "p-wellbeing")),
    (N_("Security"), ("p-lock", "p-privacy")),
    (N_("System"), ("accessibility", "p-system")),
    MOBILE_SETTINGS,
)
# GNOME's list has no headings, only lines between its blocks
GNOME = (
    (None, ("quick",)),
    ("", ("network",)),
    ("", ("display", "power", "multitasking", "appearance")),
    ("", ("apps", "notifications", "search", "wellbeing")),
    ("", ("keyboard",)),
    ("", ("accessibility", "privacy", "system")),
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
                continue
            for name in schema_names(schema):
                entry_ = [name, key] + ([opts["path"]] if opts.get("path") else [])
                if entry_ not in out:
                    out.append(entry_)
            req = opts.get("requires")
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
