import base64
import os
import tempfile
import unittest

_g = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_g.close()
os.environ["ETIKET_DB_YOLU"] = _g.name
os.environ["KOPRU_ANAHTARI"] = "deneme-anahtari"

from dev_run import uygulama_olustur  # noqa: E402
from services import etiket_ekrani_service as s  # noqa: E402

BASLIK = {"X-Kopru-Anahtari": "deneme-anahtari"}


class KuyrukTesti(unittest.TestCase):
    def setUp(self):
        os.environ["ETIKET_DB_YOLU"] = _g.name
        os.environ["KOPRU_ANAHTARI"] = "deneme-anahtari"
        s.init_schema()
        with s.baglanti_al() as b:
            b.execute("DELETE FROM baski_kuyrugu")
            b.execute("DELETE FROM kopru_durumu")
        self.istemci = uygulama_olustur().test_client()

    def test_siradaki_bir_kez(self):
        is_id = s.kuyruga_ekle("^XA^XZ", "shopify:1", "urun", 1)
        ilk = s.siradaki_isi_al()
        self.assertEqual(ilk["id"], is_id)
        self.assertEqual(ilk["zpl"], "^XA^XZ")
        self.assertIsNone(s.siradaki_isi_al())
        self.assertEqual(s.is_durumu(is_id)["durum"], "basiliyor")

    def test_zaman_asimi_tekrar_kuyruga(self):
        is_id = s.kuyruga_ekle("^XA^XZ", "shopify:1", "urun", 1)
        s.siradaki_isi_al()
        with s.baglanti_al() as b:
            b.execute("UPDATE baski_kuyrugu SET guncelleme = ? WHERE id = ?", ("2000-01-01T00:00:00+00:00", is_id))
        tekrar = s.siradaki_isi_al()
        self.assertEqual(tekrar["id"], is_id)

    def test_sirayla_gelir(self):
        a = s.kuyruga_ekle("A", "k", "urun", 1)
        b = s.kuyruga_ekle("B", "k", "urun", 1)
        self.assertEqual(s.siradaki_isi_al()["id"], a)
        self.assertEqual(s.siradaki_isi_al()["id"], b)

    def test_sonuc_durumu_gunceller(self):
        is_id = s.kuyruga_ekle("^XA^XZ", "shopify:1", "urun", 1)
        s.siradaki_isi_al()
        s.is_sonucu_yaz(is_id, True)
        self.assertEqual(s.is_durumu(is_id)["durum"], "basildi")
        is2 = s.kuyruga_ekle("^XA^XZ", "shopify:2", "urun", 1)
        s.siradaki_isi_al()
        s.is_sonucu_yaz(is2, False, "Kağıt bitti")
        d = s.is_durumu(is2)
        self.assertEqual((d["durum"], d["hata_mesaji"]), ("hata", "Kağıt bitti"))

    def test_es_zamanli_iscilerde_cift_basim_yok(self):
        import threading
        for i in range(30):
            s.kuyruga_ekle("Z%d" % i, "k", "urun", 1)
        alinanlar, kilit = [], threading.Lock()

        def isci():
            while True:
                is_ = s.siradaki_isi_al()
                if is_ is None:
                    return
                with kilit:
                    alinanlar.append(is_["id"])

        kolar = [threading.Thread(target=isci) for _ in range(4)]
        [k.start() for k in kolar]
        [k.join() for k in kolar]
        self.assertEqual(len(alinanlar), 30)
        self.assertEqual(len(set(alinanlar)), 30)

    def test_yanlis_anahtar_401(self):
        for baslik in ({}, {"X-Kopru-Anahtari": "yanlis"}):
            r = self.istemci.post("/api/etiket-ekrani/kopru/siradaki", headers=baslik)
            self.assertEqual(r.status_code, 401)
            self.assertIn("error", r.get_json())

    def test_anahtar_tanimsizsa_kimse_giremez(self):
        os.environ["KOPRU_ANAHTARI"] = ""
        r = self.istemci.post("/api/etiket-ekrani/kopru/siradaki", headers={"X-Kopru-Anahtari": ""})
        self.assertEqual(r.status_code, 401)

    def test_kopru_goruldu_gunceller(self):
        self.assertFalse(s.kopru_bagli_mi())
        r = self.istemci.post("/api/etiket-ekrani/kopru/siradaki", headers=BASLIK)
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(r.get_json()["is"])
        self.assertTrue(s.kopru_bagli_mi())

    def test_uctan_uca_http(self):
        r = self.istemci.post("/api/etiket-ekrani/bas", json={
            "anahtar": "shopify:55", "tur": "koli",
            "etiketler": [{"ozet": "Ali Veli", "bitmap": base64.b64encode(bytes(18560)).decode(), "kopya": 1}]})
        is_id = r.get_json()["is_idleri"][0]
        d = self.istemci.get("/api/etiket-ekrani/is/%d" % is_id).get_json()
        self.assertEqual(d["durum"], "bekliyor")
        self.assertFalse(d["kopru_bagli"])
        alinan = self.istemci.post("/api/etiket-ekrani/kopru/siradaki", headers=BASLIK).get_json()["is"]
        self.assertEqual(alinan["id"], is_id)
        self.assertIn("^XA", alinan["zpl"])
        self.istemci.post("/api/etiket-ekrani/kopru/sonuc", headers=BASLIK, json={"is_id": is_id, "ok": True})
        d = self.istemci.get("/api/etiket-ekrani/is/%d" % is_id).get_json()
        self.assertEqual(d["durum"], "basildi")
        self.assertTrue(d["kopru_bagli"])

    def test_is_durumu_yok_404(self):
        r = self.istemci.get("/api/etiket-ekrani/is/99999")
        self.assertEqual(r.status_code, 404)
        self.assertIn("error", r.get_json())


if __name__ == "__main__":
    unittest.main()
