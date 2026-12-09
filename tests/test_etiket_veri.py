import os
import tempfile
import unittest

_gecici = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_gecici.close()
os.environ["ETIKET_DB_YOLU"] = _gecici.name

from services import etiket_ekrani_service as s  # noqa: E402


class VeriTesti(unittest.TestCase):
    def test_siparisleri_getir_alanlari(self):
        siparisler = s.siparisleri_getir()
        self.assertGreaterEqual(len(siparisler), 4)
        for sp in siparisler:
            for alan in ("anahtar", "no", "musteri", "alici", "tarih", "kargo"):
                self.assertIn(alan, sp)
        self.assertTrue(any(sp["anahtar"].startswith("elden:") for sp in siparisler))
        self.assertTrue(any(sp["alici"] for sp in siparisler))
        self.assertTrue(any(len(sp["urunler"]) > 1 for sp in siparisler))

    def test_init_schema_iki_kez(self):
        s.init_schema()
        s.init_schema()

    def test_basim_kaydet_yazar(self):
        s.init_schema()
        s.basim_kaydet("shopify:1001", "urun", "Bal 250 g", 2)
        with s.baglanti_al() as b:
            satir = b.execute(
                "SELECT kullanici, zaman, adet FROM etiket_basim_gecmisi WHERE anahtar = ?",
                ("shopify:1001",),
            ).fetchone()
        self.assertEqual(satir[0], "test")
        self.assertTrue(satir[1])
        self.assertEqual(satir[2], 2)


if __name__ == "__main__":
    unittest.main()
