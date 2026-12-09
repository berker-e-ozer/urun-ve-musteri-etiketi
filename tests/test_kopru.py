import json
import unittest

import httpx

from yazici_koprusu import kopru

AYAR = {"sunucu_adresi": "http://sunucu.test", "anahtar": "gizli", "yazici_adi": "ZDesigner Test", "yoklama_saniye": 0}


def sahte_sunucu(is_=None, sonuclar=None):
    def isle(istek):
        assert istek.headers["X-Kopru-Anahtari"] == "gizli"
        if istek.url.path.endswith("/siradaki"):
            return httpx.Response(200, json={"is": is_})
        if istek.url.path.endswith("/sonuc"):
            sonuclar.append(json.loads(istek.content))
            return httpx.Response(200, json={"ok": True})
        return httpx.Response(404)
    return httpx.Client(transport=httpx.MockTransport(isle), base_url="http://sunucu.test")


class KopruTesti(unittest.TestCase):
    def test_is_gelir_zpl_yazdirilir_sonuc_ok(self):
        sonuclar, yazilan = [], []
        istemci = sahte_sunucu({"id": 7, "zpl": "^XA^FDŞ^FS^XZ"}, sonuclar)
        sonuc = kopru.bir_tur(istemci, AYAR, yazdir=lambda ad, veri: yazilan.append((ad, veri)))
        self.assertTrue(sonuc)
        self.assertEqual(yazilan, [("ZDesigner Test", "^XA^FDŞ^FS^XZ".encode("utf-8"))])
        self.assertEqual(sonuclar, [{"is_id": 7, "ok": True, "hata": ""}])

    def test_yazici_hata_verir_sonuc_basarisiz_ve_devam(self):
        sonuclar = []
        istemci = sahte_sunucu({"id": 8, "zpl": "^XA^XZ"}, sonuclar)

        def bozuk(ad, veri):
            raise OSError("Yazıcı bulunamadı: " + ad)

        self.assertTrue(kopru.bir_tur(istemci, AYAR, yazdir=bozuk))
        self.assertEqual(sonuclar[0]["ok"], False)
        self.assertIn("Yazıcı bulunamadı", sonuclar[0]["hata"])

    def test_is_yok_false(self):
        self.assertFalse(kopru.bir_tur(sahte_sunucu(None, []), AYAR, yazdir=lambda a, v: None))

    def test_sunucu_erisilemez_calistir_cokmez(self):
        def hata(istek):
            raise httpx.ConnectError("yok")

        istemci = httpx.Client(transport=httpx.MockTransport(hata), base_url="http://sunucu.test")
        self.assertFalse(kopru.bir_tur(istemci, AYAR, yazdir=lambda a, v: None))

    def test_ayar_eksikse_turkce_hata(self):
        with self.assertRaises(ValueError) as h:
            kopru.ayar_oku_dict({"sunucu_adresi": "", "anahtar": ""})
        self.assertIn("sunucu_adresi", str(h.exception))


if __name__ == "__main__":
    unittest.main()
