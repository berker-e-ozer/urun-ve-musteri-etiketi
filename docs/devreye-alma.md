# Devreye alma kontrol listesi

Site tarafı kurulu. Kalan: yazıcı köprüsünü dükkan bilgisayarına kurmak ve ilk baskıyı kontrol etmek.

## A. Alp'ten teyit
1. `KOPRU_ANAHTARI` ortam değişkeni tanımlı mı? Değeri güvenli yoldan alın (repoya veya açık mesaja yazmayın).
2. `/api/etiket-ekrani/kopru/siradaki` ve `/api/etiket-ekrani/kopru/sonuc` giriş kontrolünden muaf mı? Köprü giriş yapmaz.
3. Sunucudaki SQLite sürümü 3.35 veya üstü mü? (Baskı kuyruğu `UPDATE ... RETURNING` kullanır.)
4. `/etiket-ekrani` sayfası menüde mi, `init_schema()` açılışta çalışıyor mu?

## B. Köprüyü sunucuya karşı doğrula (dükkana gitmeden)
Yanlış anahtarla çağrı 401 ve `{"error": "Köprü anahtarı geçersiz"}` dönmeli. Giriş sayfası veya yönlendirme dönerse yol muaf değildir.

```bash
curl -i -X POST https://www.capsillium.com/api/etiket-ekrani/kopru/siradaki -H "X-Kopru-Anahtari: yanlis"
```

Doğru anahtarla `{"is": null}` dönmeli (kuyrukta iş varsa o iş döner):

```bash
curl -i -X POST https://www.capsillium.com/api/etiket-ekrani/kopru/siradaki -H "X-Kopru-Anahtari: BURAYA_GERCEK_ANAHTAR"
```

## C. Dükkan Windows bilgisayarı
1. ZDesigner ZD220 sürücüsü kurulu, yazıcı USB'de ve açık. "Yazıcılar ve tarayıcılar"daki adı aynen not edin.
2. Python 3.12 kurun (kurulumda "Add python.exe to PATH" işaretli olsun), sonra:

```bash
pip install httpx
```

3. `yazici_koprusu` klasörünü (zip) açın. `config.ornek.json` dosyasını `config.json` olarak kopyalayın ve doldurun:
   - `sunucu_adresi`: `https://www.capsillium.com`
   - `anahtar`: Alp'in verdiği değer
   - `yazici_adi`: Windows'taki yazıcı adı, birebir
4. `baslat.bat` dosyasına çift tıklayın. "Köprü çalışıyor" yazısı görünmeli.
5. Her açılışta başlaması için Görev Zamanlayıcı > Temel görev > "Oturum açıldığında" > `baslat.bat`.

## D. İlk baskı
- Rulo gerçekten 58x40 mm mi? Farklıysa söyleyin: `ETIKET_GENISLIK_MM` / `ETIKET_YUKSEKLIK_MM` ve `static/etiket_yerlesim.js` içindeki `GENISLIK` / `YUKSEKLIK` birlikte değişir.
- Yazıcı etiket aralığını tanımıyor veya etiket kayıyorsa ZD220'de ortam kalibrasyonu yapın (Feed tuşu).
- Sırayla: bir ürün etiketi, bir koli etiketi, sonra telefondan bir etiket basın.
- Kontrol: okunurluk (8 / 10 / 13 punto), kenar boşlukları, yazının kesilmemesi, ğ ş ı İ ö ü ç, kalın yazının dolgunluğu, baskı hızı.
- Sorun olursa etiketin fotoğrafını ve ekrandaki yazı ayarlarını gönderin. Punto ve oranlar tek yerden ayarlanır.

## Bilinen test edilmemiş noktalar
Windows `winspool` ile gerçek ham baskı ve "Yazdır (tarayıcı)" penceresi gerçek donanımda denenmedi. İlk hata büyük olasılıkla yazıcı adı veya anahtardan çıkar.
