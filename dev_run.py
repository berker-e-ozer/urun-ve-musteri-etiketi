"""Yerel gelistirme sunucusu. Ana sistemde kullanilmaz (orada bp kayit edilir)."""
from flask import Flask

from routes_etiket_ekrani import bp
from services import etiket_ekrani_service as servis


def uygulama_olustur():
    uygulama = Flask(__name__)
    servis.init_schema()
    uygulama.register_blueprint(bp)
    return uygulama


if __name__ == "__main__":
    uygulama_olustur().run(host="0.0.0.0", port=5000, debug=True)
