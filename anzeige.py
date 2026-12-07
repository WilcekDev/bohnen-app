from helfer import bewertung_schnitt, rangliste


##### ===== ANZEIGE =====


def zeige_uebersicht(bohnen):
    if bohnen == []:
        print("Noch keine Bohnen gespeichert")
    else:
        for bohne in bohnen:
            schnitt = bewertung_schnitt(bohne)
            if schnitt is None:
                bewertung_text = "Keine Bewertung"
            else:
                bewertung_text = f"{schnitt:.1f}/10"
            
            if "dauer" in bohne:
                dauer_text = f" in {bohne['dauer']} s"
            else:
                dauer_text = ""

            
            if "mahlgrad" in bohne and "muehle" in bohne:
                mahlgrad_text = f" | Mahlgrad {bohne['mahlgrad']} ({bohne['muehle']})"
            else:
                mahlgrad_text = ""

            
            print(f"{bohne['name']}: {bohne['dosis']} g → {bohne['gewicht']} g{dauer_text} (1 : {bohne['gewicht'] / bohne['dosis']:.1f}){mahlgrad_text} | {bewertung_text}")


def zeige_bohne(bohne):
    for schluessel, wert in bohne.items():
        if schluessel in ["dosis", "gewicht"]:
            print(f"{schluessel}: {wert}g")
        
            
        elif schluessel == "dauer":
            print(f"{schluessel}: {wert} Sekunden")
            
        elif schluessel == "cupping_notes":
            print(f"{schluessel}: {', '.join(wert)}")
            
        elif schluessel == "bewertung":
            print("bewertung:")
            for kategorie, punkte in wert.items():
                print(f"  {kategorie}: {punkte}/10")
            print(f"  Schnitt: {bewertung_schnitt(bohne):.1f}/10")
            
        else:
            print(f"{schluessel}: {wert}")
            
            
def zeige_menue():
    
    print("=== Bohnen-Rezepte ===")
    print("1 = Alle Bohnen anzeigen")
    print("2 = Bohne suchen")
    print("3 = Bohne hinzufügen")
    print("4 = Bohne löschen")
    print("5 = Bohne bearbeiten")
    print("6 = Rangliste anzeigen")
    print("0 = Beenden")
    
    
def zeige_rangliste(bohnen):
    liste = rangliste(bohnen)
    if liste == []:
        print("Noch keine bewerteten Bohnen.")
        return
    print("🏆 Rangliste")
    platz = 0
    for bohne in liste:
        platz += 1
        print(f"{platz}. {bohne['name']} - {bewertung_schnitt(bohne)} Punkte ")
    
