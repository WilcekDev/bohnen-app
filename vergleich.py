##### ===== VERGLEICH: Röster-Rezept (Soll) gegen deinen Bezug (Ist) =====


def zahl_text(zahl, einheit=""):
    # 17.5 → "17,5 g", None → "–"
    if zahl is None:
        return "–"
    text = f"{round(zahl, 1):g}".replace(".", ",")
    if einheit:
        text += " " + einheit
    return text


def ratio(dosis, gewicht):
    # 18 g → 40 g ergibt 2.22 (also 1 : 2,2)
    if not dosis or gewicht is None:
        return None
    return gewicht / dosis


def ratio_text(wert):
    if wert is None:
        return "–"
    return "1 : " + f"{wert:.1f}".replace(".", ",")   # immer eine Kommastelle, z. B. 1 : 2,0


def rezept_text(rezept):
    # Kurzfassung fürs Ziel beim neuen Bezug, z. B. "18 g → 40 g (1 : 2,2) in 28 s, 93 °C"
    if not rezept:
        return ""
    teile = []
    if rezept.get("dosis") is not None and rezept.get("gewicht") is not None:
        teile.append(f"{zahl_text(rezept['dosis'], 'g')} → {zahl_text(rezept['gewicht'], 'g')} "
                     f"({ratio_text(ratio(rezept['dosis'], rezept['gewicht']))})")
    elif rezept.get("dosis") is not None:
        teile.append(zahl_text(rezept["dosis"], "g"))
    if rezept.get("dauer") is not None:
        teile.append(f"in {zahl_text(rezept['dauer'], 's')}")
    text = " ".join(teile)
    if rezept.get("temperatur"):
        text += (", " if text else "") + rezept["temperatur"]
    return text


def noten_vergleich(roester_noten, eigene_noten):
    # Groß/Kleinschreibung egal, wie bei finde_bohne
    eigene_klein = []
    for note in eigene_noten:
        eigene_klein.append(note.lower())
    roester_klein = []
    for note in roester_noten:
        roester_klein.append(note.lower())

    getroffen = []
    verpasst = []
    for note in roester_noten:
        if note.lower() in eigene_klein:
            getroffen.append(note)
        else:
            verpasst.append(note)
    zusaetzlich = []
    for note in eigene_noten:
        if note.lower() not in roester_klein:
            zusaetzlich.append(note)
    return {"getroffen": getroffen, "verpasst": verpasst, "zusaetzlich": zusaetzlich}


def vergleich(bohne, bezug):
    # Gibt None zurück, wenn es nichts zu vergleichen gibt
    rezept = bohne.get("roester_rezept") or {}
    roester_noten = bohne.get("cupping_notes") or []
    if not rezept and not roester_noten:
        return None

    zeilen = []
    for name, schluessel, einheit in [("Dosis", "dosis", "g"), ("Gewicht", "gewicht", "g"), ("Zeit", "dauer", "s")]:
        soll = rezept.get(schluessel)
        ist = bezug.get(schluessel)
        zeilen.append({"name": name, "soll": zahl_text(soll, einheit), "ist": zahl_text(ist, einheit)})

    soll_ratio = ratio(rezept.get("dosis"), rezept.get("gewicht"))
    ist_ratio = ratio(bezug.get("dosis"), bezug.get("gewicht"))
    zeilen.insert(2, {"name": "Ratio", "soll": ratio_text(soll_ratio), "ist": ratio_text(ist_ratio)})

    zeilen.append({"name": "Temperatur", "soll": rezept.get("temperatur") or "–",
                   "ist": bezug.get("temperatur") or "–"})

    return {"zeilen": zeilen, "noten": noten_vergleich(roester_noten, bezug.get("geschmack") or [])}