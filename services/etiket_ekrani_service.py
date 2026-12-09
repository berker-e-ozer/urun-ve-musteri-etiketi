"""Etiket ekrani: butun is mantigi ve SQL burada."""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

KLASOR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def simdi():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def siparisleri_getir():
    """BAGLANTI NOKTASI: Alp gercek siparis kaynagina baglayacak.
    Gelistirmede sahte_veri.json doner."""
    with open(os.path.join(KLASOR, "sahte_veri.json"), encoding="utf-8") as f:
        return json.load(f)


@contextmanager
def baglanti_al():
    """Baglanti verir; bitince kaydeder (hata olursa geri alir) ve kapatir."""
    yol = os.environ.get("ETIKET_DB_YOLU", os.path.join(KLASOR, "etiket_ekrani.db"))
    baglanti = sqlite3.connect(yol, timeout=15)
    try:
        yield baglanti
        baglanti.commit()
    except Exception:
        baglanti.rollback()
        raise
    finally:
        baglanti.close()


def init_schema():
    with baglanti_al() as b:
        b.execute(
            """CREATE TABLE IF NOT EXISTS etiket_basim_gecmisi (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                anahtar TEXT NOT NULL,
                tur TEXT NOT NULL,
                icerik TEXT NOT NULL,
                adet INTEGER NOT NULL,
                kullanici TEXT NOT NULL,
                zaman TEXT NOT NULL
            )"""
        )


def basim_kaydet(anahtar, tur, icerik, adet, kullanici="test"):
    with baglanti_al() as b:
        b.execute(
            "INSERT INTO etiket_basim_gecmisi (anahtar, tur, icerik, adet, kullanici, zaman) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (anahtar, tur, icerik, adet, kullanici, simdi()),
        )
