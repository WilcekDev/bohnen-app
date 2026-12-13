##### ===== Neues Konto anlegen (nur du, z. B. in der PythonAnywhere-Bash) =====
# Start: python nutzer_anlegen.py
from getpass import getpass

from datenbank import tabellen_anlegen
from nutzer import nutzer_anlegen, nutzer_per_name


def name_abfragen():
    while True:
        name = input("Anmeldename (klein, ohne Leerzeichen, z. B. max): ").strip().lower()
        if not name or " " in name:
            print("Bitte einen Namen ohne Leerzeichen.")
        elif nutzer_per_name(name) is not None:
            print(f"„{name}“ gibt es schon. Bitte einen anderen Namen.")
        else:
            return name


def passwort_abfragen():
    while True:
        passwort = getpass("Start-Passwort (mind. 8 Zeichen, wird nicht angezeigt): ")
        if len(passwort) < 8:
            print("Bitte mindestens 8 Zeichen.")
        elif getpass("Nochmal zur Kontrolle: ") != passwort:
            print("Die beiden Eingaben sind verschieden.")
        else:
            return passwort


if __name__ == "__main__":
    tabellen_anlegen()
    name = name_abfragen()
    passwort = passwort_abfragen()
    neue_id = nutzer_anlegen(name, passwort)
    print(f"Fertig! Konto „{name}“ (id {neue_id}) angelegt.")
    print("Gib das Start-Passwort persönlich weiter, nicht per Mail.")