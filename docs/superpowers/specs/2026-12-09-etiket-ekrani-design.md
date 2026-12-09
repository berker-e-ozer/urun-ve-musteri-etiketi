# Etiket Ekranı: ürün/gramaj ve koli adres etiketi

## Context
Depoda siparişler hazırlanırken paketlere ürün adı + gramaj elle yazılıyor, koliye müşteri adres bilgisi elle yapıştırılıyor; hata çıkıyor. capsillium.com'a bir sayfa eklenecek: siparişten ürün seçip etiket bas, hediye/ek ürünü serbest yaz, koli adres etiketini seçip düzenleyip bas, WhatsApp'tan gelen dağınık alıcı bilgisini düzenli Ad / Adres / Telefon'a çevir. Yazıcı: Zebra ZD220. Repo şu an boş (yalnız CLAUDE.md, .claude/); kurallar CLAUDE.md'de, hepsine uyulacak.

## Kararlar (kullanıcıdan)
- Çıktı: hem tarayıcı yazdırma hem sunucu→yazıcı (ZPL). Önce tarayıcı yazdırma oturtulur, aynı içerikten ZPL üretilir.
- Ürün ve koli etiketi aynı boyda tek rulo.
- Ürün/gramaj Shopify varyant adından gelir: `urunler: [{ad, gramaj, adet}]`.
- Ürün adedi kadar etiket (adet kutusu ile değiştirilebilir).

## Benim varsayımlarım (onayda düzeltilebilir)
- Sipariş biçimine yeni alanlar: `urunler[]`, `telefon`, `kargo.adres`. Mevcut alan adlarına dokunulmaz; Alp `siparisleri_getir()`'i bunlarla besler.
- Etiket boyu (kullanıcı verdi): varsayılan 58x40 mm (203 dpi'de 464x320 nokta), tek yerden ayar sabiti (`ETIKET_GENISLIK_MM = 58`, `ETIKET_YUKSEKLIK_MM = 40`); sonradan değiştirilebilir. Dar etiket: satır başına ~24-28 karakter, uzun metin satıra bölünür.
- Sipariş alan adları (`urunler`, `telefon`, `kargo.adres`) bizim tahminimiz; Alp kendi sistemine göre günceller. README'de "Alp'in güncelleyeceği yerler" listesi.
- WhatsApp ayrıştırma kural tabanlı (regex), yapay zeka/dış servis yok. Sonuç her zaman düzenlenebilir önizleme olarak gelir.
- Koli etiketi alıcısı: `alici` doluysa o, boşsa `musteri`.
- Test için `unittest` (yeni kütüphane yok).
- Basım geçmişi tablosu (`etiket_basim_gecmisi`: anahtar, tur, icerik, adet, kullanici, zaman) tek tablo; "ne basıldı" sorunlarını izlemek için. İstenmezse atılır.

## Dosyalar (modül: `etiket_ekrani`)
- `services/etiket_ekrani_service.py`: `init_schema()`, `siparisleri_getir()` (sahte_veri.json), `urun_etiketi_olustur()`, `koli_etiketi_olustur()`, `alici_metnini_ayristir(metin)`, `zpl_uret(etiket)`, `basim_kaydet()`, bağlantı stub'ı `etiket_bas(zpl) -> {"ok": True}`.
- `routes_etiket_ekrani.py`: `bp = Blueprint("etiket_ekrani", __name__)`; sayfa `/etiket-ekrani`; API: `GET /api/etiket-ekrani/siparisler`, `POST .../ayristir`, `POST .../onizleme`, `POST .../bas`. Hata: `{"error": "..."}` + HTTP kodu.
- `templates/etiket_ekrani.html` (`{% extends "base.html" %}`, yalnız `content`), `static/etiket_ekrani.js` (fetch, `showLoading/hideLoading`, HTML kaçırma, buton "⏳ ..." + tekrar basılamaz).
- `templates/base.html` (yalnız geliştirme için basit), `dev_run.py`, `sahte_veri.json` (uydurma isim/adres/telefon), `tests/`, `README.md` (bağlantı fonksiyonları: `siparisleri_getir`, `etiket_bas`, kullanıcı, `showLoading/hideLoading`), `.gitignore` zaten var.

## Ekran akışı (telefon önce, 390 px)
1. Sipariş listesi (no, müşteri, tarih) → siparişe dokun.
2. Sekmeler: **Ürün etiketi** | **Koli etiketi** | **WhatsApp'tan alıcı**.
3. Ürün etiketi: sipariş kalemleri onay kutulu (ad, gramaj, adet düzenlenebilir) + "Liste dışı / serbest yazı" satırı ekle; önizleme; "Yazdır (tarayıcı)" ve "Yazıcıya gönder".
4. Koli etiketi: Ad Soyad, Adres, Telefon alanları siparişten dolu gelir, düzenlenebilir; aynı iki basım düğmesi.
5. WhatsApp: büyük metin kutusu (≥16 px) → "Düzenle" → Ad Soyad / Adres / Telefon alanları dolar, düzenlenir, koli etiketine aktarılır/basılır.

Ayrıştırma kuralı: telefon = 05xx / +90 / 5xx desenleri (boşluk, tire toleranslı) → `05xx xxx xx xx`; ad soyad = "Ad Soyad:" gibi etiketli satır ya da ilk rakamsız satır; adres = kalan satırlar birleştirilir. Etiket kelimeleri ("Adres:", "Tel:") atılır.

## Teknik notlar / riskler
- ZPL'de Türkçe karakter için `^CI28` (UTF-8) gerekir; ZD220'de gerçek yazıcıda denenmeden doğrulanamaz. README'ye "ilk basımda ğ ş ı İ ö ü ç kontrol et" notu.
- Tarayıcı yazdırma: `@media print` ile yalnız etiket, `@page` boyu ayar sabitinden. Sabit renk kodu yok, Tailwind sınıfları.
- Veritabanı yolu ana sistemde belirlenecek; geliştirmede ayrı `*.db` (gitignore'da).

## Uygulama sırası (skill'ler)
Bu tasarım onaylanınca `superpowers:writing-plans` ile adım planı → `superpowers:test-driven-development` (ayrıştırıcı, ZPL, init_schema çoklu işçi güvenliği) → `superpowers:verification-before-completion`. Frontend için `anthropic-skills:ui-ux-pro-max` yalnızca CLAUDE.md'ye uyduğu ölçüde.

## Doğrulama
- `python -m unittest discover tests`: ayrıştırıcı (düzgün ve dağınık 5+ WhatsApp örneği), ZPL çıktısı (Türkçe karakter, adet kadar kopya), `init_schema()` iki kez çağrılınca hata vermez, SQL parametreli.
- `python dev_run.py` ile Playwright: 390 px'te yatay kaydırma yok, açık/koyu tema, 1440 px; ürün seç → önizleme → basım isteği 200; sunucu hatasında Türkçe mesaj görünür.
- Gerçek yazıcı denemesi Alp'in bağlantısıyla, kullanıcı tarafında.

## REVİZYON 2: Telefondan basım ve yazıcı köprüsü (Windows, USB)

**Problem:** ZD220'de Wi-Fi/Bluetooth yok, USB ile dükkan bilgisayarına bağlı. Telefon (iPhone/Android) USB yazıcıya doğrudan basamaz; tarayıcı yazdırma da yalnız yazıcıya bağlı bilgisayarda çalışır. Sunucu da dükkandaki USB'ye erişemez.

**Çözüm: baskı kuyruğu + dükkan bilgisayarında çalışan "yazıcı köprüsü".**
```
Telefon/PC ekranı --"Yazıcıya gönder"--> Site (kuyruğa ZPL yazar)
Dükkan PC'deki köprü (her 2 sn) --> siteden sıradaki işi çeker --> Windows RAW ile USB ZD220'ye basar --> siteye "basıldı/hata" der
```
Site dışarıdan dükkan PC'sine bağlanmaz; köprü siteye bağlanır (port açmak/NAT/VPN gerekmez).

### Site tarafı (Flask modülüne eklenenler)
- Tablolar `init_schema()` içinde: `baski_kuyrugu(id, anahtar, tur, zpl, adet, durum['bekliyor'|'basiliyor'|'basildi'|'hata'], hata_mesaji, kullanici, zaman, guncelleme)`, `kopru_durumu(id=1, son_gorulme)`.
- `etiket_bas(zpl, anahtar, tur)` artık stub değil: kuyruğa yazar, `{"ok": True, "is_id": n}` döner (dış bağlantı değil, kendi tablomuz).
- Köprü uçları (`/api/etiket-ekrani/kopru/...`): `POST siradaki` (işi atomik "bekliyor→basiliyor" yapıp verir; SQLite `UPDATE ... RETURNING`, 3 işçide çift basım olmaz; 60 sn'den eski "basiliyor" tekrar kuyruğa döner), `POST sonuc` (`{is_id, ok, hata}`), her çağrı `son_gorulme` günceller. Kimlik: ortam değişkeni `KOPRU_ANAHTARI` ile başlık (`X-Kopru-Anahtari`); repoda yok. Not: bu uçlar köprü için oturumsuz çalışır, Alp ana sistemin yetki katmanında bu yolu muaf tutacak (README'de).
- Sayfa uç: `GET /api/etiket-ekrani/is/<id>` → durum; ekranda "Kuyrukta / Basılıyor / Basıldı / Hata: ..." gösterilir (polling, düz fetch). Köprü 15 sn'den uzun süredir görünmüyorsa ekranda Türkçe uyarı: "Yazıcı bilgisayarına bağlanılamıyor. Dükkandaki bilgisayarda köprü programı açık mı?" ve tarayıcı yazdırma önerilir.

### Köprü programı (`yazici_koprusu/`, dükkan Windows PC'de çalışır, siteye girmez)
- `yazici_koprusu/kopru.py`: httpx ile siteyi yoklar; `yazdir_ham(yazici_adi, zpl_bytes)` Windows `winspool.drv` (stdlib `ctypes`: OpenPrinter, StartDocPrinter datatype "RAW", WritePrinter) ile basar; **yeni kütüphane yok** (pywin32 kullanılmaz). Yazıcı fonksiyonu enjekte edilebilir, testte sahte yazıcı.
- Ayar: `config.json` (gitignore'da): `sunucu_adresi`, `anahtar`, `yazici_adi` (varsayılan "ZDesigner ZD220-203dpi ZPL"), `yoklama_saniye`. Örnek `config.ornek.json` repoda (anahtar boş).
- Hata olursa (yazıcı kapalı/kâğıt yok) `sonuc` ile Türkçe hata siteye gider, program çökmez, 5 sn sonra devam.
- `yazici_koprusu/baslat.bat` + README: Python 3.12 + `pip install httpx` kurulumu, Windows başlangıcına ekleme (Görev Zamanlayıcı), Zebra ZD220 Windows sürücüsü kurulumu ve "Yazıcı adı" bulma.
- Tarayıcı yazdırma (PC'den `window.print`) yedek olarak kalır.

### Ek testler / doğrulama
- `tests/test_kuyruk.py`: kuyruğa ekle → `siradaki` bir kez döner, ikinci çağrıda boş (çift basım yok); 60 sn zaman aşımı tekrar kuyruğa alır; `sonuc` durum günceller; yanlış/boş anahtar 401 Türkçe hata; `son_gorulme` güncellenir.
- `tests/test_kopru.py`: sahte sunucu yanıtı + sahte yazıcı ile: iş gelir → ham ZPL baytları yazıcıya gider → `sonuc ok` gönderilir; yazıcı hata fırlatınca `sonuc ok=false` ve program devam eder.
- Playwright: "Yazıcıya gönder" → durum "Kuyrukta" → sahte köprü işi alır → ekranda "Basıldı"; köprü kapalıyken uyarı görünür.
- Gerçek donanım denemesi (kullanıcı): Windows PC'de köprü + ZD220, telefondan basım, ğ ş ı İ kontrolü, 58x40 etiket hizası.

### Plana eklenen görevler (writing-plans planı güncellenecek)
- Task 3'te boyut 58x40 / ZPL ^PW464 ^LL320, dar satır kırma; `etiket_bas` kuyruğa yazar.
- Yeni **Task 4b**: kuyruk tabloları + köprü uçları + durum ucu.
- Yeni **Task 5b**: ekranda durum gösterimi ve köprü uyarısı.
- Yeni **Task 7**: `yazici_koprusu/` programı + testleri + Windows kurulum README'si.

## REVİZYON 3: Etiket görünümü (font, punto, kalın, hizalama) — resim olarak basım

**Context:** Şu an yazı tipi/boyut kodda sabit; önizleme Arial, yazıcı Zebra font 0 bastığı için ekranla çıktı birebir uyuşmuyor; sığmayan metin sessizce "..." ile kesiliyor (CLAUDE.md "hiçbir şey sessizce başarısız olmasın" kuralına aykırı, adres kesilmesi kolide en kötü hata). Kullanıcı kararları: etiket **resim olarak** basılsın; ayarlar: **Küçük/Normal/Büyük + isteğe bağlı punto**, **kalın aç/kapa**, **sola / ortala / iki yana yasla**.

### Mimari değişikliği
```
Tarayıcı: metni seçili font/punto/kalın/hizalamayla canvas'a çizer (464x320 nokta = 58x40 mm @203 dpi)
  -> 1-bit siyah/beyaz bitmap (bayt dizisi, base64)
  -> Önizleme = aynı canvas (basılanla birebir)
  -> "Yazdır (tarayıcı)": aynı bitmap 58x40 mm resim olarak yazdırılır
  -> "Yazıcıya gönder": sunucu bitmap'i ZPL ^GFA'ya çevirip baskı kuyruğuna yazar (köprü aynı kalır)
```
Metin→ZPL üretimi (`urun_etiketleri_olustur`, `koli_etiketi_olustur`, `zpl_uret`, `_yerlestir`) kalkar; tek yol: bitmap. `^CI28`/Türkçe karakter riski biter (harfler resimde).

### Ayarlar (ekranda, etiket sekmesinin üstünde)
- **Yazı tipi:** Normal (Noto Sans) / Dar (Noto Sans Condensed; uzun adresler için). Font dosyaları `static/fonts/` içine (OFL lisanslı, Türkçe karakter destekli; her cihazda aynı çıktı için sunucudan yüklenir; kod/daktilo fontu yok). Yeni kütüphane değil, varlık dosyası.
- **Boyut:** Küçük / Normal / Büyük / Özel. Başlangıç değerleri (ilk gerçek basımda ayarlanır): taban punto 8 / 10 / 13; Özel'de 6–40 punto kutusu. Satırlar tabana oranlı: ürün etiketi ad ×1.0, gramaj ×1.6; koli etiketi ad ×1.2, adres ×1.0, telefon ×1.1. (1 punto ≈ 2,82 nokta @203 dpi; 6 punto altı basılmaz.)
- **Kalın:** aç/kapa (gerçek bold yüz, 700). Etiket türüne göre varsayılan: ürün adı ve gramaj kalın, adres normal, ad kalın.
- **Hizalama:** Sola / Ortala / İki yana yasla (iki yana yasla: kaydırılan paragrafın son satırı hariç satırlar kelime aralığı açılarak her iki kenara yaslanır; tek satırlık metin sola yaslı kalır).
- **Varsayılanlar:** yeni tablo `etiket_ayarlari(tur, ayar_json, kullanici, zaman)` (ürün/koli için ayrı; telefondan da aynı ayar gelsin diye sunucuda). Uçlar: `GET/POST /api/etiket-ekrani/ayarlar`. "Varsayılan olarak kaydet" düğmesi; ayar değişikliği yalnız o basım için de geçerli olur.

### Sığmama davranışı (sessiz kesme kalkar)
Metin seçilen punto ile sığmazsa önce otomatik küçülür (alt sınır 7 punto); hâlâ sığmazsa önizlemede kırmızı çerçeve + "Metin etikete sığmıyor: yazıyı kısaltın veya boyutu küçültün" gösterilir ve **bu etiket için basım düğmeleri kilitlenir** (yanlış/eksik adres basılmaz).

### Dosyalar
- `static/etiket_yerlesim.js` (yeni, saf mantık, DOM yok): `satirlaraBol(metin, olc, genislik)`, `sigdir(parcalar, ayar, olc) -> {satirlar, sigdi, punto}`, `iki_yana_yasla(...)`; ölçüm fonksiyonu dışarıdan verilir (testte sahte ölçer, canvas'ta `measureText`). Hem tarayıcıda hem `node --test` altında çalışır (UMD).
- `static/etiket_ekrani.js`: ayar paneli, canvas çizimi, eşikleme (siyah/beyaz, anti-alias eşiği %50), bitmap paketleme (satır başına 58 bayt, 320 satır = 18560 bayt), tarayıcı yazdırma bitmap'ten, durum yoklaması aynı.
- `services/etiket_ekrani_service.py`: `bitmap_zpl_uret(bitmap_b64: str, kopya: int) -> str` (boyut != 18560 bayt ise `ValueError("Etiket resmi beklenen boyutta değil")`; `^XA^PW464^LL320^FO0,0^GFA,18560,18560,58,<HEX>^FS^PQ<kopya>^XZ`), `ayar_getir(tur)`, `ayar_kaydet(tur, ayar)` (alan doğrulama: punto 6–40, hizalama/yazı tipi listeden), tablo `etiket_ayarlari` `init_schema()` içinde. Kuyruk, köprü, ayrıştırıcı aynen kalır.
- `routes_etiket_ekrani.py`: `/onizleme` kalkar; `/bas` gövdesi `{anahtar, tur, etiketler: [{ozet, bitmap, kopya}]}` (aynı etiketten adet için tek bitmap + `kopya`; adet < 1 → 400 Türkçe); `/ayarlar` uçları eklenir.
- `templates/etiket_ekrani.html`: ayar paneli (mobilde sığan, ≥44 px düğmeler, ≥16 px giriş), `<canvas>` önizleme.
- Testler güncellenir: `tests/test_etiket_uret.py` yerine `tests/test_bitmap_zpl.py` + `tests/test_ayarlar.py`; `tests/test_rotalar.py` yeni `/bas` gövdesine; `tests/test_yerlesim.js` (`node --test`, node yeni paket gerektirmez).

### Doğrulama
- `python -m unittest discover tests` ve `node --test tests/test_yerlesim.js` yeşil.
- Birim: kalın aç → aynı metinde daha çok siyah piksel; ortala → sol/sağ boşluk eşit (±1 nokta); iki yana yasla → birden fazla satırlı metinde ara satırların ilk ve son mürekkep sütunu kenar boşluğuna eşit, son satır sola yaslı; punto 6 altı ve 40 üstü reddedilir; sığmayan metin `sigdi: false`; bitmap tam 18560 bayt; ZPL `^GFA,18560,18560,58`; yanlış boyutlu bitmap 400.
- Playwright: önizleme canvas'ı ile `/bas`'a giden bitmap piksel piksel aynı; Türkçe harfli ad (ğ ş ı İ ç ö ü) resimde dolu; sığmayan adres → kırmızı uyarı + düğmeler kilitli; her ayar değişikliğinde 390 px'te yatay kaydırma yok, açık/koyu tema; "Varsayılan olarak kaydet" sayfa yenilenince korunur.
- Gerçek ZD220 (kullanıcı): 58x40'a punto okunurluğu (8/10/13 ayarı), kenar boşlukları, baskı hızı (resim ~1-2 sn/etiket).

### Riskler / kararlar (benim)
- Resim basımı ZPL metinden yavaş; 58x40'ta kabul edilebilir.
- Font dosyası eklemek yeni varlık: Noto Sans ailesi (OFL). Onay istemezsen sistem fontuna düşülür ama cihazdan cihaza farklı çıkar; önermiyorum.
- Ayarlar sunucuda paylaşımlı; kimin değiştirdiği `kullanici` (şimdilik "test") ve `zaman` ile kayıtlı.
- Gramaj/ad oranları ve punto başlangıç değerleri tahmin; ilk basımdan sonra tek yerde (`etiket_yerlesim.js` sabitleri) ayarlanır.
