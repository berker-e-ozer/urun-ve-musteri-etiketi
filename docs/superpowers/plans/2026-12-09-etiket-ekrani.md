# Etiket Ekranı Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Sipariş ürünleri için ürün+gramaj etiketi, koli için ad/adres/telefon etiketi basan ve WhatsApp metnini düzenli alıcı bilgisine çeviren tek sayfalık modül.

**Architecture:** `etiket_ekrani` modülü: tüm iş mantığı ve SQL `services/etiket_ekrani_service.py` içinde, `routes_etiket_ekrani.py` yalnız istek/cevap. Aynı etiket verisinden hem HTML (tarayıcı yazdırma) hem ZPL (yazıcı) üretilir. Dış sistemler (sipariş, yazıcı) boş bağlantı fonksiyonlarıdır.

**Tech Stack:** Python 3.12, Flask 3, Jinja2, Tailwind (CDN), Phosphor Icons, düz JS + fetch, SQLite, `unittest`.

**Spec:** `docs/superpowers/specs/2026-12-09-etiket-ekrani-design.md`

## Global Constraints

- Yeni kütüphane yok (yalnız Flask 3 ve standart kütüphane); test `unittest`. Yeni kütüphane gerekirse önce kullanıcıya sor.
- Ekrandaki her yazı Türkçe; fonksiyon/değişken/tablo adları Türkçe ve Türkçe karaktersiz.
- Sayfa `/etiket-ekrani`, API `/api/etiket-ekrani/...`; hata `{"error": "<Türkçe mesaj>"}` + HTTP kodu.
- Kendi `app = Flask()` ana kodda yok; yalnız `dev_run.py` içinde.
- Tablolar yalnız `init_schema()` içinde, `CREATE TABLE IF NOT EXISTS`; `ALTER` try/except ile; SQL `?` parametreli; bellekte durum yok; her kayıtta `kullanici` (şimdilik `"test"`) ve `zaman`.
- Sipariş alan adları değişmez: `anahtar, no, musteri, alici, tarih, kargo{firma, il, ilce}`. Eklenenler: `urunler[{ad, gramaj, adet}]`, `telefon`, `kargo.adres`.
- Dış servise doğrudan bağlanma yok: `siparisleri_getir()` ve `etiket_bas(zpl)` bağlantı noktalarıdır, README'de listelenir.
- Gerçek müşteri verisi yok (sahte veri uydurma).
- Ekran: 390 px'te yatay kaydırma yok, giriş alanı yazısı ≥16 px, açık/koyu tema, sabit renk kodu yok (Tailwind sınıfları), daktilo yazı tipi yok, uzun işlemde düğme "⏳ ..." + tekrar basılamaz + `showLoading('...')`/`hideLoading()` (geliştirmede boş tanım), kullanıcı verisi innerHTML'e kaçırılarak.
- Etiket boyu ayar sabiti: `ETIKET_GENISLIK_MM = 58`, `ETIKET_YUKSEKLIK_MM = 40` (203 dpi → 464x320 nokta).

## Review Focus

1. WhatsApp metni telefonsuz / adressiz / yalnız tek satır: ayrıştırıcı hata vermez, boş alanı boş bırakır.
2. Telefon `+90 532 000 00 00`, `0532-000-00-00`, `532 000 0000` biçimleri hep `0532 000 00 00` olur.
3. Çok uzun ürün adı/adres: ZPL ve HTML etiketi taşırmaz (satır kırar, kısaltır, hata vermez).
4. Adet 0, negatif veya sayı olmayan: Türkçe hata (400), etiket basılmaz.
5. Türkçe karakter (ğ ş ı İ ö ü ç) ve `<script>` içeren metin: ZPL doğru kodlanır, HTML kaçırılır.

---

### Task 1: İskelet, sahte veri, şema, sipariş okuma

**Files:**
- Create: `sahte_veri.json`, `services/__init__.py`, `services/etiket_ekrani_service.py`, `tests/__init__.py`, `tests/test_etiket_veri.py`

**Interfaces:**
- Produces: `siparisleri_getir() -> list[dict]` (sahte_veri.json'dan, `urunler`, `telefon`, `kargo.adres` dahil), `baglanti_al() -> sqlite3.Connection` (dosya yolu `ETIKET_DB_YOLU` ortam değişkeni, varsayılan `etiket_ekrani.db`), `init_schema() -> None` (tablo `etiket_basim_gecmisi(id, anahtar, tur, icerik, adet, kullanici, zaman)`), `basim_kaydet(anahtar: str, tur: str, icerik: str, adet: int, kullanici: str = "test") -> None`.

- [ ] **Step 1: Write failing tests** in `tests/test_etiket_veri.py`: `test_siparisleri_getir_alanlari` (en az 4 sipariş; her birinde `anahtar,no,musteri,alici,tarih,kargo` var; en az bir `elden:` anahtarlı, bir `alici` dolu, bir çok kalemli), `test_init_schema_iki_kez` (iki çağrı hata vermez), `test_basim_kaydet_yazar` (kayıt `kullanici=="test"` ve `zaman` dolu).
- [ ] **Step 2:** Run `python -m unittest tests.test_etiket_veri -v`. Expected: FAIL (modül yok).
- [ ] **Step 3:** Create `sahte_veri.json` (uydurma isim, `shopify:1001..` ve `elden:2001`, gramajlar "250 g", "500 g", "1 kg") ve implement functions above; testler geçici DB yolu için `ETIKET_DB_YOLU` kullanır.
- [ ] **Step 4:** Run same command. Expected: PASS.
- [ ] **Step 5:** `git add -A && git commit -m "etiket ekrani: veri ve sema"`

### Task 2: WhatsApp alıcı ayrıştırıcı

**Files:**
- Modify: `services/etiket_ekrani_service.py`
- Test: `tests/test_alici_ayristir.py`

**Interfaces:**
- Produces: `alici_metnini_ayristir(metin: str) -> dict` → `{"ad_soyad": str, "adres": str, "telefon": str}`; eksik alan `""`.

- [ ] **Step 1: Write failing tests**: `test_duzenli_metin` ("Ad Soyad: Ali Veli\nAdres: Gül Mah. 5 Sok. No 3 Çankaya Ankara\nTel: 0532 000 00 00"), `test_etiketsiz_dagınık` (ilk satır isim, ortada adres, sonda telefon), `test_telefon_bicimleri` (Review Focus 2'deki üç biçim `0532 000 00 00`), `test_telefonsuz_ve_tek_satir` (hata vermez, Review Focus 1), `test_bos_metin` (üç alan `""`).
- [ ] **Step 2:** Run `python -m unittest tests.test_alici_ayristir -v`. Expected: FAIL.
- [ ] **Step 3:** Implement. Telefon: regex ile 05xx/+90/5xx 10-11 haneli, ayraç toleranslı, `05xx xxx xx xx` formatla ve metinden çıkar. Etiket önekleri (`Ad Soyad:`, `İsim:`, `Adres:`, `Tel:`, `Telefon:`, `GSM:`) atılır (büyük/küçük harf toleranslı). Ad = etiketli satır, yoksa ilk rakamsız satır; adres = kalan satırlar boşlukla birleşik.
- [ ] **Step 4:** Run same command. Expected: PASS.
- [ ] **Step 5:** Commit `etiket ekrani: alici ayristirici`.

### Task 3: Etiket üretimi, ZPL, yazıcı bağlantısı

**Files:**
- Modify: `services/etiket_ekrani_service.py`
- Test: `tests/test_etiket_uret.py`

**Interfaces:**
- Consumes: `basim_kaydet`.
- Produces: `urun_etiketleri_olustur(kalemler: list[dict]) -> list[dict]` (girdi `{ad, gramaj, adet}`, çıktı adet kadar `{"tur": "urun", "satirlar": [ad, gramaj]}`; `adet` int ≥1 değilse `ValueError("Adet 1 veya daha büyük bir sayı olmalı")`), `koli_etiketi_olustur(ad_soyad: str, adres: str, telefon: str) -> dict` (`{"tur": "koli", "satirlar": [...]}`; üç alan da boşsa `ValueError("Koli etiketi için en az bir bilgi girin")`), `zpl_uret(etiket: dict) -> str` (`^XA ... ^XZ`, `^CI28`, `^PW`/`^LL` dot'a çevrilmiş (203 dpi), uzun satır kırılır, ZPL özel karakterleri `^ ~` temizlenir), `etiket_bas(zpl: str, anahtar: str, tur: str, adet: int = 1, kullanici: str = "test") -> dict` (Task 4b'de kuyruğa yazar; bu görevde yalnız imza ve `{"ok": True}`).

- [ ] **Step 1: Write failing tests**: `test_adet_kadar_etiket` (adet 3 → 3 etiket), `test_gecersiz_adet` (0, -1, "x" → ValueError, Review Focus 4), `test_serbest_yazi_kalemi` (`gramaj` boş serbest satır geçerli), `test_koli_etiketi_bos`, `test_zpl_turkce_ve_ozel` (`^CI28` var, `ğşıİöüç` aynen, `^` ve `~` metinde kalmaz), `test_zpl_uzun_metin` (200 karakter adres tek `^FD` değil, satırlara bölünmüş ve `^XZ` ile biter), `test_etiket_bas_imza`.
- [ ] **Step 2:** Run `python -m unittest tests.test_etiket_uret -v`. Expected: FAIL.
- [ ] **Step 3:** Implement. Satır sığdırma: karakter sınırı etiket genişliğinden türetilir; ürün adı ilk satır büyük, gramaj ikinci satır büyük, adres/telefon küçük font.
- [ ] **Step 4:** Run same command. Expected: PASS.
- [ ] **Step 5:** Commit `etiket ekrani: etiket ve zpl`.

### Task 4: Flask Blueprint ve geliştirme sunucusu

**Files:**
- Create: `routes_etiket_ekrani.py`, `dev_run.py`, `templates/base.html` (yalnız geliştirme: Tailwind CDN, Phosphor, tema, boş `showLoading/hideLoading`)
- Test: `tests/test_rotalar.py`

**Interfaces:**
- Consumes: Task 1-3 fonksiyonları.
- Produces: `bp = Blueprint("etiket_ekrani", __name__)`; `GET /etiket-ekrani` (sayfa), `GET /api/etiket-ekrani/siparisler` → liste, `POST /api/etiket-ekrani/ayristir` `{"metin"}` → ayrıştırıcı sonucu, `POST /api/etiket-ekrani/onizleme` `{"tur": "urun"|"koli", ...}` → `{"etiketler": [...], "zpl": [...]}`, `POST /api/etiket-ekrani/bas` aynı gövde + `anahtar` → `basim_kaydet` + `etiket_bas`, `{"ok": true, "adet": n}`. `ValueError` → 400 `{"error": mesaj}`; beklenmeyen hata → 500 `{"error": "Beklenmeyen bir hata oluştu"}`.

- [ ] **Step 1: Write failing tests** (Flask test client; `dev_run.py`'deki `uygulama_olustur()` ile): `test_siparisler_200`, `test_ayristir`, `test_onizleme_urun_adet`, `test_bas_gecersiz_adet_400` (hata mesajı Türkçe), `test_bas_kayit_yazar`, `test_json_olmayan_istek_400`.
- [ ] **Step 2:** Run `python -m unittest tests.test_rotalar -v`. Expected: FAIL.
- [ ] **Step 3:** Implement routes (ince, iş mantığı servis'te) ve `dev_run.py` (`uygulama_olustur()`: `init_schema()`, blueprint kaydı; `__main__` ile çalıştırma).
- [ ] **Step 4:** Run same command. Expected: PASS.
- [ ] **Step 5:** Commit `etiket ekrani: rotalar`.


### Task 4b: Baskı kuyruğu ve köprü uçları

**Files:**
- Modify: `services/etiket_ekrani_service.py`, `routes_etiket_ekrani.py`
- Test: `tests/test_kuyruk.py`

**Interfaces:**
- Produces (servis): `kuyruga_ekle(zpl: str, anahtar: str, tur: str, adet: int, kullanici: str = "test") -> int` (is_id), `siradaki_isi_al() -> dict | None` (atomik `UPDATE ... RETURNING`, bekliyor→basiliyor; 60 sn'den eski `basiliyor` önce `bekliyor`a döner), `is_sonucu_yaz(is_id: int, ok: bool, hata: str = "") -> None`, `is_durumu(is_id: int) -> dict | None` (`{durum, hata_mesaji}`), `kopru_goruldu() -> None`, `kopru_bagli_mi(saniye: int = 15) -> bool`; `etiket_bas` artık `kuyruga_ekle` çağırır ve `{"ok": True, "is_id": n}` döner.
- Produces (uçlar): `POST /api/etiket-ekrani/kopru/siradaki` (başlık `X-Kopru-Anahtari` == ortam `KOPRU_ANAHTARI`, yoksa/yanlışsa 401 `{"error": "Köprü anahtarı geçersiz"}`; iş yoksa `{"is": null}`), `POST /api/etiket-ekrani/kopru/sonuc` `{is_id, ok, hata}`, `GET /api/etiket-ekrani/is/<id>` → `{durum, hata_mesaji, kopru_bagli}`. `/bas` artık kuyruğa yazar ve `is_idleri` döner.

- [ ] **Step 1: Write failing tests** `tests/test_kuyruk.py`: `test_siradaki_bir_kez`, `test_zaman_asimi_tekrar_kuyruga`, `test_sonuc_durumu_gunceller`, `test_yanlis_anahtar_401`, `test_kopru_goruldu_gunceller`, `test_is_durumu_yok_404`.
- [ ] **Step 2:** Run `python -m unittest tests.test_kuyruk -v`. Expected: FAIL.
- [ ] **Step 3:** Implement. Tablolar `init_schema()` içinde: `baski_kuyrugu(id, anahtar, tur, zpl, adet, durum, hata_mesaji, kullanici, zaman, guncelleme)`, `kopru_durumu(id=1, son_gorulme)`. Zaman damgaları UTC ISO metin.
- [ ] **Step 4:** Run same command. Expected: PASS. Ayrıca `tests.test_rotalar` hâlâ geçmeli.
- [ ] **Step 5:** Commit `etiket ekrani: baski kuyrugu`.


### Task 5: Ekran (şablon + JS)

**Files:**
- Create: `templates/etiket_ekrani.html`, `static/etiket_ekrani.js`

**Interfaces:**
- Consumes: Task 4 API uçları.
- Produces: sipariş listesi → sipariş seçimi → sekmeler **Ürün etiketi / Koli etiketi / WhatsApp'tan alıcı**; ürün kalemi onay kutuları + adet/ad/gramaj düzenleme + "Liste dışı / serbest yazı" satırı ekleme; koli alanları siparişten dolu (`alici` doluysa o, değilse `musteri`); WhatsApp sekmesinde "Düzenle" → alanlar doldurulur → "Koli etiketine aktar"; önizleme; "Yazdır (tarayıcı)" (`@media print`, `@page size: 58mm 40mm`) ve "Yazıcıya gönder".

- [ ] **Step 1:** Template yalnız `{% extends "base.html" %}` ve `{% block content %}`; tüm kullanıcı verisi JS'te `escapeHtml()` ile basılır.
- [ ] **Step 2:** JS: tek `istekGonder(url, govde)` yardımcısı; hata olursa ekranda Türkçe kırmızı uyarı (sessiz başarısızlık yok); her uzun işlemde düğme "⏳ ..." ve `disabled`, `finally` içinde geri açılır.
- [ ] **Step 3:** Playwright betiği (scratchpad'de) `python dev_run.py` ile: 390 px'te `document.documentElement.scrollWidth <= 390`; açık ve koyu temada ekran görüntüsü; ürün seç → önizleme → "Yazıcıya gönder" 200; WhatsApp metni → alanlar dolu; sunucu 400'ünde Türkçe uyarı görünür; `<script>` içeren ad ekranda düz metin. Hepsi geçmeli.
- [ ] **Step 4:** Commit `etiket ekrani: sayfa`.

### Task 5b: Ekranda baskı durumu ve köprü uyarısı

**Files:**
- Modify: `static/etiket_ekrani.js`, `templates/etiket_ekrani.html`

- [ ] **Step 1:** "Yazıcıya gönder" sonrası `GET .../is/<id>` her 2 sn yoklanır (düz fetch); durum metni Türkçe: "Kuyrukta", "Basılıyor...", "Basıldı", "Hata: <mesaj>". Basıldı/Hata'da yoklama durur.
- [ ] **Step 2:** `kopru_bagli` false ise uyarı: "Yazıcı bilgisayarına bağlanılamıyor. Dükkandaki bilgisayarda köprü programı açık mı? İsterseniz tarayıcıdan yazdırabilirsiniz."
- [ ] **Step 3:** Playwright (scratchpad): sahte köprü işi alıp `sonuc` gönderince ekranda "Basıldı"; köprü hiç görünmediyse uyarı çıkar; 390 px'te yatay kaydırma yok.
- [ ] **Step 4:** Commit `etiket ekrani: baski durumu`.


### Task 7: Yazıcı köprüsü (Windows)

**Files:**
- Create: `yazici_koprusu/kopru.py`, `yazici_koprusu/config.ornek.json`, `yazici_koprusu/baslat.bat`, `yazici_koprusu/README.md`, `tests/test_kopru.py`

**Interfaces:**
- Produces: `yazdir_ham(yazici_adi: str, veri: bytes) -> None` (Windows `winspool.drv`, `ctypes`, datatype "RAW"; yazıcı yoksa `OSError("Yazıcı bulunamadı: <ad>")`), `bir_tur(istemci, ayar: dict, yazdir=yazdir_ham) -> bool` (siradaki çağırır; iş varsa `yazdir`, sonra `sonuc` gönderir; hata olursa `sonuc ok=false` ve Türkçe mesaj; iş yoksa False), `calistir(ayar: dict) -> None` (sonsuz döngü, `yoklama_saniye`, bağlantı hatasında 5 sn bekleyip devam).

- [ ] **Step 1: Write failing tests** `tests/test_kopru.py` (httpx `MockTransport`, sahte yazıcı): `test_is_gelir_zpl_yazdirilir_sonuc_ok`, `test_yazici_hata_verir_sonuc_basarisiz_ve_devam`, `test_is_yok_false`, `test_sunucu_erisilemez_calistir_cokmez`.
- [ ] **Step 2:** Run `python -m unittest tests.test_kopru -v`. Expected: FAIL.
- [ ] **Step 3:** Implement. `config.json` (gitignore'da) alanları: `sunucu_adresi`, `anahtar`, `yazici_adi` (varsayılan `"ZDesigner ZD220-203dpi ZPL"`), `yoklama_saniye` (2). ZPL UTF-8 bayt olarak gönderilir. `yazdir_ham` Windows dışında anlaşılır Türkçe hata verir (testte kullanılmaz).
- [ ] **Step 4:** Run same command. Expected: PASS.
- [ ] **Step 5:** README: Python 3.12 + `pip install httpx`, Zebra ZD220 Windows sürücüsü, yazıcı adını bulma, `config.json` doldurma, Görev Zamanlayıcı ile oturum açılışında `baslat.bat`. Commit `etiket ekrani: yazici kopruzu`.

### Task 6: README ve son doğrulama

**Files:**
- Create: `README.md`

- [ ] **Step 1:** README: kurulum/çalıştırma (`python dev_run.py`), Alp'in bağlayacağı noktalar (`siparisleri_getir`, `etiket_bas`, kullanıcı `"test"`, `showLoading/hideLoading`, `ETIKET_DB_YOLU`), eklenen sipariş alanları, etiket boyu sabitleri, "ilk basımda ğ ş ı İ ö ü ç kontrol et" notu.
- [ ] **Step 2:** Run `python -m unittest discover tests -v`. Expected: hepsi PASS.
- [ ] **Step 3:** `superpowers:verification-before-completion` ile tüm doğrulamaları tekrar çalıştır, çıktıyı kontrol et.
- [ ] **Step 4:** Commit `etiket ekrani: readme` ve push.
