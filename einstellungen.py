##### ===== MEIN SETUP (jetzt mit der Datenbank, eins pro Nutzer) =====
from datenbank import verbinden

LEERES_SETUP = {"maschine": "", "muehle": "", "erkenntnisse": ""}

# Höchstlänge für "Meine Erkenntnisse": hält die Liste sauber und die KI-Anfrage günstig
MAX_ERKENNTNISSE = 1500


def lade_setup(nutzer_id):
    # Gibt es noch kein Setup, kommt eine KOPIE des leeren zurück (Vorlage bleibt unverändert)
    verbindung = verbinden()
    try:
        zeile = verbindung.execute(
            "SELECT maschine, muehle, erkenntnisse FROM setups WHERE nutzer_id = ?", (nutzer_id,)
        ).fetchone()
    finally:
        verbindung.close()
    if zeile is None:
        return dict(LEERES_SETUP)
    return dict(zeile)


def speichere_setup(nutzer_id, setup):
    # Gibt es schon ein Setup → überschreiben, sonst neu anlegen ("Upsert")
    verbindung = verbinden()
    try:
        verbindung.execute(
            """INSERT INTO setups (nutzer_id, maschine, muehle, erkenntnisse) VALUES (?, ?, ?, ?)
               ON CONFLICT (nutzer_id) DO UPDATE SET
                   maschine = excluded.maschine,
                   muehle = excluded.muehle,
                   erkenntnisse = excluded.erkenntnisse""",
            (nutzer_id, setup["maschine"], setup["muehle"], setup["erkenntnisse"]),
        )
        verbindung.commit()
    finally:
        verbindung.close()