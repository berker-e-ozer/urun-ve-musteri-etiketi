"""Yazici koprusu: dukkandaki Windows bilgisayarda calisir, siteden baski islerini
alip USB'deki Zebra ZD220'ye ham ZPL olarak basar. Siteye girmez, ayri calisir.

Calistirma:  python -m yazici_koprusu.kopru
Ayar: yazici_koprusu/config.json (config.ornek.json'dan kopyala)."""
import json
import os
import sys
import time

import httpx

KLASOR = os.path.dirname(os.path.abspath(__file__))
VARSAYILAN_YAZICI = "ZDesigner ZD220-203dpi ZPL"


def ayar_oku_dict(ham):
    ayar = dict(ham or {})
    eksik = [a for a in ("sunucu_adresi", "anahtar") if not str(ayar.get(a) or "").strip()]
    if eksik:
        raise ValueError("config.json içinde şu ayarlar eksik: " + ", ".join(eksik))
    ayar["sunucu_adresi"] = ayar["sunucu_adresi"].rstrip("/")
    ayar.setdefault("yazici_adi", VARSAYILAN_YAZICI)
    ayar.setdefault("yoklama_saniye", 2)
    return ayar


def ayar_oku(yol=None):
    yol = yol or os.path.join(KLASOR, "config.json")
    try:
        with open(yol, encoding="utf-8") as f:
            return ayar_oku_dict(json.load(f))
    except FileNotFoundError:
        raise ValueError("Ayar dosyası bulunamadı: %s (config.ornek.json'u kopyalayıp doldurun)" % yol)


def yazdir_ham(yazici_adi, veri):
    """Windows'ta yaziciya ham (RAW) veri gonderir; ek kutuphane gerekmez (ctypes)."""
    if sys.platform != "win32":
        raise OSError("Yazıcı köprüsü yalnızca Windows'ta basabilir")
    import ctypes
    from ctypes import wintypes

    winspool = ctypes.WinDLL("winspool.drv", use_last_error=True)

    class DOC_INFO_1(ctypes.Structure):
        _fields_ = [("pDocName", wintypes.LPWSTR), ("pOutputFile", wintypes.LPWSTR),
                    ("pDatatype", wintypes.LPWSTR)]

    winspool.OpenPrinterW.argtypes = [wintypes.LPWSTR, ctypes.POINTER(wintypes.HANDLE), ctypes.c_void_p]
    winspool.OpenPrinterW.restype = wintypes.BOOL
    winspool.StartDocPrinterW.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p]
    winspool.StartDocPrinterW.restype = wintypes.DWORD
    winspool.StartPagePrinter.argtypes = [wintypes.HANDLE]
    winspool.StartPagePrinter.restype = wintypes.BOOL
    winspool.WritePrinter.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    winspool.WritePrinter.restype = wintypes.BOOL
    winspool.EndPagePrinter.argtypes = [wintypes.HANDLE]
    winspool.EndDocPrinter.argtypes = [wintypes.HANDLE]
    winspool.ClosePrinter.argtypes = [wintypes.HANDLE]

    tutamac = wintypes.HANDLE()
    if not winspool.OpenPrinterW(yazici_adi, ctypes.byref(tutamac), None):
        raise OSError("Yazıcı bulunamadı: " + yazici_adi)
    try:
        belge = DOC_INFO_1("Etiket", None, "RAW")
        if not winspool.StartDocPrinterW(tutamac, 1, ctypes.byref(belge)):
            raise OSError("Yazıcı baskıyı başlatamadı: " + yazici_adi)
        try:
            winspool.StartPagePrinter(tutamac)
            yazilan = wintypes.DWORD(0)
            if not winspool.WritePrinter(tutamac, veri, len(veri), ctypes.byref(yazilan)) or yazilan.value != len(veri):
                raise OSError("Yazıcıya veri gönderilemedi (kapalı veya kağıt yok olabilir)")
            winspool.EndPagePrinter(tutamac)
        finally:
            winspool.EndDocPrinter(tutamac)
    finally:
        winspool.ClosePrinter(tutamac)


def _gunluk(mesaj):
    print(time.strftime("%H:%M:%S"), mesaj, flush=True)


def bir_tur(istemci, ayar, yazdir=yazdir_ham):
    """Siteden bir is ister; varsa basar ve sonucu bildirir. Is isledi ise True."""
    basliklar = {"X-Kopru-Anahtari": ayar["anahtar"]}
    try:
        yanit = istemci.post("/api/etiket-ekrani/kopru/siradaki", headers=basliklar)
        if yanit.status_code != 200:
            _gunluk("Siteye ulaşıldı ama cevap olumsuz (%s): %s" % (yanit.status_code, yanit.text[:200]))
            return False
        is_ = yanit.json().get("is")
    except (httpx.HTTPError, ValueError) as h:
        _gunluk("Siteye bağlanılamadı: %s" % h)
        return False
    if not is_:
        return False
    try:
        yazdir(ayar["yazici_adi"], is_["zpl"].encode("utf-8"))
        govde = {"is_id": is_["id"], "ok": True, "hata": ""}
        _gunluk("Basıldı: iş %s" % is_["id"])
    except Exception as h:  # yazici hatasi programi durdurmaz
        govde = {"is_id": is_["id"], "ok": False, "hata": str(h)}
        _gunluk("Yazıcı hatası (iş %s): %s" % (is_["id"], h))
    try:
        istemci.post("/api/etiket-ekrani/kopru/sonuc", headers=basliklar, json=govde)
    except httpx.HTTPError as h:
        _gunluk("Sonuç siteye bildirilemedi: %s" % h)
    return True


def calistir(ayar):
    istemci = httpx.Client(base_url=ayar["sunucu_adresi"], timeout=10)
    _gunluk("Köprü çalışıyor. Yazıcı: %s" % ayar["yazici_adi"])
    while True:
        try:
            if not bir_tur(istemci, ayar):
                time.sleep(ayar["yoklama_saniye"])
        except Exception as h:
            _gunluk("Beklenmeyen hata: %s" % h)
            time.sleep(5)


if __name__ == "__main__":
    try:
        calistir(ayar_oku())
    except ValueError as h:
        print("HATA:", h)
        sys.exit(1)
