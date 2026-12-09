# Etiket Ekranı

Siparişten ürün adı + gramaj etiketi, koli için Ad Soyad / Adres / Telefon etiketi basar; dükkandan alınıp başkasına gönderilen siparişlerin
dağınık (WhatsApp vb.) alıcı bilgisini düzenli hâle getirir. Etiket: Zebra ZD220, **58x40 mm** (203 dpi). Etiket tarayıcıda **resim olarak** çizilir; önizlemedeki resim yazıcıya giden ve
tarayıcıdan yazdırılan resimle aynıdır.

## Yerelde çalıştırma
```bash
pip install flask httpx
KOPRU_ANAHTARI=deneme python dev_run.py      # http://localhost:5000/etiket-ekrani
python -m unittest discover tests
node --test tests/test_yerlesim.js            # yerleşim mantığı (yeni paket gerekmez)
```

## Nasıl basılır
- **Yazdır (tarayıcı):** yalnız yazıcının bağlı olduğu bilgisayarda çalışır.
- **Yazıcıya gönder:** etiket baskı kuyruğuna yazılır (`baski_kuyrugu` tablosu). Dükkandaki Windows bilgisayarda
  çalışan `yazici_koprusu/` programı kuyruğu alıp USB'deki ZD220'ye basar. Telefondan (iPhone/Android) basım böyle
  çalışır. Kurulum: `yazici_koprusu/README.md`.

## Alp'in bağlayacağı / güncelleyeceği yerler
| Yer | Ne yapılacak |
|---|---|
| `services/etiket_ekrani_service.py: siparisleri_getir()` | Sahte veri yerine gerçek siparişleri döndür. Sipariş biçimi `sahte_veri.json` gibi olmalı. |
| Sipariş alanları | Mevcut alanlara ek olarak şunlar **bizim tahminimiz**: `urunler: [{ad, gramaj, adet}]` (Shopify ürün adı + varyant), `telefon`, `kargo.adres`. Sistemde başka isimle duruyorsa `siparisleri_getir()` içinde eşle. |
| `kullanici` | Şimdilik `"test"` yazılıyor (`basim_kaydet`, `kuyruga_ekle`, `etiket_bas`). Giriş yapan kullanıcıyı ver. |
| `showLoading(...)` / `hideLoading()` | Ana sistemdeki gerçekleri kullanılır; `templates/base.html` yalnız geliştirme içindir. |
| `base.html` | Gerçek `base.html` kullanılacak (Tailwind, Phosphor, tema). Şablon yalnız `content` bloğunu doldurur. |
| Blueprint | `routes_etiket_ekrani.bp` ana uygulamaya kaydedilecek; `init_schema()` açılışta çağrılacak. `dev_run.py` ana sistemde kullanılmaz. |
| Veritabanı yolu | `ETIKET_DB_YOLU` ortam değişkeni (varsayılan `etiket_ekrani.db`). |
| Köprü anahtarı | `KOPRU_ANAHTARI` ortam değişkeni; dükkan bilgisayarındaki köprü `config.json`'da aynı değeri kullanır. |
| Yetki muafiyeti | `/api/etiket-ekrani/kopru/siradaki` ve `/kopru/sonuc` köprü programı içindir ve oturum açmaz; ana sistemin giriş/yetki katmanında bu iki yol muaf tutulmalı (kimliği `X-Kopru-Anahtari` başlığı doğrular). |

## Yazı ayarları
Ekrandan: yazı tipi (Normal / Dar), boyut (Küçük 8 / Normal 10 / Büyük 13 punto / Özel 6-40 punto), kalın aç/kapa,
hizalama (sola / ortala / iki yana yasla). "Varsayılan olarak kaydet" ürün ve koli etiketi için ayrı ayrı sunucuda
saklanır (`etiket_ayarlari` tablosu), telefon ve bilgisayar aynı varsayılanı görür.
- Yazı sığmazsa önce 7 puntoya kadar otomatik küçülür (ekranda yazar). Yine sığmazsa etiket kırmızı olur ve
  **basım kilitlenir**; metin sessizce kesilmez.
- Gramaj, ürün adının 1,6 katı punto; koli etiketinde ad 1,2, telefon 1,1 kat. Sabitler `static/etiket_ekrani.js`
  ve `static/etiket_yerlesim.js` içinde; ilk gerçek basımdan sonra buradan ayarlanır.
- Fontlar `static/fonts/` içinde (Noto Sans, Roboto Condensed; SIL Open Font License, lisanslar yanlarında).
  Fontlar sunucudan yüklendiği için her cihazda aynı çıktı alınır.

## Etiket boyu
Etiket boyu: `services/etiket_ekrani_service.py` içinde `ETIKET_GENISLIK_MM = 58`, `ETIKET_YUKSEKLIK_MM = 40`;
tarayıcı tarafında `static/etiket_yerlesim.js` başındaki `GENISLIK = 464`, `YUKSEKLIK = 320` (nokta). Boyutu
değiştirirsen ikisini birlikte güncelle (203 dpi: 1 mm = 8 nokta). Resim `^GFA` ile gönderilir.

## İlk basımda kontrol et
Türkçe harfler resimde olduğu için yazıcı kodlaması sorun çıkarmaz. Gerçek ZD220'de şunlara bak: punto okunurluğu
(8 / 10 / 13), kenar boşlukları, yazının kesilmemesi, baskı hızı (resim, metinden biraz yavaştır), kalın yazının
dolgunluğu.

## API
`GET /etiket-ekrani` sayfa · `GET /api/etiket-ekrani/siparisler` · `POST /ayristir` ·
`POST /bas` (etiket resimleri) · `GET/POST /ayarlar` · `GET /is/<id>` · köprü: `POST /kopru/siradaki`, `POST /kopru/sonuc`. Hatada `{"error": "..."}`.
