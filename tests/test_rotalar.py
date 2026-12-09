import base64
import os
import tempfile
import unittest

_g = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_g.close()
os.environ["ETIKET_DB_YOLU"] = _g.name

from dev_run import uygulama_olustur  # noqa: E402
from services import etiket_ekrani_service as s  # noqa: E402


def bitmap(bayt=0x00, uzunluk=18560):
    return base64.b64encode(bytes([bayt]) * uzunluk).decode()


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

    def test_bas_bitmap_kuyruga_yazar_ve_kaydeder(self):
        r = self.istemci.post("/api/etiket-ekrani/bas", json={
            "anahtar": "shopify:7777", "tur": "urun",
            "etiketler": [{"ozet": "Bal 1 kg", "bitmap": bitmap(), "kopya": 2},
                          {"ozet": "Pekmez 700 g", "bitmap": bitmap(0xFF), "kopya": 1}]})
        self.assertEqual(r.status_code, 200)
        veri = r.get_json()
        self.assertTrue(veri["ok"])
        self.assertEqual(veri["adet"], 3)
        self.assertEqual(len(veri["is_idleri"]), 2)
        with s.baglanti_al() as b:
            zpl = b.execute("SELECT zpl, adet FROM baski_kuyrugu WHERE id = ?", (veri["is_idleri"][0],)).fetchone()
            gecmis = b.execute("SELECT icerik, adet, kullanici FROM etiket_basim_gecmisi WHERE anahtar = ? ORDER BY id",
                               ("shopify:7777",)).fetchall()
        self.assertIn("^GFA,18560,18560,58,", zpl[0])
        self.assertIn("^PQ2", zpl[0])
        self.assertEqual([tuple(x) for x in gecmis], [("Bal 1 kg", 2, "test"), ("Pekmez 700 g", 1, "test")])

    def test_bas_gecersiz_adet_400(self):
        r = self.istemci.post("/api/etiket-ekrani/bas", json={
            "anahtar": "shopify:1001", "tur": "urun", "etiketler": [{"ozet": "x", "bitmap": bitmap(), "kopya": 0}]})
        self.assertEqual(r.status_code, 400)
        self.assertIn("Adet", r.get_json()["error"])

    def test_bas_yanlis_boyutlu_resim_400_ve_hicbir_sey_yazilmaz(self):
        with s.baglanti_al() as b:
            once = b.execute("SELECT COUNT(*) FROM baski_kuyrugu").fetchone()[0]
        r = self.istemci.post("/api/etiket-ekrani/bas", json={
            "anahtar": "shopify:1001", "tur": "koli",
            "etiketler": [{"ozet": "iyi", "bitmap": bitmap(), "kopya": 1},
                          {"ozet": "kotu", "bitmap": bitmap(0, 100), "kopya": 1}]})
        self.assertEqual(r.status_code, 400)
        self.assertIn("beklenen boyutta değil", r.get_json()["error"])
        with s.baglanti_al() as b:
            sonra = b.execute("SELECT COUNT(*) FROM baski_kuyrugu").fetchone()[0]
        self.assertEqual(once, sonra)

    def test_bas_eksik_alanlar_400(self):
        for govde in ({"tur": "urun", "etiketler": [{"bitmap": bitmap(), "kopya": 1}]},
                      {"anahtar": "k", "tur": "urun", "etiketler": []},
                      {"anahtar": "k", "tur": "x", "etiketler": [{"bitmap": bitmap(), "kopya": 1}]},
                      {"anahtar": "k", "tur": "urun"}):
            r = self.istemci.post("/api/etiket-ekrani/bas", json=govde)
            self.assertEqual(r.status_code, 400, govde)
            self.assertIn("error", r.get_json())

    def test_onizleme_ucu_artik_yok(self):
        self.assertEqual(self.istemci.post("/api/etiket-ekrani/onizleme", json={}).status_code, 404)

    def test_json_olmayan_istek_400(self):
        r = self.istemci.post("/api/etiket-ekrani/bas", data="merhaba", content_type="text/plain")
        self.assertEqual(r.status_code, 400)
        self.assertIn("error", r.get_json())


if __name__ == "__main__":
    unittest.main()
