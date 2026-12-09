import os
import tempfile
import unittest

_g = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_g.close()
os.environ.setdefault("ETIKET_DB_YOLU", _g.name)

from services import etiket_ekrani_service as s  # noqa: E402


def metinler(etiket):
    return [satir["metin"] for satir in etiket["satirlar"]]


class EtiketUretTesti(unittest.TestCase):
    def test_adet_kadar_etiket(self):
        etiketler = s.urun_etiketleri_olustur([{"ad": "Çam Balı", "gramaj": "250 g", "adet": 3}])
        self.assertEqual(len(etiketler), 3)
        self.assertEqual(metinler(etiketler[0]), ["Çam Balı", "250 g"])
        self.assertEqual(etiketler[0]["tur"], "urun")

    def test_gecersiz_adet(self):
        for adet in (0, -1, "x", None, 1.5):
            with self.assertRaises(ValueError) as h:
                s.urun_etiketleri_olustur([{"ad": "Bal", "gramaj": "1 kg", "adet": adet}])
            self.assertIn("Adet", str(h.exception))

    def test_serbest_yazi_kalemi(self):
        etiketler = s.urun_etiketleri_olustur([{"ad": "Hediye: Kuru İncir", "gramaj": "", "adet": 1}])
        self.assertEqual(metinler(etiketler[0]), ["Hediye: Kuru İncir"])

    def test_bos_kalem_hatasi(self):
        with self.assertRaises(ValueError):
            s.urun_etiketleri_olustur([{"ad": " ", "gramaj": "", "adet": 1}])
        with self.assertRaises(ValueError):
            s.urun_etiketleri_olustur([])

    def test_koli_etiketi(self):
        e = s.koli_etiketi_olustur("Ali Veli", "Örnek Mah. 5 Sok. No 3", "0532 000 00 00")
        self.assertEqual(e["tur"], "koli")
        self.assertEqual(metinler(e), ["Ali Veli", "Örnek Mah. 5 Sok. No 3", "0532 000 00 00"])

    def test_koli_etiketi_bos(self):
        with self.assertRaises(ValueError) as h:
            s.koli_etiketi_olustur("", " ", "")
        self.assertIn("en az bir bilgi", str(h.exception))

    def test_zpl_turkce_ve_ozel(self):
        e = s.koli_etiketi_olustur("Şükrü Ğüler ıİöç", "Ev ^FDx~ yazı", "")
        zpl = s.zpl_uret(e)
        self.assertIn("^CI28", zpl)
        self.assertIn("Şükrü Ğüler ıİöç", zpl)
        govde = zpl.replace("^XA", "").replace("^XZ", "")
        self.assertNotIn("~", govde)
        for parca in govde.split("^FD")[1:]:
            self.assertNotIn("^FD", parca.split("^FS")[0])
        self.assertIn("^PW464", zpl)
        self.assertIn("^LL320", zpl)

    def test_zpl_uzun_metin(self):
        adres = "Çok uzun bir adres " * 12
        e = s.koli_etiketi_olustur("Ali Veli", adres, "0532 000 00 00")
        zpl = s.zpl_uret(e)
        self.assertGreater(zpl.count("^FD"), 4)
        self.assertTrue(zpl.rstrip().endswith("^XZ"))
        for satir in e["satirlar"]:
            self.assertLessEqual(len(satir["metin"]), 30)
        # tum satirlar etiket yuksekligine sigar
        son = e["satirlar"][-1]
        self.assertLessEqual(son["y"] + son["yukseklik"], 320)

    def test_html_kacirma_icin_metin_degismez(self):
        e = s.koli_etiketi_olustur("<script>x</script>", "", "")
        self.assertEqual(metinler(e)[0], "<script>x</script>")

    def test_etiket_bas_imza(self):
        s.init_schema()
        sonuc = s.etiket_bas("^XA^XZ", "shopify:1001", "urun", 1)
        self.assertTrue(sonuc["ok"])
        self.assertIsInstance(sonuc["is_id"], int)


if __name__ == "__main__":
    unittest.main()
