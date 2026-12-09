import unittest

from services.etiket_ekrani_service import alici_metnini_ayristir as ayristir


class AliciAyristirTesti(unittest.TestCase):
    def test_duzenli_metin(self):
        r = ayristir("Ad Soyad: Ali Veli\nAdres: Örnek Mah. 5 Sok. No 3 Çankaya Ankara\nTel: 0532 000 00 00")
        self.assertEqual(r["ad_soyad"], "Ali Veli")
        self.assertEqual(r["adres"], "Örnek Mah. 5 Sok. No 3 Çankaya Ankara")
        self.assertEqual(r["telefon"], "0532 000 00 00")

    def test_etiketsiz_dagınık(self):
        r = ayristir("Ayşe Test\nDeneme Mah. 12. Sok. No 4 D 2\nKadıköy İstanbul\n05320000000")
        self.assertEqual(r["ad_soyad"], "Ayşe Test")
        self.assertEqual(r["adres"], "Deneme Mah. 12. Sok. No 4 D 2 Kadıköy İstanbul")
        self.assertEqual(r["telefon"], "0532 000 00 00")

    def test_telefon_bicimleri(self):
        for metin in ("+90 532 000 00 00", "0532-000-00-00", "532 000 0000", "0 532 000 00 00"):
            r = ayristir("Ali Veli\nÖrnek Sok. 1\n" + metin)
            self.assertEqual(r["telefon"], "0532 000 00 00", metin)
            self.assertNotIn("000", r["adres"], metin)

    def test_telefonsuz_ve_tek_satir(self):
        r = ayristir("Sadece Bir Satır")
        self.assertEqual(r["telefon"], "")
        self.assertEqual(r["adres"], "")
        self.assertEqual(r["ad_soyad"], "Sadece Bir Satır")

    def test_adressiz(self):
        r = ayristir("Ali Veli\n0532 000 00 00")
        self.assertEqual((r["ad_soyad"], r["adres"], r["telefon"]), ("Ali Veli", "", "0532 000 00 00"))

    def test_bos_metin(self):
        self.assertEqual(ayristir("  \n "), {"ad_soyad": "", "adres": "", "telefon": ""})

    def test_etiket_buyuk_kucuk_harf(self):
        r = ayristir("İSİM: Ali Veli\nTELEFON: 0532 000 00 00\nADRES: Örnek Sok. 1")
        self.assertEqual((r["ad_soyad"], r["telefon"], r["adres"]), ("Ali Veli", "0532 000 00 00", "Örnek Sok. 1"))


if __name__ == "__main__":
    unittest.main()
