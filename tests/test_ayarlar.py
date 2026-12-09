import os
import tempfile
import unittest

_g = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_g.close()
os.environ.setdefault("ETIKET_DB_YOLU", _g.name)

from dev_run import uygulama_olustur  # noqa: E402
from services import etiket_ekrani_service as s  # noqa: E402

GECERLI = {"yaziTipi": "dar", "boyut": "ozel", "punto": 9, "kalin": True, "hizalama": "iki"}


class AyarTesti(unittest.TestCase):
    def setUp(self):
        s.init_schema()
        with s.baglanti_al() as b:
            b.execute("DELETE FROM etiket_ayarlari")
        self.istemci = uygulama_olustur().test_client()

    def test_varsayilanlar(self):
        urun, koli = s.ayar_getir("urun"), s.ayar_getir("koli")
        self.assertTrue(urun["kalin"])
        self.assertEqual(urun["hizalama"], "orta")
        self.assertEqual(koli["yaziTipi"], "dar")
        self.assertFalse(koli["kalin"])

    def test_kaydet_ve_getir(self):
        s.ayar_kaydet("urun", GECERLI)
        self.assertEqual(s.ayar_getir("urun"), GECERLI)
        self.assertNotEqual(s.ayar_getir("koli"), GECERLI)

    def test_ikinci_kayit_uzerine_yazar_tek_satir(self):
        s.ayar_kaydet("koli", GECERLI)
        s.ayar_kaydet("koli", dict(GECERLI, punto=11))
        self.assertEqual(s.ayar_getir("koli")["punto"], 11)
        with s.baglanti_al() as b:
            self.assertEqual(b.execute("SELECT COUNT(*) FROM etiket_ayarlari WHERE tur = ?", ("koli",)).fetchone()[0], 1)
            satir = b.execute("SELECT kullanici, zaman FROM etiket_ayarlari WHERE tur = ?", ("koli",)).fetchone()
        self.assertEqual(satir[0], "test")
        self.assertTrue(satir[1])

    def test_gecersiz_ayarlar_reddedilir(self):
        kotuler = [
            dict(GECERLI, punto=5), dict(GECERLI, punto=41), dict(GECERLI, punto="x"),
            dict(GECERLI, hizalama="sag"), dict(GECERLI, yaziTipi="comic"), dict(GECERLI, boyut="dev"),
            dict(GECERLI, kalin="evet"), dict(GECERLI, boyut="ozel", punto=None),
        ]
        for kotu in kotuler:
            with self.assertRaises(ValueError, msg=str(kotu)):
                s.ayar_kaydet("urun", kotu)

    def test_gecersiz_tur(self):
        with self.assertRaises(ValueError):
            s.ayar_getir("kargo")
        with self.assertRaises(ValueError):
            s.ayar_kaydet("kargo", GECERLI)

    def test_uclar(self):
        r = self.istemci.get("/api/etiket-ekrani/ayarlar")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(set(r.get_json()), {"urun", "koli"})
        r = self.istemci.post("/api/etiket-ekrani/ayarlar", json={"tur": "urun", "ayar": GECERLI})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.istemci.get("/api/etiket-ekrani/ayarlar").get_json()["urun"], GECERLI)

    def test_uc_gecersiz_ayar_400_turkce(self):
        r = self.istemci.post("/api/etiket-ekrani/ayarlar", json={"tur": "urun", "ayar": dict(GECERLI, punto=3)})
        self.assertEqual(r.status_code, 400)
        self.assertIn("Punto", r.get_json()["error"])

    def test_json_ayar_dosyasi_js_ile_ayni_alan_adlari(self):
        self.assertEqual(set(s.ayar_getir("urun")), {"yaziTipi", "boyut", "punto", "kalin", "hizalama"})


if __name__ == "__main__":
    unittest.main()
