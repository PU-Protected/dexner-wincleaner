"""
Dexner Ultimate Tool - Auto Updater
Kontroluje GitHub Releases a sťahuje nové verzie.
"""

import os
import sys
import json
import requests
import subprocess
import tempfile
from pathlib import Path
from packaging import version
from i18n import t


# ---------- KONFIGURÁCIA ----------
GITHUB_REPO = "PU-Protected/dexner-wincleaner"
CURRENT_VERSION = "v2.2"  # fallback (ak nie je parameter)
GITHUB_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"


class Updater:
    def __init__(self, current_version=None):
        self.current_version = current_version or CURRENT_VERSION
        self.latest_version = None
        self.download_url = None
        self.release_notes = None
        self.asset_name = None

    # ---------- KONTROLA VERZIE ----------
    def check_for_updates(self) -> tuple[bool, str]:
        """
        Skontroluje GitHub, či existuje novšia verzia.
        Vráti: (je_novsia: bool, info: str)
        """
        try:
            r = requests.get(GITHUB_API, timeout=10)
            if r.status_code == 404:
                return False, t("upd_no_release")
            if r.status_code != 200:
                return False, t("upd_http_error", code=r.status_code)

            data = r.json()
            self.latest_version = data.get("tag_name", "")
            self.release_notes = data.get("body", t("upd_no_notes"))

            # Nájdi .exe asset
            for asset in data.get("assets", []):
                if asset["name"].endswith(".exe"):
                    self.download_url = asset["browser_download_url"]
                    self.asset_name = asset["name"]
                    break

            if not self.download_url:
                return False, t("upd_no_exe")

            # Porovnaj verzie
            try:
                current = version.parse(self.current_version.lstrip("vV"))
                latest = version.parse(self.latest_version.lstrip("vV"))
            except Exception:
                return False, t("upd_version_compare_error")

            if latest > current:
                return True, self.latest_version
            else:
                return False, t("upd_latest")

        except requests.exceptions.ConnectionError:
            return False, t("upd_no_internet")
        except Exception as e:
            return False, t("upd_error", e=e)

    # ---------- STIAHNUTIE ----------
    def download_update(self, progress_callback=None) -> str:
        """
        Stiahne nové .exe do dočasného priečinka.
        Vráti cestu k stiahnutému súboru.
        """
        if not self.download_url:
            raise Exception(t("upd_not_available"))

        temp_dir = Path(tempfile.gettempdir()) / "WinCleanerUpdate"
        temp_dir.mkdir(exist_ok=True)
        new_exe = temp_dir / self.asset_name

        r = requests.get(self.download_url, stream=True, timeout=30)
        total = int(r.headers.get("content-length", 0))
        downloaded = 0

        with open(new_exe, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if progress_callback and total > 0:
                        percent = int(downloaded * 100 / total)
                        progress_callback(percent)

        return str(new_exe)

    # ---------- INŠTALÁCIA (BAT SCRIPT) ----------
    def apply_update(self, new_exe_path: str):
        """
        Vytvorí .bat script, ktorý po zatvorení appky nahradí .exe a spustí novú verziu.
        Potom ukončí aktuálnu appku.
        """
        current_exe = sys.executable if getattr(sys, "frozen", False) else __file__

        if getattr(sys, "frozen", False):
            current_exe = sys.executable
        else:
            current_exe = os.path.abspath(sys.argv[0])

        bat_content = f"""@echo off
timeout /t 2 /nobreak >nul
:loop
tasklist /FI "IMAGENAME eq {os.path.basename(current_exe)}" 2>NUL | find /I "{os.path.basename(current_exe)}" >NUL
if "%ERRORLEVEL%"=="0" (
    timeout /t 1 /nobreak >nul
    goto loop
)
move /Y "{new_exe_path}" "{current_exe}"
start "" "{current_exe}"
del "%~f0"
"""

        bat_path = Path(tempfile.gettempdir()) / "wincleaner_update.bat"
        with open(bat_path, "w") as f:
            f.write(bat_content)

        subprocess.Popen(
            ["cmd", "/c", str(bat_path)],
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        )

        sys.exit(0)

    # ---------- GETTERS ----------
    def get_release_notes(self):
        return self.release_notes or t("upd_no_notes")

    def get_latest_version(self):
        return self.latest_version or self.current_version

    def get_current_version(self):
        return self.current_version