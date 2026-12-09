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
- Etiket boyu bilinmiyor: varsayılan 100x50 mm, README'de tek yerden ayar sabiti (`ETIKET_GENISLIK_MM`, `ETIKET_YUKSEKLIK_MM`).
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
