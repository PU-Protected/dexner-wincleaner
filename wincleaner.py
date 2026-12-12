"""
Dexner Ultimate Tool v2.1
Komplexny nastroj pre opravu, cistenie a optimalizaciu Windows.
Jazyky: CZ, SK, ENG, RU, DE, PL (vyber pri spusteni).
"""

import customtkinter as ctk
from tkinter import messagebox
import subprocess
import platform
import os
import ctypes
import sys
# ---------- DPI AWARENESS (musi byt PRED vytvorenim okna) ----------
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)  # PROCESS_SYSTEM_DPI_AWARE
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

import shutil
import threading
import time
import json
import re
import urllib.request
import socket
import winreg
import tempfile
from datetime import datetime

# ---------- TICKET IMPORT ----------
try:
    import ticket
    TICKET_AVAILABLE = True
except ImportError:
    TICKET_AVAILABLE = False

# ---------- UPDATER IMPORT ----------
try:
    from updater import Updater
    from update_window import UpdateWindow
    UPDATER_AVAILABLE = True
except ImportError:
    UPDATER_AVAILABLE = False

# ---------- ADMIN IMPORT ----------
try:
    import admin as admin_module
    ADMIN_AVAILABLE = True
except ImportError:
    ADMIN_AVAILABLE = False

# ---------- ADMIN CHECK ----------
def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

if not is_admin():
    ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, " ".join(sys.argv), None, 1)
    sys.exit()

# ---------- CONFIG ----------
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

# ---------- AUTO-SCALING PODLA DPI (4K monitory) ----------
try:
    import tkinter as _tk
    _root = _tk.Tk()
    _dpi = _root.winfo_fpixels('1i')
    _root.destroy()
    _scale = _dpi / 96.0  # 96 DPI = 100%
    if _scale > 1.0:
        ctk.set_widget_scaling(min(_scale, 2.0))
        ctk.set_window_scaling(min(_scale, 2.0))
except Exception:
    pass

APP_NAME = "Dexner Ultimate Tool"
APP_VERSION = "v2.3"
GITHUB_REPO = "PU-Protected/dexner-wincleaner"
ACCENT = "#00d4ff"
ACCENT_HOVER = "#00a8cc"
BG_DARK = "#0a0e1a"
BG_PANEL = "#131829"
BG_CARD = "#1a2036"
TEXT_MAIN = "#e6f1ff"
TEXT_DIM = "#7a8ba8"
SUCCESS_GREEN = "#2ed573"
ERROR_RED = "#ff4757"
WARNING_YELLOW = "#feca57"
OWNER_GOLD = "#feca57"
ADMIN_PURPLE = "#a29bfe"


# ---------- JAZYKY (preklady su v i18n.py) ----------
from i18n import (LANGUAGES, LANG_NAMES, t, set_language, get_language,
                  load_saved_language, save_language)


class LanguageSelector(ctk.CTk):
    """Okno na vyber jazyka - zobrazi sa pri kazdom spusteni."""

    def __init__(self, last_lang=None):
        super().__init__()
        self.selected = None
        self.title(f"{APP_NAME} — Language")
        self.configure(fg_color=BG_DARK)
        self.resizable(False, False)

        w, h = 520, 480
        x = (self.winfo_screenwidth() // 2) - (w // 2)
        y = (self.winfo_screenheight() // 2) - (h // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")

        ctk.CTkLabel(self, text="⚡ DEXNER", font=("Segoe UI", 24, "bold"),
                     text_color=ACCENT).pack(pady=(30, 0))
        ctk.CTkLabel(self, text="Ultimate Tool", font=("Segoe UI", 13),
                     text_color=TEXT_DIM).pack(pady=(0, 0))

        ctk.CTkLabel(self, text="🌐 Choose your language", font=("Segoe UI", 18, "bold"),
                     text_color=TEXT_MAIN).pack(pady=(28, 4))
        ctk.CTkLabel(self, text="Vyber jazyk · Vyberte jazyk · Выберите язык\nSprache wählen · Wybierz język",
                     font=("Segoe UI", 11), text_color=TEXT_DIM,
                     justify="center").pack(pady=(0, 22))

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(padx=30, fill="x")
        grid.grid_columnconfigure((0, 1), weight=1, uniform="col")

        for i, (code, short, name) in enumerate(LANGUAGES):
            is_last = (code == last_lang)
            btn = ctk.CTkButton(
                grid, text=f"{short}   {name}", height=54, corner_radius=10,
                fg_color=ACCENT if is_last else BG_CARD,
                hover_color=ACCENT_HOVER if is_last else BG_PANEL,
                text_color=BG_DARK if is_last else TEXT_MAIN,
                border_width=1, border_color="#2a3352",
                font=("Segoe UI", 14, "bold"),
                command=lambda c=code: self.choose(c))
            btn.grid(row=i // 2, column=i % 2, padx=6, pady=6, sticky="ew")

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(100, self.focus_force)

    def choose(self, code):
        self.selected = code
        self.destroy()

    def on_close(self):
        self.selected = None
        self.destroy()


# ---------- DETEKCIA WINDOWS ----------
def get_windows_info():
    ver = platform.version()
    release = platform.release()
    try:
        build = int(ver.split('.')[-1])
    except:
        build = 0
    if release == "10":
        if build >= 22000:
            return "Windows 11", build
        else:
            return "Windows 10", build
    return f"Windows {release}", build


def windows_build():
    """Cislo buildu Windows (0 ak sa neda precitat)."""
    try:
        return int(platform.version().split(".")[-1])
    except Exception:
        return 0


def is_win11():
    """True na Windows 11 (build 22000 a viac)."""
    return windows_build() >= 22000


# ---------- ZOZNAM BLOATWARE ----------
BLOATWARE = [
    "Microsoft.3DBuilder", "Microsoft.BingNews", "Microsoft.BingWeather",
    "Microsoft.GetHelp", "Microsoft.Getstarted", "Microsoft.Messaging",
    "Microsoft.MicrosoftOfficeHub", "Microsoft.MicrosoftSolitaireCollection",
    "Microsoft.MixedReality.Portal", "Microsoft.OneConnect", "Microsoft.People",
    "Microsoft.Print3D", "Microsoft.SkypeApp", "Microsoft.WindowsAlarms",
    "Microsoft.WindowsFeedbackHub", "Microsoft.WindowsMaps", "Microsoft.XboxApp",
    "Microsoft.XboxGameOverlay", "Microsoft.XboxGamingOverlay",
    "Microsoft.XboxIdentityProvider", "Microsoft.XboxSpeechToTextOverlay",
    "Microsoft.YourPhone", "Microsoft.ZuneMusic", "Microsoft.ZuneVideo",
    "Microsoft.MicrosoftStickyNotes", "Microsoft.Todos",
    "Microsoft.PowerAutomateDesktop", "Microsoft.WindowsSoundRecorder",
    "MicrosoftTeams", "Clipchamp.Clipchamp", "Microsoft.549981C3F5F10",
]


# ---------- POMOCNÉ ----------
def run_ps(cmd):
    """Spusti PowerShell prikaz."""
    return subprocess.run(
        ["powershell", "-NoProfile", "-Command", cmd],
        capture_output=True, text=True, creationflags=0x08000000
    )


def run_cmd(cmd):
    """Spusti CMD prikaz."""
    return subprocess.run(
        cmd, shell=True, capture_output=True, text=True,
        creationflags=0x08000000
    )


def run_args(args):
    """Spusti program s argumentmi (bez shell citovania)."""
    return subprocess.run(
        args, capture_output=True, text=True, creationflags=0x08000000
    )


# Sluzby, ktore hry a bezny beh Windows nepotrebuju.
UNNEEDED_SERVICES = [
    "RemoteRegistry", "MapsBroker", "RetailDemo", "lfsvc", "WerSvc",
    "Fax", "WMPNetworkSvc", "PcaSvc", "RemoteAccess", "TrkWks",
]

# Predvolene start typy sluzieb (pre tlacidlo Obnovit).
SERVICE_DEFAULTS = {
    "DiagTrack": "auto",
    "dmwappushservice": "demand",
    "RemoteRegistry": "demand",
    "MapsBroker": "delayed-auto",
    "RetailDemo": "demand",
    "lfsvc": "demand",
    "WerSvc": "demand",
    "Fax": "demand",
    "WMPNetworkSvc": "demand",
    "PcaSvc": "demand",
    "RemoteAccess": "demand",
    "TrkWks": "auto",
}

# Naplanovane ulohy telemetrie.
TELEMETRY_TASKS = [
    r"Microsoft\Windows\Application Experience\Microsoft Compatibility Appraiser",
    r"Microsoft\Windows\Application Experience\ProgramDataUpdater",
    r"Microsoft\Windows\Application Experience\StartupAppTask",
    r"Microsoft\Windows\Feedback\Siuf\DmClient",
    r"Microsoft\Windows\Feedback\Siuf\DmClientOnScenarioDownload",
    r"Microsoft\Windows\Customer Experience Improvement Program\Consolidator",
    r"Microsoft\Windows\Customer Experience Improvement Program\UsbCeip",
    r"Microsoft\Windows\Autochk\Proxy",
    r"Microsoft\Windows\Windows Error Reporting\QueueReporting",
]


def get_load():
    """Vrati (CPU %, RAM %) jednym PowerShell volanim."""
    ps = ('$cpu = (Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average; '
          '$os = Get-CimInstance Win32_OperatingSystem; '
          '$total = (Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory; '
          '$used = [math]::Round((1 - ($os.FreePhysicalMemory * 1024 / $total)) * 100); '
          'Write-Output "$cpu|$used"')
    try:
        out = run_ps(ps).stdout.strip()
        cpu_text, ram_text = out.split("|", 1)
        return int(float(cpu_text)), int(ram_text)
    except Exception:
        return 0, 0
# ---------- APP ----------
class WinCleaner(ctk.CTk):
    def __init__(self, user_email=None):
        super().__init__()
        self.user_email = user_email or "host"
        self.title(f"{APP_NAME} {APP_VERSION} — {self.user_email}")
        self.geometry("1200x750")
        self.configure(fg_color=BG_DARK)
        self.resizable(True, True)

        self.bloatware_vars = {}
        self.is_admin_user = False
        self.is_owner_user = False
        self.user_role = "consumer"

        self.build_ui()
        self.start_win_detection()
        self.check_admin_status()

    def build_ui(self):
        # Sidebar
        self.sidebar = ctk.CTkFrame(self, width=230, fg_color=BG_PANEL, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(self.sidebar, text="⚡ DEXNER", font=("Segoe UI", 22, "bold"),
                     text_color=ACCENT).pack(pady=(30, 5))
        ctk.CTkLabel(self.sidebar, text="Ultimate Tool", font=("Segoe UI", 13),
                     text_color=TEXT_DIM).pack(pady=(0, 5))

        user_frame = ctk.CTkFrame(self.sidebar, fg_color=BG_CARD, corner_radius=8)
        user_frame.pack(fill="x", padx=15, pady=(0, 20))
        ctk.CTkLabel(user_frame, text=f"👤 {self.user_email[:20]}",
                     font=("Segoe UI", 10), text_color=TEXT_MAIN,
                     anchor="w").pack(fill="x", padx=10, pady=6)

        self.nav_buttons = {}
        # (interne ID stranky, ikona, kluc prekladu)
        items = [
            ("Dashboard", "📊", "nav_dashboard"),
            ("Cleaner", "🧹", "nav_cleaner"),
            ("Debloat", "📦", "nav_debloat"),
            ("Performance", "⚡", "nav_performance"),
            ("Gaming", "🎮", "nav_gaming"),
            ("Tweaks", "🧰", "nav_tweaks"),
            ("Network", "🌐", "nav_network"),
            ("System Info", "💻", "nav_sysinfo"),
            ("Log", "📜", "nav_log"),
            ("Support", "🎫", "nav_support"),
            ("Profile", "👤", "nav_profile"),
            ("Settings", "⚙️", "nav_settings"),
        ]

        for page_id, icon, key in items:
            btn = ctk.CTkButton(self.sidebar, text=f"{icon}  {t(key)}", anchor="w",
                                fg_color="transparent", hover_color=BG_CARD,
                                text_color=TEXT_MAIN, font=("Segoe UI", 13),
                                command=lambda n=page_id: self.switch_page(n))
            btn.pack(fill="x", padx=15, pady=2)
            self.nav_buttons[page_id] = btn

        # Status dole
        self.status_frame = ctk.CTkFrame(self.sidebar, fg_color=BG_CARD, corner_radius=10)
        self.status_frame.pack(side="bottom", fill="x", padx=15, pady=15)

        self.win_label = ctk.CTkLabel(self.status_frame, text=t("detecting"),
                                       font=("Consolas", 10), text_color=TEXT_DIM)
        self.win_label.pack(anchor="w", padx=10, pady=(8, 0))

        self.cpu_label = ctk.CTkLabel(self.status_frame, text="CPU: --%",
                                       font=("Consolas", 10), text_color=TEXT_DIM)
        self.cpu_label.pack(anchor="w", padx=10)

        self.ram_label = ctk.CTkLabel(self.status_frame, text="RAM: --%",
                                       font=("Consolas", 10), text_color=TEXT_DIM)
        self.ram_label.pack(anchor="w", padx=10, pady=(0, 8))

        # Main area
        self.main_area = ctk.CTkFrame(self, fg_color=BG_DARK, corner_radius=0)
        self.main_area.pack(side="right", fill="both", expand=True)

        self.pages = {}
        self.create_dashboard_page()
        self.create_cleaner_page()
        self.create_debloat_page()
        self.create_performance_page()
        self.create_gaming_page()
        self.create_tweaks_page()
        self.create_network_page()
        self.create_sysinfo_page()
        self.create_log_page()
        self.create_support_page()
        self.create_profile_page()
        self.create_settings_page()

        self.switch_page("Dashboard")

    def check_admin_status(self):
        if not ADMIN_AVAILABLE:
            self.user_role = "consumer"
            self.refresh_profile()
            self.load_profile_location()
            return

        def run():
            try:
                self.is_admin_user = admin_module.is_admin(self.user_email)
                self.is_owner_user = admin_module.is_owner(self.user_email)

                if self.is_owner_user:
                    self.user_role = "owner"
                elif self.is_admin_user:
                    self.user_role = "admin"
                else:
                    self.user_role = "consumer"

                self.after(0, self.on_admin_checked)
            except Exception as e:
                print(f"[ERROR] Admin check: {e}")
                self.after(0, self.on_admin_checked)

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def on_admin_checked(self):
        if self.is_admin_user:
            self.create_admin_page()

            admin_btn = ctk.CTkButton(self.sidebar, text=f"👑  {t('nav_admin')}", anchor="w",
                                       fg_color="transparent", hover_color=BG_CARD,
                                       text_color=OWNER_GOLD, font=("Segoe UI", 13),
                                       command=lambda: self.switch_page("Admin"))
            admin_btn.pack(fill="x", padx=15, pady=2)
            self.nav_buttons["Admin"] = admin_btn

            admin_btn.pack_forget()
            admin_btn.pack(fill="x", padx=15, pady=2, before=self.nav_buttons["Settings"])

        self.refresh_profile()
        self.load_profile_location()

    def switch_page(self, name):
        for page in self.pages.values():
            page.pack_forget()
        self.pages[name].pack(fill="both", expand=True)
        for n, btn in self.nav_buttons.items():
            selected = (n == name)
            btn.configure(
                fg_color=ACCENT if selected else "transparent",
                text_color=BG_DARK if selected else (OWNER_GOLD if n == "Admin" else TEXT_MAIN))

    # ---------- DASHBOARD ----------
    def create_dashboard_page(self):
        page = ctk.CTkFrame(self.main_area, fg_color=BG_DARK, corner_radius=0)
        self.pages["Dashboard"] = page

        ctk.CTkLabel(page, text=f"📊 {t('nav_dashboard')}", font=("Segoe UI", 26, "bold"),
                     text_color=TEXT_MAIN).pack(anchor="w", padx=30, pady=(30, 5))
        ctk.CTkLabel(page, text=t("dash_sub"),
                     font=("Segoe UI", 12), text_color=TEXT_DIM).pack(anchor="w", padx=30, pady=(0, 20))

        cards = ctk.CTkFrame(page, fg_color="transparent")
        cards.pack(fill="x", padx=30, pady=10)

        self.dash_cards = {}
        card_data = [
            ("windows", "🪟", "Windows", "#00d4ff"),
            ("cpu", "🔥", "CPU", "#ff6b6b"),
            ("ram", "🧠", "RAM", "#00d4ff"),
            ("disk", "💾", t("card_disk"), "#2ed573"),
        ]

        for key, icon, label, color in card_data:
            c = ctk.CTkFrame(cards, fg_color=BG_CARD, corner_radius=12, height=120)
            c.pack(side="left", expand=True, fill="both", padx=5)
            c.pack_propagate(False)
            ctk.CTkLabel(c, text=f"{icon} {label}", font=("Segoe UI", 12, "bold"),
                         text_color=color).pack(anchor="w", padx=15, pady=(15, 5))
            val = ctk.CTkLabel(c, text="--", font=("Segoe UI", 18, "bold"),
                                text_color=TEXT_MAIN)
            val.pack(anchor="w", padx=15)
            self.dash_cards[key] = val

        ctk.CTkLabel(page, text=f"⚡ {t('quick_actions')}", font=("Segoe UI", 16, "bold"),
                     text_color=TEXT_MAIN).pack(anchor="w", padx=30, pady=(30, 10))

        quick = ctk.CTkFrame(page, fg_color="transparent")
        quick.pack(fill="x", padx=30)

        ctk.CTkButton(quick, text=f"🧹 {t('btn_quick_clean')}", height=45,
                      fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=BG_DARK,
                      font=("Segoe UI", 13, "bold"),
                      command=self.quick_clean).pack(side="left", fill="x", expand=True, padx=(0, 5))

        ctk.CTkButton(quick, text=f"🌐 {t('net_reset')}", height=45,
                      fg_color=WARNING_YELLOW, hover_color="#e0b040", text_color=BG_DARK,
                      font=("Segoe UI", 13, "bold"),
                      command=self.network_full_reset).pack(side="left", fill="x", expand=True, padx=(0, 5))

        ctk.CTkButton(quick, text=f"⚡ {t('perf_boost')}", height=45,
                      fg_color=SUCCESS_GREEN, hover_color="#26b562", text_color="white",
                      font=("Segoe UI", 13, "bold"),
                      command=self.performance_boost).pack(side="left", fill="x", expand=True)

    def quick_clean(self):
        self.log_a("log_quick_clean")
        self.clean_temp()
        self.empty_recycle_bin()
        self.flush_dns()

    # ---------- CLEANER ----------
    def create_cleaner_page(self):
        page = ctk.CTkFrame(self.main_area, fg_color=BG_DARK, corner_radius=0)
        self.pages["Cleaner"] = page

        ctk.CTkLabel(page, text=f"🧹 {t('cleaner_title')}", font=("Segoe UI", 26, "bold"),
                     text_color=TEXT_MAIN).pack(anchor="w", padx=30, pady=(30, 5))
        ctk.CTkLabel(page, text=t("cleaner_sub"),
                     font=("Segoe UI", 12), text_color=TEXT_DIM).pack(anchor="w", padx=30, pady=(0, 20))

        scroll = ctk.CTkScrollableFrame(page, fg_color=BG_DARK)
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        tools = [
            (f"🗑️ {t('c_temp_title')}", t("c_temp_desc"), f"🧹 {t('btn_clean')}", ACCENT, BG_DARK, self.clean_temp),
            (f"♻️ {t('c_bin_title')}", t("c_bin_desc"), f"🗑️ {t('btn_empty')}", WARNING_YELLOW, BG_DARK, self.empty_recycle_bin),
            (f"📦 {t('c_prefetch_title')}", t("c_prefetch_desc"), f"📦 {t('btn_clean')}", ACCENT, BG_DARK, self.clean_prefetch),
            (f"🌐 {t('c_dns_title')}", t("c_dns_desc"), f"🌐 {t('btn_flush')}", ACCENT, BG_DARK, self.flush_dns),
            (f"🖼️ {t('c_thumb_title')}", t("c_thumb_desc"), f"🖼️ {t('btn_clean')}", ACCENT, BG_DARK, self.clean_thumbnails),
            (f"📥 {t('c_wu_title')}", t("c_wu_desc"), f"📥 {t('btn_clean')}", WARNING_YELLOW, BG_DARK, self.clean_windows_update),
            (f"🌐 {t('c_browser_title')}", t("c_browser_desc"), f"🌐 {t('btn_clean')}", ACCENT, BG_DARK, self.clean_browser_cache),
            (f"💾 {t('c_restore_title')}", t("c_restore_desc"), f"💾 {t('btn_create')}", SUCCESS_GREEN, "white", self.create_restore_point),
            (f"🔄 {t('c_explorer_title')}", t("c_explorer_desc"), f"🔄 {t('btn_restart')}", BG_PANEL, TEXT_MAIN, self.restart_explorer),
        ]

        for title, desc, btn_text, btn_color, txt_color, cmd in tools:
            card = ctk.CTkFrame(scroll, fg_color=BG_CARD, corner_radius=12)
            card.pack(fill="x", padx=10, pady=6)

            left = ctk.CTkFrame(card, fg_color="transparent")
            left.pack(side="left", fill="both", expand=True, padx=20, pady=12)

            ctk.CTkLabel(left, text=title, font=("Segoe UI", 14, "bold"),
                         text_color=TEXT_MAIN).pack(anchor="w")
            ctk.CTkLabel(left, text=desc, font=("Segoe UI", 11),
                         text_color=TEXT_DIM).pack(anchor="w")

            ctk.CTkButton(card, text=btn_text, width=160, height=38,
                          fg_color=btn_color, hover_color=ACCENT_HOVER if btn_color == ACCENT else BG_DARK,
                          text_color=txt_color, font=("Segoe UI", 12, "bold"),
                          command=cmd).pack(side="right", padx=20)

    def clean_temp(self):
        self.log_a("log_clean_temp")

        def run():
            paths = [
                os.environ.get("TEMP", ""),
                os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "Temp"),
                os.path.join(os.environ.get("LOCALAPPDATA", ""), "Temp"),
            ]
            deleted = 0
            for p in paths:
                if not p or not os.path.exists(p):
                    continue
                for root_dir, dirs, files in os.walk(p, topdown=False):
                    for f in files:
                        try:
                            os.remove(os.path.join(root_dir, f))
                            deleted += 1
                        except Exception:
                            pass

            self.after(0, lambda: self.log_ok("ok_temp_deleted", n=deleted))
            self.after(0, lambda: messagebox.showinfo(t("msg_done"), t("ok_temp_deleted", n=deleted)))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def empty_recycle_bin(self):
        self.log_a("log_empty_bin")

        def run():
            run_ps("Clear-RecycleBin -Force -ErrorAction SilentlyContinue")
            self.after(0, lambda: self.log_ok("ok_bin_emptied"))
            self.after(0, lambda: messagebox.showinfo("OK", t("ok_bin_emptied")))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def clean_prefetch(self):
        self.log_a("log_clean_prefetch")

        def run():
            prefetch = os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "Prefetch")
            deleted = 0
            if os.path.exists(prefetch):
                for f in os.listdir(prefetch):
                    try:
                        full = os.path.join(prefetch, f)
                        if os.path.isfile(full) and f.endswith(".pf"):
                            os.remove(full)
                            deleted += 1
                    except Exception:
                        pass
            self.after(0, lambda: self.log_ok("ok_prefetch_deleted", n=deleted))
            self.after(0, lambda: messagebox.showinfo(t("msg_done"), t("ok_prefetch_deleted", n=deleted)))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def flush_dns(self):
        self.log_a("log_flush_dns")

        def run():
            run_cmd("ipconfig /flushdns")
            self.after(0, lambda: self.log_ok("ok_dns_flushed"))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def clean_thumbnails(self):
        self.log_a("log_clean_thumbs")

        def run():
            path = os.path.join(os.environ.get("LOCALAPPDATA", ""),
                                 "Microsoft", "Windows", "Explorer")
            deleted = 0
            if os.path.exists(path):
                for f in os.listdir(path):
                    if f.startswith("thumbcache") and f.endswith(".db"):
                        try:
                            os.remove(os.path.join(path, f))
                            deleted += 1
                        except Exception:
                            pass
            self.after(0, lambda: self.log_ok("ok_thumbs_deleted", n=deleted))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def clean_windows_update(self):
        self.log_a("log_clean_wu")

        def run():
            run_ps("Stop-Service wuauserv -Force -ErrorAction SilentlyContinue")
            path = os.path.join(os.environ.get("SystemRoot", "C:\\Windows"),
                                 "SoftwareDistribution", "Download")
            deleted = 0
            if os.path.exists(path):
                for root_dir, dirs, files in os.walk(path, topdown=False):
                    for f in files:
                        try:
                            os.remove(os.path.join(root_dir, f))
                            deleted += 1
                        except Exception:
                            pass
            run_ps("Start-Service wuauserv -ErrorAction SilentlyContinue")
            self.after(0, lambda: self.log_ok("ok_wu_deleted", n=deleted))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def clean_browser_cache(self):
        self.log_a("log_clean_browser")

        def run():
            local = os.environ.get("LOCALAPPDATA", "")
            appdata = os.environ.get("APPDATA", "")
            paths = []

            # Chromium prehliadace - iba cache priecinky, nie profily (hesla, zalozky).
            for browser in ("Google\\Chrome\\User Data",
                            "Microsoft\\Edge\\User Data",
                            "BraveSoftware\\Brave-Browser\\User Data"):
                user_data = os.path.join(local, browser)
                if not os.path.isdir(user_data):
                    continue
                for profile in os.listdir(user_data):
                    if profile != "Default" and not profile.startswith("Profile "):
                        continue
                    base = os.path.join(user_data, profile)
                    for sub in ("Cache", "Code Cache", "GPUCache", "Service Worker\\CacheStorage"):
                        paths.append(os.path.join(base, sub))

            # Firefox - iba cache, NIE cely profil (hesla, zalozky, historia).
            profiles = os.path.join(appdata, "Mozilla", "Firefox", "Profiles")
            if os.path.isdir(profiles):
                for profile in os.listdir(profiles):
                    base = os.path.join(profiles, profile)
                    if not os.path.isdir(base):
                        continue
                    for sub in ("cache2", "startupCache", "thumbnails"):
                        paths.append(os.path.join(base, sub))

            deleted = 0
            for p in paths:
                if not p or not os.path.isdir(p):
                    continue
                for root_dir, dirs, files in os.walk(p, topdown=False):
                    for f in files:
                        try:
                            os.remove(os.path.join(root_dir, f))
                            deleted += 1
                        except Exception:
                            pass
            self.after(0, lambda: self.log_ok("ok_browser_deleted", n=deleted))
            self.after(0, lambda: messagebox.showinfo(t("msg_done"), t("ok_browser_deleted", n=deleted)))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def create_restore_point(self):
        self.log_a("log_restore")

        def run():
            r = run_ps('Checkpoint-Computer -Description "Dexner Ultimate Tool" -RestorePointType "MODIFY_SETTINGS"')
            if r.returncode == 0:
                self.after(0, lambda: self.log_ok("ok_restore"))
                self.after(0, lambda: messagebox.showinfo("OK", t("ok_restore")))
            else:
                self.after(0, lambda: self.log_err("err_restore"))
                self.after(0, lambda: messagebox.showwarning(t("msg_warning"), t("warn_restore")))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def restart_explorer(self):
        self.log_a("log_explorer")

        def run():
            run_ps("Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue")
            self.after(0, lambda: self.log_ok("ok_explorer"))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    # ---------- DEBLOAT ----------
    def create_debloat_page(self):
        page = ctk.CTkFrame(self.main_area, fg_color=BG_DARK, corner_radius=0)
        self.pages["Debloat"] = page

        header = ctk.CTkFrame(page, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 5))

        ctk.CTkLabel(header, text=f"📦 {t('nav_debloat')}", font=("Segoe UI", 26, "bold"),
                     text_color=TEXT_MAIN).pack(side="left")

        ctk.CTkButton(header, text=f"🔄 {t('btn_load_list')}", fg_color=ACCENT,
                      hover_color=ACCENT_HOVER, text_color=BG_DARK,
                      font=("Segoe UI", 12, "bold"), height=35,
                      command=self.load_bloatware).pack(side="right")

        ctk.CTkLabel(page, text=t("debloat_sub"),
                     font=("Segoe UI", 12), text_color=TEXT_DIM).pack(anchor="w", padx=30, pady=(0, 15))

        quick = ctk.CTkFrame(page, fg_color="transparent")
        quick.pack(fill="x", padx=30, pady=(0, 10))

        ctk.CTkButton(quick, text=f"✅ {t('btn_select_all')}", width=170, height=32,
                      fg_color=BG_CARD, hover_color=BG_PANEL, text_color=TEXT_MAIN,
                      font=("Segoe UI", 11), command=self.bloat_select_all).pack(side="left", padx=(0, 5))

        ctk.CTkButton(quick, text=f"❌ {t('btn_deselect_all')}", width=170, height=32,
                      fg_color=BG_CARD, hover_color=BG_PANEL, text_color=TEXT_MAIN,
                      font=("Segoe UI", 11), command=self.bloat_deselect_all).pack(side="left")

        self.bloat_scroll = ctk.CTkScrollableFrame(page, fg_color=BG_DARK)
        self.bloat_scroll.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        ctk.CTkLabel(self.bloat_scroll,
                     text="📭 " + t("debloat_empty", btn=f"🔄 {t('btn_load_list')}"),
                     font=("Segoe UI", 14), text_color=TEXT_DIM,
                     justify="center").pack(pady=60)

        bottom = ctk.CTkFrame(page, fg_color="transparent")
        bottom.pack(fill="x", padx=30, pady=(0, 20))

        ctk.CTkButton(bottom, text=f"🗑️ {t('btn_remove_selected')}", height=50,
                      fg_color=ERROR_RED, hover_color="#c03030", text_color="white",
                      font=("Segoe UI", 14, "bold"),
                      command=self.remove_selected).pack(fill="x")

    def load_bloatware(self):
        self.log_info("log_bloat_load")

        for widget in self.bloat_scroll.winfo_children():
            widget.destroy()
        self.bloatware_vars.clear()

        ctk.CTkLabel(self.bloat_scroll, text=f"⏳ {t('loading')}",
                     font=("Segoe UI", 12), text_color=TEXT_DIM).pack(pady=40)

        def run():
            apps = self._installed_bloatware()
            self.after(0, lambda: self.render_bloatware(apps))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def _installed_bloatware(self):
        """Najde nainstalovane bloatware balicky jednym PowerShell volanim."""
        try:
            r = run_ps("Get-AppxPackage | Select-Object -ExpandProperty Name")
            installed = {line.strip().lower() for line in r.stdout.splitlines() if line.strip()}
            return [app for app in BLOATWARE if app.lower() in installed]
        except Exception as e:
            self.after(0, lambda msg=str(e): self.log_err_text(msg))
            return []

    def render_bloatware(self, apps):
        for widget in self.bloat_scroll.winfo_children():
            widget.destroy()
        self.bloatware_vars.clear()

        if not apps:
            ctk.CTkLabel(self.bloat_scroll, text="📭 " + t("bloat_found_none"),
                         font=("Segoe UI", 14), text_color=TEXT_DIM,
                         justify="center").pack(pady=60)
            self.log_ok("ok_bloat_found", n=0)
            return

        for app in apps:
            self.add_bloatware_checkbox(app)
        self.log_ok("ok_bloat_found", n=len(apps))

    def add_bloatware_checkbox(self, app):
        var = ctk.BooleanVar(value=False)
        self.bloatware_vars[app] = var
        cb = ctk.CTkCheckBox(self.bloat_scroll, text=app, variable=var,
                              fg_color=ACCENT, hover_color=ACCENT_HOVER,
                              text_color=TEXT_MAIN, font=("Segoe UI", 11))
        cb.pack(anchor="w", padx=10, pady=3)

    def bloat_select_all(self):
        for var in self.bloatware_vars.values():
            var.set(True)

    def bloat_deselect_all(self):
        for var in self.bloatware_vars.values():
            var.set(False)

    def remove_selected(self):
        selected = [app for app, var in self.bloatware_vars.items() if var.get()]
        if not selected:
            messagebox.showinfo("Info", t("bloat_nothing"))
            return

        if not messagebox.askyesno(t("msg_confirm"), t("bloat_confirm", n=len(selected))):
            return

        self.log_a("log_bloat_remove", n=len(selected))

        def run():
            removed, failed = 0, []
            for app in selected:
                cmd = f'Get-AppxPackage -Name "{app}" | Remove-AppxPackage -ErrorAction SilentlyContinue'
                r = run_ps(cmd)
                if r.returncode == 0:
                    removed += 1
                    self.after(0, lambda a=app: self.log(f"  ✓ {a}"))
                else:
                    failed.append(app)
                    self.after(0, lambda a=app: self.log(f"  ✗ {a}"))

            msg = t("bloat_removed", n=removed)
            if failed:
                msg += "\n" + t("bloat_failed", n=len(failed))
            self.after(0, lambda: messagebox.showinfo(t("msg_done"), msg))
            self.after(0, lambda: self.log_done("done_bloat", r=removed, f=len(failed)))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread
            # ---------- PERFORMANCE ----------
    def create_performance_page(self):
        page = ctk.CTkFrame(self.main_area, fg_color=BG_DARK, corner_radius=0)
        self.pages["Performance"] = page

        ctk.CTkLabel(page, text=f"⚡ {t('perf_boost')}", font=("Segoe UI", 26, "bold"),
                     text_color=TEXT_MAIN).pack(anchor="w", padx=30, pady=(30, 5))
        ctk.CTkLabel(page, text=t("perf_sub"),
                     font=("Segoe UI", 12), text_color=TEXT_DIM).pack(anchor="w", padx=30, pady=(0, 20))

        ctk.CTkButton(page, text=f"⚡ {t('btn_run_boost')}", height=60,
                      fg_color=SUCCESS_GREEN, hover_color="#26b562", text_color="white",
                      font=("Segoe UI", 16, "bold"),
                      command=self.performance_boost).pack(fill="x", padx=30, pady=(0, 20))

        scroll = ctk.CTkScrollableFrame(page, fg_color=BG_DARK)
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        tools = [
            (f"⚡ {t('p_hp_title')}", t("p_hp_desc"), self.set_high_performance),
            (f"📊 {t('p_tel_title')}", t("p_tel_desc"), self.disable_telemetry),
            (f"🔄 {t('p_sysmain_title')}", t("p_sysmain_desc"), self.disable_sysmain),
            (f"🔍 {t('p_search_title')}", t("p_search_desc"), self.disable_search),
            (f"📈 {t('p_anim_title')}", t("p_anim_desc"), self.disable_animations),
            (f"🚀 {t('p_startup_title')}", t("p_startup_desc"), self.open_startup_manager),
            (f"🎮 {t('p_game_title')}", t("p_game_desc"), self.enable_game_mode),
            (f"🧠 {t('p_ram_title')}", t("p_ram_desc"), self.test_ram),
        ]

        for title, desc, cmd in tools:
            card = ctk.CTkFrame(scroll, fg_color=BG_CARD, corner_radius=12)
            card.pack(fill="x", padx=10, pady=6)

            left = ctk.CTkFrame(card, fg_color="transparent")
            left.pack(side="left", fill="both", expand=True, padx=20, pady=12)

            ctk.CTkLabel(left, text=title, font=("Segoe UI", 14, "bold"),
                         text_color=TEXT_MAIN).pack(anchor="w")
            ctk.CTkLabel(left, text=desc, font=("Segoe UI", 11),
                         text_color=TEXT_DIM).pack(anchor="w")

            ctk.CTkButton(card, text=f"▶ {t('btn_run')}", width=140, height=38,
                          fg_color=ACCENT, hover_color=ACCENT_HOVER,
                          text_color=BG_DARK, font=("Segoe UI", 12, "bold"),
                          command=cmd).pack(side="right", padx=20)

    def performance_boost(self):
        if not messagebox.askyesno(t("perf_boost"), t("pb_confirm")):
            return

        self.log_a("log_pb")
        self.set_high_performance()
        self.disable_telemetry()
        self.disable_sysmain()
        self.disable_animations()
        self.after(2000, lambda: messagebox.showinfo("OK", t("pb_done")))

    def set_high_performance(self):
        self.log_a("log_hp")

        def run():
            run_cmd("powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c")
            self.after(0, lambda: self.log_ok("ok_hp"))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def disable_telemetry(self):
        self.log_a("log_tel")

        def run():
            run_cmd("sc stop DiagTrack")
            run_cmd("sc config DiagTrack start= disabled")
            run_cmd("sc stop dmwappushservice")
            run_cmd("sc config dmwappushservice start= disabled")
            self.after(0, lambda: self.log_ok("ok_tel"))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def disable_sysmain(self):
        self.log_a("log_sysmain")

        def run():
            run_cmd("sc stop SysMain")
            run_cmd("sc config SysMain start= disabled")
            self.after(0, lambda: self.log_ok("ok_sysmain"))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def disable_search(self):
        self.log_a("log_search")

        def run():
            run_cmd("sc stop WSearch")
            run_cmd("sc config WSearch start= disabled")
            self.after(0, lambda: self.log_ok("ok_search"))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def disable_animations(self):
        self.log_a("log_anim")

        def run():
            try:
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                      r"Control Panel\Desktop\WindowMetrics",
                                      0, winreg.KEY_SET_VALUE)
                winreg.SetValueEx(key, "MinAnimate", 0, winreg.REG_SZ, "0")
                winreg.CloseKey(key)
                self.after(0, lambda: self.log_ok("ok_anim"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def open_startup_manager(self):
        self.log_a("log_startup")
        try:
            os.startfile("taskmgr.exe")
            self.log_ok("ok_startup")
        except Exception as e:
            self.log_err_text(str(e))

    def _apply_game_mode(self):
        """Zapne Windows Herny rezim (bez vlakna - da sa cakat)."""
        self._set_hkcu(r"Software\Microsoft\GameBar", "AllowAutoGameMode", 1, winreg.REG_DWORD)
        self._set_hkcu(r"Software\Microsoft\GameBar", "AutoGameModeEnabled", 1, winreg.REG_DWORD)

    def enable_game_mode(self):
        self.log_a("log_game")

        def run():
            try:
                self._apply_game_mode()
                self.after(0, lambda: self.log_ok("ok_game"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def test_ram(self):
        if not messagebox.askyesno(t("ram_test_title"), t("ram_confirm")):
            return
        self.log_a("log_ram")
        run_cmd("mdsched.exe")

    # ---------- GAMING ----------
    def create_gaming_page(self):
        page = ctk.CTkFrame(self.main_area, fg_color=BG_DARK, corner_radius=0)
        self.pages["Gaming"] = page

        header = ctk.CTkFrame(page, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 5))

        ctk.CTkLabel(header, text=f"🎮 {t('gaming_title')}", font=("Segoe UI", 26, "bold"),
                     text_color=TEXT_MAIN).pack(side="left")

        ctk.CTkButton(header, text=f"🔄 {t('btn_refresh')}", fg_color=ACCENT,
                      hover_color=ACCENT_HOVER, text_color=BG_DARK,
                      font=("Segoe UI", 12, "bold"), height=35,
                      command=self.refresh_gaming_status).pack(side="right")

        ctk.CTkLabel(page, text=t("gaming_sub"),
                     font=("Segoe UI", 12), text_color=TEXT_DIM).pack(anchor="w", padx=30, pady=(0, 15))

        # --- Stav hier ---
        status_card = ctk.CTkFrame(page, fg_color=BG_CARD, corner_radius=12)
        status_card.pack(fill="x", padx=30, pady=(0, 15))

        ctk.CTkLabel(status_card, text=f"📋 {t('gaming_status')}",
                     font=("Segoe UI", 12, "bold"),
                     text_color=TEXT_MAIN).pack(anchor="w", padx=20, pady=(12, 6))

        status_row = ctk.CTkFrame(status_card, fg_color="transparent")
        status_row.pack(fill="x", padx=20, pady=(0, 12))

        self.gaming_status_labels = {}
        for key, label in [("power", t("gs_power")), ("gamemode", t("gs_gamemode")),
                           ("hags", t("gs_hags")), ("dvr", t("gs_dvr"))]:
            cell = ctk.CTkFrame(status_row, fg_color="transparent")
            cell.pack(side="left", expand=True, fill="x")
            ctk.CTkLabel(cell, text=label, font=("Segoe UI", 10),
                         text_color=TEXT_DIM, anchor="w").pack(anchor="w")
            value = ctk.CTkLabel(cell, text="…", font=("Segoe UI", 11, "bold"),
                                 text_color=TEXT_DIM, anchor="w")
            value.pack(anchor="w")
            self.gaming_status_labels[key] = value

        # --- Jeden klik ---
        ctk.CTkButton(page, text=f"🎮 {t('gb_boost')}", height=60,
                      fg_color=SUCCESS_GREEN, hover_color="#26b562", text_color="white",
                      font=("Segoe UI", 16, "bold"),
                      command=self.gaming_boost).pack(fill="x", padx=30, pady=(0, 8))

        ctk.CTkButton(page, text=f"↩️ {t('g_undo_title')}", height=42,
                      fg_color=WARNING_YELLOW, hover_color="#e0b040", text_color=BG_DARK,
                      font=("Segoe UI", 12, "bold"),
                      command=self.gaming_restore_defaults).pack(fill="x", padx=30, pady=(0, 15))

        scroll = ctk.CTkScrollableFrame(page, fg_color=BG_DARK)
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        tools = [
            (f"🎮 {t('g_gamemode_title')}", t("g_gamemode_desc"), self.enable_game_mode),
            (f"📹 {t('g_dvr_title')}", t("g_dvr_desc"), self.game_dvr_off),
            (f"⚡ {t('g_power_title')}", t("g_power_desc"), self.set_ultimate_performance),
            (f"🔥 {t('g_cpu_title')}", t("g_cpu_desc"), self.cpu_always_max),
            (f"🖥️ {t('g_hags_title')}", t("g_hags_desc"), self.enable_hags),
            (f"🔋 {t('g_throttle_title')}", t("g_throttle_desc"), self.disable_power_throttling),
            (f"🎚️ {t('g_mmcss_title')}", t("g_mmcss_desc"), self.mmcss_tweaks),
            (f"🖱️ {t('g_mouse_title')}", t("g_mouse_desc"), self.mouse_accel_off),
            (f"🌐 {t('g_nagle_title')}", t("g_nagle_desc"), self.disable_nagle),
            (f"✨ {t('g_visual_title')}", t("g_visual_desc"), self.visual_effects_performance),
            (f"💤 {t('g_hibernate_title')}", t("g_hibernate_desc"), self.disable_hibernation),
            (f"❌ {t('g_xbox_title')}", t("g_xbox_desc"), self.disable_xbox_services),
        ]

        for title, desc, cmd in tools:
            card = ctk.CTkFrame(scroll, fg_color=BG_CARD, corner_radius=12)
            card.pack(fill="x", padx=10, pady=6)

            left = ctk.CTkFrame(card, fg_color="transparent")
            left.pack(side="left", fill="both", expand=True, padx=20, pady=12)

            ctk.CTkLabel(left, text=title, font=("Segoe UI", 14, "bold"),
                         text_color=TEXT_MAIN).pack(anchor="w")
            ctk.CTkLabel(left, text=desc, font=("Segoe UI", 11),
                         text_color=TEXT_DIM, wraplength=650,
                         justify="left").pack(anchor="w")

            ctk.CTkButton(card, text=f"▶ {t('btn_run')}", width=140, height=38,
                          fg_color=ACCENT, hover_color=ACCENT_HOVER,
                          text_color=BG_DARK, font=("Segoe UI", 12, "bold"),
                          command=cmd).pack(side="right", padx=20)

        self.after(300, self.refresh_gaming_status)

    # ---------- POMOCNE PRE REGISTER ----------
    def _set_hkcu(self, path, name, value, vtype):
        key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_SET_VALUE)
        try:
            winreg.SetValueEx(key, name, 0, vtype, value)
        finally:
            winreg.CloseKey(key)

    def _set_hklm(self, path, name, value, vtype):
        key = winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_SET_VALUE)
        try:
            winreg.SetValueEx(key, name, 0, vtype, value)
        finally:
            winreg.CloseKey(key)

    def _del_hklm(self, path, name):
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_SET_VALUE)
            try:
                winreg.DeleteValue(key, name)
            finally:
                winreg.CloseKey(key)
        except Exception:
            pass

    def _service_disable(self, name):
        run_args(["sc", "stop", name])
        run_args(["sc", "config", name, "start=", "disabled"])

    def _service_set_start(self, name, start):
        run_args(["sc", "config", name, "start=", start])
        run_args(["sc", "start", name])

    # ---------- GAMING AKCIE ----------
    def gaming_boost(self):
        if not messagebox.askyesno(t("gb_boost"), t("gb_boost_confirm")):
            return

        self.log_a("log_g_boost")

        steps = [
            ("g_gamemode_title", self._apply_game_mode),
            ("g_dvr_title", self._apply_game_dvr),
            ("g_mmcss_title", self._apply_mmcss),
            ("g_mouse_title", self._apply_mouse_accel_off),
            ("g_power_title", self._apply_ultimate_performance),
        ]

        def run():
            failed = 0
            for title_key, step in steps:
                try:
                    step()
                    self.after(0, lambda k=title_key: self.log(f"  ✓ {t(k)}"))
                except Exception as e:
                    failed += 1
                    self.after(0, lambda k=title_key, m=str(e): self.log(f"  ✗ {t(k)}: {m}"))

            if failed:
                self.after(0, lambda n=failed: self.log_err("err_g_boost", n=n))
            else:
                self.after(0, lambda: self.log_ok("ok_g_boost"))
            self.after(0, self.refresh_gaming_status)

            # Az teraz, ked vsetky kroky naozaj dobehli.
            title = t("msg_warning") if failed else t("msg_done")
            self.after(0, lambda: messagebox.showinfo(title, t("gb_boost_done")))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def gaming_restore_defaults(self):
        if not messagebox.askyesno(t("g_undo_title"), t("g_undo_confirm")):
            return

        self.log_a("log_g_undo")

        def step(title_key, fn):
            try:
                fn()
                self.after(0, lambda: self.log(f"  ✓ {t(title_key)}"))
            except Exception as e:
                self.after(0, lambda m=str(e): self.log(f"  ✗ {m}"))

        def restore_dvr():
            path = r"System\GameConfigStore"
            for name, value in (("GameDVR_Enabled", 1),
                                ("GameDVR_FSEBehavior", 0),
                                ("GameDVR_FSEBehaviorMode", 0),
                                ("GameDVR_HonorUserFSEBehaviorMode", 0),
                                ("GameDVR_DXGIHonorFSEWindowsCompatible", 0),
                                ("GameDVR_EFSEFeatureFlags", 0)):
                self._set_hkcu(path, name, value, winreg.REG_DWORD)
            self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\GameDVR",
                           "AppCaptureEnabled", 1, winreg.REG_DWORD)
            self._del_hklm(r"SOFTWARE\Policies\Microsoft\Windows\GameDVR", "AllowGameDVR")

        def restore_mmcss():
            base = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile"
            self._set_hklm(base, "NetworkThrottlingIndex", 10, winreg.REG_DWORD)
            self._set_hklm(base, "SystemResponsiveness", 20, winreg.REG_DWORD)
            games = base + r"\Tasks\Games"
            self._set_hklm(games, "GPU Priority", 8, winreg.REG_DWORD)
            self._set_hklm(games, "Priority", 2, winreg.REG_DWORD)
            self._set_hklm(games, "Scheduling Category", "Medium", winreg.REG_SZ)
            self._set_hklm(games, "SFIO Priority", "Normal", winreg.REG_SZ)

        def restore_nagle():
            base = r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as root:
                count = winreg.QueryInfoKey(root)[0]
                for i in range(count):
                    try:
                        name = winreg.EnumKey(root, i)
                        self._del_hklm(f"{base}\\{name}", "TcpAckFrequency")
                        self._del_hklm(f"{base}\\{name}", "TCPNoDelay")
                    except Exception:
                        continue

        def restore_mouse():
            path = r"Control Panel\Mouse"
            self._set_hkcu(path, "MouseSpeed", "1", winreg.REG_SZ)
            self._set_hkcu(path, "MouseThreshold1", "6", winreg.REG_SZ)
            self._set_hkcu(path, "MouseThreshold2", "10", winreg.REG_SZ)

        def restore_xbox():
            for svc in ("XblAuthManager", "XblGameSave", "XboxNetApiSvc", "XboxGipSvc"):
                run_args(["sc", "config", svc, "start=", "demand"])
                run_args(["sc", "start", svc])

        def restore_hibernation():
            run_args(["powercfg", "/h", "on"])

        def run():
            step("g_dvr_title", restore_dvr)
            step("g_mmcss_title", restore_mmcss)
            step("g_nagle_title", restore_nagle)
            step("g_mouse_title", restore_mouse)
            step("g_xbox_title", restore_xbox)
            step("g_hibernate_title", restore_hibernation)

            self.after(0, lambda: self.log_ok("ok_g_undo"))
            self.after(0, self.refresh_gaming_status)
            self.after(1500, lambda: messagebox.showinfo(t("msg_done"), t("ok_g_undo")))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def _apply_game_dvr(self):
        """Vypne Game DVR a fullscreen optimalizacie (bez vlakna)."""
        path = r"System\GameConfigStore"
        for name, value in [("GameDVR_Enabled", 0),
                            ("GameDVR_FSEBehavior", 2),
                            ("GameDVR_FSEBehaviorMode", 2),
                            ("GameDVR_HonorUserFSEBehaviorMode", 1),
                            ("GameDVR_DXGIHonorFSEWindowsCompatible", 1),
                            ("GameDVR_EFSEFeatureFlags", 0)]:
            self._set_hkcu(path, name, value, winreg.REG_DWORD)

        self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\GameDVR",
                       "AppCaptureEnabled", 0, winreg.REG_DWORD)
        try:
            self._set_hklm(r"SOFTWARE\Policies\Microsoft\Windows\GameDVR",
                           "AllowGameDVR", 0, winreg.REG_DWORD)
        except Exception:
            pass

    def game_dvr_off(self):
        self.log_a("log_g_dvr")

        def run():
            try:
                self._apply_game_dvr()
                self.after(0, lambda: self.log_ok("ok_g_dvr"))
                self.after(0, self.refresh_gaming_status)
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def _apply_ultimate_performance(self):
        """Vytvori a zapne plan Ultimate Performance (bez vlakna)."""
        r = run_cmd("powercfg -duplicatescheme e9a42b02-d5df-448d-aa00-03f14749eb61")
        match = re.search(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}",
                          r.stdout or "")
        guid = match.group(0) if match else "e9a42b02-d5df-448d-aa00-03f14749eb61"

        if run_cmd(f"powercfg /setactive {guid}").returncode != 0:
            # Zaloha: High Performance
            run_cmd("powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c")

    def set_ultimate_performance(self):
        self.log_a("log_g_power")

        def run():
            try:
                self._apply_ultimate_performance()
                self.after(0, lambda: self.log_ok("ok_g_power"))
                self.after(0, self.refresh_gaming_status)
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def cpu_always_max(self):
        self.log_a("log_g_cpu")

        def run():
            try:
                run_cmd("powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMIN 100")
                run_cmd("powercfg /setactive SCHEME_CURRENT")
                self.after(0, lambda: self.log_ok("ok_g_cpu"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def enable_hags(self):
        self.log_a("log_g_hags")

        def run():
            try:
                self._set_hklm(r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers",
                               "HwSchMode", 2, winreg.REG_DWORD)
                self.after(0, lambda: self.log_ok("ok_g_hags"))
                self.after(0, self.refresh_gaming_status)
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def disable_power_throttling(self):
        self.log_a("log_g_throttle")

        def run():
            try:
                self._set_hklm(r"SYSTEM\CurrentControlSet\Control\Power\PowerThrottling",
                               "PowerThrottlingOff", 1, winreg.REG_DWORD)
                self.after(0, lambda: self.log_ok("ok_g_throttle"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def _apply_mmcss(self):
        """Nastavi MMCSS priority pre hry (bez vlakna)."""
        base = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile"
        self._set_hklm(base, "NetworkThrottlingIndex", 0xFFFFFFFF, winreg.REG_DWORD)
        self._set_hklm(base, "SystemResponsiveness", 10, winreg.REG_DWORD)

        games = base + r"\Tasks\Games"
        self._set_hklm(games, "GPU Priority", 8, winreg.REG_DWORD)
        self._set_hklm(games, "Priority", 6, winreg.REG_DWORD)
        self._set_hklm(games, "Scheduling Category", "High", winreg.REG_SZ)
        self._set_hklm(games, "SFIO Priority", "High", winreg.REG_SZ)

    def mmcss_tweaks(self):
        self.log_a("log_g_mmcss")

        def run():
            try:
                self._apply_mmcss()
                self.after(0, lambda: self.log_ok("ok_g_mmcss"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def _apply_mouse_accel_off(self):
        """Vypne zrychlenie mysi (bez vlakna)."""
        path = r"Control Panel\Mouse"
        self._set_hkcu(path, "MouseSpeed", "0", winreg.REG_SZ)
        self._set_hkcu(path, "MouseThreshold1", "0", winreg.REG_SZ)
        self._set_hkcu(path, "MouseThreshold2", "0", winreg.REG_SZ)

    def mouse_accel_off(self):
        self.log_a("log_g_mouse")

        def run():
            try:
                self._apply_mouse_accel_off()
                self.after(0, lambda: self.log_ok("ok_g_mouse"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def disable_nagle(self):
        self.log_a("log_g_nagle")

        def run():
            base = r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces"
            changed = 0
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as root:
                    count = winreg.QueryInfoKey(root)[0]
                    for i in range(count):
                        try:
                            name = winreg.EnumKey(root, i)
                            self._set_hklm(f"{base}\\{name}", "TcpAckFrequency", 1, winreg.REG_DWORD)
                            self._set_hklm(f"{base}\\{name}", "TCPNoDelay", 1, winreg.REG_DWORD)
                            changed += 1
                        except Exception:
                            continue
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))
                return

            self.after(0, lambda: self.log_ok("ok_g_nagle", n=changed))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def visual_effects_performance(self):
        self.log_a("log_g_visual")

        def run():
            try:
                self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects",
                               "VisualFXSetting", 2, winreg.REG_DWORD)
                self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
                               "EnableTransparency", 0, winreg.REG_DWORD)
                self._set_hkcu(r"Control Panel\Desktop\WindowMetrics",
                               "MinAnimate", "0", winreg.REG_SZ)
                self.after(0, lambda: self.log_ok("ok_g_visual"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def disable_hibernation(self):
        self.log_a("log_g_hibernate")

        def run():
            try:
                run_cmd("powercfg /h off")
                self.after(0, lambda: self.log_ok("ok_g_hibernate"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def disable_xbox_services(self):
        self.log_a("log_g_xbox")

        def run():
            for svc in ("XblAuthManager", "XblGameSave", "XboxNetApiSvc", "XboxGipSvc"):
                run_cmd(f"sc stop {svc}")
                run_cmd(f"sc config {svc} start= disabled")
            self.after(0, lambda: self.log_ok("ok_g_xbox"))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def refresh_gaming_status(self):
        def run():
            power = "?"
            try:
                r = run_cmd("powercfg /getactivescheme")
                match = re.search(r"\(([^)]+)\)", r.stdout or "")
                if match:
                    power = match.group(1)
            except Exception:
                pass

            def read(hive, path, name):
                try:
                    with winreg.OpenKey(hive, path) as key:
                        return winreg.QueryValueEx(key, name)[0]
                except Exception:
                    return None

            gamemode = read(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\GameBar", "AutoGameModeEnabled")
            hags = read(winreg.HKEY_LOCAL_MACHINE,
                        r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers", "HwSchMode")
            dvr = read(winreg.HKEY_CURRENT_USER,
                       r"System\GameConfigStore", "GameDVR_Enabled")

            self.after(0, lambda: self._render_gaming_status(power, gamemode, hags, dvr))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def _render_gaming_status(self, power, gamemode, hags, dvr):
        labels = getattr(self, "gaming_status_labels", None)
        if not labels:
            return

        def state(value, on_value):
            if value is None:
                return t("gs_unknown"), TEXT_DIM
            try:
                value = int(value)
            except Exception:
                return t("gs_unknown"), TEXT_DIM
            if value == on_value:
                return t("gs_on"), SUCCESS_GREEN
            return t("gs_off"), WARNING_YELLOW

        try:
            labels["power"].configure(text=str(power)[:24], text_color=ACCENT)

            text, color = state(gamemode, 1)
            labels["gamemode"].configure(text=text, text_color=color)

            text, color = state(hags, 2)
            labels["hags"].configure(text=text, text_color=color)

            text, color = state(dvr, 1)
            labels["dvr"].configure(text=text, text_color=color)
        except Exception:
            pass

    # ---------- TWEAKY ----------
    def create_tweaks_page(self):
        page = ctk.CTkFrame(self.main_area, fg_color=BG_DARK, corner_radius=0)
        self.pages["Tweaks"] = page

        ctk.CTkLabel(page, text=f"🧰 {t('tweaks_title')}", font=("Segoe UI", 26, "bold"),
                     text_color=TEXT_MAIN).pack(anchor="w", padx=30, pady=(30, 5))
        ctk.CTkLabel(page, text=t("tweaks_sub"),
                     font=("Segoe UI", 12), text_color=TEXT_DIM).pack(anchor="w", padx=30, pady=(0, 4))
        ctk.CTkLabel(page, text=f"⚠️ {t('tweaks_hint')}",
                     font=("Segoe UI", 11), text_color=WARNING_YELLOW).pack(anchor="w", padx=30, pady=(0, 4))

        win_name, win_build = get_windows_info()
        ctk.CTkLabel(page, text="🪟 " + t("compat_line", name=win_name, build=win_build),
                     font=("Segoe UI", 11), text_color=ACCENT).pack(anchor="w", padx=30, pady=(0, 15))

        scroll = ctk.CTkScrollableFrame(page, fg_color=BG_DARK)
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        self.tweak_vars = {}
        self.tweak_actions = {}

        # (kluc, nazov, popis, akcia, len pre Win 11?)
        tools = [
            ("telemetry", f"📊 {t('t_telemetry_title')}", t("t_telemetry_desc"), self.tweaks_telemetry, False),
            ("services", f"🔧 {t('t_services_title')}", t("t_services_desc"), self.tweaks_services, False),
            ("tasks", f"🗓️ {t('t_tasks_title')}", t("t_tasks_desc"), self.tweaks_tasks, False),
            ("ads", f"📢 {t('t_ads_title')}", t("t_ads_desc"), self.tweaks_ads, False),
            ("search", f"🔍 {t('t_search_title')}", t("t_search_desc"), self.tweaks_search_web, False),
            ("copilot", f"🤖 {t('t_copilot_title')}", t("t_copilot_desc"), self.tweaks_copilot, False),
            ("widgets", f"📰 {t('t_widgets_title')}", t("t_widgets_desc"), self.tweaks_widgets, False),
            ("bgapps", f"🧩 {t('t_bgapps_title')}", t("t_bgapps_desc"), self.tweaks_bg_apps, False),
            ("delivery", f"📥 {t('t_delivery_title')}", t("t_delivery_desc"), self.tweaks_delivery, False),
            ("store", f"🏪 {t('t_store_title')}", t("t_store_desc"), self.tweaks_store, False),
            ("boot", f"🚀 {t('t_boot_title')}", t("t_boot_desc"), self.tweaks_boot, False),
            ("ntfs", f"💽 {t('t_ntfs_title')}", t("t_ntfs_desc"), self.tweaks_ntfs, False),
            ("wer", f"❗ {t('t_wer_title')}", t("t_wer_desc"), self.tweaks_error_reporting, False),
            ("activity", f"🕘 {t('t_activity_title')}", t("t_activity_desc"), self.tweaks_activity, False),
            ("search_hl", f"🔆 {t('t_search_hl_title')}", t("t_search_hl_desc"), self.tweaks_search_highlights, True),
            ("autoplay", f"💿 {t('t_autoplay_title')}", t("t_autoplay_desc"), self.tweaks_autoplay, False),
            ("remote", f"🛰️ {t('t_remote_title')}", t("t_remote_desc"), self.tweaks_remote_assist, False),
            ("reboot", f"🔁 {t('t_reboot_title')}", t("t_reboot_desc"), self.tweaks_no_auto_reboot, False),
            ("fastboot", f"⚡ {t('t_fastboot_title')}", t("t_fastboot_desc"), self.tweaks_fast_startup_off, False),
            ("menu", f"📋 {t('t_menu_title')}", t("t_menu_desc"), self.tweaks_fast_menus, False),
            ("killto", f"⏱️ {t('t_killto_title')}", t("t_killto_desc"), self.tweaks_shorter_shutdown, False),
            ("tcp", f"🌐 {t('t_tcp_title')}", t("t_tcp_desc"), self.tweaks_tcp_tuning, False),
            ("startdocs", f"🗂️ {t('t_startdocs_title')}", t("t_startdocs_desc"), self.tweaks_start_recent_off, False),
        ]

        for key, title, desc, action, win11_only in tools:
            card = ctk.CTkFrame(scroll, fg_color=BG_CARD, corner_radius=12)
            card.pack(fill="x", padx=10, pady=6)

            var = ctk.BooleanVar(value=False)
            self.tweak_vars[key] = var
            self.tweak_actions[key] = action

            left = ctk.CTkFrame(card, fg_color="transparent")
            left.pack(side="left", fill="both", expand=True, padx=20, pady=12)

            if win11_only and not is_win11():
                title = f"{title}  ·  {t('badge_win11')}"

            ctk.CTkCheckBox(left, text=title, variable=var,
                            fg_color=ACCENT, hover_color=ACCENT_HOVER,
                            text_color=TEXT_MAIN, font=("Segoe UI", 14, "bold")
                            ).pack(anchor="w")
            ctk.CTkLabel(left, text=desc, font=("Segoe UI", 11),
                         text_color=TEXT_DIM, wraplength=650,
                         justify="left").pack(anchor="w", padx=26)

        quick = ctk.CTkFrame(page, fg_color="transparent")
        quick.pack(fill="x", padx=30, pady=(0, 8))

        ctk.CTkButton(quick, text=f"✅ {t('btn_select_all')}", width=170, height=32,
                      fg_color=BG_CARD, hover_color=BG_PANEL, text_color=TEXT_MAIN,
                      font=("Segoe UI", 11),
                      command=self.tweaks_select_all).pack(side="left", padx=(0, 5))

        ctk.CTkButton(quick, text=f"❌ {t('btn_deselect_all')}", width=170, height=32,
                      fg_color=BG_CARD, hover_color=BG_PANEL, text_color=TEXT_MAIN,
                      font=("Segoe UI", 11),
                      command=self.tweaks_deselect_all).pack(side="left")

        ctk.CTkButton(page, text=f"▶ {t('tweaks_run_selected')}", height=52,
                      fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=BG_DARK,
                      font=("Segoe UI", 14, "bold"),
                      command=self.run_selected_tweaks).pack(fill="x", padx=30, pady=(0, 8))

        buttons = ctk.CTkFrame(page, fg_color="transparent")
        buttons.pack(fill="x", padx=30, pady=(0, 15))

        ctk.CTkButton(buttons, text=f"💾 {t('c_restore_title')}", height=45,
                      fg_color=SUCCESS_GREEN, hover_color="#26b562", text_color="white",
                      font=("Segoe UI", 12, "bold"),
                      command=self.create_restore_point).pack(side="left", fill="x", expand=True, padx=(0, 5))

        ctk.CTkButton(buttons, text=f"↩️ {t('t_undo_title')}", height=45,
                      fg_color=WARNING_YELLOW, hover_color="#e0b040", text_color=BG_DARK,
                      font=("Segoe UI", 12, "bold"),
                      command=self.tweaks_restore_defaults).pack(side="left", fill="x", expand=True, padx=(5, 0))

    def tweaks_select_all(self):
        for var in getattr(self, "tweak_vars", {}).values():
            var.set(True)

    def tweaks_deselect_all(self):
        for var in getattr(self, "tweak_vars", {}).values():
            var.set(False)

    def run_selected_tweaks(self):
        """Spusti vsetky oznacene tweaky a caka na kazdy z nich."""
        selected = [key for key, var in self.tweak_vars.items() if var.get()]
        if not selected:
            messagebox.showinfo(t("tweaks_run_selected"), t("tweaks_none_selected"))
            return

        if not messagebox.askyesno(t("tweaks_run_selected"),
                                   t("tweaks_confirm", n=len(selected))):
            return

        self.log_a("log_tweaks_batch", n=len(selected))

        def run():
            failed = 0
            for key in selected:
                action = self.tweak_actions.get(key)
                if action is None:
                    continue
                try:
                    thread = action()
                    if thread is not None:
                        thread.join()
                except Exception as e:
                    failed += 1
                    self.after(0, lambda m=str(e): self.log(f"  ✗ {m}"))

            if failed:
                self.after(0, lambda n=failed: self.log_err("err_tweaks_batch", n=n))
            else:
                self.after(0, lambda n=len(selected): self.log_ok("ok_tweaks_batch", n=n))

            # Az teraz, ked vsetky vybrane kroky dobehli.
            title = t("msg_warning") if failed else t("msg_done")
            self.after(0, lambda: messagebox.showinfo(title, t("tweaks_done")))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    # ---------- TWEAKY: AKCIE ----------
    def tweaks_telemetry(self):
        self.log_a("log_t_telemetry")

        def run():
            try:
                for svc in ("DiagTrack", "dmwappushservice"):
                    self._service_disable(svc)
                self._set_hklm(r"SOFTWARE\Policies\Microsoft\Windows\DataCollection",
                               "AllowTelemetry", 0, winreg.REG_DWORD)
                self.after(0, lambda: self.log_ok("ok_t_telemetry"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def tweaks_services(self):
        self.log_a("log_t_services")

        def run():
            done = 0
            for svc in UNNEEDED_SERVICES:
                try:
                    self._service_disable(svc)
                    done += 1
                    self.after(0, lambda s=svc: self.log(f"  ✓ {s}"))
                except Exception:
                    self.after(0, lambda s=svc: self.log(f"  ✗ {s}"))
            self.after(0, lambda: self.log_ok("ok_t_services", n=done))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def tweaks_tasks(self):
        self.log_a("log_t_tasks")

        def run():
            done = 0
            for task in TELEMETRY_TASKS:
                if run_args(["schtasks", "/Change", "/TN", task, "/Disable"]).returncode == 0:
                    done += 1
            self.after(0, lambda: self.log_ok("ok_t_tasks", n=done))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def tweaks_ads(self):
        self.log_a("log_t_ads")

        def run():
            try:
                path = r"Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager"
                for name in ("SubscribedContent-338388Enabled", "SubscribedContent-338389Enabled",
                             "SubscribedContent-353694Enabled", "SubscribedContent-353696Enabled",
                             "SubscribedContent-310093Enabled", "SubscribedContent-338387Enabled",
                             "SoftLandingEnabled", "SystemPaneSuggestionsEnabled",
                             "RotatingLockScreenOverlayEnabled", "SilentInstalledAppsEnabled"):
                    self._set_hkcu(path, name, 0, winreg.REG_DWORD)

                policy = r"SOFTWARE\Policies\Microsoft\Windows\CloudContent"
                self._set_hklm(policy, "DisableWindowsConsumerFeatures", 1, winreg.REG_DWORD)
                self._set_hklm(policy, "DisableSoftLanding", 1, winreg.REG_DWORD)
                self._set_hklm(policy, "DisableWindowsSpotlightFeatures", 1, winreg.REG_DWORD)

                self.after(0, lambda: self.log_ok("ok_t_ads"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def tweaks_search_web(self):
        self.log_a("log_t_search")

        def run():
            try:
                path = r"Software\Microsoft\Windows\CurrentVersion\Search"
                for name in ("BingSearchEnabled", "CortanaConsent", "AllowSearchToUseLocation",
                             "ConnectedSearchUseWeb", "CortanaEnabled"):
                    self._set_hkcu(path, name, 0, winreg.REG_DWORD)

                policy = r"Software\Policies\Microsoft\Windows\Windows Search"
                self._set_hkcu(policy, "AllowCortana", 0, winreg.REG_DWORD)
                self._set_hkcu(policy, "ConnectedSearchUseWeb", 0, winreg.REG_DWORD)

                self.after(0, lambda: self.log_ok("ok_t_search"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def tweaks_copilot(self):
        self.log_a("log_t_copilot")

        def run():
            try:
                self._set_hkcu(r"Software\Policies\Microsoft\Windows\WindowsCopilot",
                               "TurnOffWindowsCopilot", 1, winreg.REG_DWORD)
                self._set_hklm(r"SOFTWARE\Policies\Microsoft\Windows\WindowsCopilot",
                               "TurnOffWindowsCopilot", 1, winreg.REG_DWORD)
                self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
                               "ShowCopilotButton", 0, winreg.REG_DWORD)
                self.after(0, lambda: self.log_ok("ok_t_copilot"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def tweaks_widgets(self):
        self.log_a("log_t_widgets")

        def run():
            try:
                adv = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
                self._set_hkcu(adv, "TaskbarDa", 0, winreg.REG_DWORD)
                self._set_hkcu(adv, "TaskbarMn", 0, winreg.REG_DWORD)

                feeds = r"Software\Microsoft\Windows\CurrentVersion\Feeds"
                self._set_hkcu(feeds, "ShellFeedsTaskbarViewMode", 2, winreg.REG_DWORD)
                self._set_hkcu(feeds, "ShellFeedsTaskbarOpenOnHover", 0, winreg.REG_DWORD)

                self.after(0, lambda: self.log_ok("ok_t_widgets"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def tweaks_bg_apps(self):
        self.log_a("log_t_bgapps")

        def run():
            try:
                self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications",
                               "GlobalUserDisabled", 1, winreg.REG_DWORD)
                self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\Search",
                               "BackgroundAppGlobalToggle", 0, winreg.REG_DWORD)
                self.after(0, lambda: self.log_ok("ok_t_bgapps"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def tweaks_delivery(self):
        self.log_a("log_t_delivery")

        def run():
            try:
                self._set_hklm(r"SOFTWARE\Microsoft\Windows\CurrentVersion\DeliveryOptimization\Config",
                               "DODownloadMode", 0, winreg.REG_DWORD)
                self.after(0, lambda: self.log_ok("ok_t_delivery"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def tweaks_store(self):
        self.log_a("log_t_store")

        def run():
            try:
                self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\WindowsStore\WindowsUpdate",
                               "AutoDownload", 2, winreg.REG_DWORD)
                self.after(0, lambda: self.log_ok("ok_t_store"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def tweaks_boot(self):
        self.log_a("log_t_boot")

        def run():
            try:
                self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\Explorer\Serialize",
                               "StartupDelayInMSec", 0, winreg.REG_DWORD)
                self.after(0, lambda: self.log_ok("ok_t_boot"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def tweaks_ntfs(self):
        self.log_a("log_t_ntfs")

        def run():
            try:
                run_args(["fsutil", "behavior", "set", "disablelastaccess", "1"])
                run_args(["fsutil", "behavior", "set", "memoryusage", "2"])
                self.after(0, lambda: self.log_ok("ok_t_ntfs"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def tweaks_error_reporting(self):
        self.log_a("log_t_wer")

        def run():
            try:
                self._set_hkcu(r"Software\Microsoft\Windows\Windows Error Reporting",
                               "Disabled", 1, winreg.REG_DWORD)
                self._set_hklm(r"SOFTWARE\Microsoft\Windows\Windows Error Reporting",
                               "Disabled", 1, winreg.REG_DWORD)
                self._service_disable("WerSvc")
                self.after(0, lambda: self.log_ok("ok_t_wer"))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    # ---------- NOVE TWEAKY (Win 10 + Win 11) ----------
    def _run_tweak(self, log_key, ok_key, apply_fn, win11_only=False):
        """Spusti jeden tweak vo vlakne a zapis vysledok do logu."""
        self.log_a(log_key)

        def run():
            if win11_only and not is_win11():
                self.after(0, lambda: self.log_info("skip_win11"))
                return
            try:
                apply_fn()
                self.after(0, lambda: self.log_ok(ok_key))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def _apply_activity_history_off(self):
        base = r"Software\Microsoft\Windows\CurrentVersion\System"
        self._set_hkcu(base, "EnableActivityFeed", 0, winreg.REG_DWORD)
        self._set_hkcu(base, "PublishUserActivities", 0, winreg.REG_DWORD)
        self._set_hkcu(base, "UploadUserActivities", 0, winreg.REG_DWORD)

    def tweaks_activity(self):
        return self._run_tweak("log_t_activity", "ok_t_activity",
                               self._apply_activity_history_off)

    def _apply_search_highlights_off(self):
        self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\SearchSettings",
                       "IsDynamicSearchBoxEnabled", 0, winreg.REG_DWORD)

    def tweaks_search_highlights(self):
        return self._run_tweak("log_t_search_hl", "ok_t_search_hl",
                               self._apply_search_highlights_off, win11_only=True)

    def _apply_autoplay_off(self):
        self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\Explorer\AutoplayHandlers",
                       "DisableAutoplay", 1, winreg.REG_DWORD)
        self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\Policies\Explorer",
                       "NoDriveTypeAutoRun", 255, winreg.REG_DWORD)

    def tweaks_autoplay(self):
        return self._run_tweak("log_t_autoplay", "ok_t_autoplay",
                               self._apply_autoplay_off)

    def _apply_remote_assist_off(self):
        self._set_hklm(r"SYSTEM\CurrentControlSet\Control\Remote Assistance",
                       "fAllowToGetHelp", 0, winreg.REG_DWORD)

    def tweaks_remote_assist(self):
        return self._run_tweak("log_t_remote", "ok_t_remote",
                               self._apply_remote_assist_off)

    def _apply_no_auto_reboot(self):
        self._set_hklm(r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU",
                       "NoAutoRebootWithLoggedOnUsers", 1, winreg.REG_DWORD)

    def tweaks_no_auto_reboot(self):
        return self._run_tweak("log_t_reboot", "ok_t_reboot",
                               self._apply_no_auto_reboot)

    def _apply_fast_startup_off(self):
        self._set_hklm(r"SYSTEM\CurrentControlSet\Control\Session Manager\Power",
                       "HiberbootEnabled", 0, winreg.REG_DWORD)

    def tweaks_fast_startup_off(self):
        return self._run_tweak("log_t_fastboot", "ok_t_fastboot",
                               self._apply_fast_startup_off)

    def _apply_fast_menus(self):
        self._set_hkcu(r"Control Panel\Desktop", "MenuShowDelay", "0", winreg.REG_SZ)
        self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
                       "DisallowShaking", 1, winreg.REG_DWORD)

    def tweaks_fast_menus(self):
        return self._run_tweak("log_t_menu", "ok_t_menu",
                               self._apply_fast_menus)

    def _apply_shorter_shutdown(self):
        self._set_hklm(r"SYSTEM\CurrentControlSet\Control", "WaitToKillServiceTimeout",
                       "2000", winreg.REG_SZ)

    def tweaks_shorter_shutdown(self):
        return self._run_tweak("log_t_killto", "ok_t_killto",
                               self._apply_shorter_shutdown)

    def _apply_tcp_tuning(self):
        for args in (["autotuninglevel=normal"], ["rss=enabled"]):
            result = run_args(["netsh", "int", "tcp", "set", "global"] + args)
            if result.returncode != 0:
                message = (result.stderr or result.stdout or "").strip()[:120]
                raise RuntimeError(message or "netsh zlyhal")

    def tweaks_tcp_tuning(self):
        return self._run_tweak("log_t_tcp", "ok_t_tcp",
                               self._apply_tcp_tuning)

    def _apply_start_recent_off(self):
        self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
                       "Start_TrackDocs", 0, winreg.REG_DWORD)

    def tweaks_start_recent_off(self):
        return self._run_tweak("log_t_startdocs", "ok_t_startdocs",
                               self._apply_start_recent_off)

    def _restore_extra_tweaks(self):
        """Vrati nové tweaky na predvolené hodnoty Windows."""
        system = r"Software\Microsoft\Windows\CurrentVersion\System"
        self._set_hkcu(system, "EnableActivityFeed", 1, winreg.REG_DWORD)
        self._set_hkcu(system, "PublishUserActivities", 1, winreg.REG_DWORD)
        self._set_hkcu(system, "UploadUserActivities", 1, winreg.REG_DWORD)

        self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\SearchSettings",
                       "IsDynamicSearchBoxEnabled", 1, winreg.REG_DWORD)
        self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\Explorer\AutoplayHandlers",
                       "DisableAutoplay", 0, winreg.REG_DWORD)
        self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\Policies\Explorer",
                       "NoDriveTypeAutoRun", 145, winreg.REG_DWORD)

        self._set_hklm(r"SYSTEM\CurrentControlSet\Control\Remote Assistance",
                       "fAllowToGetHelp", 1, winreg.REG_DWORD)
        self._del_hklm(r"SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU",
                       "NoAutoRebootWithLoggedOnUsers")
        self._set_hklm(r"SYSTEM\CurrentControlSet\Control\Session Manager\Power",
                       "HiberbootEnabled", 1, winreg.REG_DWORD)

        self._set_hkcu(r"Control Panel\Desktop", "MenuShowDelay", "400", winreg.REG_SZ)
        self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
                       "DisallowShaking", 0, winreg.REG_DWORD)
        self._set_hklm(r"SYSTEM\CurrentControlSet\Control", "WaitToKillServiceTimeout",
                       "5000", winreg.REG_SZ)
        self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
                       "Start_TrackDocs", 1, winreg.REG_DWORD)

        run_args(["netsh", "int", "tcp", "set", "global", "autotuninglevel=normal"])
        run_args(["netsh", "int", "tcp", "set", "global", "rss=enabled"])

    def tweaks_restore_defaults(self):
        if not messagebox.askyesno(t("t_undo_title"), t("t_undo_confirm")):
            return

        self.log_a("log_t_undo")

        def run():
            try:
                for svc, start in SERVICE_DEFAULTS.items():
                    self._service_set_start(svc, start)

                self._del_hklm(r"SOFTWARE\Policies\Microsoft\Windows\DataCollection",
                               "AllowTelemetry")

                ads = r"Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager"
                for name in ("SubscribedContent-338388Enabled", "SubscribedContent-338389Enabled",
                             "SubscribedContent-353694Enabled", "SubscribedContent-353696Enabled",
                             "SubscribedContent-310093Enabled", "SoftLandingEnabled",
                             "SystemPaneSuggestionsEnabled", "RotatingLockScreenOverlayEnabled"):
                    self._set_hkcu(ads, name, 1, winreg.REG_DWORD)

                search = r"Software\Microsoft\Windows\CurrentVersion\Search"
                self._set_hkcu(search, "BingSearchEnabled", 1, winreg.REG_DWORD)
                self._set_hkcu(search, "BackgroundAppGlobalToggle", 1, winreg.REG_DWORD)

                self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications",
                               "GlobalUserDisabled", 0, winreg.REG_DWORD)

                adv = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
                self._set_hkcu(adv, "TaskbarDa", 1, winreg.REG_DWORD)
                self._set_hkcu(adv, "TaskbarMn", 1, winreg.REG_DWORD)
                self._set_hkcu(adv, "ShowCopilotButton", 1, winreg.REG_DWORD)

                self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\Explorer\Serialize",
                               "StartupDelayInMSec", 400, winreg.REG_DWORD)
                self._set_hkcu(r"Software\Microsoft\Windows\Windows Error Reporting",
                               "Disabled", 0, winreg.REG_DWORD)
                self._set_hkcu(r"Software\Microsoft\Windows\CurrentVersion\WindowsStore\WindowsUpdate",
                               "AutoDownload", 4, winreg.REG_DWORD)
                self._set_hklm(r"SOFTWARE\Microsoft\Windows\CurrentVersion\DeliveryOptimization\Config",
                               "DODownloadMode", 1, winreg.REG_DWORD)

                self._restore_extra_tweaks()

                run_args(["fsutil", "behavior", "set", "memoryusage", "1"])
                for task in TELEMETRY_TASKS:
                    run_args(["schtasks", "/Change", "/TN", task, "/Enable"])

                self.after(0, lambda: self.log_ok("ok_t_undo"))
                self.after(2500, lambda: messagebox.showinfo(t("msg_done"), t("ok_t_undo")))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    # ---------- NETWORK ----------
    def create_network_page(self):
        page = ctk.CTkFrame(self.main_area, fg_color=BG_DARK, corner_radius=0)
        self.pages["Network"] = page

        ctk.CTkLabel(page, text=f"🌐 {t('net_title')}", font=("Segoe UI", 26, "bold"),
                     text_color=TEXT_MAIN).pack(anchor="w", padx=30, pady=(30, 5))
        ctk.CTkLabel(page, text=t("net_sub"),
                     font=("Segoe UI", 12), text_color=TEXT_DIM).pack(anchor="w", padx=30, pady=(0, 20))

        ctk.CTkButton(page, text=f"🌐 {t('btn_net_full_reset')}", height=60,
                      fg_color=WARNING_YELLOW, hover_color="#e0b040", text_color=BG_DARK,
                      font=("Segoe UI", 16, "bold"),
                      command=self.network_full_reset).pack(fill="x", padx=30, pady=(0, 20))

        scroll = ctk.CTkScrollableFrame(page, fg_color=BG_DARK)
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        tools = [
            (f"🌐 {t('n_flush_title')}", t("c_dns_desc"), self.flush_dns),
            (f"🔌 {t('n_winsock_title')}", t("n_winsock_desc"), self.reset_winsock),
            (f"📡 {t('n_tcpip_title')}", t("n_tcpip_desc"), self.reset_tcpip),
            (f"🔄 {t('n_renew_title')}", t("n_renew_desc"), self.renew_ip),
            (f"📊 {t('n_ping_title')}", t("n_ping_desc"), self.ping_test),
            (f"🌍 {t('n_ipconfig_title')}", t("n_ipconfig_desc"), self.show_ipconfig),
            (f"📶 {t('n_wifi_title')}", t("n_wifi_desc"), self.show_wifi_profiles),
        ]

        for title, desc, cmd in tools:
            card = ctk.CTkFrame(scroll, fg_color=BG_CARD, corner_radius=12)
            card.pack(fill="x", padx=10, pady=6)

            left = ctk.CTkFrame(card, fg_color="transparent")
            left.pack(side="left", fill="both", expand=True, padx=20, pady=12)

            ctk.CTkLabel(left, text=title, font=("Segoe UI", 14, "bold"),
                         text_color=TEXT_MAIN).pack(anchor="w")
            ctk.CTkLabel(left, text=desc, font=("Segoe UI", 11),
                         text_color=TEXT_DIM).pack(anchor="w")

            ctk.CTkButton(card, text=f"▶ {t('btn_run')}", width=140, height=38,
                          fg_color=ACCENT, hover_color=ACCENT_HOVER,
                          text_color=BG_DARK, font=("Segoe UI", 12, "bold"),
                          command=cmd).pack(side="right", padx=20)

    def network_full_reset(self):
        if not messagebox.askyesno(t("net_reset"), t("net_confirm")):
            return

        self.log_a("log_net_reset")

        def run():
            run_cmd("ipconfig /flushdns")
            run_cmd("netsh winsock reset")
            run_cmd("netsh int ip reset")
            run_cmd("ipconfig /release")
            run_cmd("ipconfig /renew")
            self.after(0, lambda: self.log_ok("ok_net_reset"))
            self.after(0, lambda: messagebox.showinfo("OK", t("net_done_msg")))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def reset_winsock(self):
        self.log_a("log_winsock")

        def run():
            r = run_cmd("netsh winsock reset")
            self.after(0, lambda: self.log_ok("ok_winsock"))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def reset_tcpip(self):
        self.log_a("log_tcpip")

        def run():
            run_cmd("netsh int ip reset")
            self.after(0, lambda: self.log_ok("ok_tcpip"))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def renew_ip(self):
        self.log_a("log_renew")

        def run():
            run_cmd("ipconfig /release")
            run_cmd("ipconfig /renew")
            self.after(0, lambda: self.log_ok("ok_renew"))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def ping_test(self):
        self.log_a("log_ping")

        def run():
            r = run_cmd("ping -n 4 google.com")
            self.after(0, lambda: self.log(r.stdout[:500] if r.stdout else t("ping_failed")))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def show_ipconfig(self):
        self.log_a("log_ipconfig")

        def run():
            r = run_cmd("ipconfig /all")
            self.after(0, lambda: self.log(r.stdout[:1000] if r.stdout else t("ipconfig_failed")))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def show_wifi_profiles(self):
        self.log_a("log_wifi")

        def run():
            r = run_cmd("netsh wlan show profiles")
            self.after(0, lambda: self.log(r.stdout[:800] if r.stdout else t("wifi_none")))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    # ---------- SYSTEM INFO ----------
    def create_sysinfo_page(self):
        page = ctk.CTkFrame(self.main_area, fg_color=BG_DARK, corner_radius=0)
        self.pages["System Info"] = page

        header = ctk.CTkFrame(page, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 5))

        ctk.CTkLabel(header, text=f"💻 {t('sysinfo_title')}", font=("Segoe UI", 26, "bold"),
                     text_color=TEXT_MAIN).pack(side="left")

        ctk.CTkButton(header, text=f"🔄 {t('btn_refresh')}", fg_color=ACCENT,
                      hover_color=ACCENT_HOVER, text_color=BG_DARK,
                      font=("Segoe UI", 12, "bold"), height=35,
                      command=self.load_sysinfo).pack(side="right")
        ctk.CTkLabel(page, text=t("sysinfo_sub"),
                     font=("Segoe UI", 12), text_color=TEXT_DIM).pack(anchor="w", padx=30, pady=(0, 20))
        self.sysinfo_box = ctk.CTkTextbox(page, fg_color="#0d1117", text_color=TEXT_MAIN, font=("Consolas", 11))
        self.sysinfo_box.pack(fill="both", expand=True, padx=30, pady=(0, 30))
        self.sysinfo_box.insert("end", t("sysinfo_hint", btn=f"🔄 {t('btn_refresh')}"))
        self.sysinfo_box.configure(state="disabled")

    def load_sysinfo(self):
        self.log_info("log_sysinfo")

        self.sysinfo_box.configure(state="normal")
        self.sysinfo_box.delete("1.0", "end")
        self.sysinfo_box.insert("end", t("sysinfo_loading") + "\n")
        self.sysinfo_box.configure(state="disabled")

        def run():
            info = []
            try:
                info.append("=" * 60)
                info.append("  " + t("sysinfo_header"))
                info.append("=" * 60)

                name, build = get_windows_info()
                info.append(f"\n🪟 OS: {name} (build {build})")
                info.append(f"💻 {t('si_pc')}: {platform.node()}")
                info.append(f"👤 {t('si_user')}: {os.environ.get('USERNAME', 'N/A')}")
                info.append(f"🐍 Python: {platform.python_version()}")

                try:
                    r = run_ps("Get-CimInstance Win32_Processor | Select-Object -ExpandProperty Name")
                    cpu = r.stdout.strip()
                    if cpu:
                        info.append(f"\n🔥 CPU: {cpu}")
                except Exception:
                    pass

                try:
                    r = run_ps("(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory")
                    ram = int(r.stdout.strip()) // (1024**3)
                    info.append(f"🧠 RAM: {ram} GB")
                except Exception:
                    pass

                try:
                    total, used, free = shutil.disk_usage("C:\\")
                    info.append(f"\n💾 {t('si_disk')}")
                    info.append(f"   {t('si_total')}: {total // (1024**3)} GB")
                    info.append(f"   {t('si_used')}: {used // (1024**3)} GB")
                    info.append(f"   {t('si_free')}: {free // (1024**3)} GB")
                except Exception:
                    pass

                try:
                    r = run_ps("Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name")
                    gpu = r.stdout.strip().replace("\n", ", ")
                    if gpu:
                        info.append(f"\n🎮 GPU: {gpu}")
                except Exception:
                    pass

                try:
                    r = run_ps("(Get-CimInstance Win32_OperatingSystem).LastBootUpTime")
                    info.append(f"\n⏰ {t('si_boot')}: {r.stdout.strip()}")
                except Exception:
                    pass

                info.append("\n" + "=" * 60)

            except Exception as e:
                info.append(f"\n[{t('tag_error')}] {e}")

            text = "\n".join(info)
            self.after(0, lambda: self._set_sysinfo(text))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def _set_sysinfo(self, text):
        self.sysinfo_box.configure(state="normal")
        self.sysinfo_box.delete("1.0", "end")
        self.sysinfo_box.insert("end", text)
        self.sysinfo_box.configure(state="disabled")
        self.log_ok("ok_sysinfo")

    # ---------- PROFILE ----------
    def create_profile_page(self):
        page = ctk.CTkFrame(self.main_area, fg_color=BG_DARK, corner_radius=0)
        self.pages["Profile"] = page

        ctk.CTkLabel(page, text=f"👤 {t('nav_profile')}", font=("Segoe UI", 26, "bold"),
                     text_color=TEXT_MAIN).pack(anchor="w", padx=30, pady=(30, 5))
        ctk.CTkLabel(page, text=t("profile_sub"),
                     font=("Segoe UI", 12), text_color=TEXT_DIM).pack(anchor="w", padx=30, pady=(0, 20))

        self.profile_card = ctk.CTkFrame(page, fg_color=BG_CARD, corner_radius=12)
        self.profile_card.pack(fill="x", padx=30, pady=10)

        avatar_frame = ctk.CTkFrame(self.profile_card, fg_color="transparent")
        avatar_frame.pack(fill="x", padx=30, pady=(30, 20))

        avatar = ctk.CTkLabel(avatar_frame, text="👤", font=("Segoe UI", 60),
                              text_color=ACCENT)
        avatar.pack(side="left", padx=(0, 20))

        info = ctk.CTkFrame(avatar_frame, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True)

        self.profile_email = ctk.CTkLabel(info, text=f"📧 {self.user_email}",
                                            font=("Segoe UI", 18, "bold"),
                                            text_color=TEXT_MAIN)
        self.profile_email.pack(anchor="w")

        self.profile_role_badge = ctk.CTkLabel(info, text=f"🎯 {t('pf_role')}: {t('loading')}",
                                                 font=("Segoe UI", 13),
                                                 text_color=TEXT_DIM)
        self.profile_role_badge.pack(anchor="w", pady=(5, 0))

        details = ctk.CTkFrame(self.profile_card, fg_color="transparent")
        details.pack(fill="x", padx=30, pady=(0, 20))

        for label, attr in [("🆔 User ID", "user_id"),
                              (f"⏰ {t('pf_last_login')}", "last_login"),
                              (f"🌐 {t('pf_ip')}", "ip"),
                              (f"🌍 {t('pf_country')}", "country"),
                              (f"🏙️ {t('pf_city')}", "city"),
                              (f"📡 {t('pf_isp')}", "isp"),
                              (f"🔥 {t('pf_status')}", "status")]:
            row = ctk.CTkFrame(details, fg_color="transparent")
            row.pack(fill="x", pady=6)
            ctk.CTkLabel(row, text=label, width=190, anchor="w",
                         font=("Segoe UI", 12), text_color=TEXT_DIM).pack(side="left")
            val = ctk.CTkLabel(row, text=t("loading"), anchor="w",
                                font=("Consolas", 12), text_color=TEXT_MAIN)
            val.pack(side="left")
            setattr(self, f"{attr}_label", val)

        self.user_id_label.configure(text=self.user_email[:25])
        self.status_label.configure(text=f"🟢 {t('status_active')}", text_color=SUCCESS_GREEN)

        role_info = ctk.CTkFrame(page, fg_color=BG_CARD, corner_radius=12)
        role_info.pack(fill="x", padx=30, pady=10)

        ctk.CTkLabel(role_info, text=f"🎯 {t('pf_role_means')}",
                     font=("Segoe UI", 13, "bold"), text_color=TEXT_MAIN).pack(anchor="w", padx=20, pady=(15, 8))

        self.role_desc_label = ctk.CTkLabel(role_info, text=t("loading"),
                                              font=("Segoe UI", 11),
                                              text_color=TEXT_DIM,
                                              justify="left", anchor="w", wraplength=700)
        self.role_desc_label.pack(anchor="w", padx=20, pady=(0, 15))

        ctk.CTkButton(page, text=f"🚪 {t('btn_logout')}", fg_color=ERROR_RED,
                      hover_color="#c03030", height=45,
                      font=("Segoe UI", 13, "bold"),
                      command=self.do_logout).pack(fill="x", padx=30, pady=(30, 10))

    def refresh_profile(self):
        if "Profile" not in self.pages:
            return

        if self.user_role == "owner":
            role_text = f"👑 {t('role_owner')}"
            role_color = OWNER_GOLD
            role_desc = f"👑 {t('role_owner_desc')}"
        elif self.user_role == "admin":
            role_text = f"🛡️ {t('role_admin')}"
            role_color = ADMIN_PURPLE
            role_desc = f"🛡️ {t('role_admin_desc')}"
        else:
            role_text = f"👤 {t('role_consumer')}"
            role_color = ACCENT
            role_desc = f"👤 {t('role_consumer_desc')}"

        if hasattr(self, "profile_role_badge"):
            self.profile_role_badge.configure(text=f"🎯 {t('pf_role')}: {role_text}", text_color=role_color)
        if hasattr(self, "role_desc_label"):
            self.role_desc_label.configure(text=role_desc)

    def load_profile_location(self):
        def run():
            try:
                hostname = socket.gethostname()
                local_ip = socket.gethostbyname(hostname)
            except Exception:
                local_ip = "N/A"

            try:
                req = urllib.request.Request(
                    "https://ipapi.co/json/",
                    headers={"User-Agent": "Mozilla/5.0 (DexnerUltimateTool)"}
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    data = json.loads(resp.read().decode("utf-8"))

                ip = data.get("ip", local_ip)
                country = data.get("country_name", "?")
                country_code = data.get("country_code", "")
                city = data.get("city", "?")
                region = data.get("region", "")
                isp = data.get("org", "?")

                flag = self._country_flag(country_code) if country_code else "🌍"
                last_login = datetime.now().strftime("%d.%m.%Y %H:%M:%S")

                self.after(0, lambda: self.ip_label.configure(text=ip, text_color=ACCENT))
                self.after(0, lambda: self.country_label.configure(text=f"{flag} {country}"))
                self.after(0, lambda: self.city_label.configure(
                    text=f"{city}, {region}" if region else city))
                self.after(0, lambda: self.isp_label.configure(text=isp))
                self.after(0, lambda: self.last_login_label.configure(text=last_login))

                self.log_info("log_login_from", city=city, country=country, ip=ip)

            except Exception as e:
                err_text = str(e)
                self.after(0, lambda: self.ip_label.configure(text=local_ip, text_color=ACCENT))
                self.after(0, lambda: self.country_label.configure(text=t("loc_failed")))
                self.after(0, lambda: self.city_label.configure(text=t("loc_failed")))
                self.after(0, lambda: self.isp_label.configure(text="N/A"))
                self.after(0, lambda: self.last_login_label.configure(
                    text=datetime.now().strftime("%d.%m.%Y %H:%M:%S")))
                self.log_err("err_location", e=err_text)

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def _country_flag(self, country_code):
        try:
            return chr(ord(country_code[0]) + 127397) + chr(ord(country_code[1]) + 127397)
        except Exception:
            return "🌍"
            # ---------- ADMIN ----------
    def create_admin_page(self):
        page = ctk.CTkFrame(self.main_area, fg_color=BG_DARK, corner_radius=0)
        self.pages["Admin"] = page

        header = ctk.CTkFrame(page, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 5))

        ctk.CTkLabel(header, text=f"👑 {t('admin_title')}", font=("Segoe UI", 26, "bold"),
                     text_color=TEXT_MAIN).pack(side="left")

        if self.is_owner_user:
            ctk.CTkLabel(header, text="👑 OWNER", font=("Segoe UI", 12, "bold"),
                         text_color=OWNER_GOLD).pack(side="left", padx=(15, 0))

        ctk.CTkLabel(page, text=t("admin_sub"),
                     font=("Segoe UI", 12), text_color=TEXT_DIM).pack(anchor="w", padx=30, pady=(0, 15))

        stats_frame = ctk.CTkFrame(page, fg_color="transparent")
        stats_frame.pack(fill="x", padx=30, pady=(0, 20))

        self.admin_stats_labels = {}
        for key, label, color in [
            ("total_users", f"👥 {t('stat_users')}", "#00d4ff"),
            ("active_users", f"🟢 {t('stat_active')}", "#2ed573"),
            ("disabled_users", f"🔴 {t('stat_banned')}", "#ff4757"),
            ("total_admins", f"👑 {t('stat_admins')}", "#feca57"),
        ]:
            c = ctk.CTkFrame(stats_frame, fg_color=BG_CARD, corner_radius=10, height=90)
            c.pack(side="left", expand=True, fill="x", padx=5)
            c.pack_propagate(False)
            ctk.CTkLabel(c, text=label, font=("Segoe UI", 11),
                         text_color=TEXT_DIM).pack(anchor="w", padx=15, pady=(12, 3))
            val = ctk.CTkLabel(c, text="--", font=("Segoe UI", 20, "bold"),
                                text_color=color)
            val.pack(anchor="w", padx=15)
            self.admin_stats_labels[key] = val

        scroll = ctk.CTkScrollableFrame(page, fg_color=BG_DARK)
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        ctk.CTkLabel(scroll, text=f"👑 {t('stat_admins')}", font=("Segoe UI", 16, "bold"),
                     text_color=TEXT_MAIN).pack(anchor="w", padx=10, pady=(10, 5))

        admins_frame = ctk.CTkFrame(scroll, fg_color=BG_CARD, corner_radius=10)
        admins_frame.pack(fill="x", padx=10, pady=(0, 20))

        self.admins_list_frame = ctk.CTkFrame(admins_frame, fg_color="transparent")
        self.admins_list_frame.pack(fill="x", padx=15, pady=10)

        ctk.CTkButton(admins_frame, text=f"➕ {t('btn_add_admin')}", fg_color=ACCENT,
                      hover_color=ACCENT_HOVER, text_color=BG_DARK,
                      font=("Segoe UI", 12, "bold"), height=38,
                      command=self.add_admin_dialog).pack(fill="x", padx=15, pady=(0, 15))

        ctk.CTkLabel(scroll, text=f"👥 {t('stat_users')}", font=("Segoe UI", 16, "bold"),
                     text_color=TEXT_MAIN).pack(anchor="w", padx=10, pady=(10, 5))

        users_frame = ctk.CTkFrame(scroll, fg_color=BG_CARD, corner_radius=10)
        users_frame.pack(fill="x", padx=10, pady=(0, 10))

        self.users_list_frame = ctk.CTkFrame(users_frame, fg_color="transparent")
        self.users_list_frame.pack(fill="x", padx=15, pady=15)

        # ── ADMIN TICKETY ──
        ctk.CTkLabel(scroll, text=f"🎫 {t('ticket_title')}", font=("Segoe UI", 16, "bold"),
                     text_color=TEXT_MAIN).pack(anchor="w", padx=10, pady=(20, 5))

        tickets_frame = ctk.CTkFrame(scroll, fg_color=BG_CARD, corner_radius=10)
        tickets_frame.pack(fill="x", padx=10, pady=(0, 10))

        filter_row = ctk.CTkFrame(tickets_frame, fg_color="transparent")
        filter_row.pack(fill="x", padx=15, pady=(10, 5))

        self.admin_ticket_filter = ctk.StringVar(value="all")
        for label_key, val in [("ticket_filter_all", "all"),
                                ("ticket_filter_open", "open"),
                                ("ticket_filter_progress", "in_progress"),
                                ("ticket_filter_closed", "closed")]:
            ctk.CTkRadioButton(filter_row, text=t(label_key),
                                variable=self.admin_ticket_filter, value=val,
                                fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                text_color=TEXT_MAIN, font=("Segoe UI", 10),
                                command=self.refresh_admin_tickets).pack(side="left", padx=(0, 12))

        ctk.CTkButton(filter_row, text="🔄", width=40, height=28,
                      fg_color=BG_PANEL, hover_color=BG_DARK,
                      text_color=TEXT_MAIN, font=("Segoe UI", 12),
                      command=self.refresh_admin_tickets).pack(side="right")

        ctk.CTkButton(filter_row, text=f"🩹 {t('btn_migrate')}", width=170, height=28,
                      fg_color=WARNING_YELLOW, hover_color="#e0b040",
                      text_color=BG_DARK, font=("Segoe UI", 10, "bold"),
                      command=self.do_migrate_tickets).pack(side="right", padx=(0, 6))

        self.admin_tickets_list = ctk.CTkFrame(tickets_frame, fg_color="transparent")
        self.admin_tickets_list.pack(fill="x", padx=15, pady=(5, 15))

        ctk.CTkLabel(self.admin_tickets_list, text="⏳ Načítavam...",
                     font=("Segoe UI", 11), text_color=TEXT_DIM).pack(pady=15)

        self.after(500, self.refresh_admin_data)
        self.after(800, self.refresh_admin_tickets)

        # Zosynchronizuj admin claim s Firestore pravidlami.
        threading.Thread(target=self._sync_admin_claims, daemon=True).start()

    def do_migrate_tickets(self):
        """Doplni user_email do starych sprav, aby ich pustili firestore.rules."""
        if not messagebox.askyesno(t("btn_migrate"), t("migrate_confirm")):
            return

        self.log_a("log_migrate")

        def run():
            try:
                preview = admin_module.migrate_message_owners(dry_run=True)
                if preview.get("error"):
                    self.after(0, lambda m=preview["error"]: self.log_err_text(m))
                    return

                if not preview["messages"] and not preview["tickets"]:
                    self.after(0, lambda: self.log_ok("ok_migrate_none"))
                    self.after(0, lambda: messagebox.showinfo(
                        t("msg_done"), t("ok_migrate_none")))
                    return

                result = admin_module.migrate_message_owners(dry_run=False)
                if result.get("error"):
                    self.after(0, lambda m=result["error"]: self.log_err_text(m))
                    return

                done_msg = t("ok_migrate", m=result["messages"], k=result["tickets"])
                self.after(0, lambda: self.log_ok(
                    "ok_migrate", m=result["messages"], k=result["tickets"]))

                problems = result.get("problems") or []
                if problems:
                    self.after(0, lambda n=len(problems): self.log_err(
                        "err_migrate_problems", n=n))
                    done_msg += "\n" + t("err_migrate_problems", n=len(problems))

                self.after(0, self.refresh_admin_tickets)
                self.after(0, lambda: messagebox.showinfo(t("msg_done"), done_msg))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.log_err_text(msg))

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread

    def _sync_admin_claims(self):
        """Nastavi custom claim 'admin' pre adminov (pre firestore.rules)."""
        try:
            admin_module.sync_claims()
        except Exception as e:
            print(f"[ERROR] sync claims: {e}")

    def refresh_admin_data(self):
        if not ADMIN_AVAILABLE:
            return

        def load_stats():
            try:
                stats = admin_module.get_stats()
                self.after(0, lambda: self.update_admin_stats(stats))
            except Exception:
                pass

        def load_admins():
            try:
                admins = admin_module.list_admins()
                self.after(0, lambda: self.render_admins(admins))
            except Exception:
                pass

        def load_users():
            try:
                users = admin_module.list_users()
                self.after(0, lambda: self.render_users(users))
            except Exception:
                pass

        threading.Thread(target=load_stats, daemon=True).start()
        threading.Thread(target=load_admins, daemon=True).start()
        threading.Thread(target=load_users, daemon=True).start()

    def refresh_admin_tickets(self):
        if not TICKET_AVAILABLE or not hasattr(self, "admin_tickets_list"):
            return

        def load():
            try:
                status_filter = self.admin_ticket_filter.get()
                status = None if status_filter == "all" else status_filter
                tickets = ticket.list_all_tickets(status=status, limit=50)
                self.after(0, lambda: self.render_admin_tickets(tickets))
            except Exception as e:
                print(f"[ERROR] admin tickets: {e}")

        threading.Thread(target=load, daemon=True).start()

    def render_admin_tickets(self, tickets):
        if not hasattr(self, "admin_tickets_list"):
            return

        for w in self.admin_tickets_list.winfo_children():
            w.destroy()

        if not tickets:
            ctk.CTkLabel(self.admin_tickets_list, text=t("ticket_empty"),
                         font=("Segoe UI", 11), text_color=TEXT_DIM).pack(pady=15)
            return

        for tk in tickets:
            tid = tk.get("id", "")
            subject = tk.get("subject", "(bez predmetu)")
            status = tk.get("status", "open")
            user_email = tk.get("user_email", "?")
            msg_count = tk.get("message_count", 0)
            updated = ticket.format_date(tk.get("updated_at"))

            row = ctk.CTkFrame(self.admin_tickets_list, fg_color=BG_PANEL, corner_radius=8)
            row.pack(fill="x", pady=4)

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", fill="x", expand=True, padx=12, pady=8)

            ctk.CTkLabel(info, text=f"{ticket.get_status_emoji(status)} {subject}",
                         font=("Segoe UI", 12, "bold"), text_color=TEXT_MAIN,
                         anchor="w").pack(anchor="w")
            ctk.CTkLabel(info,
                         text=f"👤 {user_email}  •  💬 {msg_count}  •  🕐 {updated}",
                         font=("Segoe UI", 9), text_color=TEXT_DIM,
                         anchor="w").pack(anchor="w")

            ctk.CTkButton(row, text=t("ticket_open_btn"), width=100, height=30,
                          fg_color=ACCENT, hover_color=ACCENT_HOVER,
                          text_color=BG_DARK, font=("Segoe UI", 10, "bold"),
                          command=lambda i=tid: self.open_ticket_dialog(i)
                          ).pack(side="right", padx=10)

    def update_admin_stats(self, stats):
        for key, label in self.admin_stats_labels.items():
            val = stats.get(key, 0)
            label.configure(text=str(val))

    def render_admins(self, admins):
        for widget in self.admins_list_frame.winfo_children():
            widget.destroy()

        if not admins:
            ctk.CTkLabel(self.admins_list_frame, text=t("no_admins"),
                         font=("Segoe UI", 11), text_color=TEXT_DIM).pack(pady=10)
            return

        for a in admins:
            email = a.get("email", "?")
            role = a.get("role", "admin")

            row = ctk.CTkFrame(self.admins_list_frame, fg_color="transparent")
            row.pack(fill="x", pady=4)

            ctk.CTkLabel(row, text=f"📧 {email}", font=("Consolas", 11),
                         text_color=TEXT_MAIN, anchor="w").pack(side="left")

            if role == "owner":
                ctk.CTkLabel(row, text="👑 OWNER", font=("Segoe UI", 10, "bold"),
                             text_color=OWNER_GOLD).pack(side="left", padx=(15, 0))
            else:
                ctk.CTkLabel(row, text="🛡️ ADMIN", font=("Segoe UI", 10, "bold"),
                             text_color=ADMIN_PURPLE).pack(side="left", padx=(15, 0))

            if role != "owner" and email.lower() != self.user_email.lower():
                ctk.CTkButton(row, text="🗑️", width=35, height=28,
                              fg_color=BG_PANEL, hover_color="#5a1a1a",
                              text_color=TEXT_MAIN, font=("Segoe UI", 12),
                              command=lambda e=email: self.do_remove_admin(e)).pack(side="right")

    def render_users(self, users):
        for widget in self.users_list_frame.winfo_children():
            widget.destroy()

        if not users:
            ctk.CTkLabel(self.users_list_frame, text=t("no_users"),
                         font=("Segoe UI", 11), text_color=TEXT_DIM).pack(pady=10)
            return

        for u in users:
            email = u.get("email", "?")
            uid = u.get("uid", "")
            disabled = u.get("disabled", False)

            row = ctk.CTkFrame(self.users_list_frame, fg_color=BG_PANEL, corner_radius=8)
            row.pack(fill="x", pady=4)

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="left", fill="x", expand=True, padx=12, pady=8)

            ctk.CTkLabel(info, text=f"📧 {email}", font=("Consolas", 11),
                         text_color=TEXT_MAIN, anchor="w").pack(anchor="w")

            status = f"🔴 {t('user_banned')}" if disabled else f"🟢 {t('user_active')}"
            status_color = ERROR_RED if disabled else SUCCESS_GREEN
            ctk.CTkLabel(info, text=status, font=("Segoe UI", 9),
                         text_color=status_color, anchor="w").pack(anchor="w")

            btns = ctk.CTkFrame(row, fg_color="transparent")
            btns.pack(side="right", padx=10)

            if disabled:
                ctk.CTkButton(btns, text=f"✅ {t('btn_unban')}", width=110, height=30,
                              fg_color=SUCCESS_GREEN, hover_color="#26b562",
                              text_color="white", font=("Segoe UI", 10, "bold"),
                              command=lambda u=uid: self.do_enable_user(u)).pack(side="left", padx=2)
            else:
                ctk.CTkButton(btns, text=f"🚫 {t('btn_ban')}", width=110, height=30,
                              fg_color=WARNING_YELLOW, hover_color="#e0b040",
                              text_color=BG_DARK, font=("Segoe UI", 10, "bold"),
                              command=lambda u=uid: self.do_disable_user(u)).pack(side="left", padx=2)

            ctk.CTkButton(btns, text="📧", width=35, height=30,
                          fg_color=BG_CARD, hover_color=BG_DARK,
                          text_color=TEXT_MAIN, font=("Segoe UI", 12),
                          command=lambda e=email: self.do_reset_password(e)).pack(side="left", padx=2)

            ctk.CTkButton(btns, text="🗑️", width=35, height=30,
                          fg_color=BG_CARD, hover_color="#5a1a1a",
                          text_color=TEXT_MAIN, font=("Segoe UI", 12),
                          command=lambda u=uid, e=email: self.do_delete_user(u, e)).pack(side="left", padx=2)

    def add_admin_dialog(self):
        dialog = ctk.CTkToplevel(self)
        dialog.title(t("btn_add_admin"))
        dialog.geometry("450x280")
        dialog.configure(fg_color=BG_DARK)
        dialog.transient(self)
        dialog.grab_set()

        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - 225
        y = (dialog.winfo_screenheight() // 2) - 140
        dialog.geometry(f"450x280+{x}+{y}")

        ctk.CTkLabel(dialog, text=f"👑 {t('btn_add_admin')}", font=("Segoe UI", 18, "bold"),
                     text_color=TEXT_MAIN).pack(pady=(25, 15))

        ctk.CTkLabel(dialog, text=t("dlg_email_label"), font=("Segoe UI", 12),
                     text_color=TEXT_DIM, anchor="w").pack(fill="x", padx=40, pady=(5, 3))

        email_entry = ctk.CTkEntry(dialog, height=40, fg_color=BG_PANEL,
                                     border_color=ACCENT, text_color=TEXT_MAIN,
                                     placeholder_text="email@gmail.com",
                                     font=("Segoe UI", 12))
        email_entry.pack(fill="x", padx=40, pady=(0, 15))

        role_var = ctk.StringVar(value="admin")
        role_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        role_frame.pack(fill="x", padx=40, pady=(0, 15))

        ctk.CTkLabel(role_frame, text=f"{t('pf_role')}:", font=("Segoe UI", 11),
                     text_color=TEXT_DIM).pack(side="left", padx=(0, 10))
        ctk.CTkRadioButton(role_frame, text="🛡️ Admin", variable=role_var,
                            value="admin", fg_color=ACCENT,
                            text_color=TEXT_MAIN).pack(side="left", padx=5)
        ctk.CTkRadioButton(role_frame, text="👑 Owner", variable=role_var,
                            value="owner", fg_color=OWNER_GOLD,
                            text_color=TEXT_MAIN).pack(side="left", padx=5)

        def do_add():
            email = email_entry.get().strip()
            role = role_var.get()
            if not email:
                messagebox.showerror(t("msg_error"), t("dlg_enter_email"))
                return
            try:
                ok, msg = admin_module.add_admin(email, role=role)
                if ok:
                    messagebox.showinfo("OK", msg)
                    dialog.destroy()
                    self.refresh_admin_data()
                else:
                    messagebox.showerror(t("msg_error"), msg)
            except Exception as e:
                messagebox.showerror(t("msg_error"), str(e))

        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(fill="x", padx=40, pady=(5, 20))

        ctk.CTkButton(btn_frame, text=f"➕ {t('btn_add')}", fg_color=ACCENT,
                      hover_color=ACCENT_HOVER, text_color=BG_DARK,
                      font=("Segoe UI", 12, "bold"), height=40,
                      command=do_add).pack(side="left", fill="x", expand=True, padx=(0, 5))

        ctk.CTkButton(btn_frame, text=t("btn_cancel"), fg_color=BG_CARD,
                      hover_color=BG_PANEL, text_color=TEXT_MAIN,
                      font=("Segoe UI", 12), height=40,
                      command=dialog.destroy).pack(side="right", padx=(5, 0))

    def do_remove_admin(self, email):
        if not messagebox.askyesno(t("remove_admin_title"), t("remove_admin_confirm", email=email)):
            return
        try:
            ok, msg = admin_module.remove_admin(email, by_email=self.user_email)
            if ok:
                messagebox.showinfo("OK", msg)
                self.refresh_admin_data()
            else:
                messagebox.showerror(t("msg_error"), msg)
        except Exception as e:
            messagebox.showerror(t("msg_error"), str(e))

    def do_disable_user(self, uid):
        if not messagebox.askyesno(t("btn_ban"), t("ban_confirm")):
            return
        try:
            ok, msg = admin_module.disable_user(uid)
            if ok:
                messagebox.showinfo("OK", msg)
                self.refresh_admin_data()
            else:
                messagebox.showerror(t("msg_error"), msg)
        except Exception as e:
            messagebox.showerror(t("msg_error"), str(e))

    def do_enable_user(self, uid):
        try:
            ok, msg = admin_module.enable_user(uid)
            if ok:
                messagebox.showinfo("OK", msg)
                self.refresh_admin_data()
            else:
                messagebox.showerror(t("msg_error"), msg)
        except Exception as e:
            messagebox.showerror(t("msg_error"), str(e))

    def do_delete_user(self, uid, email):
        if not messagebox.askyesno(t("delete_user_title"), t("delete_user_confirm", email=email)):
            return
        try:
            ok, msg = admin_module.delete_user(uid)
            if ok:
                messagebox.showinfo("OK", msg)
                self.refresh_admin_data()
            else:
                messagebox.showerror(t("msg_error"), msg)
        except Exception as e:
            messagebox.showerror(t("msg_error"), str(e))

    def do_reset_password(self, email):
        try:
            ok, msg = admin_module.send_reset_email(email)
            if ok:
                messagebox.showinfo("OK", msg)
            else:
                messagebox.showerror(t("msg_error"), msg)
        except Exception as e:
            messagebox.showerror(t("msg_error"), str(e))

    def do_logout(self):
        if not messagebox.askyesno(t("btn_logout"), t("logout_confirm")):
            return
        try:
            from auth import FirebaseAuth
            auth = FirebaseAuth()
            auth.logout()
        except Exception:
            pass
        self.restart_app()
        self.destroy()

    def restart_app(self):
        """Spusti aplikaciu nanovo (funguje aj v .exe)."""
        try:
            if getattr(sys, "frozen", False):
                subprocess.Popen([sys.executable] + sys.argv[1:])
            else:
                subprocess.Popen([sys.executable] + sys.argv,
                                 cwd=os.path.dirname(os.path.abspath(__file__)))
        except Exception as e:
            print(f"[ERROR] restart: {e}")

    # ---------- SUPPORT (TICKETY) ----------
    def create_support_page(self):
        page = ctk.CTkFrame(self.main_area, fg_color=BG_DARK, corner_radius=0)
        self.pages["Support"] = page

        header = ctk.CTkFrame(page, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 5))

        ctk.CTkLabel(header, text=f"🎫 {t('ticket_title')}", font=("Segoe UI", 26, "bold"),
                     text_color=TEXT_MAIN).pack(side="left")

        ctk.CTkButton(header, text=f"➕ {t('ticket_new')}", fg_color=ACCENT,
                      hover_color=ACCENT_HOVER, text_color=BG_DARK,
                      font=("Segoe UI", 12, "bold"), height=38,
                      command=self.new_ticket_dialog).pack(side="right")

        ctk.CTkLabel(page, text=t("ticket_sub"),
                     font=("Segoe UI", 12), text_color=TEXT_DIM).pack(anchor="w", padx=30, pady=(0, 15))

        filter_frame = ctk.CTkFrame(page, fg_color="transparent")
        filter_frame.pack(fill="x", padx=30, pady=(0, 10))

        self.ticket_filter = ctk.StringVar(value="all")
        for label_key, val in [("ticket_filter_all", "all"),
                                ("ticket_filter_open", "open"),
                                ("ticket_filter_progress", "in_progress"),
                                ("ticket_filter_closed", "closed")]:
            ctk.CTkRadioButton(filter_frame, text=t(label_key), variable=self.ticket_filter,
                                value=val, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                text_color=TEXT_MAIN, font=("Segoe UI", 11),
                                command=self.refresh_tickets).pack(side="left", padx=(0, 15))

        ctk.CTkButton(filter_frame, text=f"🔄 {t('ticket_refresh')}", fg_color=BG_CARD,
                      hover_color=BG_PANEL, text_color=TEXT_MAIN,
                      font=("Segoe UI", 11), height=30, width=120,
                      command=self.refresh_tickets).pack(side="right")

        self.tickets_scroll = ctk.CTkScrollableFrame(page, fg_color=BG_DARK)
        self.tickets_scroll.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        self.after(300, self.refresh_tickets)

    def refresh_tickets(self):
        if not TICKET_AVAILABLE:
            for w in self.tickets_scroll.winfo_children():
                w.destroy()
            ctk.CTkLabel(self.tickets_scroll,
                         text="❌ ticket.py nie je dostupný",
                         font=("Segoe UI", 14), text_color=ERROR_RED).pack(pady=60)
            return

        for w in self.tickets_scroll.winfo_children():
            w.destroy()

        ctk.CTkLabel(self.tickets_scroll, text="⏳ Načítavam...",
                     font=("Segoe UI", 12), text_color=TEXT_DIM).pack(pady=20)

        def load():
            try:
                status_filter = self.ticket_filter.get()
                status = None if status_filter == "all" else status_filter
                tickets = ticket.list_tickets(user_email=self.user_email, status=status)
                self.after(0, lambda: self.render_tickets(tickets))
            except Exception as e:
                self.after(0, lambda msg=str(e): self.render_tickets_error(msg))

        threading.Thread(target=load, daemon=True).start()

    def render_tickets_error(self, err):
        for w in self.tickets_scroll.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.tickets_scroll, text=f"❌ Chyba: {err}",
                     font=("Segoe UI", 12), text_color=ERROR_RED).pack(pady=40)

    def render_tickets(self, tickets):
        for w in self.tickets_scroll.winfo_children():
            w.destroy()

        if not tickets:
            ctk.CTkLabel(self.tickets_scroll,
                         text=t("ticket_empty"),
                         font=("Segoe UI", 14), text_color=TEXT_DIM,
                         justify="center").pack(pady=60)
            return

        for tk in tickets:
            tid = tk.get("id", "")
            subject = tk.get("subject", "(bez predmetu)")
            status = tk.get("status", "open")
            priority = tk.get("priority", "medium")
            category = tk.get("category", "other")
            msg_count = tk.get("message_count", 0)
            updated = ticket.format_date(tk.get("updated_at"))

            card = ctk.CTkFrame(self.tickets_scroll, fg_color=BG_CARD, corner_radius=12)
            card.pack(fill="x", padx=10, pady=6)

            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x", padx=20, pady=(15, 5))

            status_emoji = ticket.get_status_emoji(status)
            status_label_text = ticket.get_status_label(status)
            status_color = ticket.get_status_color(status)

            ctk.CTkLabel(top, text=f"{status_emoji} {status_label_text}",
                         font=("Segoe UI", 11, "bold"),
                         text_color=status_color).pack(side="left")

            ctk.CTkLabel(top, text=f" | {subject}", font=("Segoe UI", 15, "bold"),
                         text_color=TEXT_MAIN, anchor="w").pack(side="left")

            pri_emoji = ticket.get_priority_emoji(priority)
            pri_label = ticket.get_priority_label(priority)
            pri_color = ticket.get_priority_color(priority)
            ctk.CTkLabel(top, text=f"{pri_emoji} {pri_label}",
                         font=("Segoe UI", 10, "bold"),
                         text_color=pri_color).pack(side="right")

            info = ctk.CTkFrame(card, fg_color="transparent")
            info.pack(fill="x", padx=20, pady=(0, 10))

            cat_emoji = ticket.get_category_emoji(category)
            cat_label = ticket.get_category_label(category)
            ctk.CTkLabel(info, text=f"{cat_emoji} {cat_label}",
                         font=("Segoe UI", 10), text_color=TEXT_DIM).pack(side="left")

            ctk.CTkLabel(info, text=f"💬 {msg_count} správ",
                         font=("Segoe UI", 10), text_color=TEXT_DIM).pack(side="left", padx=(15, 0))

            ctk.CTkLabel(info, text=f"🕐 {updated}",
                         font=("Segoe UI", 10), text_color=TEXT_DIM).pack(side="left", padx=(15, 0))

            ctk.CTkButton(card, text=t("ticket_open_btn"), width=110, height=32,
                          fg_color=ACCENT, hover_color=ACCENT_HOVER,
                          text_color=BG_DARK, font=("Segoe UI", 11, "bold"),
                          command=lambda i=tid: self.open_ticket_dialog(i)).pack(side="right", padx=20, pady=(0, 15))

    def new_ticket_dialog(self):
        if not TICKET_AVAILABLE:
            messagebox.showerror("Chyba", "ticket.py nie je dostupný!")
            return

        dialog = ctk.CTkToplevel(self)
        dialog.title(t("ticket_dlg_title"))
        dialog.geometry("700x850")
        dialog.configure(fg_color=BG_DARK)
        dialog.transient(self)
        dialog.grab_set()

        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - 350
        y = (dialog.winfo_screenheight() // 2) - 425
        dialog.geometry(f"700x850+{x}+{y}")

        ctk.CTkLabel(dialog, text=f"🎫 {t('ticket_dlg_title')}", font=("Segoe UI", 22, "bold"),
                     text_color=TEXT_MAIN).pack(pady=(25, 5))
        ctk.CTkLabel(dialog, text=t("ticket_dlg_sub"),
                     font=("Segoe UI", 11), text_color=TEXT_DIM).pack(pady=(0, 20))

        ctk.CTkLabel(dialog, text=f"📝 {t('ticket_subject')}:", font=("Segoe UI", 12),
                     text_color=TEXT_MAIN, anchor="w").pack(fill="x", padx=40, pady=(5, 3))
        subject_entry = ctk.CTkEntry(dialog, height=40, fg_color=BG_PANEL,
                                       border_color=ACCENT, text_color=TEXT_MAIN,
                                       placeholder_text=t("ticket_subject_ph"),
                                       font=("Segoe UI", 12))
        subject_entry.pack(fill="x", padx=40, pady=(0, 12))

        ctk.CTkLabel(dialog, text=f"🏷️ {t('ticket_category')}:", font=("Segoe UI", 12),
                     text_color=TEXT_MAIN, anchor="w").pack(fill="x", padx=40, pady=(5, 3))
        category_var = ctk.StringVar(value="bug")
        cat_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        cat_frame.pack(fill="x", padx=40)

        for key, info in ticket.CATEGORIES.items():
            ctk.CTkRadioButton(cat_frame, text=f"{info['emoji']} {t(info['label_key'])}",
                                variable=category_var, value=key,
                                fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                text_color=TEXT_MAIN, font=("Segoe UI", 11)
                                ).pack(side="left", padx=(0, 12))

        priority_section = ctk.CTkFrame(dialog, fg_color="transparent")
        priority_section.pack(fill="x", padx=40, pady=(15, 0))

        ctk.CTkLabel(priority_section, text=f"⚡ {t('ticket_priority')}:", font=("Segoe UI", 12),
                     text_color=TEXT_MAIN, anchor="w").pack(fill="x", pady=(0, 3))

        priority_var = ctk.StringVar(value="medium")
        pri_frame = ctk.CTkFrame(priority_section, fg_color="transparent")
        pri_frame.pack(fill="x")

        for key, info in ticket.PRIORITIES.items():
            ctk.CTkRadioButton(pri_frame, text=f"{info['emoji']} {t(info['label_key'])}",
                                variable=priority_var, value=key,
                                fg_color=info.get("color", ACCENT),
                                hover_color=ACCENT_HOVER,
                                text_color=TEXT_MAIN, font=("Segoe UI", 11)
                                ).pack(side="left", padx=(0, 12))

        def update_priority_visibility(*args):
            cat = category_var.get()
            if cat in ["bug", "beta_help"]:
                priority_section.pack(fill="x", padx=40, pady=(15, 0))
            else:
                priority_section.pack_forget()
                priority_var.set("medium")

        category_var.trace_add("write", update_priority_visibility)
        update_priority_visibility()

        ctk.CTkLabel(dialog, text=f"💬 {t('ticket_message')}:", font=("Segoe UI", 12),
                     text_color=TEXT_MAIN, anchor="w").pack(fill="x", padx=40, pady=(15, 3))
        message_box = ctk.CTkTextbox(dialog, height=150, fg_color=BG_PANEL,
                                       border_color=ACCENT, border_width=1,
                                       text_color=TEXT_MAIN, font=("Segoe UI", 11),
                                       wrap="word")
        message_box.pack(fill="x", padx=40, pady=(0, 15))

        status_label = ctk.CTkLabel(dialog, text="", font=("Segoe UI", 11),
                                     text_color=TEXT_DIM)
        status_label.pack(pady=(0, 10))

        def do_create():
            subject = subject_entry.get().strip()
            message = message_box.get("1.0", "end").strip()
            category = category_var.get()
            priority = priority_var.get()

            if not subject:
                status_label.configure(text=f"❌ {t('ticket_err_subject')}", text_color=ERROR_RED)
                return
            if not message:
                status_label.configure(text=f"❌ {t('ticket_err_message')}", text_color=ERROR_RED)
                return

            status_label.configure(text=f"⏳ {t('ticket_creating')}", text_color=ACCENT)
            dialog.update()

            ok, msg = ticket.create_ticket(self.user_email, subject, category, priority, message)
            if ok:
                status_label.configure(text=f"✅ {msg}", text_color=SUCCESS_GREEN)
                dialog.after(1000, dialog.destroy)
                dialog.after(1200, self.refresh_tickets)
            else:
                status_label.configure(text=f"❌ {msg}", text_color=ERROR_RED)

        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(fill="x", padx=40, pady=(5, 20))

        ctk.CTkButton(btn_frame, text=f"➕ {t('ticket_create_btn')}", fg_color=ACCENT,
                      hover_color=ACCENT_HOVER, text_color=BG_DARK,
                      font=("Segoe UI", 13, "bold"), height=45,
                      command=do_create).pack(side="left", fill="x", expand=True, padx=(0, 5))

        ctk.CTkButton(btn_frame, text=t("ticket_cancel_btn"), fg_color=BG_CARD,
                      hover_color=BG_PANEL, text_color=TEXT_MAIN,
                      font=("Segoe UI", 12), height=45,
                      command=dialog.destroy).pack(side="right", padx=(5, 0))

    def open_ticket_dialog(self, ticket_id):
        if not TICKET_AVAILABLE:
            return

        dialog = ctk.CTkToplevel(self)
        dialog.title(t("tdet_title"))
        dialog.geometry("700x700")
        dialog.configure(fg_color=BG_DARK)
        dialog.transient(self)
        dialog.grab_set()

        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - 350
        y = (dialog.winfo_screenheight() // 2) - 350
        dialog.geometry(f"700x700+{x}+{y}")

        header = ctk.CTkFrame(dialog, fg_color=BG_PANEL, corner_radius=0)
        header.pack(fill="x")

        # Horný riadok s tlačidlami
        top_row = ctk.CTkFrame(header, fg_color="transparent")
        top_row.pack(fill="x", padx=20, pady=(15, 5))

        # JEDEN label "Ticket"
        ctk.CTkLabel(top_row, text=f"🎫 {t('tdet_title')}", font=("Segoe UI", 18, "bold"),
                     text_color=TEXT_MAIN).pack(side="left")

        # Načítaj status (aby sme vedeli, či je closed)
        _t_ticket = ticket.get_ticket(ticket_id)
        _status = (_t_ticket or {}).get("status", "open")

        def do_close():
            if not messagebox.askyesno(t("tdet_close"), t("tdet_close_confirm")):
                return
            ok, msg = ticket.update_status(ticket_id, "closed")
            if ok:
                messagebox.showinfo("OK", t("ticket_closed_ok"))
                self.refresh_tickets()
                dialog.destroy()
            else:
                messagebox.showerror(t("msg_error"), msg)

        def do_reopen():
            if not messagebox.askyesno(t("tdet_reopen"), t("tdet_reopen_confirm")):
                return
            ok, msg = ticket.update_status(ticket_id, "open")
            if ok:
                messagebox.showinfo("OK", t("ticket_reopened_ok"))
                self.refresh_tickets()
                dialog.destroy()
            else:
                messagebox.showerror(t("msg_error"), msg)

        # Delete (len admin)
        if self.is_admin_user:
            def do_delete():
                if not messagebox.askyesno(t("tdet_delete"), t("tdet_delete_confirm")):
                    return
                ok, msg = ticket.delete_ticket(ticket_id)
                if ok:
                    messagebox.showinfo("OK", t("ticket_deleted_ok"))
                    self.refresh_tickets()
                    dialog.destroy()
                else:
                    messagebox.showerror(t("msg_error"), msg)

            ctk.CTkButton(top_row, text=f"🗑️ {t('tdet_delete')}", width=110, height=30,
                          fg_color=ERROR_RED, hover_color="#c03030",
                          text_color="white", font=("Segoe UI", 11, "bold"),
                          command=do_delete).pack(side="right", padx=(5, 0))

        # Close / Reopen podľa statusu
        if _status == "closed":
            ctk.CTkButton(top_row, text=f"🔓 {t('tdet_reopen')}", width=110, height=30,
                          fg_color=SUCCESS_GREEN, hover_color="#26b562",
                          text_color="white", font=("Segoe UI", 11, "bold"),
                          command=do_reopen).pack(side="right", padx=(5, 0))
        else:
            ctk.CTkButton(top_row, text=f"🔒 {t('tdet_close')}", width=100, height=30,
                          fg_color=WARNING_YELLOW, hover_color="#e0b040",
                          text_color=BG_DARK, font=("Segoe UI", 11, "bold"),
                          command=do_close).pack(side="right", padx=(5, 0))

        self.ticket_info_label = ctk.CTkLabel(header, text=f"⏳ {t('tdet_loading')}",
                                                font=("Segoe UI", 11),
                                                text_color=TEXT_DIM)
        self.ticket_info_label.pack(anchor="w", padx=20, pady=(0, 15))

        self.messages_scroll = ctk.CTkScrollableFrame(dialog, fg_color=BG_DARK)
        self.messages_scroll.pack(fill="both", expand=True, padx=20, pady=(15, 10))

        input_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        input_frame.pack(fill="x", padx=20, pady=(5, 20))

        self.ticket_reply_input = ctk.CTkEntry(input_frame, height=45,
                                                 placeholder_text=t("tdet_reply_ph"),
                                                 fg_color=BG_PANEL, border_color=ACCENT,
                                                 text_color=TEXT_MAIN, font=("Segoe UI", 12))
        self.ticket_reply_input.pack(side="left", fill="x", expand=True, padx=(0, 8))

        def send_reply():
            text = self.ticket_reply_input.get().strip()
            if not text:
                return
            self.ticket_reply_input.delete(0, "end")

            def do_send():
                ok, msg = ticket.reply_ticket(ticket_id, self.user_email, text,
                                                is_admin=self.is_admin_user)
                if ok:
                    self.after(0, lambda: self.load_ticket_detail(ticket_id, dialog))

            threading.Thread(target=do_send, daemon=True).start()

        self.send_btn = ctk.CTkButton(input_frame, text=f"▶ {t('tdet_send')}",
                                       width=110, height=45,
                                       fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                       text_color=BG_DARK, font=("Segoe UI", 12, "bold"),
                                       command=send_reply)
        self.send_btn.pack(side="left")

        self.ticket_reply_input.bind("<Return>", lambda e: send_reply())

        self.load_ticket_detail(ticket_id, dialog)

    def load_ticket_detail(self, ticket_id, dialog):
        def load():
            ticket_data = ticket.get_ticket(ticket_id)
            self.after(0, lambda: self.render_ticket_detail(ticket_data, dialog))
        threading.Thread(target=load, daemon=True).start()

    def render_ticket_detail(self, ticket_data, dialog):
        if not ticket_data:
            self.ticket_info_label.configure(text=f"❌ {t('tdet_not_found')}")
            return

        subject = ticket_data.get("subject", "?")
        status = ticket_data.get("status", "open")
        priority = ticket_data.get("priority", "medium")
        cat = ticket_data.get("category", "other")

        if hasattr(self, "send_btn") and self.send_btn.winfo_exists():
            if status == "closed":
                self.send_btn.configure(state="disabled", text=f"🔒 {t('tstat_closed')}")
                self.ticket_reply_input.configure(state="disabled",
                                                    placeholder_text=t("tdet_reply_closed"))
            else:
                self.send_btn.configure(state="normal", text=f"▶ {t('tdet_send')}")
                self.ticket_reply_input.configure(state="normal",
                                                    placeholder_text=t("tdet_reply_ph"))

        status_emoji = ticket.get_status_emoji(status)
        status_label = ticket.get_status_label(status)
        pri_emoji = ticket.get_priority_emoji(priority)
        pri_label = ticket.get_priority_label(priority)
        cat_emoji = ticket.get_category_emoji(cat)
        cat_label = ticket.get_category_label(cat)

        self.ticket_info_label.configure(
            text=f"{subject}  •  {status_emoji} {status_label}  •  {pri_emoji} {pri_label}  •  {cat_emoji} {cat_label}")

        for w in self.messages_scroll.winfo_children():
            w.destroy()

        messages = ticket_data.get("messages", [])
        if not messages:
            ctk.CTkLabel(self.messages_scroll, text="(žiadne správy)",
                         font=("Segoe UI", 11), text_color=TEXT_DIM).pack(pady=20)
            return

        for m in messages:
            sender = m.get("sender", "?")
            is_admin = m.get("is_admin", False)
            text = m.get("text", "")
            sent = ticket.format_date(m.get("sent_at"))

            bubble = ctk.CTkFrame(self.messages_scroll,
                                    fg_color="#1a3a5c" if is_admin else BG_CARD,
                                    corner_radius=10)
            bubble.pack(fill="x", padx=10, pady=5)

            head = ctk.CTkFrame(bubble, fg_color="transparent")
            head.pack(fill="x", padx=12, pady=(8, 3))

            if is_admin:
                ctk.CTkLabel(head, text=f"👑 {t('tdet_admin')}", font=("Segoe UI", 10, "bold"),
                             text_color="#feca57").pack(side="left")
            else:
                ctk.CTkLabel(head, text=f"👤 {sender}", font=("Segoe UI", 10, "bold"),
                             text_color=ACCENT).pack(side="left")

            ctk.CTkLabel(head, text=sent, font=("Segoe UI", 9),
                         text_color=TEXT_DIM).pack(side="right")

            ctk.CTkLabel(bubble, text=text, font=("Segoe UI", 11),
                         text_color=TEXT_MAIN, wraplength=550,
                         justify="left", anchor="w").pack(fill="x", padx=12, pady=(0, 10))

    # ---------- LOG ----------
    def create_log_page(self):
        page = ctk.CTkFrame(self.main_area, fg_color=BG_DARK, corner_radius=0)
        self.pages["Log"] = page

        header = ctk.CTkFrame(page, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 5))

        ctk.CTkLabel(header, text=f"📜 {t('nav_log')}", font=("Segoe UI", 26, "bold"),
                     text_color=TEXT_MAIN).pack(side="left")

        ctk.CTkButton(header, text=f"🗑️ {t('btn_clear')}", fg_color=BG_CARD,
                      hover_color=BG_PANEL, text_color=TEXT_MAIN,
                      font=("Segoe UI", 12), height=35,
                      command=self.clear_log).pack(side="right")

        ctk.CTkLabel(page, text=t("log_sub"),
                     font=("Segoe UI", 12), text_color=TEXT_DIM).pack(anchor="w", padx=30, pady=(0, 15))

        self.log_box = ctk.CTkTextbox(page, fg_color="#0d1117", text_color=SUCCESS_GREEN,
                                        font=("Consolas", 11))
        self.log_box.pack(fill="both", expand=True, padx=30, pady=(0, 30))
        self.log_box.insert("end", f"⚡ {APP_NAME} {APP_VERSION}\n")
        self.log_box.insert("end", t("log_empty"))
        self.log_box.configure(state="disabled")

    def clear_log(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.insert("end", "⚡ " + t("log_cleared"))
        self.log_box.configure(state="disabled")

    def log(self, msg):
        if not hasattr(self, "log_box"):
            return
        try:
            self.log_box.configure(state="normal")
            self.log_box.insert("end", msg + "\n")
            self.log_box.see("end")
            self.log_box.configure(state="disabled")
        except Exception:
            pass

    def _tag(self, name):
        return f"[{t('tag_' + name)}]"

    def log_a(self, key, **kw):
        self.log(f"{self._tag('action')} {t(key, **kw)}")

    def log_ok(self, key, **kw):
        self.log(f"{self._tag('ok')} {t(key, **kw)}")

    def log_err(self, key, **kw):
        self.log(f"{self._tag('error')} {t(key, **kw)}")

    def log_err_text(self, text):
        self.log(f"{self._tag('error')} {text}")

    def log_info(self, key, **kw):
        self.log(f"{self._tag('info')} {t(key, **kw)}")

    def log_done(self, key, **kw):
        self.log(f"{self._tag('done')} {t(key, **kw)}")

    # ---------- SETTINGS ----------
    def create_settings_page(self):
        page = ctk.CTkFrame(self.main_area, fg_color=BG_DARK, corner_radius=0)
        self.pages["Settings"] = page

        ctk.CTkLabel(page, text=f"⚙️ {t('nav_settings')}", font=("Segoe UI", 26, "bold"),
                     text_color=TEXT_MAIN).pack(anchor="w", padx=30, pady=(30, 5))
        ctk.CTkLabel(page, text=t("settings_sub"),
                     font=("Segoe UI", 12), text_color=TEXT_DIM).pack(anchor="w", padx=30, pady=(0, 20))

        card = ctk.CTkFrame(page, fg_color=BG_CARD, corner_radius=12)
        card.pack(fill="x", padx=30, pady=10)

        for label, value in [(t("set_logged_in"), self.user_email),
                              (t("set_language"), LANG_NAMES.get(get_language(), get_language())),
                              (t("set_version"), APP_VERSION),
                              (t("set_author"), "Dexner.xyz"),
                              ("Python", sys.version.split()[0]),
                              ("GUI", "CustomTkinter"),
                              (t("set_repo"), GITHUB_REPO)]:
            f = ctk.CTkFrame(card, fg_color="transparent")
            f.pack(fill="x", padx=20, pady=8)
            ctk.CTkLabel(f, text=label, width=160, anchor="w",
                         font=("Segoe UI", 12), text_color=TEXT_DIM).pack(side="left")
            ctk.CTkLabel(f, text=value, anchor="w", font=("Consolas", 12),
                         text_color=TEXT_MAIN).pack(side="left")

        def check_updates():
            if not UPDATER_AVAILABLE:
                messagebox.showerror(t("msg_error"), t("updater_missing"))
                return

            def run_check():
                try:
                    updater = Updater(current_version=APP_VERSION)
                    has_update, msg = updater.check_for_updates()
                    if has_update:
                        self.after(0, lambda: UpdateWindow(self, updater))
                    else:
                        self.after(0, lambda: messagebox.showinfo(t("updates_title"), f"OK: {msg}"))
                except Exception as e:
                    self.after(0, lambda msg=str(e): messagebox.showerror(t("msg_error"), msg))

            threading.Thread(target=run_check, daemon=True).start()

        ctk.CTkButton(page, text=f"🔄 {t('btn_check_updates')}",
                      fg_color=ACCENT, hover_color=ACCENT_HOVER,
                      text_color=BG_DARK, height=45,
                      font=("Segoe UI", 13, "bold"),
                      command=check_updates).pack(pady=(30, 5), padx=30, fill="x")

        def do_logout_settings():
            if not messagebox.askyesno(t("btn_logout"), t("logout_confirm")):
                return
            try:
                from auth import FirebaseAuth
                auth = FirebaseAuth()
                auth.logout()
            except Exception:
                pass
            self.restart_app()
            self.destroy()

        ctk.CTkButton(page, text=f"🚪 {t('btn_logout')}",
                      fg_color=ERROR_RED, hover_color="#c03030",
                      height=45, font=("Segoe UI", 13, "bold"),
                      command=do_logout_settings).pack(pady=(5, 30), padx=30, fill="x")

        ctk.CTkLabel(page, text="🌐 dexner.xyz", font=("Segoe UI", 14, "bold"),
                     text_color=ACCENT).pack(pady=(0, 30))

    # ---------- WINDOWS DETEKCIA ----------
    def start_win_detection(self):
        def detect():
            name, build = get_windows_info()
            self.after(0, lambda: self.win_label.configure(text=f"{name} (b{build})"))
            self.after(0, lambda: self.dash_cards["windows"].configure(text=name))
            self.log_info("log_system", name=name, build=build)

            try:
                total, used, free = shutil.disk_usage("C:\\")
                disk_pct = round(used / total * 100, 1)
                self.after(0, lambda: self.dash_cards["disk"].configure(
                    text=t("disk_card", pct=disk_pct, free=free // (1024**3))))
            except Exception:
                pass

            while True:
                try:
                    cpu, used_pct = get_load()

                    self.after(0, lambda c=cpu: self.cpu_label.configure(text=f"CPU: {c}%"))
                    self.after(0, lambda u=used_pct: self.ram_label.configure(text=f"RAM: {u}%"))
                    self.after(0, lambda c=cpu: self.dash_cards["cpu"].configure(text=f"{c}%"))
                    self.after(0, lambda u=used_pct: self.dash_cards["ram"].configure(text=f"{u}%"))
                except Exception:
                    pass
                time.sleep(5)

        threading.Thread(target=detect, daemon=True).start()
        

# ---------- ŠTART ----------
if __name__ == "__main__":
    # 1) Vyber jazyka (zobrazi sa pri kazdom spusteni)
    selector = LanguageSelector(last_lang=load_saved_language())
    selector.mainloop()

    if not selector.selected:
        sys.exit()

    set_language(selector.selected)
    save_language(selector.selected)

    # 2) Prihlasenie a hlavna aplikacia
    from login_window import LoginWindow

    login = LoginWindow()
    login.mainloop()

    if login.logged_in_user:
        app = WinCleaner(user_email=login.logged_in_user)
        app.mainloop()