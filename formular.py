from helfer import finde_bohne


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


def bohne_aus_formular(formular, bohnen):
    fehler = []

    name = formular.get("name", "").strip()
    if name == "":
        fehler.append("Name: Bitte einen Namen eingeben.")
    elif finde_bohne(bohnen, name) is not None:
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

    bohne = {
        "name": name,
        "roester": formular.get("roester", "").strip(),
        "herkunft": formular.get("herkunft", "").strip(),
        "anbaugebiet": formular.get("anbaugebiet", "").strip(),
        "sorte": formular.get("sorte", "").strip(),
        "typ": formular.get("typ", ""),
        "anteile": anteile,
        "cupping_notes": liste_aus_text(formular.get("cupping_notes", "")),
        "muehle": formular.get("muehle", "").strip(),
        "vorrat_g": vorrat,
        "roester_rezept": rezept,
        "bezuege": [],
    }
    return bohne, fehler