"""
Dexner BotForge - Firebase Admin
Sprava pouzivatelov, adminov, statistiky.
"""

import os
import sys
import firebase_admin
from firebase_admin import credentials, auth, firestore

# ---------- INICIALIZACIA ----------
_db = None
_app = None


def _key_path():
    """Najde servisny kluc. NIKDY nie je v .exe - iba lokalne na admin PC."""
    candidates = [
        # 1) Admin PC: %APPDATA%\DexnerUltimateTool\firebase_admin_key.json
        os.path.join(os.environ.get("APPDATA", ""), "DexnerUltimateTool",
                     "firebase_admin_key.json"),
        # 2) Vyvoj v priecinku projektu
        os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     "firebase_admin_key.json"),
    ]
    if hasattr(sys, "_MEIPASS"):
        candidates.append(os.path.join(sys._MEIPASS, "firebase_admin_key.json"))

    for path in candidates:
        if path and os.path.exists(path):
            return path
    return None


def _init():
    """Inicializuje Firebase Admin SDK (len raz)."""
    global _app, _db
    if _app is not None and _db is not None:
        return _db

    try:
        _app = firebase_admin.get_app()
    except ValueError:
        key_path = _key_path()
        if not key_path:
            raise FileNotFoundError(
                "Servisny kluc chyba. Daj ho do %APPDATA%\\DexnerUltimateTool\\"
                "firebase_admin_key.json - iba na admin PC.")
        cred = credentials.Certificate(key_path)
        _app = firebase_admin.initialize_app(cred)

    if _db is None:
        _db = firestore.client()
    return _db


def get_db():
    """Vrati Firestore klienta."""
    return _init()


# ---------- ADMIN FUNKCIE ----------
def is_admin(email: str) -> bool:
    """Skontroluje, ci je pouzivatel admin."""
    try:
        db = get_db()
        doc = db.collection("admins").document(email.lower()).get()
        return doc.exists
    except Exception:
        return False


def is_owner(email: str) -> bool:
    """Skontroluje, ci je pouzivatel OWNER."""
    try:
        db = get_db()
        doc = db.collection("admins").document(email.lower()).get()
        if not doc.exists:
            return False
        data = doc.to_dict() or {}
        return data.get("role") == "owner"
    except Exception:
        return False

def add_admin(email: str, role: str = "admin"):
    """Prida admina podla emailu. Role: 'admin' alebo 'owner'."""
    try:
        db = get_db()
        email = email.lower().strip()
        db.collection("admins").document(email).set({
            "email": email,
            "role": role,
            "added_at": firestore.SERVER_TIMESTAMP,
        })
        # Custom claim pre Firestore Security Rules (plati po novom prihlaseni).
        try:
            user = auth.get_user_by_email(email)
            auth.set_custom_user_claims(user.uid, {"admin": True, "role": role})
        except Exception:
            pass
        return True, f"{role.capitalize()} {email} pridany."
    except Exception as e:
        return False, f"Chyba: {e}"


def remove_admin(email: str, by_email: str = None):
    """Odobra admina. Neda sa odobrat OWNER. Neda sa odobrat sam seba."""
    try:
        db = get_db()
        email = email.lower().strip()

        # Kontrola ci existuje
        doc = db.collection("admins").document(email).get()
        if not doc.exists:
            return False, f"Admin {email} neexistuje."

        # Kontrola ci je OWNER
        data = doc.to_dict() or {}
        if data.get("role") == "owner":
            return False, f"Nemozno odobrat OWNERA ({email})."

        # Kontrola ci sa neodobera sam seba
        if by_email and email == by_email.lower().strip():
            return False, "Nemozes odobrat sam seba."

        db.collection("admins").document(email).delete()
        # Zrus admin claim, aby pravidla prestali pustat.
        try:
            user = auth.get_user_by_email(email)
            auth.set_custom_user_claims(user.uid, {"admin": False})
        except Exception:
            pass
        return True, f"Admin {email} odstraneny."
    except Exception as e:
        return False, f"Chyba: {e}"


def list_admins() -> list:
    """Vrati zoznam vsetkych adminov s rolami."""
    try:
        db = get_db()
        docs = db.collection("admins").stream()
        result = []
        for d in docs:
            data = d.to_dict() or {}
            result.append({
                "email": d.id,
                "role": data.get("role", "admin"),
            })
        return result
    except Exception:
        return []


# ---------- POUZIVATELIA ----------
def migrate_message_owners(dry_run: bool = True) -> dict:
    """Doplni user_email do starych sprav a ticketov.

    Stare spravy nemaju pole user_email, takze ich firestore.rules
    nepustia. Funkcia ho doplni podla vlastnika ticketu.
    dry_run=True nic nezapise, len spocita.
    """
    result = {"tickets": 0, "messages": 0, "problems": [], "dry_run": dry_run}
    try:
        db = get_db()
        for doc in db.collection("tickets").stream():
            data = doc.to_dict() or {}
            messages = list(doc.reference.collection("messages").stream())

            owner = str(data.get("user_email") or "").strip().lower()
            if not owner:
                # Skus najst pouzivatela v prvej sprave od zakaznika.
                for m in messages:
                    md = m.to_dict() or {}
                    if md.get("sender") and not md.get("is_admin"):
                        owner = str(md["sender"]).strip().lower()
                        break
            if not owner:
                result["problems"].append(doc.id)
                continue

            if not data.get("user_email"):
                result["tickets"] += 1
                if not dry_run:
                    doc.reference.update({"user_email": owner})

            for m in messages:
                md = m.to_dict() or {}
                if md.get("user_email"):
                    continue
                result["messages"] += 1
                if not dry_run:
                    m.reference.update({"user_email": owner})
    except Exception as e:
        result["error"] = str(e)
    return result


def sync_claims():
    """Nastavi custom claim 'admin' pre vsetkych adminov.

    Firestore Security Rules kontroluju request.auth.token.admin.
    Volaj pri otvoreni admin stranky, aby pravidla sedeli so zoznamom adminov.
    """
    done, failed = 0, 0
    for entry in list_admins():
        email = entry.get("email")
        role = entry.get("role", "admin")
        try:
            user = auth.get_user_by_email(email)
            auth.set_custom_user_claims(user.uid, {"admin": True, "role": role})
            done += 1
        except Exception:
            failed += 1

    if done:
        try:
            from auth import invalidate_token
            invalidate_token()
        except Exception:
            pass
    return done, failed


def list_users() -> list:
    """Vrati zoznam vsetkych pouzivatelov z Firebase Auth."""
    users = []
    try:
        page = auth.list_users()
        while page:
            for user in page.users:
                users.append({
                    "uid": user.uid,
                    "email": user.email or "(bez emailu)",
                    "disabled": user.disabled,
                    "created": user.user_metadata.creation_timestamp,
                    "last_login": user.user_metadata.last_sign_in_timestamp,
                    "email_verified": user.email_verified,
                })
            page = page.get_next_page()
    except Exception as e:
        print(f"Chyba pri list_users: {e}")
    return users


def delete_user(uid: str):
    """Zmaze pouzivatela podla UID."""
    try:
        auth.delete_user(uid)
        return True, "Pouzivatel zmazany."
    except Exception as e:
        return False, f"Chyba: {e}"


def disable_user(uid: str):
    """Zabanuje (zakaze) pouzivatela."""
    try:
        auth.update_user(uid, disabled=True)
        return True, "Pouzivatel zabanovany."
    except Exception as e:
        return False, f"Chyba: {e}"


def enable_user(uid: str):
    """Odbanuje pouzivatela."""
    try:
        auth.update_user(uid, disabled=False)
        return True, "Pouzivatel odbanovany."
    except Exception as e:
        return False, f"Chyba: {e}"


def send_reset_email(email: str):
    """Posle email na reset hesla (Firebase REST API - mail naozaj odosle)."""
    try:
        from auth import FirebaseAuth
        ok, msg = FirebaseAuth().send_password_reset(email)
        return ok, msg
    except Exception as e:
        return False, f"Chyba: {e}"


# ---------- STATISTIKY ----------
def get_stats() -> dict:
    """Vrati statistiky."""
    try:
        users = list_users()
        admins = list_admins()
        total = len(users)
        disabled = sum(1 for u in users if u["disabled"])
        active = total - disabled
        return {
            "total_users": total,
            "active_users": active,
            "disabled_users": disabled,
            "total_admins": len(admins),
        }
    except Exception as e:
        return {
            "total_users": 0,
            "active_users": 0,
            "disabled_users": 0,
            "total_admins": 0,
            "error": str(e),
        }