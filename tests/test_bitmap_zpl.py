import base64
import os
import tempfile
import unittest

_g = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_g.close()
os.environ.setdefault("ETIKET_DB_YOLU", _g.name)

from services import etiket_ekrani_service as s  # noqa: E402


def bitmap(bayt=0x00, uzunluk=18560):
    return base64.b64encode(bytes([bayt]) * uzunluk).decode()


class BitmapZplTesti(unittest.TestCase):
    def test_zpl_baslik_ve_boyut(self):
        zpl = s.bitmap_zpl_uret(bitmap(0xFF), 1)
        self.assertIn("^PW464", zpl)
        self.assertIn("^LL320", zpl)
        self.assertIn("^GFA,18560,18560,58,", zpl)
        self.assertTrue(zpl.startswith("^XA"))
        self.assertTrue(zpl.rstrip().endswith("^XZ"))

    def test_hex_icerik_ve_kopya(self):
        zpl = s.bitmap_zpl_uret(bitmap(0xA5), 3)
        self.assertIn("A5" * 100, zpl)
        self.assertIn("^PQ3", zpl)
        govde = zpl.split("^GFA,18560,18560,58,")[1].split("^FS")[0]
        self.assertEqual(len(govde), 18560 * 2)

    def test_yanlis_boyut(self):
        for uzunluk in (0, 100, 18559, 18561):
            with self.assertRaises(ValueError) as h:
                s.bitmap_zpl_uret(bitmap(0, uzunluk), 1)
            self.assertIn("beklenen boyutta değil", str(h.exception))

    def test_bozuk_base64(self):
        for kotu in ("###", "", None, 5):
            with self.assertRaises(ValueError):
                s.bitmap_zpl_uret(kotu, 1)

    def test_gecersiz_kopya(self):
        for kopya in (0, -1, "x", None, 1.5, True, 1000):
            with self.assertRaises(ValueError) as h:
                s.bitmap_zpl_uret(bitmap(), kopya)
            self.assertIn("Adet", str(h.exception))

    def test_etiket_bas_kuyruga_yazar(self):
        s.init_schema()
        sonuc = s.etiket_bas("^XA^XZ", "shopify:1001", "urun", 1)
        self.assertTrue(sonuc["ok"])
        self.assertIsInstance(sonuc["is_id"], int)


if __name__ == "__main__":
    unittest.main()
