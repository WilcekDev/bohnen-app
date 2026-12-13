from helfer import finde_bohne
from zeit import heute


##### ===== FORMULAR: Eingaben aus dem Web prüfen =====


def zahl_lesen(text, feld, minimum, maximum, fehler):
    # Leeres Feld ist erlaubt → None. Sonst Zahl prüfen wie bei zahl_abfragen.
    text = text.strip().replace(",", ".")
    if text == "":
        return None
    try:
        zahl = float(text)
    except ValueError:
        fehler.append(f"{feld}: Bitte eine Zahl eingeben.")
        return None
    if zahl < minimum or zahl > maximum:
        fehler.append(f"{feld}: Die Zahl muss zwischen {minimum} und {maximum} liegen.")
        return None
    return zahl


def liste_aus_text(text):
    # "Johannisbeere, Zitrus" → ["Johannisbeere", "Zitrus"]
    ergebnis = []
    for teil in text.split(","):
        teil = teil.strip()
        if teil != "":
            ergebnis.append(teil)
    return ergebnis


# Feste Auswahl, damit Code und KI immer dieselben Wörter bekommen
ROESTGRADE = ["hell", "mittel", "mittel-dunkel", "dunkel"]


def bohne_aus_formular(formular, bohnen, alter_name=None):
    # alter_name: beim Bearbeiten der bisherige Name, beim Neu-Anlegen None
    fehler = []

    name = formular.get("name", "").strip()
    gefunden = finde_bohne(bohnen, name)
    if name == "":
        fehler.append("Name: Bitte einen Namen eingeben.")
    elif gefunden is not None and gefunden["name"] != alter_name:
        fehler.append(f"Name: „{name}“ gibt es schon.")

    anteile = {}
    arabica = zahl_lesen(formular.get("arabica", ""), "Arabica", 0, 100, fehler)
    robusta = zahl_lesen(formular.get("robusta", ""), "Robusta", 0, 100, fehler)
    if arabica:
        anteile["arabica"] = arabica
    if robusta:
        anteile["robusta"] = robusta
    if anteile != {} and sum(anteile.values()) != 100:
        fehler.append("Anteile: Arabica und Robusta müssen zusammen 100 % ergeben.")

    rezept = {}
    dosis = zahl_lesen(formular.get("rezept_dosis", ""), "Rezept Dosis", 1, 40, fehler)
    gewicht = zahl_lesen(formular.get("rezept_gewicht", ""), "Rezept Gewicht", 1, 150, fehler)
    dauer = zahl_lesen(formular.get("rezept_dauer", ""), "Rezept Dauer", 1, 120, fehler)
    temperatur = formular.get("rezept_temperatur", "").strip()
    if dosis is not None:
        rezept["dosis"] = dosis
    if gewicht is not None:
        rezept["gewicht"] = gewicht
    if dauer is not None:
        rezept["dauer"] = dauer
    if temperatur != "":
        rezept["temperatur"] = temperatur

    vorrat = zahl_lesen(formular.get("vorrat_g", ""), "Vorrat", 0, 5000, fehler)

    roestgrad = formular.get("roestgrad", "")
    if roestgrad != "" and roestgrad not in ROESTGRADE:
        fehler.append("Röstgrad: Bitte einen Wert aus der Liste wählen.")
        roestgrad = ""

    bohne = {
        "name": name,
        "roester": formular.get("roester", "").strip(),
        "herkunft": formular.get("herkunft", "").strip(),
        "anbaugebiet": formular.get("anbaugebiet", "").strip(),
        "sorte": formular.get("sorte", "").strip(),
        "typ": formular.get("typ", ""),
        "roestgrad": roestgrad,
        "aufbereitung": formular.get("aufbereitung", "").strip(),
        "hoehe": formular.get("hoehe", "").strip(),
        "anteile": anteile,
        "cupping_notes": liste_aus_text(formular.get("cupping_notes", "")),
        "muehle": formular.get("muehle", "").strip(),
        "vorrat_g": vorrat,
        "roester_rezept": rezept,
        "bezuege": [],
    }
    return bohne, fehler


def zahl_als_text(zahl):
    # 18.0 → "18", 17.5 → "17.5", None → ""
    if zahl is None:
        return ""
    return f"{zahl:g}"


def bohne_zu_formular(bohne):
    # Umgekehrte Richtung: Bohne → Texte fürs vorausgefüllte Formular
    anteile = bohne.get("anteile", {})
    rezept = bohne.get("roester_rezept", {})
    return {
        "name": bohne["name"],
        "roester": bohne.get("roester", ""),
        "herkunft": bohne.get("herkunft", ""),
        "anbaugebiet": bohne.get("anbaugebiet", ""),
        "sorte": bohne.get("sorte", ""),
        "typ": bohne.get("typ", ""),
        "roestgrad": bohne.get("roestgrad", ""),
        "aufbereitung": bohne.get("aufbereitung", ""),
        "hoehe": bohne.get("hoehe", ""),
        "arabica": zahl_als_text(anteile.get("arabica")),
        "robusta": zahl_als_text(anteile.get("robusta")),
        "cupping_notes": ", ".join(bohne.get("cupping_notes", [])),
        "muehle": bohne.get("muehle", ""),
        "vorrat_g": zahl_als_text(bohne.get("vorrat_g")),
        "rezept_dosis": zahl_als_text(rezept.get("dosis")),
        "rezept_gewicht": zahl_als_text(rezept.get("gewicht")),
        "rezept_dauer": zahl_als_text(rezept.get("dauer")),
        "rezept_temperatur": rezept.get("temperatur", ""),
    }


KATEGORIEN = ["duft", "saeure", "suesse", "koerper", "abgang"]


def bezug_aus_formular(formular):
    fehler = []

    dosis = zahl_lesen(formular.get("dosis", ""), "Dosis", 1, 40, fehler)
    gewicht = zahl_lesen(formular.get("gewicht", ""), "Gewicht", 1, 150, fehler)
    if dosis is None and formular.get("dosis", "").strip() == "":
        fehler.append("Dosis: Bitte eingeben.")
    if gewicht is None and formular.get("gewicht", "").strip() == "":
        fehler.append("Gewicht: Bitte eingeben.")

    mahlgrad = zahl_lesen(formular.get("mahlgrad", ""), "Mahlgrad", 0, 200, fehler)
    dauer = zahl_lesen(formular.get("dauer", ""), "Dauer", 1, 120, fehler)

    # Bewertung: entweder alle 5 Kategorien oder gar keine
    bewertung = {}
    for kategorie in KATEGORIEN:
        wert = zahl_lesen(formular.get(kategorie, ""), kategorie.capitalize(), 1, 10, fehler)
        if wert is not None:
            bewertung[kategorie] = wert
    if bewertung == {}:
        bewertung = None
    elif len(bewertung) != len(KATEGORIEN):
        fehler.append("Bewertung: Bitte alle fünf Kategorien ausfüllen oder alle leer lassen.")

    bezug = {
        "datum": heute(),
        "dosis": dosis,
        "mahlgrad": mahlgrad,
        "dauer": dauer,
        "gewicht": gewicht,
        "temperatur": formular.get("temperatur", "").strip(),
        "bewertung": bewertung,
        "geschmack": liste_aus_text(formular.get("geschmack", "")),
        "notiz": formular.get("notiz", "").strip(),
    }
    return bezug, fehler


def bezug_zu_formular(bezug, bohnenname):
    # Umgekehrte Richtung: Bezug → Texte fürs vorausgefüllte Formular
    werte = {
        "bohne": bohnenname,
        "dosis": zahl_als_text(bezug.get("dosis")),
        "mahlgrad": zahl_als_text(bezug.get("mahlgrad")),
        "dauer": zahl_als_text(bezug.get("dauer")),
        "gewicht": zahl_als_text(bezug.get("gewicht")),
        "temperatur": bezug.get("temperatur", ""),
        "geschmack": ", ".join(bezug.get("geschmack", [])),
        "notiz": bezug.get("notiz", ""),
    }
    bewertung = bezug.get("bewertung") or {}
    for kategorie in KATEGORIEN:
        werte[kategorie] = zahl_als_text(bewertung.get(kategorie))
    return werte