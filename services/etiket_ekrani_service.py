"""Etiket ekrani: butun is mantigi ve SQL burada."""
import base64
import binascii
import json
import os
import re
import sqlite3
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
            """CREATE TABLE IF NOT EXISTS etiket_ayarlari (
                tur TEXT PRIMARY KEY,
                ayar_json TEXT NOT NULL,
                kullanici TEXT NOT NULL,
                zaman TEXT NOT NULL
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


# ---- Etiket resmi (bitmap) ve ZPL ----

ETIKET_GENISLIK_MM = 58
ETIKET_YUKSEKLIK_MM = 40
NOKTA_MM = 8  # 203 dpi: 1 mm = ~8 nokta
GENISLIK_NOKTA = ETIKET_GENISLIK_MM * NOKTA_MM      # 464
YUKSEKLIK_NOKTA = ETIKET_YUKSEKLIK_MM * NOKTA_MM    # 320
SATIR_BAYT = GENISLIK_NOKTA // 8                    # 58
BITMAP_BAYT = SATIR_BAYT * YUKSEKLIK_NOKTA          # 18560
EN_COK_KOPYA = 200


def adet_dogrula(adet):
    if isinstance(adet, bool) or not isinstance(adet, int) or adet < 1:
        raise ValueError("Adet 1 veya daha büyük bir sayı olmalı")
    if adet > EN_COK_KOPYA:
        raise ValueError("Adet çok büyük (en fazla %d)" % EN_COK_KOPYA)
    return adet


def bitmap_zpl_uret(bitmap_b64, kopya):
    """Tarayicida cizilen 1-bit etiket resmini (koyu=1, MSB once) ZPL ^GFA komutuna cevirir."""
    kopya = adet_dogrula(kopya)
    try:
        ham = base64.b64decode(bitmap_b64, validate=True)
    except (binascii.Error, ValueError, TypeError):
        raise ValueError("Etiket resmi okunamadı")
    if len(ham) != BITMAP_BAYT:
        raise ValueError("Etiket resmi beklenen boyutta değil")
    return "\n".join([
        "^XA", "^PW%d" % GENISLIK_NOKTA, "^LL%d" % YUKSEKLIK_NOKTA, "^LH0,0",
        "^FO0,0^GFA,%d,%d,%d,%s^FS" % (BITMAP_BAYT, BITMAP_BAYT, SATIR_BAYT, ham.hex().upper()),
        "^PQ%d" % kopya, "^XZ",
    ])


# ---- Etiket gorunum ayarlari (paylasimli varsayilanlar) ----

TURLER = ("urun", "koli")
BOYUTLAR = ("kucuk", "normal", "buyuk", "ozel")
YAZI_TIPLERI = ("normal", "dar")
HIZALAMALAR = ("sola", "orta", "iki")
EN_AZ_PUNTO = 6
EN_COK_PUNTO = 40
VARSAYILAN_AYARLAR = {
    "urun": {"yaziTipi": "normal", "boyut": "normal", "punto": None, "kalin": True, "hizalama": "orta"},
    "koli": {"yaziTipi": "dar", "boyut": "normal", "punto": None, "kalin": False, "hizalama": "sola"},
}


def _tur_dogrula(tur):
    if tur not in TURLER:
        raise ValueError("Etiket türü 'urun' veya 'koli' olmalı")
    return tur


def ayar_dogrula(ayar):
    if not isinstance(ayar, dict):
        raise ValueError("Ayar bilgisi eksik")
    boyut = ayar.get("boyut", "normal")
    if boyut not in BOYUTLAR:
        raise ValueError("Geçersiz boyut seçimi")
    yazi_tipi = ayar.get("yaziTipi", "normal")
    if yazi_tipi not in YAZI_TIPLERI:
        raise ValueError("Geçersiz yazı tipi")
    hizalama = ayar.get("hizalama", "sola")
    if hizalama not in HIZALAMALAR:
        raise ValueError("Geçersiz hizalama")
    kalin = ayar.get("kalin", False)
    if not isinstance(kalin, bool):
        raise ValueError("Kalın ayarı açık veya kapalı olmalı")
    punto = ayar.get("punto")
    if punto is not None:
        if isinstance(punto, bool) or not isinstance(punto, (int, float)) or not EN_AZ_PUNTO <= punto <= EN_COK_PUNTO:
            raise ValueError("Punto %d ile %d arasında olmalı" % (EN_AZ_PUNTO, EN_COK_PUNTO))
    if boyut == "ozel" and punto is None:
        raise ValueError("Özel boyut için punto girin")
    return {"yaziTipi": yazi_tipi, "boyut": boyut, "punto": punto, "kalin": kalin, "hizalama": hizalama}


def ayar_getir(tur):
    _tur_dogrula(tur)
    with baglanti_al() as b:
        satir = b.execute("SELECT ayar_json FROM etiket_ayarlari WHERE tur = ?", (tur,)).fetchone()
    if satir is None:
        return dict(VARSAYILAN_AYARLAR[tur])
    return ayar_dogrula(json.loads(satir[0]))


def ayar_kaydet(tur, ayar, kullanici="test"):
    _tur_dogrula(tur)
    temiz = ayar_dogrula(ayar)
    with baglanti_al() as b:
        b.execute(
            "INSERT INTO etiket_ayarlari (tur, ayar_json, kullanici, zaman) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(tur) DO UPDATE SET ayar_json = excluded.ayar_json, "
            "kullanici = excluded.kullanici, zaman = excluded.zaman",
            (tur, json.dumps(temiz, ensure_ascii=False), kullanici, simdi()),
        )
    return temiz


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
