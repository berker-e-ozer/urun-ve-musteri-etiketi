"""Etiket ekrani: butun is mantigi ve SQL burada."""
import json
import os
import re
import sqlite3
import textwrap
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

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
        b.execute(
            """CREATE TABLE IF NOT EXISTS baski_kuyrugu (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                anahtar TEXT NOT NULL,
                tur TEXT NOT NULL,
                zpl TEXT NOT NULL,
                adet INTEGER NOT NULL,
                durum TEXT NOT NULL,
                hata_mesaji TEXT NOT NULL DEFAULT '',
                kullanici TEXT NOT NULL,
                zaman TEXT NOT NULL,
                guncelleme TEXT NOT NULL
            )"""
        )
        b.execute(
            """CREATE TABLE IF NOT EXISTS kopru_durumu (
                id INTEGER PRIMARY KEY,
                son_gorulme TEXT NOT NULL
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


# ---- Etiket uretimi ve ZPL ----

ETIKET_GENISLIK_MM = 58
ETIKET_YUKSEKLIK_MM = 40
NOKTA_MM = 8  # 203 dpi: 1 mm = ~8 nokta
GENISLIK_NOKTA = ETIKET_GENISLIK_MM * NOKTA_MM
YUKSEKLIK_NOKTA = ETIKET_YUKSEKLIK_MM * NOKTA_MM
KENAR = 16
SATIR_ARASI = 6


def _temizle(metin):
    """ZPL'i bozan karakterleri (^ ~ ve kontrol karakterleri) atar."""
    metin = "".join(k for k in str(metin) if k not in "^~" and (k >= " " or k == "\t"))
    return re.sub(r"\s+", " ", metin).strip()


def _yerlestir(parcalar):
    """parcalar: [(metin, yukseklik, en_cok_karakter)] -> satir listesi.
    Uzun metni satirlara boler; etikete sigmayani '...' ile keser."""
    satirlar = []
    y = KENAR
    alt_sinir = YUKSEKLIK_NOKTA - KENAR
    for metin, yukseklik, kar in parcalar:
        metin = _temizle(metin)
        if not metin:
            continue
        for parca in textwrap.wrap(metin, width=kar, break_long_words=True) or [""]:
            if y + yukseklik > alt_sinir:
                if satirlar and not satirlar[-1]["metin"].endswith("..."):
                    onceki = satirlar[-1]["metin"]
                    satirlar[-1]["metin"] = onceki[: max(0, len(onceki) - 3)].rstrip() + "..."
                return satirlar
            satirlar.append({"metin": parca, "yukseklik": yukseklik, "y": y})
            y += yukseklik + SATIR_ARASI
    return satirlar


def _adet_dogrula(adet):
    if isinstance(adet, bool) or not isinstance(adet, int):
        if isinstance(adet, str) and adet.strip().isdigit():
            adet = int(adet.strip())
        else:
            raise ValueError("Adet 1 veya daha büyük bir sayı olmalı")
    if adet < 1:
        raise ValueError("Adet 1 veya daha büyük bir sayı olmalı")
    return adet


def urun_etiketleri_olustur(kalemler):
    """kalemler: [{ad, gramaj, adet}] -> adet kadar urun etiketi."""
    if not kalemler:
        raise ValueError("Etiket için en az bir ürün seçin")
    etiketler = []
    for kalem in kalemler:
        ad = _temizle(kalem.get("ad") or "")
        gramaj = _temizle(kalem.get("gramaj") or "")
        if not ad:
            raise ValueError("Ürün adı boş olamaz")
        adet = _adet_dogrula(kalem.get("adet"))
        satirlar = _yerlestir([(ad, 38, 22), (gramaj, 64, 14)])
        for _ in range(adet):
            etiketler.append({"tur": "urun", "satirlar": [dict(x) for x in satirlar]})
    return etiketler


def koli_etiketi_olustur(ad_soyad, adres, telefon):
    if not any(_temizle(x or "") for x in (ad_soyad, adres, telefon)):
        raise ValueError("Koli etiketi için en az bir bilgi girin")
    satirlar = _yerlestir([(ad_soyad or "", 34, 24), (adres or "", 28, 28), (telefon or "", 32, 20)])
    return {"tur": "koli", "satirlar": satirlar}


def zpl_uret(etiket):
    """Etiketi Zebra ZPL komutuna cevirir (UTF-8, ^CI28)."""
    parcalar = ["^XA", "^CI28", "^PW%d" % GENISLIK_NOKTA, "^LL%d" % YUKSEKLIK_NOKTA, "^LH0,0"]
    for s in etiket["satirlar"]:
        parcalar.append(
            "^FO%d,%d^A0N,%d,%d^FD%s^FS" % (KENAR, s["y"], s["yukseklik"], s["yukseklik"], _temizle(s["metin"]))
        )
    parcalar.append("^XZ")
    return "\n".join(parcalar)


# ---- Baski kuyrugu (dukkan bilgisayarindaki yazici koprusu icin) ----

KUYRUK_ZAMAN_ASIMI_SANIYE = 60


def _utc(saniye_once=0):
    return (datetime.now(timezone.utc) - timedelta(seconds=saniye_once)).isoformat(timespec="seconds")


def kuyruga_ekle(zpl, anahtar, tur, adet, kullanici="test"):
    simdi_ = simdi()
    with baglanti_al() as b:
        imle = b.execute(
            "INSERT INTO baski_kuyrugu (anahtar, tur, zpl, adet, durum, kullanici, zaman, guncelleme) "
            "VALUES (?, ?, ?, ?, 'bekliyor', ?, ?, ?)",
            (anahtar, tur, zpl, adet, kullanici, simdi_, simdi_),
        )
        return imle.lastrowid


def siradaki_isi_al():
    """Siradaki isi tek adimda 'bekliyor' -> 'basiliyor' yapip verir; 3 isci ayni isi almaz.
    60 sn'den uzun suredir 'basiliyor' kalan is (kopru coktu) tekrar siraya doner."""
    with baglanti_al() as b:
        b.execute(
            "UPDATE baski_kuyrugu SET durum = 'bekliyor' WHERE durum = 'basiliyor' AND guncelleme < ?",
            (_utc(KUYRUK_ZAMAN_ASIMI_SANIYE),),
        )
        satir = b.execute(
            "UPDATE baski_kuyrugu SET durum = 'basiliyor', guncelleme = ? "
            "WHERE id = (SELECT id FROM baski_kuyrugu WHERE durum = 'bekliyor' ORDER BY id LIMIT 1) "
            "RETURNING id, zpl, anahtar, tur, adet",
            (_utc(),),
        ).fetchone()
    if satir is None:
        return None
    return {"id": satir[0], "zpl": satir[1], "anahtar": satir[2], "tur": satir[3], "adet": satir[4]}


def is_sonucu_yaz(is_id, ok, hata=""):
    with baglanti_al() as b:
        b.execute(
            "UPDATE baski_kuyrugu SET durum = ?, hata_mesaji = ?, guncelleme = ? WHERE id = ?",
            ("basildi" if ok else "hata", "" if ok else str(hata or "Bilinmeyen yazıcı hatası"), _utc(), is_id),
        )


def is_durumu(is_id):
    with baglanti_al() as b:
        satir = b.execute("SELECT durum, hata_mesaji FROM baski_kuyrugu WHERE id = ?", (is_id,)).fetchone()
    if satir is None:
        return None
    return {"durum": satir[0], "hata_mesaji": satir[1]}


def kopru_goruldu():
    with baglanti_al() as b:
        b.execute(
            "INSERT INTO kopru_durumu (id, son_gorulme) VALUES (1, ?) "
            "ON CONFLICT(id) DO UPDATE SET son_gorulme = excluded.son_gorulme",
            (_utc(),),
        )


def kopru_bagli_mi(saniye=15):
    with baglanti_al() as b:
        satir = b.execute("SELECT son_gorulme FROM kopru_durumu WHERE id = 1").fetchone()
    return bool(satir) and satir[0] >= _utc(saniye)


def etiket_bas(zpl, anahtar, tur, adet=1, kullanici="test"):
    """Etiketi baski kuyruguna yazar; dukkandaki kopru programi alip yaziciya basar."""
    return {"ok": True, "is_id": kuyruga_ekle(zpl, anahtar, tur, adet, kullanici)}
