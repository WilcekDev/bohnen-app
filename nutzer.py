##### ===== NUTZER: anlegen, finden, Anmeldung prüfen =====
from datetime import datetime

from werkzeug.security import check_password_hash, generate_password_hash

from datenbank import verbinden

# Ein Hash, der zu keinem Passwort passt. Wird geprüft, wenn es den Namen gar nicht gibt,
# damit die Antwort gleich lange dauert (sonst verrät die Zeit, welche Namen existieren).
ATTRAPPE = generate_password_hash("gibt-es-nicht")


def nutzer_per_name(name):
    verbindung = verbinden()
    try:
        zeile = verbindung.execute(
            "SELECT id, name, passwort_hash FROM nutzer WHERE name = ?", (name.strip().lower(),)
        ).fetchone()
    finally:
        verbindung.close()
    return zeile


def nutzer_name(nutzer_id):
    # Name zur id, oder None, wenn es den Nutzer (nicht mehr) gibt
    if nutzer_id is None:
        return None
    verbindung = verbinden()
    try:
        zeile = verbindung.execute("SELECT name FROM nutzer WHERE id = ?", (nutzer_id,)).fetchone()
    finally:
        verbindung.close()
    return zeile["name"] if zeile else None


def anmeldung_pruefen(name, passwort):
    # Gibt die id zurück, wenn Name und Passwort stimmen, sonst None
    nutzer = nutzer_per_name(name)
    if nutzer is None:
        check_password_hash(ATTRAPPE, passwort)   # gleich lange rechnen, Ergebnis egal
        return None
    if check_password_hash(nutzer["passwort_hash"], passwort):
        return nutzer["id"]
    return None


def nutzer_anlegen(name, passwort, ki_limit=20):
    # Neuer Nutzer + leeres Setup, in einer Transaktion. Gibt die neue id zurück.
    verbindung = verbinden()
    try:
        cursor = verbindung.execute(
            "INSERT INTO nutzer (name, passwort_hash, ki_limit, erstellt) VALUES (?, ?, ?, ?)",
            (name.strip().lower(), generate_password_hash(passwort), ki_limit,
             datetime.now().isoformat(timespec="seconds")),
        )
        nutzer_id = cursor.lastrowid
        verbindung.execute("INSERT INTO setups (nutzer_id) VALUES (?)", (nutzer_id,))
        verbindung.commit()
    except Exception:
        verbindung.rollback()
        raise
    finally:
        verbindung.close()
    return nutzer_id