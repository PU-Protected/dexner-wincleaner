"""
Dexner Ultimate Tool - Firebase Authentication
Handles Login, Register, Password Reset, Session.

Firebase settings are NOT in this file. They live in firebase_config.json,
which is not part of the repository. Copy firebase_config.example.json
to firebase_config.json and fill in your own values.
"""

import json
import os
import sys
import time
import requests
from pathlib import Path


# ---------- FIREBASE CONFIG ----------
def _resource_path(name):
    """Path to a bundled file (works in .exe too)."""
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, name)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), name)


def _load_config():
    try:
        with open(_resource_path("firebase_config.json"), "r", encoding="utf-8") as f:
            return json.load(f) or {}
    except Exception:
        return {}


FIREBASE_CONFIG = _load_config()
API_KEY = FIREBASE_CONFIG.get("apiKey", "")
BASE_URL = "https://identitytoolkit.googleapis.com/v1"
MISSING_CONFIG = "Chyba firebase_config.json s Firebase nastavením."

# Session file pre "Zapamätať si ma"
SESSION_FILE = Path(os.getenv("APPDATA", ".")) / "DexnerBotForge" / "session.json"
SESSION_FILE.parent.mkdir(parents=True, exist_ok=True)


# ---------- AKTUALNA SESSION (pre ticket.py - Firestore REST) ----------
# ID token prihlaseneho pouzivatela. Servisny kluc netreba.
_SESSION = {"id_token": None, "refresh_token": None, "email": None, "expires_at": 0.0}
_TOKEN_URL = f"https://securetoken.googleapis.com/v1/token?key={API_KEY}"


def _store_session(id_token, refresh_token, email, expires_in=3600):
    _SESSION["id_token"] = id_token
    _SESSION["refresh_token"] = refresh_token
    _SESSION["email"] = email
    try:
        _SESSION["expires_at"] = time.time() + max(60, int(expires_in) - 60)
    except Exception:
        _SESSION["expires_at"] = time.time() + 3000


def _load_saved_refresh():
    try:
        with open(SESSION_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def get_current_email():
    """Email prihlaseneho pouzivatela."""
    return _SESSION["email"] or _load_saved_refresh().get("email")


def get_id_token():
    """Vrati platny ID token. Ak vyprsal, obnovi ho cez refresh_token."""
    if _SESSION["id_token"] and time.time() < _SESSION["expires_at"]:
        return _SESSION["id_token"]

    refresh_token = _SESSION["refresh_token"]
    email = _SESSION["email"]
    if not refresh_token:
        saved = _load_saved_refresh()
        refresh_token = saved.get("refresh_token")
        email = email or saved.get("email")
    if not refresh_token:
        return None

    try:
        r = requests.post(_TOKEN_URL,
                          data={"grant_type": "refresh_token",
                                "refresh_token": refresh_token},
                          timeout=10)
        if r.status_code != 200:
            return None
        res = r.json()
        _store_session(res["id_token"], res["refresh_token"], email,
                       res.get("expires_in", 3600))
        return _SESSION["id_token"]
    except Exception:
        return None


def invalidate_token():
    """Vynuti obnovenie ID tokenu (napr. po zmene admin claim)."""
    _SESSION["expires_at"] = 0.0


def clear_session():
    _SESSION.update({"id_token": None, "refresh_token": None,
                     "email": None, "expires_at": 0.0})


class FirebaseAuth:
    """Zjednodušená knižnica pre Firebase Auth (REST API)."""

    def __init__(self):
        self.id_token = None
        self.refresh_token = None
        self.email = None
        self.local_id = None

    # ---------- REGISTER ----------
    def register(self, email: str, password: str) -> tuple[bool, str]:
        if not API_KEY:
            return False, MISSING_CONFIG
        url = f"{BASE_URL}/accounts:signUp?key={API_KEY}"
        payload = {"email": email, "password": password, "returnSecureToken": True}

        try:
            r = requests.post(url, json=payload, timeout=10)
            data = r.json()

            if r.status_code == 200:
                self.id_token = data["idToken"]
                self.refresh_token = data["refreshToken"]
                self.email = data["email"]
                self.local_id = data["localId"]
                _store_session(self.id_token, self.refresh_token, self.email,
                               data.get("expiresIn", 3600))
                return True, "Účet úspešne vytvorený!"

            error = data.get("error", {}).get("message", "Neznáma chyba")
            return False, self._translate_error(error)

        except requests.exceptions.ConnectionError:
            return False, "Žiadne internetové pripojenie!"
        except Exception as e:
            return False, f"Chyba: {e}"

    # ---------- LOGIN ----------
    def login(self, email: str, password: str) -> tuple[bool, str]:
        if not API_KEY:
            return False, MISSING_CONFIG
        url = f"{BASE_URL}/accounts:signInWithPassword?key={API_KEY}"
        payload = {"email": email, "password": password, "returnSecureToken": True}

        try:
            r = requests.post(url, json=payload, timeout=10)
            data = r.json()

            if r.status_code == 200:
                self.id_token = data["idToken"]
                self.refresh_token = data["refreshToken"]
                self.email = data["email"]
                self.local_id = data["localId"]
                _store_session(self.id_token, self.refresh_token, self.email,
                               data.get("expiresIn", 3600))
                return True, "Prihlásenie úspešné!"

            error = data.get("error", {}).get("message", "Neznáma chyba")
            return False, self._translate_error(error)

        except requests.exceptions.ConnectionError:
            return False, "Žiadne internetové pripojenie!"
        except Exception as e:
            return False, f"Chyba: {e}"

    # ---------- LOGOUT ----------
    def logout(self):
        self.id_token = None
        self.refresh_token = None
        self.email = None
        self.local_id = None
        clear_session()
        if SESSION_FILE.exists():
            SESSION_FILE.unlink()

    # ---------- ZAPAMÄTAŤ SI MA ----------
    def save_session(self):
        if not self.refresh_token:
            return
        data = {
            "refresh_token": self.refresh_token,
            "email": self.email,
            "local_id": self.local_id,
        }
        with open(SESSION_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)

    def load_session(self) -> bool:
        """Skúsi obnoviť prihlásenie z uloženého refresh_tokenu."""
        if not API_KEY or not SESSION_FILE.exists():
            return False
        try:
            with open(SESSION_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)

            url = f"https://securetoken.googleapis.com/v1/token?key={API_KEY}"
            payload = {
                "grant_type": "refresh_token",
                "refresh_token": data["refresh_token"],
            }
            r = requests.post(url, data=payload, timeout=10)
            if r.status_code == 200:
                res = r.json()
                self.id_token = res["id_token"]
                self.refresh_token = res["refresh_token"]
                self.email = data["email"]
                self.local_id = data["local_id"]
                _store_session(self.id_token, self.refresh_token, self.email,
                               res.get("expires_in", 3600))
                return True
            return False
        except Exception:
            return False

    # ---------- RESET HESLA ----------
    def send_password_reset(self, email: str) -> tuple[bool, str]:
        if not API_KEY:
            return False, MISSING_CONFIG
        url = f"{BASE_URL}/accounts:sendOobCode?key={API_KEY}"
        payload = {"requestType": "PASSWORD_RESET", "email": email}

        try:
            r = requests.post(url, json=payload, timeout=10)
            if r.status_code == 200:
                return True, "Email na obnovu hesla bol odoslaný!"
            data = r.json()
            error = data.get("error", {}).get("message", "Neznáma chyba")
            return False, self._translate_error(error)
        except Exception as e:
            return False, f"Chyba: {e}"

    # ---------- PREKLAD CHÝB ----------
    def _translate_error(self, code: str) -> str:
        errors = {
            "EMAIL_EXISTS": "Tento email je už zaregistrovaný.",
            "EMAIL_NOT_FOUND": "Email neexistuje.",
            "INVALID_PASSWORD": "Nesprávne heslo.",
            "INVALID_EMAIL": "Neplatný formát emailu.",
            "WEAK_PASSWORD": "Heslo musí mať aspoň 6 znakov.",
            "USER_DISABLED": "Tento účet bol zakázaný.",
            "TOO_MANY_ATTEMPTS_TRY_LATER": "Príliš veľa pokusov. Skús neskôr.",
            "INVALID_LOGIN_CREDENTIALS": "Nesprávny email alebo heslo.",
        }
        return errors.get(code, f"Chyba: {code}")