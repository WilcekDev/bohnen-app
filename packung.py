import base64
import io
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

import anthropic
from dotenv import load_dotenv
from PIL import Image, ImageOps

load_dotenv(Path(__file__).parent / ".env")

MODELL = "claude-sonnet-5-5"

ANWEISUNG = """Du bekommst ein Foto einer Kaffeebohnen-Packung.

1. Lies alles, was auf der Packung steht.
2. Recherchiere im Web die Infos, die auf der Packung FEHLEN:
   zuerst auf der Seite des Rösters, dann auf anderen seriösen Seiten,
   z. B. Online-Shops, die genau diese Bohne verkaufen.
   Widersprechen sich Seiten, gilt die Angabe des Rösters.
3. Erfinde NICHTS. Was du weder auf der Packung noch im Web sicher findest,
   bleibt leer ("" bzw. null bzw. leere Liste).

Antworte am Ende NUR mit einem JSON-Objekt, ohne Text davor oder danach,
genau in diesem Aufbau:

{
  "name": "Name der Bohne",
  "roester": "Name der Rösterei",
  "herkunft": "Land, z. B. Kenia",
  "anbaugebiet": "Region, z. B. Nyeri",
  "sorte": "Varietät, z. B. SL28, SL34",
  "typ": "Single Origin" oder "Blend" oder "",
  "roestgrad": "hell" oder "mittel" oder "mittel-dunkel" oder "dunkel" oder "",
  "aufbereitung": "z. B. gewaschen, natural, honey",
  "hoehe": "Anbauhöhe, z. B. 1.400–1.600 m",
  "anteile": {"arabica": 60, "robusta": 40},
  "cupping_notes": ["Johannisbeere", "Zitrus"],
  "roester_rezept": {"dosis": 18, "gewicht": 40, "dauer": 28, "temperatur": "93 °C"},
  "recherchiert": ["Namen der Bohnen-Felder, die NICHT von der Packung stammen"],
  "quellen": ["URLs der Webseiten, die du benutzt hast (höchstens 3)"]
}

Regeln:
- Schreib auf Deutsch (Länder und Geschmacksnoten).
- anteile: nur Werte über 0, zusammen 100, z. B. {"arabica": 100}. Unbekannt: {}.
- roester_rezept: nur Werte, die der Röster wirklich angibt (Espresso).
  Zahlen ohne Einheit (Gramm, Sekunden). Unbekanntes weglassen. Sonst {}.
"""


FELDNAMEN = {
    "name": "Name", "roester": "Röster", "herkunft": "Herkunft",
    "anbaugebiet": "Anbaugebiet", "sorte": "Sorte", "typ": "Typ",
    "anteile": "Anteile", "cupping_notes": "Cupping Notes",
    "roester_rezept": "Rezept vom Röster",
}


def bild_vorbereiten(bild_bytes):
    # Handyfotos sind oft riesig (über 5 MB) → verkleinern und als JPEG speichern.
    # Wirft einen Fehler, wenn die Datei kein Bild ist, das Pillow kennt.
    bild = Image.open(io.BytesIO(bild_bytes))
    bild = ImageOps.exif_transpose(bild)      # Handyfoto richtig herum drehen
    bild = bild.convert("RGB")
    bild.thumbnail((1568, 1568))              # längste Seite höchstens 1568 Pixel
    ausgabe = io.BytesIO()
    bild.save(ausgabe, format="JPEG", quality=85)
    return ausgabe.getvalue(), "image/jpeg"


def text(wert):
    # Alles, was kein Text ist (z. B. None), wird zu ""
    if isinstance(wert, str):
        return wert.strip()
    return ""


def liste(wert):
    # Nur echte Listen übernehmen, sonst leere Liste
    if isinstance(wert, list):
        return wert
    return []


def dict_oder_leer(wert):
    # Nur echte Dicts übernehmen, sonst leeres Dict
    if isinstance(wert, dict):
        return wert
    return {}


def zahl(wert):
    # Nur echte Zahlen übernehmen, alles andere wird None
    if isinstance(wert, (int, float)) and not isinstance(wert, bool):
        return wert
    return None


def ki_zu_bohne(daten):
    # Claudes Antwort → Bohne im selben Aufbau wie in bohnen.json.
    # Wir übernehmen nur, was den richtigen Typ hat: KI-Antworten nie blind vertrauen!
    anteile = {}
    for art in ["arabica", "robusta"]:
        wert = zahl(dict_oder_leer(daten.get("anteile")).get(art))
        if wert:
            anteile[art] = wert

    rezept = {}
    ki_rezept = dict_oder_leer(daten.get("roester_rezept"))
    for feld in ["dosis", "gewicht", "dauer"]:
        wert = zahl(ki_rezept.get(feld))
        if wert is not None:
            rezept[feld] = wert
    if text(ki_rezept.get("temperatur")):
        rezept["temperatur"] = text(ki_rezept.get("temperatur"))

    notes = []
    for note in liste(daten.get("cupping_notes")):
        if text(note):
            notes.append(text(note))

    typ = text(daten.get("typ"))
    if typ not in ["Single Origin", "Blend"]:
        typ = ""

    roestgrad = text(daten.get("roestgrad")).lower()
    if roestgrad not in ["hell", "mittel", "mittel-dunkel", "dunkel"]:
        roestgrad = ""

    return {
        "name": text(daten.get("name")),
        "roester": text(daten.get("roester")),
        "herkunft": text(daten.get("herkunft")),
        "anbaugebiet": text(daten.get("anbaugebiet")),
        "sorte": text(daten.get("sorte")),
        "typ": typ,
        "roestgrad": roestgrad,
        "aufbereitung": text(daten.get("aufbereitung")),
        "hoehe": text(daten.get("hoehe")),
        "anteile": anteile,
        "cupping_notes": notes,
        "muehle": "",
        "vorrat_g": None,
        "roester_rezept": rezept,
        "bezuege": [],
    }


def ki_hinweis(daten):
    # Für den Kasten im Formular: welche Felder recherchiert wurden + Quellen-Links
    felder = []
    for feld in liste(daten.get("recherchiert")):
        if isinstance(feld, str) and feld in FELDNAMEN:
            felder.append(FELDNAMEN[feld])

    quellen = []
    seiten = []
    for url in liste(daten.get("quellen"))[:3]:
        # Nur echte Web-Links zulassen (Sicherheit: keine "javascript:"-Links)
        if isinstance(url, str) and url.startswith(("https://", "http://")):
            seite = urlparse(url).netloc.removeprefix("www.")
            if seite not in seiten:           # jede Webseite nur einmal anzeigen
                seiten.append(seite)
                quellen.append({"url": url, "seite": seite})

    return {"felder": felder, "quellen": quellen}


def json_aus_text(antwort_text):
    # Schneidet das JSON-Objekt aus Claudes Antwort heraus
    start = antwort_text.find("{")
    ende = antwort_text.rfind("}")
    if start == -1 or ende == -1:
        raise ValueError("Claude hat kein JSON geschickt.")
    return json.loads(antwort_text[start:ende + 1])


def packung_lesen(bild_bytes, typ):
    # Foto → Claude (liest + recherchiert) → Dict mit den Bohnen-Infos
    client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
    bild_text = base64.standard_b64encode(bild_bytes).decode("utf-8")

    nachrichten = [{
        "role": "user",
        "content": [
            {"type": "image",
             "source": {"type": "base64", "media_type": typ, "data": bild_text}},
            {"type": "text", "text": ANWEISUNG},
        ],
    }]

    # Bei langen Recherchen macht die API manchmal Pause ("pause_turn").
    # Dann schicken wir die bisherige Antwort zurück, damit Claude weitermacht.
    for versuch in range(3):
        antwort = client.messages.create(
            model=MODELL,
            max_tokens=2000,
            messages=nachrichten,
            tools=[{"type": "web_search_20250305", "name": "web_search", "max_uses": 5}],
        )
        if antwort.stop_reason != "pause_turn":
            break
        nachrichten.append({"role": "assistant", "content": antwort.content})

    # Die Antwort besteht aus mehreren Blöcken (Text, Suchen, Ergebnisse).
    # Wir sammeln nur die Text-Blöcke ein.
    antwort_text = ""
    for block in antwort.content:
        if block.type == "text":
            antwort_text += block.text
    return json_aus_text(antwort_text)


# Nur zum Testen: python packung.py pfad/zum/foto.jpg
if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("So benutzen: python packung.py pfad/zum/foto.jpg")
        sys.exit()

    bild, typ = bild_vorbereiten(Path(sys.argv[1]).read_bytes())
    print("☕ Claude liest die Packung und recherchiert … (kann bis zu 1 Minute dauern)")
    daten = packung_lesen(bild, typ)
    print(json.dumps(daten, ensure_ascii=False, indent=4))
    print("\nAls Bohne:", ki_zu_bohne(daten))
    print("Hinweis:", ki_hinweis(daten))