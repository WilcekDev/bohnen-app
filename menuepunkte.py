from helfer import finde_bohne, zahl_abfragen
from anzeige import zeige_bohne
from eingabe import bohne_eingeben, bewertung_eingeben



##### ===== MENÜPUNKTE =====


def bohne_suchen_menue(bohnen):
    eingabe = input("Welche Bohne? ").strip()
    gefunden = finde_bohne(bohnen, eingabe)
    if gefunden is None:
        print("Diese Bohne gibt es nicht")
    else:
        zeige_bohne(gefunden)
        

def bohne_loeschen_menue(bohnen):
    eingabe = input("Welche Bohne löschen? ").strip()
    gefunden = finde_bohne(bohnen, eingabe)
    if gefunden is None:
        print("Diese Bohne gibt es nicht")
    else:
        bohnen.remove(gefunden)
        print(f"{gefunden['name']} wurde gelöscht")
    

def bohne_hinzufuegen_menue(bohnen):
    neue_bohne = bohne_eingeben()
    bohnen.append(neue_bohne)
    print(f"{neue_bohne['name']} wurde hinzugefügt.")


def bohne_bearbeiten_menue(bohnen):
    eingabe = input("Welche Bohne bearbeiten? ").strip()
    gefunden = finde_bohne(bohnen, eingabe)
    if gefunden is None:
        print("Diese Bohne gibt es nicht")
    else:
        zeige_bohne(gefunden)
        print("Was willst du ändern?")
        print("1 = Dosis")
        print("2 = Gewicht")
        print("3 = Bewertung")
        auswahl = input("Deine Wahl: ")
        if auswahl == "1":
            gefunden["dosis"] = zahl_abfragen("Dosis in g", 1, 40)
        elif auswahl == "2":
            gefunden["gewicht"] = zahl_abfragen("Gewicht in g", 1, 100)
        elif auswahl == "3":
            gefunden["bewertung"] = bewertung_eingeben()
        else:
            print("Ungültige Eingabe")
            return
        print(f"{gefunden['name']} wurde aktualisiert.")