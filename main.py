from datei import lade_bohnen, speichere_bohnen
from anzeige import zeige_uebersicht, zeige_menue, zeige_rangliste 
from menuepunkte import bohne_suchen_menue, bohne_loeschen_menue, bohne_hinzufuegen_menue, bohne_bearbeiten_menue




    
    
##### ===== HAUPTPROGRAMM =====


bohnen = lade_bohnen()
wahl = ""


while wahl != "0":
    zeige_menue()
    wahl = input("Wähle eine Zahl zwischen 0-6: ")
    if wahl == "1":
        zeige_uebersicht(bohnen)
        
    elif wahl == "2":
        bohne_suchen_menue(bohnen)
        
    elif wahl == "3":
        bohne_hinzufuegen_menue(bohnen)
        
    elif wahl == "4":
        bohne_loeschen_menue(bohnen)
        
    elif wahl == "5":
        bohne_bearbeiten_menue(bohnen)
        
    elif wahl == "6":
        zeige_rangliste(bohnen)
        
    
    
    elif wahl == "0":
        speichere_bohnen(bohnen)
        print("Tschüss")
        
    else:
        print("Ungültige Eingabe")
        