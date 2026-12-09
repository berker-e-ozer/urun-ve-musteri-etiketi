# Etiket Ekranı

Siparişten ürün adı + gramaj etiketi, koli için Ad Soyad / Adres / Telefon etiketi basar; WhatsApp'tan gelen
dağınık alıcı bilgisini düzenli hâle getirir. Etiket: Zebra ZD220, **58x40 mm** (203 dpi).

## Yerelde çalıştırma
```bash
pip install flask httpx
KOPRU_ANAHTARI=deneme python dev_run.py      # http://localhost:5000/etiket-ekrani
python -m unittest discover tests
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

## Etiket boyu
`services/etiket_ekrani_service.py` başında `ETIKET_GENISLIK_MM = 58`, `ETIKET_YUKSEKLIK_MM = 40`. Boyu değiştirirsen
satır karakter sınırlarını (`urun_etiketleri_olustur`, `koli_etiketi_olustur`) ve `static/etiket_ekrani.js`
başındaki nokta sabitlerini birlikte güncelle.

## İlk basımda kontrol et
ZPL, Türkçe karakter için `^CI28` (UTF-8) kullanır. İlk gerçek basımda **ğ ş ı İ ö ü ç Ğ Ş** harflerini ve etiketin
kenarlara hizasını kontrol et; bu gerçek yazıcı olmadan doğrulanamadı.

## API
`GET /etiket-ekrani` sayfa · `GET /api/etiket-ekrani/siparisler` · `POST /ayristir` · `POST /onizleme` ·
`POST /bas` · `GET /is/<id>` · köprü: `POST /kopru/siradaki`, `POST /kopru/sonuc`. Hatada `{"error": "..."}`.
