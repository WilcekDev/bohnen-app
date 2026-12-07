##### ===== HELFER =====


def nur_bewertete(bohnen):
    bewertete = []
    for bohne in bohnen:
        if "bewertung" in bohne:
            bewertete.append(bohne)
    return bewertete


def rangliste(bohnen):
    bewertete = nur_bewertete(bohnen)
    ergebnis = sorted(bewertete, key=bewertung_schnitt, reverse=True)
    return ergebnis


def finde_bohne(bohnen, name):
    for bohne in bohnen:
        if name.lower() == bohne["name"].lower():
            return bohne
    return None


def bewertung_schnitt(bohne):
    if "bewertung" in bohne:
        bewertung = bohne["bewertung"]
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
