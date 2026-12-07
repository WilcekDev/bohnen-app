from helfer import zahl_abfragen
from zeit import stoppuhr, heute


##### ===== EINGABE =====


def bohne_eingeben():
    name = input("Name: ").strip()
    dosis = zahl_abfragen("Dosis in g", 1, 40)
    muehle = input("Mühle: ").strip()
    mahlgrad = zahl_abfragen(f"Mahlgrad({muehle})", 1, 80)
    dauer = stoppuhr()
    gewicht = zahl_abfragen("Gewicht in g", 1, 100)
    bewertung = bewertung_eingeben()
    datum = heute()
    bohne_neu = {"name": name, "dosis": dosis, "muehle": muehle, "mahlgrad": mahlgrad, "dauer": dauer, "gewicht": gewicht, "bewertung": bewertung, "datum": datum}
    return bohne_neu


def bewertung_eingeben():
    kategorien = ["duft", "saeure", "suesse", "koerper", "abgang"]
    bewertung = {}
    for kategorie in kategorien:
        punkte = zahl_abfragen(kategorie, 1, 10)
        bewertung[kategorie] = punkte
    
    return bewertung

