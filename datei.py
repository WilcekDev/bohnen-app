import json


##### ===== DATEI =====
def speichere_bohnen(bohnen):
    with open("bohnen.json", "w", encoding="utf-8") as datei:
        json.dump(bohnen, datei, ensure_ascii=False, indent=4)


def lade_bohnen():
    try:
        with open("bohnen.json", "r", encoding="utf-8") as datei:
            return json.load(datei)

    except FileNotFoundError:
        return []