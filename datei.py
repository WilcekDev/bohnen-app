import json
from pathlib import Path

DATEI = Path(__file__).parent / "bohnen.json"


##### ===== DATEI =====
def speichere_bohnen(bohnen):
    with open(DATEI, "w", encoding="utf-8") as datei:
        json.dump(bohnen, datei, ensure_ascii=False, indent=4)


def lade_bohnen():
    try:
        with open(DATEI, "r", encoding="utf-8") as datei:
            return json.load(datei)
    except FileNotFoundError:
        return []