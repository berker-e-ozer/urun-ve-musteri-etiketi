"""Etiket ekrani: butun is mantigi ve SQL burada."""
import json
import os
import re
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


# ---- WhatsApp'tan gelen duzensiz alici metnini ayristirma ----

_AYRAC = r"[ \t.\-]*"
_TELEFON_DESENI = re.compile(
    r"(?<!\d)(?:\+?\s*90[ \t.\-]*|0[ \t.\-]*)?(5\d{2})" + _AYRAC + r"(\d{3})" + _AYRAC
    + r"(\d{2})" + _AYRAC + r"(\d{2})(?!\d)"
)
_ETIKETLER = {
    "ad": ("ad soyad", "adi soyadi", "isim", "isim soyisim", "ad", "alici", "alici adi", "musteri"),
    "adres": ("adres", "acik adres", "teslimat adresi"),
    "telefon": ("telefon", "tel", "tel no", "gsm", "cep", "cep telefonu", "telefon no", "numara"),
}
_ETIKET_SATIRI = re.compile(r"^\s*([^:\n]{1,25}?)\s*:\s*(.*)$")


def _sade(metin):
    """Etiket karsilastirmasi icin: kucuk harf, Turkce harfler sade."""
    metin = metin.replace("İ", "i").replace("I", "i").replace("ı", "i").lower()
    cevir = str.maketrans("çğöşü", "cgosu")
    return metin.translate(cevir).strip()


def _etiket_rolu(etiket):
    sade = _sade(etiket)
    for rol, adaylar in _ETIKETLER.items():
        if sade in adaylar:
            return rol
    return None


def alici_metnini_ayristir(metin):
    """Duzensiz metinden {"ad_soyad", "adres", "telefon"} cikarir.
    Bulunamayan alan bos kalir; hata vermez."""
    metin = metin or ""
    telefon = ""
    eslesme = _TELEFON_DESENI.search(metin)
    if eslesme:
        telefon = "0%s %s %s %s" % eslesme.groups()
        metin = metin[: eslesme.start()] + " " + metin[eslesme.end():]

    ad = ""
    adres_parcalari = []
    for ham in metin.splitlines():
        satir = ham.strip()
        if not satir:
            continue
        rol = None
        e = _ETIKET_SATIRI.match(satir)
        if e and _etiket_rolu(e.group(1)):
            rol = _etiket_rolu(e.group(1))
            satir = e.group(2).strip()
        satir = re.sub(r"\s+", " ", satir)
        if not satir:
            continue
        if rol == "telefon":
            continue
        if rol == "ad" and not ad:
            ad = satir
        elif rol == "adres":
            adres_parcalari.append(satir)
        elif rol is None and not ad and not re.search(r"\d", satir):
            ad = satir
        else:
            adres_parcalari.append(satir)
    return {"ad_soyad": ad, "adres": " ".join(adres_parcalari), "telefon": telefon}
