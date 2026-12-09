"""Etiket ekrani: yalniz istek al / cevap don. Is mantigi services/ icinde."""
import hmac
import os

from flask import Blueprint, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from services import etiket_ekrani_service as servis

bp = Blueprint("etiket_ekrani", __name__)


def _hata(mesaj, kod):
    return jsonify({"error": mesaj}), kod


def _govde():
    veri = request.get_json(silent=True)
    if not isinstance(veri, dict):
        raise ValueError("İstek JSON biçiminde olmalı")
    return veri


@bp.errorhandler(ValueError)
def _deger_hatasi(h):
    return _hata(str(h), 400)


@bp.errorhandler(Exception)
def _beklenmeyen(h):
    if isinstance(h, HTTPException):
        return _hata("İstek işlenemedi", h.code or 400)
    return _hata("Beklenmeyen bir hata oluştu", 500)


@bp.get("/etiket-ekrani")
def sayfa():
    return render_template("etiket_ekrani.html")


@bp.get("/api/etiket-ekrani/siparisler")
def siparisler():
    return jsonify(servis.siparisleri_getir())


@bp.post("/api/etiket-ekrani/ayristir")
def ayristir():
    veri = _govde()
    return jsonify(servis.alici_metnini_ayristir(veri.get("metin") or ""))


@bp.post("/api/etiket-ekrani/bas")
def bas():
    veri = _govde()
    anahtar = str(veri.get("anahtar") or "").strip()
    if not anahtar:
        raise ValueError("Sipariş anahtarı eksik")
    tur = veri.get("tur")
    if tur not in ("urun", "koli"):
        raise ValueError("Etiket türü 'urun' veya 'koli' olmalı")
    etiketler = veri.get("etiketler")
    if not isinstance(etiketler, list) or not etiketler:
        raise ValueError("Basılacak etiket yok")
    # Once hepsini dogrula, sonra yaz: hata varsa kuyruga hicbir sey girmez.
    hazir = []
    for e in etiketler:
        if not isinstance(e, dict):
            raise ValueError("Etiket bilgisi hatalı")
        kopya = servis.adet_dogrula(e.get("kopya"))
        hazir.append((str(e.get("ozet") or "").strip(), servis.bitmap_zpl_uret(e.get("bitmap"), kopya), kopya))
    is_idleri = []
    for ozet, zpl, kopya in hazir:
        is_idleri.append(servis.etiket_bas(zpl, anahtar, tur, kopya)["is_id"])
        servis.basim_kaydet(anahtar, tur, ozet, kopya)
    return jsonify({"ok": True, "adet": sum(h[2] for h in hazir), "is_idleri": is_idleri})


@bp.get("/api/etiket-ekrani/ayarlar")
def ayarlar_getir():
    return jsonify({tur: servis.ayar_getir(tur) for tur in servis.TURLER})


@bp.post("/api/etiket-ekrani/ayarlar")
def ayarlar_kaydet():
    veri = _govde()
    return jsonify(servis.ayar_kaydet(veri.get("tur"), veri.get("ayar")))


# ---- Yazici koprusu uclari (dukkan bilgisayarindaki program cagirir) ----

def _kopru_yetkili():
    beklenen = os.environ.get("KOPRU_ANAHTARI", "")
    gelen = request.headers.get("X-Kopru-Anahtari", "")
    return bool(beklenen) and hmac.compare_digest(beklenen.encode(), gelen.encode())


@bp.post("/api/etiket-ekrani/kopru/siradaki")
def kopru_siradaki():
    if not _kopru_yetkili():
        return _hata("Köprü anahtarı geçersiz", 401)
    servis.kopru_goruldu()
    return jsonify({"is": servis.siradaki_isi_al()})


@bp.post("/api/etiket-ekrani/kopru/sonuc")
def kopru_sonuc():
    if not _kopru_yetkili():
        return _hata("Köprü anahtarı geçersiz", 401)
    servis.kopru_goruldu()
    veri = _govde()
    if not isinstance(veri.get("is_id"), int):
        raise ValueError("İş numarası eksik")
    servis.is_sonucu_yaz(veri["is_id"], bool(veri.get("ok")), veri.get("hata") or "")
    return jsonify({"ok": True})


@bp.get("/api/etiket-ekrani/is/<int:is_id>")
def is_durumu(is_id):
    durum = servis.is_durumu(is_id)
    if durum is None:
        return _hata("İş bulunamadı", 404)
    return jsonify({**durum, "kopru_bagli": servis.kopru_bagli_mi()})
