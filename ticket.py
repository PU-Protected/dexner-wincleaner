"""
Dexner Ultimate Tool - Ticket System
Firestore REST API s ID tokenom prihlaseneho pouzivatela.

Servisny kluc (firebase_admin_key.json) tu NIE JE potrebny.
Pristup riadia Firestore Security Rules (subor firestore.rules).
"""

from datetime import datetime, timezone

import requests

from auth import get_id_token
from i18n import t as _t

PROJECT_ID = "d3xner-host"
BASE_URL = f"https://firestore.googleapis.com/v1/projects/{PROJECT_ID}/databases/(default)/documents"


class TicketError(Exception):
    pass


# ---------- POMOCNE PRE FIRESTORE REST ----------
def _now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_time(text):
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S.%fZ"):
        try:
            return datetime.strptime(text, fmt)
        except Exception:
            continue
    try:
        return datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except Exception:
        return text


def _from_fs(fields):
    """Firestore REST fields -> bezny dict."""
    out = {}
    for key, value in (fields or {}).items():
        if "stringValue" in value:
            out[key] = value["stringValue"]
        elif "integerValue" in value:
            out[key] = int(value["integerValue"])
        elif "doubleValue" in value:
            out[key] = float(value["doubleValue"])
        elif "booleanValue" in value:
            out[key] = value["booleanValue"]
        elif "timestampValue" in value:
            out[key] = _parse_time(value["timestampValue"])
        elif "nullValue" in value:
            out[key] = None
        else:
            out[key] = None
    return out


def _error_text(response):
    try:
        message = response.json().get("error", {}).get("message", "")
    except Exception:
        message = ""
    if response.status_code == 401:
        return "Prihlasenie vyprsalo. Prihlas sa znova."
    if response.status_code == 403:
        return "Nemáš oprávnenie na túto akciu (skontroluj firestore.rules)."
    return f"HTTP {response.status_code}: {message or 'chyba servera'}"


def _token():
    token = get_id_token()
    if not token:
        raise TicketError("Nie si prihlásený.")
    return token


def _call(method, url, token, payload=None, params=None):
    r = requests.request(method, url,
                         headers={"Authorization": f"Bearer {token}"},
                         json=payload, params=params, timeout=15)
    if r.status_code >= 400:
        raise TicketError(_error_text(r))
    if not r.content:
        return {}
    return r.json()


def _doc(path):
    return f"{BASE_URL}/{path}"


def _run_query(token, email=None, limit=200):
    """Vrati zoznam dokumentov. Bez orderBy - triedime az v Pythone."""
    query = {"structuredQuery": {
        "from": [{"collectionId": "tickets"}],
        "limit": limit,
    }}
    if email:
        query["structuredQuery"]["where"] = {"fieldFilter": {
            "field": {"fieldPath": "user_email"},
            "op": "EQUAL",
            "value": {"stringValue": email.lower()},
        }}

    rows = _call("POST", BASE_URL + ":runQuery", token, query)
    tickets = []
    for row in rows or []:
        doc = row.get("document")
        if not doc:
            continue
        data = _from_fs(doc.get("fields"))
        data["id"] = doc.get("name", "").rsplit("/", 1)[-1]
        tickets.append(data)
    return tickets


def _sort_time(value):
    if isinstance(value, datetime):
        return value.timestamp()
    return 0


# ---------- KATEGÓRIE A STATUSY ----------
CATEGORIES = {
    "bug":         {"emoji": "🐛", "label_key": "tcat_bug"},
    "feature":     {"emoji": "💡", "label_key": "tcat_feature"},
    "question":    {"emoji": "❓", "label_key": "tcat_question"},
    "beta_help":   {"emoji": "🎯", "label_key": "tcat_beta_help"},
    "other":       {"emoji": "📋", "label_key": "tcat_other"},
}

PRIORITIES = {
    "low":      {"emoji": "🟢", "label_key": "tpri_low", "color": "#2ed573"},
    "medium":   {"emoji": "🟡", "label_key": "tpri_medium", "color": "#feca57"},
    "high":     {"emoji": "🔴", "label_key": "tpri_high", "color": "#ff6b6b"},
    "critical": {"emoji": "⚡", "label_key": "tpri_critical", "color": "#e04040"},
}

STATUSES = {
    "open":        {"emoji": "🟢", "label_key": "tstat_open", "color": "#2ed573"},
    "in_progress": {"emoji": "🟡", "label_key": "tstat_in_progress", "color": "#feca57"},
    "closed":      {"emoji": "🟠", "label_key": "tstat_closed", "color": "#ff9f43"},
}


# ---------- VYTVORENIE TICKETU ----------
def create_ticket(user_email: str, subject: str, category: str, priority: str, message: str):
    """Vytvorí nový ticket s prvou správou."""
    try:
        token = _token()
        now = _now_iso()

        doc = _call("POST", _doc("tickets"), token, {"fields": {
            "user_email": {"stringValue": user_email.lower()},
            "subject": {"stringValue": subject.strip()},
            "category": {"stringValue": category},
            "priority": {"stringValue": priority},
            "status": {"stringValue": "open"},
            "created_at": {"timestampValue": now},
            "updated_at": {"timestampValue": now},
            "message_count": {"integerValue": "1"},
        }})

        ticket_id = doc.get("name", "").rsplit("/", 1)[-1]
        _call("POST", _doc(f"tickets/{ticket_id}/messages"), token, {"fields": {
            "user_email": {"stringValue": user_email.lower()},
            "sender": {"stringValue": user_email.lower()},
            "is_admin": {"booleanValue": False},
            "text": {"stringValue": message.strip()},
            "sent_at": {"timestampValue": now},
        }})

        return True, f"Ticket #{ticket_id[:8]} vytvorený!"
    except Exception as e:
        return False, f"Chyba: {e}"


# ---------- ZOZNAM TICKETOV (USER) ----------
def list_tickets(user_email: str = None, status: str = None):
    """Vráti zoznam ticketov daného usera. Ak status, len daný status."""
    try:
        token = _token()
        tickets = _run_query(token, email=user_email)
        if status:
            tickets = [x for x in tickets if x.get("status") == status]
        tickets.sort(key=lambda x: _sort_time(x.get("updated_at")), reverse=True)
        return tickets
    except Exception as e:
        print(f"[CHYBA] list_tickets: {e}")
        return []


# ---------- ZOZNAM VŠETKÝCH TICKETOV (ADMIN) ----------
def list_all_tickets(status: str = None, limit: int = 100):
    """Admin: vráti VŠETKY tickety všetkých userov."""
    try:
        token = _token()
        tickets = _run_query(token, email=None, limit=limit)
        if status:
            tickets = [x for x in tickets if x.get("status") == status]
        tickets.sort(key=lambda x: _sort_time(x.get("updated_at")), reverse=True)
        return tickets[:limit]
    except Exception as e:
        print(f"[CHYBA] list_all_tickets: {e}")
        return []


# ---------- DETAIL TICKETU ----------
def get_ticket(ticket_id: str):
    """Vráti ticket vrátane správ."""
    try:
        token = _token()
        doc = _call("GET", _doc(f"tickets/{ticket_id}"), token)

        data = _from_fs(doc.get("fields"))
        data["id"] = ticket_id

        messages = []
        listing = _call("GET", _doc(f"tickets/{ticket_id}/messages"), token)
        for m in listing.get("documents", []) or []:
            mdata = _from_fs(m.get("fields"))
            mdata["id"] = m.get("name", "").rsplit("/", 1)[-1]
            messages.append(mdata)

        messages.sort(key=lambda x: _sort_time(x.get("sent_at")))
        data["messages"] = messages
        return data
    except Exception as e:
        print(f"[CHYBA] get_ticket: {e}")
        return None


# ---------- ODPOVEĎ ----------
def reply_ticket(ticket_id: str, sender: str, text: str, is_admin: bool = False):
    """Pridá odpoveď do ticketu."""
    try:
        token = _token()
        now = _now_iso()

        doc = _call("GET", _doc(f"tickets/{ticket_id}"), token)
        current = _from_fs(doc.get("fields"))
        if not current:
            return False, "Ticket neexistuje."

        owner_email = (current.get("user_email") or sender).lower()
        _call("POST", _doc(f"tickets/{ticket_id}/messages"), token, {"fields": {
            "user_email": {"stringValue": owner_email},
            "sender": {"stringValue": sender.lower()},
            "is_admin": {"booleanValue": bool(is_admin)},
            "text": {"stringValue": text.strip()},
            "sent_at": {"timestampValue": now},
        }})

        fields = {
            "updated_at": {"timestampValue": now},
            "message_count": {"integerValue": str(int(current.get("message_count") or 0) + 1)},
        }
        mask = ["updated_at", "message_count"]

        if is_admin and current.get("status") == "open":
            fields["status"] = {"stringValue": "in_progress"}
            mask.append("status")

        _call("PATCH", _doc(f"tickets/{ticket_id}"), token, {"fields": fields},
              params=[("updateMask.fieldPaths", m) for m in mask])

        return True, "Odpoveď odoslaná."
    except Exception as e:
        return False, f"Chyba: {e}"


# ---------- ZMENA STATUSU ----------
def update_status(ticket_id: str, status: str):
    """Zmení status ticketu."""
    if status not in STATUSES:
        return False, f"Neznámy status: {status}"
    try:
        token = _token()
        _call("PATCH", _doc(f"tickets/{ticket_id}"), token, {"fields": {
            "status": {"stringValue": status},
            "updated_at": {"timestampValue": _now_iso()},
        }}, params=[("updateMask.fieldPaths", "status"),
                    ("updateMask.fieldPaths", "updated_at")])
        return True, f"Status zmenený na {STATUSES[status]['label_key']}"
    except Exception as e:
        return False, f"Chyba: {e}"


# ---------- ZATVORENIE ----------
def close_ticket(ticket_id: str):
    """Zatvorí ticket."""
    return update_status(ticket_id, "closed")


# ---------- ZMAZANIE (admin) ----------
def delete_ticket(ticket_id: str):
    """Zmaže ticket vrátane správ."""
    try:
        token = _token()
        listing = _call("GET", _doc(f"tickets/{ticket_id}/messages"), token)
        for m in listing.get("documents", []) or []:
            msg_id = m.get("name", "").rsplit("/", 1)[-1]
            try:
                _call("DELETE", _doc(f"tickets/{ticket_id}/messages/{msg_id}"), token)
            except Exception:
                continue

        _call("DELETE", _doc(f"tickets/{ticket_id}"), token)
        return True, "Ticket zmazaný."
    except Exception as e:
        return False, f"Chyba: {e}"


# ---------- ŠTATISTIKY ----------
def get_ticket_stats():
    """Vráti štatistiky pre admin dashboard."""
    tickets = list_all_tickets(limit=1000)
    return {
        "total": len(tickets),
        "open": sum(1 for x in tickets if x.get("status") == "open"),
        "in_progress": sum(1 for x in tickets if x.get("status") == "in_progress"),
        "closed": sum(1 for x in tickets if x.get("status") == "closed"),
    }


# ---------- POMOCNÉ ----------
def format_date(timestamp):
    """Sformátuje Firestore timestamp."""
    if not timestamp:
        return "—"
    try:
        if hasattr(timestamp, "strftime"):
            return timestamp.strftime("%d.%m.%Y %H:%M")
        return str(timestamp)
    except Exception:
        return "—"


def get_category_label(cat):
    entry = CATEGORIES.get(cat, {})
    return _t(entry.get("label_key", "tcat_other"))


def get_category_emoji(cat):
    return CATEGORIES.get(cat, {}).get("emoji", "📋")


def get_status_label(status):
    entry = STATUSES.get(status, {})
    return _t(entry.get("label_key", "tstat_open"))


def get_status_emoji(status):
    return STATUSES.get(status, {}).get("emoji", "⚪")


def get_status_color(status):
    return STATUSES.get(status, {}).get("color", "#7a8ba8")


def get_priority_label(priority):
    entry = PRIORITIES.get(priority, {})
    return _t(entry.get("label_key", "tpri_medium"))


def get_priority_emoji(priority):
    return PRIORITIES.get(priority, {}).get("emoji", "⚪")


def get_priority_color(priority):
    return PRIORITIES.get(priority, {}).get("color", "#7a8ba8")
