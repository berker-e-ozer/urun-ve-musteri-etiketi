import os
import tempfile
import unittest

_g = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_g.close()
os.environ["ETIKET_DB_YOLU"] = _g.name

from dev_run import uygulama_olustur  # noqa: E402
from services import etiket_ekrani_service as s  # noqa: E402


class RotaTesti(unittest.TestCase):
    def setUp(self):
        self.istemci = uygulama_olustur().test_client()

    def test_siparisler_200(self):
        r = self.istemci.get("/api/etiket-ekrani/siparisler")
        self.assertEqual(r.status_code, 200)
        self.assertGreaterEqual(len(r.get_json()), 4)

    def test_ayristir(self):
        r = self.istemci.post("/api/etiket-ekrani/ayristir", json={"metin": "Ali Veli\nÖrnek Sok. 1\n0532 000 00 00"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["telefon"], "0532 000 00 00")

    def test_onizleme_urun_adet(self):
        r = self.istemci.post("/api/etiket-ekrani/onizleme", json={
            "tur": "urun", "kalemler": [{"ad": "Çam Balı", "gramaj": "250 g", "adet": 2}]})
        self.assertEqual(r.status_code, 200)
        veri = r.get_json()
        self.assertEqual(len(veri["etiketler"]), 2)
        self.assertEqual(len(veri["zpl"]), 2)

    def test_onizleme_koli(self):
        r = self.istemci.post("/api/etiket-ekrani/onizleme", json={
            "tur": "koli", "ad_soyad": "Ali Veli", "adres": "Örnek Sok. 1", "telefon": "0532 000 00 00"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.get_json()["etiketler"]), 1)

    def test_bas_gecersiz_adet_400(self):
        r = self.istemci.post("/api/etiket-ekrani/bas", json={
            "anahtar": "shopify:1001", "tur": "urun", "kalemler": [{"ad": "Bal", "gramaj": "1 kg", "adet": 0}]})
        self.assertEqual(r.status_code, 400)
        self.assertIn("Adet", r.get_json()["error"])

    def test_bas_kayit_yazar(self):
        r = self.istemci.post("/api/etiket-ekrani/bas", json={
            "anahtar": "shopify:7777", "tur": "urun", "kalemler": [{"ad": "Bal", "gramaj": "1 kg", "adet": 2}]})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.get_json()["ok"])
        with s.baglanti_al() as b:
            satir = b.execute("SELECT adet, kullanici FROM etiket_basim_gecmisi WHERE anahtar = ?",
                              ("shopify:7777",)).fetchone()
        self.assertEqual(tuple(satir), (2, "test"))

    def test_json_olmayan_istek_400(self):
        r = self.istemci.post("/api/etiket-ekrani/onizleme", data="merhaba", content_type="text/plain")
        self.assertEqual(r.status_code, 400)
        self.assertIn("error", r.get_json())

    def test_bilinmeyen_tur_400(self):
        r = self.istemci.post("/api/etiket-ekrani/onizleme", json={"tur": "x"})
        self.assertEqual(r.status_code, 400)


if __name__ == "__main__":
    unittest.main()
