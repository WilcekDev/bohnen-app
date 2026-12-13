import json
from pathlib import Path

# Eigene Datei für "Mein Setup", getrennt von den Bohnen
SETUP_DATEI = Path(__file__).parent / "setup.json"

LEERES_SETUP = {"maschine": "", "muehle": "", "erkenntnisse": ""}

# Höchstlänge für "Meine Erkenntnisse": hält die Liste sauber und die KI-Anfrage günstig
MAX_ERKENNTNISSE = 1500


def lade_setup():
    # Gibt es noch kein Setup, kommt ein leeres zurück (kein Absturz)
    try:
        with open(SETUP_DATEI, "r", encoding="utf-8") as datei:
            setup = json.load(datei)
    except FileNotFoundError:
        return dict(LEERES_SETUP)
    # Fehlende Schlüssel ergänzen, falls später neue Felder dazukommen
    for schluessel, wert in LEERES_SETUP.items():
        setup.setdefault(schluessel, wert)
    return setup


def speichere_setup(setup):
    with open(SETUP_DATEI, "w", encoding="utf-8") as datei:
        json.dump(setup, datei, ensure_ascii=False, indent=4)