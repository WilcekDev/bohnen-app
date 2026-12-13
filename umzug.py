##### ===== UMZUG: bohnen.json + setup.json → bohnen.db (läuft EINMAL) =====
# Start: python umzug.py
# Legt deinen Nutzer an (mit Passwort) und kopiert alle Bohnen, Bezüge und dein Setup.
# Die JSON-Dateien werden NICHT verändert oder gelöscht.

import json
from datetime import datetime
from getpass import getpass
from pathlib import Path

from werkzeug.security import generate_password_hash

from datei import bezug_einfuegen, bohne_einfuegen
from datenbank import DB_DATEI, tabellen_anlegen, verbinden

ORDNER = Path(__file__).parent


def json_lesen(dateiname, ersatz):
    # Liest eine JSON-Datei; gibt es sie nicht, kommt der Ersatz zurück
    pfad = ORDNER / dateiname
    if not pfad.exists():
        return ersatz
    with open(pfad, "r", encoding="utf-8") as datei:
        return json.load(datei)


def passwort_abfragen():
    # getpass zeigt beim Tippen nichts an (wie bei Windows-Anmeldungen)
    while True:
        passwort = getpass("Passwort für deinen Login: ")
        if len(passwort) < 8:
            print("Bitte mindestens 8 Zeichen.")
            continue
        if getpass("Nochmal zur Kontrolle: ") != passwort:
            print("Die beiden Eingaben sind verschieden. Nochmal.")
            continue
        return passwort


def umziehen():
    bohnen = json_lesen("bohnen.json", [])
    setup = json_lesen("setup.json", {})
    print(f"Gefunden: {len(bohnen)} Bohnen mit zusammen "
          f"{sum(len(b.get('bezuege', [])) for b in bohnen)} Bezügen.")

    tabellen_anlegen()
    verbindung = verbinden()

    name = input("Dein Anmeldename (z. B. johannes): ").strip().lower()
    if verbindung.execute("SELECT id FROM nutzer WHERE name = ?", (name,)).fetchone():
        print(f"Den Nutzer „{name}“ gibt es in {DB_DATEI.name} schon. Abbruch, nichts geändert.")
        verbindung.close()
        return
    passwort = passwort_abfragen()

    try:
        cursor = verbindung.execute(
            "INSERT INTO nutzer (name, passwort_hash, erstellt) VALUES (?, ?, ?)",
            (name, generate_password_hash(passwort), datetime.now().isoformat(timespec="seconds")),
        )
        nutzer_id = cursor.lastrowid

        verbindung.execute(
            "INSERT INTO setups (nutzer_id, maschine, muehle, erkenntnisse) VALUES (?, ?, ?, ?)",
            (nutzer_id, setup.get("maschine", ""), setup.get("muehle", ""), setup.get("erkenntnisse", "")),
        )

        for bohne in bohnen:
            bohne_id = bohne_einfuegen(verbindung, nutzer_id, bohne)
            for bezug in bohne.get("bezuege", []):
                bezug_einfuegen(verbindung, bohne_id, bezug)

        verbindung.commit()          # erst JETZT wird alles auf einmal gespeichert
    except Exception:
        verbindung.rollback()        # bei einem Fehler: alles rückgängig, die Datenbank bleibt sauber
        verbindung.close()
        raise

    # Kontrolle: stimmen die Zahlen?
    anzahl_bohnen = verbindung.execute(
        "SELECT COUNT(*) FROM bohnen WHERE nutzer_id = ?", (nutzer_id,)).fetchone()[0]
    anzahl_bezuege = verbindung.execute(
        """SELECT COUNT(*) FROM bezuege
           JOIN bohnen ON bezuege.bohne_id = bohnen.id
           WHERE bohnen.nutzer_id = ?""", (nutzer_id,)).fetchone()[0]
    verbindung.close()
    print(f"Fertig! Nutzer „{name}“ (id {nutzer_id}) mit {anzahl_bohnen} Bohnen "
          f"und {anzahl_bezuege} Bezügen in {DB_DATEI.name}.")


if __name__ == "__main__":
    umziehen()