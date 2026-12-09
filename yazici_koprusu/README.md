# Yazıcı Köprüsü (dükkan Windows bilgisayarı)

Telefondan veya bilgisayardan "Yazıcıya gönder" denince etiket önce sitedeki baskı kuyruğuna yazılır.
Bu program dükkandaki bilgisayarda çalışır, kuyruğu her 2 saniyede bir kontrol eder ve işi USB'deki
Zebra ZD220'ye basar. Siteye dışarıdan dükkana bağlantı açılmaz; program siteye bağlanır.

## Kurulum (bir kez)
1. Zebra ZD220 USB ile bilgisayara takılı olsun, Zebra'nın **ZDesigner ZD220** Windows sürücüsü kurulu olsun.
2. Python 3.12 kurun (python.org, kurulumda "Add python.exe to PATH" işaretli olsun).
3. Komut satırında: `pip install httpx`
4. Bu `yazici_koprusu` klasörünü bilgisayara kopyalayın.
5. `config.ornek.json` dosyasını `config.json` olarak kopyalayın ve doldurun:
   - `sunucu_adresi`: sitenin adresi
   - `anahtar`: sitedeki `KOPRU_ANAHTARI` ile **aynı** değer (Alp verecek; repoya yazmayın)
   - `yazici_adi`: Windows "Yazıcılar ve tarayıcılar" ekranındaki yazıcı adı (aynen)
6. `baslat.bat` dosyasına çift tıklayın. "Köprü çalışıyor" yazısını görmelisiniz.

## Her açılışta kendiliğinden başlasın
Görev Zamanlayıcı > Temel görev oluştur > "Oturum açıldığında" > `baslat.bat` dosyasını seçin.

## Sorun giderme
- Ekranda "Yazıcı köprüsü bağlı değil" uyarısı: bilgisayar kapalı, internet yok veya program kapanmış.
- "Yazıcı bulunamadı": `config.json` içindeki `yazici_adi` Windows'taki adla birebir aynı olmalı.
- Türkçe harf (ğ ş ı İ ö ü ç) hatalı çıkarsa Alp'e/geliştiriciye haber verin; yazıcı ayarı gerekebilir.
