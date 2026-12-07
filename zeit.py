import time
from datetime import date

def stoppuhr():
    input("Enter drücken, wenn der Bezug startet....")
    start = time.time()
    input("Enter drücken, wenn der Bezug fertig ist....")
    ende = time.time()
    dauer = ende - start
    return round(dauer, 1)


def heute():
    datum = date.today()
    return datum.strftime("%d.%m.%Y")
