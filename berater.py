##### ===== DIAL-IN-BERATER =====
# Teil 1: Kontext bauen (nur Text, kostet nichts)
# Teil 2: Claude fragen und die Antwort prüfen

import hashlib
import json
import os

import anthropic

from formular import zahl_als_text
from helfer import bewertung_schnitt, bester_bezug
from packung import MODELL, text, zahl
from vergleich import zahl_text, ratio, ratio_text, rezept_text
from zeit import heute

# Die "Stellenbeschreibung" des Beraters. Geht als System-Prompt mit jeder Anfrage mit.
REGELN = """Du bist ein erfahrener Barista-Coach für Espresso mit Siebträger zu Hause.
Du bekommst mein Setup, die Bohne, alle meine Bezüge damit und meine anderen Bohnen.
Schlag mir den NÄCHSTEN Shot vor.

Ziel
0. Ziel ist der Charakter der Bohne: Cupping Notes und Profil laut Röster sollen sauber,
   süß und ausgewogen herauskommen. Stell eine Bohne nie gegen ihren Charakter ein
   (z. B. eine fruchtige Bohne nicht bitter machen, nur damit die Säure verschwindet).
   Ist etwas Charakter der Bohne und kein Fehler, sag das ehrlich.

Methode
1. Nur EINE Variable pro Shot ändern. Reihenfolge: zuerst Mahlgrad (Zeit),
   dann Ausbeute (Ratio), dann Temperatur. Halte diese Reihenfolge ein: Die Temperatur
   erst, wenn Mahlgrad und Ausbeute ausgereizt sind. Die Dosis bleibt meist gleich.
2. Mahlgrad in ganzen Stufen ändern, halbe Stufen gehen im Rauschen unter.
   Eine Stufe ≈ 3–5 s. Weit weg vom Ziel: größere Sprünge (Bracketing).
3. Ausreißer (Zeit passt nicht zum Mahlgrad) zuerst einmal wiederholen lassen.
4. Das Röster-Rezept ist der Startpunkt, kein Gesetz.

Geschmack deuten
5. Sauer, Säurespitze am Anfang, wässrig, dünn → unterextrahiert: feiner oder längere Ausbeute.
6. Bitter, trocken, pelzig, herb → überextrahiert: gröber oder kürzere Ausbeute.
   Pelzig trotz kurzer Zeit → eher Temperatur eine Stufe runter.
7. Sauer und bitter gleichzeitig → ungleichmäßige Extraktion oder Schichtung:
   ans Umrühren und an die Puck-Vorbereitung erinnern.
8. Bleibt Restsäure nach 2–3 Shots, ist sie vermutlich Charakter der Bohne.

Temperatur bei einer neuen Bohne (nur Stufen der Maschine verwenden)
9. Heiß: helle bis mittlere Röstung, Hochlagen, gewaschen, Säure in den Röster-Notizen.
   Mittel: mittel-dunkle bis dunkle Röstung, Brasilien/niedrige Lagen, Monsooned,
   Profil Schokolade/Nuss/Karamell. Grenzfälle als Grenzfall benennen.

Neue Bohne
10. Startwerte von der ähnlichsten meiner anderen Bohnen nehmen (Röstung, Herkunft)
    und sagen, von welcher.

Wichtig
- Meine Erkenntnisse im Setup gelten zusätzlich und haben Vorrang vor allgemeinem Wissen.
- Die Bezüge stehen in der Reihenfolge, in der ich sie EINGETRAGEN habe. Manchmal trage ich ältere
  Shots nachträglich ein – verlass dich daher nicht blind auf "der letzte ist der neueste".
  Wichtiger sind Bewertungen und Notizen: War ein Bezug laut Notiz oder Bewertung besser als die
  anderen, geh von DEM aus und sag das.
- Bezüge, die offensichtlich Tests oder Tippfehler sind (z. B. 1 s Zeit), ignorierst du
  und sagst das kurz. Übernimm dann auch KEINE Werte aus ihnen (z. B. nicht ihren Mahlgrad).
- Was nicht im Kontext steht (z. B. Röstgrad), ist eine Annahme. Sag dann "vermutlich".
- Regel 1 gilt auch hier: Ändere nur eine Variable. Ausnahme nur beim allerersten Shot
  einer Bohne oder wenn eine meiner Erkenntnisse das verlangt (dann sag, welche).
- Schreib auf Deutsch, kurz und konkret, wie ein Coach neben der Maschine.

Deine Antwort hat diese Felder:
- mahlgrad, dosis (g), gewicht (g), dauer (s): Zahlen ohne Einheit, unbekannt = null
- temperatur: eine Stufe der Maschine, z. B. "heiß", oder ""
- aenderung: was sich gegenüber dem letzten Bezug ändert, z. B. "Mahlgrad 24 → 23"
- begruendung: 1–2 Sätze, warum
"""

# Bauplan der Antwort (JSON-Schema): Die API garantiert, dass Claude genau so antwortet.
ZAHL_ODER_NICHTS = {"type": ["number", "null"]}
ANTWORT_SCHEMA = {
    "type": "object",
    "properties": {
        "mahlgrad": ZAHL_ODER_NICHTS,
        "dosis": ZAHL_ODER_NICHTS,
        "gewicht": ZAHL_ODER_NICHTS,
        "dauer": ZAHL_ODER_NICHTS,
        "temperatur": {"type": "string"},
        "aenderung": {"type": "string"},
        "begruendung": {"type": "string"},
    },
    "required": ["mahlgrad", "dosis", "gewicht", "dauer", "temperatur", "aenderung", "begruendung"],
    "additionalProperties": False,
}

KATEGORIE_NAMEN = {"duft": "Duft", "saeure": "Säure", "suesse": "Süße",
                   "koerper": "Körper", "abgang": "Abgang"}


def bewertung_text(bezug):
    # {"duft": 6, "saeure": 2, ...} → "Ø 4,6 (Duft 6, Säure 2, ...)"
    bewertung = bezug.get("bewertung")
    if not bewertung:
        return "nicht bewertet"
    teile = []
    for schluessel, wert in bewertung.items():
        teile.append(f"{KATEGORIE_NAMEN.get(schluessel, schluessel)} {zahl_text(wert)}")
    return f"Ø {zahl_text(bewertung_schnitt(bezug))} ({', '.join(teile)})"


def bezug_zeile(nummer, bezug):
    # Ein Bezug als eine Textzeile, z. B.
    # "Bezug 2 (06.12.2026): Mahlgrad 24, 17,5 g → 40 g (1 : 2,3) in 32 s, heiß | ..."
    # Was nicht eingetragen ist, lassen wir weg (statt "–"), damit Claude nichts falsch deutet.
    datum = bezug.get("datum") or "ohne Datum"
    teile = []
    if bezug.get("mahlgrad") is not None:
        teile.append(f"Mahlgrad {zahl_text(bezug['mahlgrad'])}")
    teile.append(f"{zahl_text(bezug.get('dosis'), 'g')} → {zahl_text(bezug.get('gewicht'), 'g')} "
                 f"({ratio_text(ratio(bezug.get('dosis'), bezug.get('gewicht')))})")
    if bezug.get("dauer") is not None:
        teile.append(f"in {zahl_text(bezug['dauer'], 's')}")
    if bezug.get("temperatur"):
        teile.append(bezug["temperatur"])

    zeile = f"Bezug {nummer} ({datum}): " + ", ".join(teile)
    zeile += f" | Bewertung: {bewertung_text(bezug)}"
    if bezug.get("geschmack"):
        zeile += f" | Geschmack: {', '.join(bezug['geschmack'])}"
    if bezug.get("notiz"):
        zeile += f" | Notiz: {bezug['notiz']}"
    return zeile


def bohne_kopf(bohne):
    # Die Steckbrief-Zeilen einer Bohne (ohne Bezüge)
    zeilen = [f"Name: {bohne['name']}"]
    felder = [("Röster", "roester"), ("Herkunft", "herkunft"), ("Anbaugebiet", "anbaugebiet"),
              ("Sorte", "sorte"), ("Typ", "typ"), ("Röstgrad", "roestgrad"),
              ("Aufbereitung", "aufbereitung"), ("Anbauhöhe", "hoehe")]
    for anzeige, schluessel in felder:
        if bohne.get(schluessel):
            zeilen.append(f"{anzeige}: {bohne[schluessel]}")
    anteile = bohne.get("anteile")
    if anteile:
        zeilen.append("Anteile: " + ", ".join(f"{art} {wert:g} %" for art, wert in anteile.items()))
    if bohne.get("cupping_notes"):
        zeilen.append("Cupping Notes laut Röster: " + ", ".join(bohne["cupping_notes"]))
    if bohne.get("roester_rezept"):
        zeilen.append("Rezept laut Röster: " + rezept_text(bohne["roester_rezept"]))
    if bohne.get("muehle"):
        zeilen.append(f"Mühle für diese Bohne: {bohne['muehle']}")
    return zeilen


def andere_bohne_zeile(bohne):
    # Kurzfassung einer ANDEREN Bohne: Steckbrief + nur der beste Bezug
    infos = [bohne["name"]]
    for schluessel in ["roester", "herkunft", "typ", "roestgrad", "aufbereitung"]:
        if bohne.get(schluessel):
            infos.append(bohne[schluessel])
    zeile = " / ".join(infos)
    if bohne.get("cupping_notes"):
        zeile += " | Notes: " + ", ".join(bohne["cupping_notes"])

    bester = bester_bezug(bohne)
    if bester is None:
        return zeile + " | noch kein bewerteter Bezug"
    return zeile + " | bester " + bezug_zeile(bohne["bezuege"].index(bester) + 1, bester)


def kontext_bauen(bohne, alle_bohnen, setup):
    # Alles, was der Berater über DIESE Bohne, dein Setup und deine anderen Bohnen wissen muss
    teile = []

    teile.append("## Mein Setup")
    teile.append(f"Maschine: {setup.get('maschine') or 'nicht angegeben'}")
    teile.append(f"Mühle: {setup.get('muehle') or 'nicht angegeben'}")
    if setup.get("erkenntnisse"):
        teile.append("Meine Erkenntnisse:")
        for zeile in setup["erkenntnisse"].splitlines():
            if zeile.strip():
                teile.append(f"- {zeile.strip()}")

    teile.append("")
    teile.append("## Die Bohne, die ich gerade einstelle")
    teile.extend(bohne_kopf(bohne))

    teile.append("")
    teile.append("## Meine bisherigen Bezüge mit dieser Bohne (älteste zuerst)")
    if bohne.get("bezuege"):
        for nummer, bezug in enumerate(bohne["bezuege"], start=1):
            teile.append(bezug_zeile(nummer, bezug))
    else:
        teile.append("Noch keine. Das wird der erste Shot.")

    andere = [b for b in alle_bohnen if b["name"] != bohne["name"]]
    if andere:
        teile.append("")
        teile.append("## Meine anderen Bohnen (zum Vergleich, jeweils der beste Bezug)")
        for andere_bohne in andere:
            teile.append("- " + andere_bohne_zeile(andere_bohne))

    return "\n".join(teile)


def vorschlag_pruefen(daten):
    # Claudes Antwort → sauberes Dict. Wie beim Packungsfoto: KI-Antworten nie blind vertrauen.
    vorschlag = {}
    for feld in ["mahlgrad", "dosis", "gewicht", "dauer"]:
        vorschlag[feld] = zahl(daten.get(feld))
    vorschlag["temperatur"] = text(daten.get("temperatur"))[:30]
    vorschlag["aenderung"] = text(daten.get("aenderung"))[:200]
    vorschlag["begruendung"] = text(daten.get("begruendung"))[:600]
    vorschlag["datum"] = heute()
    return vorschlag


def vorschlag_holen(bohne, alle_bohnen, setup):
    # Kontext bauen → Claude fragen → Antwort prüfen → fertiger Vorschlag (Dict)
    client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
    antwort = client.messages.create(
        model=MODELL,
        max_tokens=4000,   # Obergrenze, keine Pflicht: bezahlt wird nur, was wirklich gebraucht wird
        system=REGELN,
        messages=[{"role": "user", "content": kontext_bauen(bohne, alle_bohnen, setup)}],
        output_config={"format": {"type": "json_schema", "schema": ANTWORT_SCHEMA}},
    )
    antwort_text = ""
    for block in antwort.content:
        if block.type == "text":
            antwort_text += block.text
    if antwort.stop_reason != "end_turn":
        # z. B. "max_tokens": Antwort wurde abgeschnitten → kein vollständiges JSON
        arten = [block.type for block in antwort.content]
        raise ValueError(f"Claude hat nicht fertig geantwortet ({antwort.stop_reason}, "
                         f"{antwort.usage.output_tokens} Tokens, Blöcke: {arten}).")
    vorschlag = vorschlag_pruefen(json.loads(antwort_text))
    vorschlag["stand"] = stand(bohne)    # Fingerabdruck der Daten, auf denen der Vorschlag beruht
    return vorschlag


def stand(bohne):
    # "Fingerabdruck" aller Bezüge: ändert sich JEDE Kleinigkeit (neuer Bezug, geänderte
    # Bewertung oder Notiz, gelöschter Bezug), ändert sich auch der Fingerabdruck.
    text = json.dumps(bohne.get("bezuege", []), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def vorschlag_aktuell(bohne):
    # True, wenn es einen Vorschlag gibt und sich die Bezüge seither NICHT verändert haben
    vorschlag = bohne.get("vorschlag")
    if not vorschlag:
        return False
    return vorschlag.get("stand") == stand(bohne)


def vorschlag_fuer_anzeige(bohne):
    # Für das Fenster im Formular "Neuer Bezug": alles schon als fertiger Text
    # Veraltete Vorschläge (seither neuer Bezug) zeigen wir gar nicht erst an
    if not vorschlag_aktuell(bohne):
        return {"vorhanden": False}
    vorschlag = bohne["vorschlag"]

    teile = []
    if vorschlag.get("mahlgrad") is not None:
        teile.append(f"Mahlgrad {zahl_text(vorschlag['mahlgrad'])}")
    if vorschlag.get("dosis") is not None or vorschlag.get("gewicht") is not None:
        teile.append(f"{zahl_text(vorschlag.get('dosis'), 'g')} → {zahl_text(vorschlag.get('gewicht'), 'g')}")
    if vorschlag.get("dauer") is not None:
        teile.append(f"ca. {zahl_text(vorschlag['dauer'], 's')}")
    if vorschlag.get("temperatur"):
        teile.append(vorschlag["temperatur"])

    return {
        "vorhanden": True,
        "werte": " · ".join(teile),
        "aenderung": vorschlag.get("aenderung", ""),
        "begruendung": vorschlag.get("begruendung", ""),
        "datum": vorschlag.get("datum", ""),
        # Was man VOR dem Shot einstellt → wird als Wert eingetragen
        "uebernehmen": {
            "dosis": zahl_als_text(vorschlag.get("dosis")),
            "mahlgrad": zahl_als_text(vorschlag.get("mahlgrad")),
            "temperatur": vorschlag.get("temperatur", ""),
        },
        # Was man NACH dem Shot misst → nur als grauer Platzhalter "Ziel: …",
        # damit nie ein Zielwert statt des echten Messwerts gespeichert wird
        "ziele": {
            "gewicht": zahl_als_text(vorschlag.get("gewicht")),
            "dauer": zahl_als_text(vorschlag.get("dauer")),
        },
    }


# Nur zum Testen:
#   python berater.py "Name der Bohne"          → zeigt nur den Kontext (kostet nichts)
#   python berater.py "Name der Bohne" --frage  → fragt wirklich Claude (ca. 1 Cent)
if __name__ == "__main__":
    import sys
    from datei import lade_bohnen
    from einstellungen import lade_setup
    from helfer import finde_bohne

    if len(sys.argv) not in [2, 3]:
        print('So benutzen: python berater.py "Name der Bohne" [--frage]')
        sys.exit()

    bohnen = lade_bohnen(1)   # Test: Nutzer 1
    bohne = finde_bohne(bohnen, sys.argv[1])
    if bohne is None:
        print(f"Keine Bohne namens „{sys.argv[1]}“ gefunden.")
        sys.exit()

    kontext = kontext_bauen(bohne, bohnen, lade_setup(1))
    print(kontext)
    print(f"\n({len(kontext)} Zeichen, grob {len(kontext) // 4} Tokens)")

    if len(sys.argv) == 3 and sys.argv[2] == "--frage":
        print("\n◎ Claude denkt nach …")
        vorschlag = vorschlag_holen(bohne, bohnen, lade_setup(1))
        for schluessel, wert in vorschlag.items():
            print(f"{schluessel}: {wert}")