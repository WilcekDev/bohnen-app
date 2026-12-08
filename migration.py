import json

# Wandelt bohnen.json EINMAL vom alten ins neue Format um (siehe PLAN.md).
# Alt: ein Bezug direkt in der Bohne.  Neu: Liste "bezuege" + neue Felder.


def bohne_umwandeln(alt):
    # Schon im neuen Format? Dann nichts ändern.
    if "bezuege" in alt:
        return alt

    bezug = {
        "datum": alt.get("datum", ""),
        "dosis": alt.get("dosis"),
        "mahlgrad": alt.get("mahlgrad"),
        "dauer": alt.get("dauer"),
        "gewicht": alt.get("gewicht"),
        "temperatur": "",
        "bewertung": alt.get("bewertung"),
        "notiz": "",
    }

    neu = {
        "name": alt["name"],
        "roester": "",
        "herkunft": "",
        "anbaugebiet": "",
        "sorte": "",
        "typ": "",
        "anteile": {},
        "cupping_notes": alt.get("cupping_notes", []),
        "muehle": alt.get("muehle", ""),
        "vorrat_g": None,
        "roester_rezept": {},
        "bezuege": [bezug],
    }
    return neu


def main():
    with open("bohnen.json", "r", encoding="utf-8") as datei:
        bohnen = json.load(datei)

    neue_bohnen = []
    for bohne in bohnen:
        neue_bohnen.append(bohne_umwandeln(bohne))

    with open("bohnen.json", "w", encoding="utf-8") as datei:
        json.dump(neue_bohnen, datei, ensure_ascii=False, indent=4)

    print(f"{len(neue_bohnen)} Bohnen umgewandelt.")


if __name__ == "__main__":
    main()
