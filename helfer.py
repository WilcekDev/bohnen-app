
##### ===== HELFER =====


def bester_bezug(bohne):
    bewertete = []
    for bezug in bohne["bezuege"]:
        if bewertung_schnitt(bezug) is not None:
            bewertete.append(bezug)
    if bewertete == []:
        return None
    sortiert = sorted(bewertete, key=bewertung_schnitt, reverse=True)
    return sortiert[0]


def bester_schnitt(bohne):
    bester = bester_bezug(bohne)
    if bester is None:
        return None
    return bewertung_schnitt(bester)


def rangliste(bohnen):
    bewertete = []
    unbewertete = []
    for bohne in bohnen:
        if bester_schnitt(bohne) is None:
            unbewertete.append(bohne)
        else:
            bewertete.append(bohne)
    sortiert = sorted(bewertete, key=bester_schnitt, reverse=True)
    return sortiert + unbewertete


def finde_bohne(bohnen, name):
    for bohne in bohnen:
        if name.lower() == bohne["name"].lower():
            return bohne
    return None


def bewertung_schnitt(bezug):
    if bezug.get("bewertung") is not None:
        bewertung = bezug["bewertung"]
        werte = bewertung.values()
        durchschnitt = sum(werte) / len(werte)
        return durchschnitt
    else:
        return None


def zahl_abfragen(frage, minimum, maximum):
    while True:
        try:
            zahl = float(input(f"{frage}: "))
            if zahl >= minimum and zahl <= maximum:
                return zahl
            else:
                print(f"Die Zahl muss zwischen {minimum} und {maximum} liegen.")
        except ValueError:
            print("Bitte eine Zahl eingeben!")


