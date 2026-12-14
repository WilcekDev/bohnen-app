##### ===== DATEN: Bohnen laden und speichern (jetzt mit der Datenbank) =====
# Der Rest der App merkt vom Umbau nichts: lade_bohnen gibt weiterhin
# eine Liste von Dicts zurück, genau wie früher aus bohnen.json.

import json

from datenbank import verbinden

KATEGORIEN = ["duft", "saeure", "suesse", "koerper", "abgang"]


##### ===== Zeile (Datenbank) → Dict (App) =====

def zahl_schoen(wert):
    # Die Datenbank liefert Kommazahlen (REAL): 36.0 → 36, 17.5 bleibt 17.5, None bleibt None
    if isinstance(wert, float) and wert.is_integer():
        return int(wert)
    return wert


def bezug_aus_zeile(zeile):
    # Die 5 Bewertungs-Spalten werden wieder zu einem Dict (alle oder keine)
    if zeile["duft"] is None:
        bewertung = None
    else:
        bewertung = {kategorie: zahl_schoen(zeile[kategorie]) for kategorie in KATEGORIEN}
    return {
        "datum": zeile["datum"],
        "dosis": zahl_schoen(zeile["dosis"]),
        "mahlgrad": zahl_schoen(zeile["mahlgrad"]),
        "dauer": zahl_schoen(zeile["dauer"]),
        "gewicht": zahl_schoen(zeile["gewicht"]),
        "temperatur": zeile["temperatur"],
        "bewertung": bewertung,
        "geschmack": json.loads(zeile["geschmack"]),
        "notiz": zeile["notiz"],
    }


def bohne_aus_zeile(zeile, bezuege):
    bohne = {
        "name": zeile["name"],
        "roester": zeile["roester"],
        "herkunft": zeile["herkunft"],
        "anbaugebiet": zeile["anbaugebiet"],
        "sorte": zeile["sorte"],
        "typ": zeile["typ"],
        "roestgrad": zeile["roestgrad"],
        "aufbereitung": zeile["aufbereitung"],
        "hoehe": zeile["hoehe"],
        "anteile": json.loads(zeile["anteile"]),
        "cupping_notes": json.loads(zeile["cupping_notes"]),
        "muehle": zeile["muehle"],
        "vorrat_g": zahl_schoen(zeile["vorrat_g"]),
        "roester_rezept": json.loads(zeile["roester_rezept"]),
        "bezuege": bezuege,
    }
    if zeile["vorschlag"]:
        bohne["vorschlag"] = json.loads(zeile["vorschlag"])
    return bohne


##### ===== Dict (App) → Zeile (Datenbank) =====

def bohne_einfuegen(verbindung, nutzer_id, bohne):
    # Eine Bohne als Zeile in die Tabelle bohnen. Gibt ihre neue id zurück.
    vorschlag = bohne.get("vorschlag")
    cursor = verbindung.execute(
        """INSERT INTO bohnen (nutzer_id, name, roester, herkunft, anbaugebiet, sorte, typ,
                               roestgrad, aufbereitung, hoehe, muehle, vorrat_g,
                               cupping_notes, anteile, roester_rezept, vorschlag)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            nutzer_id,
            bohne["name"],
            bohne.get("roester", ""),
            bohne.get("herkunft", ""),
            bohne.get("anbaugebiet", ""),
            bohne.get("sorte", ""),
            bohne.get("typ", ""),
            bohne.get("roestgrad", ""),
            bohne.get("aufbereitung", ""),
            bohne.get("hoehe", ""),
            bohne.get("muehle", ""),
            bohne.get("vorrat_g"),
            json.dumps(bohne.get("cupping_notes", []), ensure_ascii=False),
            json.dumps(bohne.get("anteile", {}), ensure_ascii=False),
            json.dumps(bohne.get("roester_rezept", {}), ensure_ascii=False),
            json.dumps(vorschlag, ensure_ascii=False) if vorschlag else None,
        ),
    )
    return cursor.lastrowid          # die id, die SQLite gerade vergeben hat


def bezug_einfuegen(verbindung, bohne_id, bezug):
    # Ein Bezug als Zeile; die Bewertung wird auf 5 Spalten verteilt
    bewertung = bezug.get("bewertung") or {}
    verbindung.execute(
        """INSERT INTO bezuege (bohne_id, datum, dosis, gewicht, mahlgrad, dauer, temperatur,
                                duft, saeure, suesse, koerper, abgang, geschmack, notiz)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            bohne_id,
            bezug.get("datum", ""),
            bezug["dosis"],
            bezug["gewicht"],
            bezug.get("mahlgrad"),
            bezug.get("dauer"),
            bezug.get("temperatur", ""),
            *[bewertung.get(kategorie) for kategorie in KATEGORIEN],
            json.dumps(bezug.get("geschmack", []), ensure_ascii=False),
            bezug.get("notiz", ""),
        ),
    )


##### ===== Die beiden Funktionen, die der Rest der App benutzt =====

def lade_bohnen(nutzer_id):
    # Alle Bohnen EINES Nutzers mit ihren Bezügen, als Liste von Dicts
    verbindung = verbinden()
    try:
        bohnen_zeilen = verbindung.execute(
            "SELECT * FROM bohnen WHERE nutzer_id = ? ORDER BY id", (nutzer_id,)
        ).fetchall()
        bezug_zeilen = verbindung.execute(
            """SELECT bezuege.* FROM bezuege
               JOIN bohnen ON bezuege.bohne_id = bohnen.id
               WHERE bohnen.nutzer_id = ?
               ORDER BY bezuege.id""",
            (nutzer_id,),
        ).fetchall()
    finally:
        verbindung.close()

    # Bezüge nach Bohne sortieren: {bohne_id: [bezug, bezug, ...]}
    bezuege_pro_bohne = {}
    for zeile in bezug_zeilen:
        bezuege_pro_bohne.setdefault(zeile["bohne_id"], []).append(bezug_aus_zeile(zeile))

    bohnen = []
    for zeile in bohnen_zeilen:
        bohnen.append(bohne_aus_zeile(zeile, bezuege_pro_bohne.get(zeile["id"], [])))
    return bohnen


def speichere_bohnen(nutzer_id, bohnen):
    # Speichert die ganze Liste eines Nutzers: alte Zeilen raus, neue rein.
    # Alles in EINER Transaktion: entweder klappt alles oder es bleibt der alte Stand.
    verbindung = verbinden()
    try:
        verbindung.execute("DELETE FROM bohnen WHERE nutzer_id = ?", (nutzer_id,))  # Bezüge per CASCADE mit
        for bohne in bohnen:
            bohne_id = bohne_einfuegen(verbindung, nutzer_id, bohne)
            for bezug in bohne.get("bezuege", []):
                bezug_einfuegen(verbindung, bohne_id, bezug)
        verbindung.commit()
    except Exception:
        verbindung.rollback()
        raise
    finally:
        verbindung.close()