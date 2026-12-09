
from flask import Flask, render_template
from datei import lade_bohnen
from helfer import rangliste, bester_schnitt


app = Flask(__name__)


@app.route("/")
def startseite():
    eintraege = []
    for bohne in rangliste(lade_bohnen()):
        eintraege.append({"name": bohne["name"], "schnitt": bester_schnitt(bohne)})
    return render_template("start.html", eintraege=eintraege)


@app.route("/vorrat")
def vorrat():
    return "<h1>📦 Mein Vorrat</h1><p>Kommt bald!</p>"


if __name__ == "__main__":
    app.run(debug=True)