# Proje Kuralları

## Teknoloji (bunların dışına çıkma)
- Python 3.12, Flask 3, HTTP istemci olarak httpx (requests değil).
- Sayfalar Jinja2 şablonu; her sayfa `{% extends "base.html" %}` ile başlar ve yalnızca
  `{% block content %}` içini doldurur. Menü, üst çubuk ve tema base.html'den gelir. Geliştirirken
  kendime basit bir base.html yapabilirim; içeri alınınca gerçeği kullanılacak.
- Stil: Tailwind sınıfları (base.html'de CDN'den geliyor). İkon: Phosphor Icons.
- JS: düz JavaScript + fetch. React, Vue, jQuery, npm, derleme adımı YOK.
- Veritabanı: SQLite. Yalnızca yeni tablolar.
- Yeni bir kütüphane gerekiyorsa ekleme, önce bana sor.

## Dosya yapısı (<modul> = kısa Türkçe ad, ör. etiket_ekrani)
```
services/<modul>_service.py   # bütün iş mantığı ve SQL
routes_<modul>.py             # Flask Blueprint: bp = Blueprint("<modul>", __name__); yalnız istek al / cevap dön
templates/<modul>.html
static/<modul>.js             # gerekirse
tests/                        # sahte veriyle testler
sahte_veri.json
README.md
```
- Kendi `app = Flask()` sunucunu ana kodun içine kurma. Yerelde çalıştırmak için ayrı bir `dev_run.py` olabilir.
- URL: sayfa `/<modul-adi>`, veri uçları `/api/<modul-adi>/...`; JSON döner, hatada
  `{"error": "anlaşılır Türkçe mesaj"}` + uygun HTTP kodu.
- Fonksiyon, değişken, tablo adları Türkçe ama Türkçe karaktersiz (`siparis_listesi`, `etiket_bas`).
  Ekrandaki her yazı Türkçe.

## Veri
- Sipariş verisini kendin çekme. Tek bir `siparisleri_getir()` fonksiyonu olsun; geliştirmede
  `sahte_veri.json`'u döndürsün. Alp içeri alırken sadece bu fonksiyonu gerçeğine bağlayacak.
- Sahte sipariş biçimi (sistemdeki biçim bu, alan adlarını değiştirme):
  ```json
  {"anahtar": "shopify:1001", "no": "#9001", "musteri": "Ayşe Yılmaz", "alici": "",
   "tarih": "2026-11-12T10:15:00+03:00", "kargo": {"firma": "Yurtiçi", "il": "Ankara", "ilce": "Çankaya"}}
  ```
  `anahtar` siparişin kimliğidir (`shopify:<id>` ya da dükkan siparişi için `elden:<id>`); kendi
  tablolarında siparişe bununla bağlan.
- Shopify'a, Yurtiçi'ne, yazıcıya ya da başka bir dış servise doğrudan bağlanma. Bu tür işler için
  boş "bağlantı" fonksiyonu yaz (ör. `etiket_bas(anahtar) -> {"ok": True}`), README'de listele;
  Alp sistemdeki gerçeğine bağlayacak.
- Uydurma isimler kullan, gerçek müşteri adı / telefonu / adresi asla koda veya teste girmesin.

## Veritabanı kuralları
- Tabloları `CREATE TABLE IF NOT EXISTS` ile, hepsi tek bir `init_schema()` fonksiyonunda.
- Sonradan `ALTER TABLE ... ADD COLUMN` yazarsan try/except ile sar, "duplicate column" hatasını yut
  (sunucu 3 işçiyle aynı anda açılıyor, biri hata verirse sistem çöker).
- Global değişkende / bellekte durum tutma; 3 işçi birbirini görmez. Kalıcı her şey veritabanında.
- Her kayıtta kim ve ne zaman alanları (`kullanici`, `zaman`). Kullanıcıyı Alp bağlayacak; şimdilik `"test"`.
- SQL her zaman `?` parametreleriyle, metin birleştirerek değil.
- Mevcut tablolara dokunma, değiştirme, silme.

## Ekran kuralları
- Önce telefon: elemanlar iPhone'dan kullanıyor. 390 px'te yatay kaydırma olmasın, düğmeler parmakla
  rahat basılsın, yazı kutularında yazı en az 16 px (iPhone yakınlaştırmasın). 1440 px masaüstünde de düzgün.
- Açık ve koyu temada okunur olsun. Sabit renk kodu (`#fff` gibi) yazma, Tailwind renk sınıfları kullan.
- Uzun süren her işlemde (basım, kaydetme) düğme "⏳ ..." olsun ve tekrar basılamasın; ayrıca
  `showLoading('yapılan iş')` / `hideLoading()` çağır. Bunlar sistemde hazır, kendi yükleniyor
  animasyonunu yazma; geliştirirken bu ikisini boş fonksiyon olarak tanımla.
- Sunucu hata dönerse ekranda Türkçe, anlaşılır mesaj göster. Hiçbir şey sessizce başarısız olmasın.
- Daktilo / kod yazı tipi kullanma.
- Kullanıcı verisini innerHTML ile basıyorsan HTML kaçır (escape).

## Yasaklar
- Repoya şifre, API anahtarı, jeton koyma. `.gitignore`'da `.env`, `*.db`, `config.json` olsun.
- Kendi giriş / şifre / kullanıcı sistemini yazma; giriş ve yetki ana sistemde hazır.
- Sorulmadan kapsam genişletme: istenmeyen özellik ekleme, istenen davranışı değiştirme.

## Skill zorunluluğu
- Her işlemde gereken skiller kullanılmadan işlem yapılmayacak. Önce işe uyan skill'i çağır, sonra işe başla.
