##### ===== DATENBANK: Bauplan und Verbindung =====
import sqlite3
from pathlib import Path

DB_DATEI = Path(__file__).parent / "bohnen.db"

# Der Bauplan (Schema). ON DELETE CASCADE = abhängige Zeilen werden automatisch mitgelöscht.
SCHEMA = """
CREATE TABLE IF NOT EXISTS nutzer (
    id             INTEGER PRIMARY KEY,
    name           TEXT NOT NULL UNIQUE,
    passwort_hash  TEXT NOT NULL,
    erstellt       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS setups (
    nutzer_id     INTEGER PRIMARY KEY REFERENCES nutzer(id) ON DELETE CASCADE,
    maschine      TEXT NOT NULL DEFAULT '',
    muehle        TEXT NOT NULL DEFAULT '',
    erkenntnisse  TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS bohnen (
    id              INTEGER PRIMARY KEY,
    nutzer_id       INTEGER NOT NULL REFERENCES nutzer(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,
    roester         TEXT NOT NULL DEFAULT '',
    herkunft        TEXT NOT NULL DEFAULT '',
    anbaugebiet     TEXT NOT NULL DEFAULT '',
    sorte           TEXT NOT NULL DEFAULT '',
    typ             TEXT NOT NULL DEFAULT '',
    roestgrad       TEXT NOT NULL DEFAULT '',
    aufbereitung    TEXT NOT NULL DEFAULT '',
    hoehe           TEXT NOT NULL DEFAULT '',
    muehle          TEXT NOT NULL DEFAULT '',
    vorrat_g        REAL,
    cupping_notes   TEXT NOT NULL DEFAULT '[]',
    anteile         TEXT NOT NULL DEFAULT '{}',
    roester_rezept  TEXT NOT NULL DEFAULT '{}',
    vorschlag       TEXT,
    UNIQUE (nutzer_id, name)
);

CREATE TABLE IF NOT EXISTS bezuege (
    id           INTEGER PRIMARY KEY,
    bohne_id     INTEGER NOT NULL REFERENCES bohnen(id) ON DELETE CASCADE,
    datum        TEXT NOT NULL DEFAULT '',
    dosis        REAL NOT NULL,
    gewicht      REAL NOT NULL,
    mahlgrad     REAL,
    dauer        REAL,
    temperatur   TEXT NOT NULL DEFAULT '',
    duft         REAL,
    saeure       REAL,
    suesse       REAL,
    koerper      REAL,
    abgang       REAL,
    geschmack    TEXT NOT NULL DEFAULT '[]',
    notiz        TEXT NOT NULL DEFAULT ''
);

"""


def verbinden():
    # Öffnet die Datenbank. Wer verbindet, muss am Ende .close() aufrufen.
    verbindung = sqlite3.connect(DB_DATEI)
    verbindung.row_factory = sqlite3.Row             # Zeilen wie Dicts lesen: zeile["name"]
    verbindung.execute("PRAGMA foreign_keys = ON")    # SQLite prüft Fremdschlüssel sonst NICHT!
    return verbindung


def alte_teile_entfernen(verbindung):
    # Schema-Migration: Was frühere Versionen angelegt haben, aber nicht mehr gebraucht wird.
    # (CREATE TABLE IF NOT EXISTS ändert bestehende Tabellen nicht, darum hier von Hand.)
    spalten = [zeile["name"] for zeile in verbindung.execute("PRAGMA table_info(nutzer)")]
    if "ki_limit" in spalten:
        try:
            verbindung.execute("ALTER TABLE nutzer DROP COLUMN ki_limit")
        except sqlite3.OperationalError:
            pass    # sehr alte SQLite-Versionen können das nicht; die Spalte stört dann aber auch nicht
    verbindung.execute("DROP TABLE IF EXISTS ki_nutzung")


def tabellen_anlegen():
    verbindung = verbinden()
    verbindung.executescript(SCHEMA)                  # mehrere SQL-Befehle auf einmal
    alte_teile_entfernen(verbindung)
    verbindung.commit()
    verbindung.close()