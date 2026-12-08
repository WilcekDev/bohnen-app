from flask import Flask

app = Flask(__name__)


@app.route("/")
def startseite():
    return "<h1>☕ Bohnen-App</h1><p>Servus Johannes!</p>"

@app.route("/vorrat")
def vorrat():
    return "<h1>📦 Mein Vorrat</h1><p>Kommt bald!</p>"


if __name__ == "__main__":
    app.run(debug=True)