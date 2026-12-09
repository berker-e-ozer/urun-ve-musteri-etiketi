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
- Etiket boyu ayar sabiti: `ETIKET_GENISLIK_MM = 100`, `ETIKET_YUKSEKLIK_MM = 50`.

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
- Produces: `urun_etiketleri_olustur(kalemler: list[dict]) -> list[dict]` (girdi `{ad, gramaj, adet}`, çıktı adet kadar `{"tur": "urun", "satirlar": [ad, gramaj]}`; `adet` int ≥1 değilse `ValueError("Adet 1 veya daha büyük bir sayı olmalı")`), `koli_etiketi_olustur(ad_soyad: str, adres: str, telefon: str) -> dict` (`{"tur": "koli", "satirlar": [...]}`; üç alan da boşsa `ValueError("Koli etiketi için en az bir bilgi girin")`), `zpl_uret(etiket: dict) -> str` (`^XA ... ^XZ`, `^CI28`, `^PW`/`^LL` dot'a çevrilmiş (203 dpi), uzun satır kırılır, ZPL özel karakterleri `^ ~` temizlenir), `etiket_bas(zpl: str) -> dict` (stub, `{"ok": True}`).

- [ ] **Step 1: Write failing tests**: `test_adet_kadar_etiket` (adet 3 → 3 etiket), `test_gecersiz_adet` (0, -1, "x" → ValueError, Review Focus 4), `test_serbest_yazi_kalemi` (`gramaj` boş serbest satır geçerli), `test_koli_etiketi_bos`, `test_zpl_turkce_ve_ozel` (`^CI28` var, `ğşıİöüç` aynen, `^` ve `~` metinde kalmaz), `test_zpl_uzun_metin` (200 karakter adres tek `^FD` değil, satırlara bölünmüş ve `^XZ` ile biter), `test_etiket_bas_stub`.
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

### Task 5: Ekran (şablon + JS)

**Files:**
- Create: `templates/etiket_ekrani.html`, `static/etiket_ekrani.js`

**Interfaces:**
- Consumes: Task 4 API uçları.
- Produces: sipariş listesi → sipariş seçimi → sekmeler **Ürün etiketi / Koli etiketi / WhatsApp'tan alıcı**; ürün kalemi onay kutuları + adet/ad/gramaj düzenleme + "Liste dışı / serbest yazı" satırı ekleme; koli alanları siparişten dolu (`alici` doluysa o, değilse `musteri`); WhatsApp sekmesinde "Düzenle" → alanlar doldurulur → "Koli etiketine aktar"; önizleme; "Yazdır (tarayıcı)" (`@media print`, `@page size: 100mm 50mm`) ve "Yazıcıya gönder".

- [ ] **Step 1:** Template yalnız `{% extends "base.html" %}` ve `{% block content %}`; tüm kullanıcı verisi JS'te `escapeHtml()` ile basılır.
- [ ] **Step 2:** JS: tek `istekGonder(url, govde)` yardımcısı; hata olursa ekranda Türkçe kırmızı uyarı (sessiz başarısızlık yok); her uzun işlemde düğme "⏳ ..." ve `disabled`, `finally` içinde geri açılır.
- [ ] **Step 3:** Playwright betiği (scratchpad'de) `python dev_run.py` ile: 390 px'te `document.documentElement.scrollWidth <= 390`; açık ve koyu temada ekran görüntüsü; ürün seç → önizleme → "Yazıcıya gönder" 200; WhatsApp metni → alanlar dolu; sunucu 400'ünde Türkçe uyarı görünür; `<script>` içeren ad ekranda düz metin. Hepsi geçmeli.
- [ ] **Step 4:** Commit `etiket ekrani: sayfa`.

### Task 6: README ve son doğrulama

**Files:**
- Create: `README.md`

- [ ] **Step 1:** README: kurulum/çalıştırma (`python dev_run.py`), Alp'in bağlayacağı noktalar (`siparisleri_getir`, `etiket_bas`, kullanıcı `"test"`, `showLoading/hideLoading`, `ETIKET_DB_YOLU`), eklenen sipariş alanları, etiket boyu sabitleri, "ilk basımda ğ ş ı İ ö ü ç kontrol et" notu.
- [ ] **Step 2:** Run `python -m unittest discover tests -v`. Expected: hepsi PASS.
- [ ] **Step 3:** `superpowers:verification-before-completion` ile tüm doğrulamaları tekrar çalıştır, çıktıyı kontrol et.
- [ ] **Step 4:** Commit `etiket ekrani: readme` ve push.
