"""Etiket ekrani: yalniz istek al / cevap don. Is mantigi services/ icinde."""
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


def _etiketleri_hazirla(veri):
    tur = veri.get("tur")
    if tur == "urun":
        return servis.urun_etiketleri_olustur(veri.get("kalemler") or [])
    if tur == "koli":
        return [servis.koli_etiketi_olustur(veri.get("ad_soyad"), veri.get("adres"), veri.get("telefon"))]
    raise ValueError("Etiket türü 'urun' veya 'koli' olmalı")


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


@bp.post("/api/etiket-ekrani/onizleme")
def onizleme():
    etiketler = _etiketleri_hazirla(_govde())
    return jsonify({"etiketler": etiketler, "zpl": [servis.zpl_uret(e) for e in etiketler]})


@bp.post("/api/etiket-ekrani/bas")
def bas():
    veri = _govde()
    anahtar = str(veri.get("anahtar") or "").strip()
    if not anahtar:
        raise ValueError("Sipariş anahtarı eksik")
    etiketler = _etiketleri_hazirla(veri)
    zpl = "\n".join(servis.zpl_uret(e) for e in etiketler)
    ozet = " / ".join(s["metin"] for s in etiketler[0]["satirlar"])
    sonuc = servis.etiket_bas(zpl, anahtar, veri["tur"], len(etiketler))
    servis.basim_kaydet(anahtar, veri["tur"], ozet, len(etiketler))
    return jsonify({**sonuc, "adet": len(etiketler)})
