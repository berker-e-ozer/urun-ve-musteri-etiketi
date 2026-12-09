// Etiket ekrani: duz JavaScript + fetch. Etiket tarayicida resim olarak cizilir; yazdirilan resim
// onizlemedeki resimle aynidir. Kullanici verisi hep textContent / canvas ile basilir (innerHTML yok).
(function () {
  'use strict';

  var Y = window.EtiketYerlesim;
  var durum = {
    siparis: null, sekme: 'urun', siparisler: [], yoklama: null, zamanlayici: null,
    ayarlar: { urun: null, koli: null }, etiketler: [], yazdirilabilir: false, fontlarHazir: false
  };
  var AILELER = { normal: 'EtiketNormal', dar: 'EtiketDar' };

  function $(id) { return document.getElementById(id); }

  function el(etiket, ozellikler, metin) {
    var e = document.createElement(etiket);
    Object.keys(ozellikler || {}).forEach(function (k) {
      if (k === 'class') { e.className = ozellikler[k]; } else { e.setAttribute(k, ozellikler[k]); }
    });
    if (metin !== undefined && metin !== null) { e.textContent = metin; }
    return e;
  }

  // ---- Hata gosterimi: hicbir sey sessizce basarisiz olmasin ----
  function hataGoster(mesaj) {
    var kutu = $('uyari');
    kutu.textContent = mesaj;
    kutu.classList.remove('hidden');
    kutu.scrollIntoView({ block: 'nearest' });
  }
  function hataTemizle() { $('uyari').classList.add('hidden'); }

  function istek(url, govde) {
    var secenekler = govde === undefined ? {} : {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(govde)
    };
    return fetch(url, secenekler).then(function (yanit) {
      return yanit.json().catch(function () { return {}; }).then(function (veri) {
        if (!yanit.ok) { throw new Error(veri.error || 'Sunucudan beklenmeyen bir cevap geldi (' + yanit.status + ')'); }
        return veri;
      });
    }, function () {
      throw new Error('Sunucuya ulaşılamadı. İnternet bağlantınızı kontrol edin.');
    });
  }

  // Uzun sureli islem: dugme "⏳ ..." olur, tekrar basilamaz, yukleniyor animasyonu acilir.
  function mesgul(dugme, isAdi, islem) {
    if (dugme.disabled) { return Promise.resolve(); }
    var eski = dugme.textContent;
    dugme.disabled = true;
    dugme.dataset.mesgul = '1';
    dugme.textContent = '⏳ ...';
    showLoading(isAdi);
    hataTemizle();
    return Promise.resolve().then(islem).catch(function (h) { hataGoster(h.message); }).then(function () {
      hideLoading();
      delete dugme.dataset.mesgul;
      dugme.textContent = eski;
      dugmeleriGuncelle();
    });
  }

  function dugmeleriGuncelle() {
    ['dugme-tarayici', 'dugme-yazici'].forEach(function (id) {
      var d = $(id);
      d.disabled = !durum.yazdirilabilir || !!d.dataset.mesgul;
    });
  }

  // ---- Siparis listesi ----
  function tarihYaz(iso) {
    var t = new Date(iso);
    return isNaN(t) ? '' : t.toLocaleString('tr-TR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
  }

  function siparisleriCiz() {
    var liste = $('siparis-listesi');
    liste.textContent = '';
    durum.siparisler.forEach(function (sp) {
      var d = el('button', { type: 'button', class: 'siparis-dugme flex min-h-12 items-center justify-between gap-2 rounded-lg border border-gray-300 p-2 text-left text-base dark:border-gray-600' });
      d.appendChild(el('span', { class: 'font-medium' }, sp.no + ' · ' + sp.musteri));
      d.appendChild(el('span', { class: 'text-sm text-gray-500 dark:text-gray-400' }, tarihYaz(sp.tarih)));
      d.addEventListener('click', function () { siparisSec(sp); });
      d.dataset.anahtar = sp.anahtar;
      liste.appendChild(d);
    });
  }

  function siparisSec(sp) {
    durum.siparis = sp;
    document.querySelectorAll('.siparis-dugme').forEach(function (d) {
      var secili = d.dataset.anahtar === sp.anahtar;
      d.classList.toggle('border-blue-600', secili);
      d.classList.toggle('bg-blue-50', secili);
      d.classList.toggle('dark:bg-blue-950', secili);
    });
    $('secili-siparis').textContent = 'Seçili: ' + sp.no + ' · ' + sp.musteri;
    kalemleriCiz(sp.urunler || []);
    var k = sp.kargo || {};
    var yer = [k.ilce, k.il].filter(Boolean).join(' / ');
    $('koli-ad').value = sp.alici || sp.musteri || '';
    $('koli-adres').value = [k.adres, yer].filter(Boolean).join(' ');
    $('koli-telefon').value = sp.telefon || '';
    yenile();
  }

  // ---- Urun kalemleri ----
  function kalemSatiri(kalem, serbest) {
    var satir = el('div', { class: 'kalem-satiri rounded-lg border border-gray-300 p-2 dark:border-gray-600' });
    var ust = el('label', { class: 'mb-2 flex min-h-12 items-center gap-3 text-base' });
    var kutu = el('input', { type: 'checkbox', class: 'kalem-sec h-6 w-6' });
    kutu.checked = true;
    ust.appendChild(kutu);
    ust.appendChild(el('span', { class: 'font-medium' }, serbest ? 'Liste dışı / serbest yazı' : 'Etikete dahil et'));
    satir.appendChild(ust);
    var alanlar = el('div', { class: 'grid grid-cols-6 gap-2' });
    function alan(sinif, ad, tip, deger, kolon) {
      var kap = el('div', { class: kolon });
      kap.appendChild(el('span', { class: 'mb-1 block text-xs text-gray-500 dark:text-gray-400' }, ad));
      var giris = el('input', { type: tip, class: sinif + ' min-h-12 w-full rounded-lg border border-gray-400 bg-white p-2 text-base text-gray-900 dark:border-gray-500 dark:bg-gray-800 dark:text-gray-100' });
      giris.value = deger;
      if (tip === 'number') { giris.min = '1'; giris.step = '1'; giris.inputMode = 'numeric'; }
      kap.appendChild(giris);
      alanlar.appendChild(kap);
    }
    alan('kalem-ad', 'Ürün adı / yazı', 'text', kalem.ad || '', 'col-span-6');
    alan('kalem-gramaj', 'Gramaj', 'text', kalem.gramaj || '', 'col-span-4');
    alan('kalem-adet', 'Adet', 'number', String(kalem.adet || 1), 'col-span-2');
    satir.appendChild(alanlar);
    if (serbest) {
      var sil = el('button', { type: 'button', class: 'mt-2 flex min-h-12 items-center gap-2 rounded-lg px-2 text-base text-red-700 dark:text-red-300' });
      sil.appendChild(el('i', { class: 'ph ph-trash text-xl' }));
      sil.appendChild(document.createTextNode(' Kaldır'));
      sil.addEventListener('click', function () { satir.remove(); yenile(); });
      satir.appendChild(sil);
    }
    return satir;
  }

  function kalemleriCiz(urunler) {
    var liste = $('kalem-listesi');
    liste.textContent = '';
    urunler.forEach(function (u) { liste.appendChild(kalemSatiri(u, false)); });
  }

  // ---- Ayar paneli ----
  function ayarTuru() { return durum.sekme === 'koli' ? 'koli' : 'urun'; }

  function ayarPaneliniDoldur() {
    var ayar = durum.ayarlar[ayarTuru()];
    if (!ayar) { return; }
    $('ayar-baslik').textContent = ayarTuru() === 'urun' ? '(ürün etiketi)' : '(koli etiketi)';
    $('ayar-yazitipi').value = ayar.yaziTipi;
    $('ayar-kalin').checked = !!ayar.kalin;
    $('ayar-punto').value = ayar.punto === null || ayar.punto === undefined ? '' : String(ayar.punto);
    ayarGorunumunuGuncelle(ayar);
  }

  function ayarGorunumunuGuncelle(ayar) {
    $('ayar-punto-kap').classList.toggle('hidden', ayar.boyut !== 'ozel');
    function sec(sinif, ozellik, deger) {
      document.querySelectorAll(sinif).forEach(function (d) {
        var secili = d.dataset[ozellik] === deger;
        d.classList.toggle('bg-blue-600', secili);
        d.classList.toggle('text-white', secili);
        d.classList.toggle('border-blue-600', secili);
        d.setAttribute('aria-pressed', secili ? 'true' : 'false');
      });
    }
    sec('.ayar-boyut', 'boyut', ayar.boyut);
    sec('.ayar-hizalama', 'hizalama', ayar.hizalama);
  }

  function ayarOku() {
    var ayar = durum.ayarlar[ayarTuru()];
    return {
      yaziTipi: $('ayar-yazitipi').value, boyut: ayar.boyut, hizalama: ayar.hizalama,
      kalin: $('ayar-kalin').checked,
      punto: ayar.boyut === 'ozel' && $('ayar-punto').value !== '' ? Number($('ayar-punto').value) : null
    };
  }

  function ayarDegisti() {
    var ayar = ayarOku();
    durum.ayarlar[ayarTuru()] = ayar;
    ayarGorunumunuGuncelle(ayar);
    yenile();
  }

  // ---- Sekmeler ----
  function sekmeGoster(ad) {
    durum.sekme = ad;
    ['urun', 'koli', 'whatsapp'].forEach(function (s) {
      $('sekme-' + s).classList.toggle('hidden', s !== ad);
    });
    document.querySelectorAll('.sekme-dugme').forEach(function (d) {
      var secili = d.dataset.sekme === ad;
      d.classList.toggle('bg-white', secili);
      d.classList.toggle('dark:bg-gray-600', secili);
      d.classList.toggle('shadow', secili);
    });
    var etiketSekmesi = ad !== 'whatsapp';
    $('islem-cubugu').classList.toggle('hidden', !etiketSekmesi);
    $('ayar-paneli').classList.toggle('hidden', !etiketSekmesi);
    $('onizleme-alani').classList.toggle('hidden', !etiketSekmesi);
    ayarPaneliniDoldur();
    yenile();
  }

  // ---- Etiket cizimi: ZPL'e giden resimle ayni ----
  function fontlariYukle() {
    var parcalar = [];
    Object.keys(AILELER).forEach(function (a) {
      ['400', '700'].forEach(function (agirlik) {
        parcalar.push(document.fonts.load(agirlik + ' 24px ' + AILELER[a], 'ĞğİıŞşÇçÖöÜü'));
      });
    });
    return Promise.all(parcalar);
  }

  // Etiket resmi: siyah mürekkep beyaz kağıt (fiziksel etiket; ekran temasından bağımsız).
  function etiketOlustur(bloklar, ayar) {
    var kanvas = document.createElement('canvas');
    kanvas.width = Y.GENISLIK;
    kanvas.height = Y.YUKSEKLIK;
    var c = kanvas.getContext('2d', { willReadFrequently: true });
    var aile = AILELER[ayar.yaziTipi] || AILELER.normal;
    function fontAyarla(pn, kalin) { c.font = (kalin ? '700 ' : '400 ') + pn + 'px ' + aile; }
    var sonuc = Y.sigdir(bloklar, ayar, function (m, pn, kalin) { fontAyarla(pn, kalin); return c.measureText(m).width; });
    c.fillStyle = 'white';
    c.fillRect(0, 0, Y.GENISLIK, Y.YUKSEKLIK);
    c.fillStyle = 'black';
    c.textBaseline = 'top';
    sonuc.satirlar.forEach(function (s) {
      fontAyarla(s.puntoNokta, s.kalin);
      var ust = s.y + Math.round((s.satirYuksekligi - s.puntoNokta) / 2);
      s.parcalar.forEach(function (p) { c.fillText(p.metin, p.x, ust); });
    });
    var bayt = Y.bitmapPaketle(c.getImageData(0, 0, Y.GENISLIK, Y.YUKSEKLIK).data, Y.GENISLIK, Y.YUKSEKLIK);
    return { bayt: bayt, sonuc: sonuc };
  }

  // 1-bit paketten (yazicidaki gibi) goruntu: onizleme ve tarayici baskisi bundan cizilir.
  function bitKanvasi(bayt) {
    var kanvas = document.createElement('canvas');
    kanvas.width = Y.GENISLIK;
    kanvas.height = Y.YUKSEKLIK;
    var c = kanvas.getContext('2d');
    var goruntu = c.createImageData(Y.GENISLIK, Y.YUKSEKLIK);
    var satirBayt = Y.GENISLIK / 8;
    for (var y = 0; y < Y.YUKSEKLIK; y++) {
      for (var x = 0; x < Y.GENISLIK; x++) {
        var koyu = bayt[y * satirBayt + (x >> 3)] & (0x80 >> (x & 7));
        var i = (y * Y.GENISLIK + x) * 4;
        var deger = koyu ? 0 : 255;
        goruntu.data[i] = deger; goruntu.data[i + 1] = deger; goruntu.data[i + 2] = deger; goruntu.data[i + 3] = 255;
      }
    }
    c.putImageData(goruntu, 0, 0);
    return kanvas;
  }

  function base64Yap(bayt) {
    var metin = '';
    for (var i = 0; i < bayt.length; i += 8192) {
      metin += String.fromCharCode.apply(null, bayt.subarray(i, i + 8192));
    }
    return btoa(metin);
  }

  // Ekrandaki alanlardan etiket tanimlari: {ozet, bloklar, kopya, hata}
  function etiketTanimlari() {
    if (durum.sekme === 'koli') {
      var ad = $('koli-ad').value, adres = $('koli-adres').value, tel = $('koli-telefon').value;
      if (![ad, adres, tel].some(function (m) { return m.trim(); })) {
        return { bilgi: 'Koli etiketi için en az bir bilgi girin', liste: [] };
      }
      return { bilgi: '', liste: [{
        ozet: [ad, adres, tel].filter(function (m) { return m.trim(); }).join(' / '),
        bloklar: [{ metin: ad, oran: 1.2 }, { metin: adres, oran: 1 }, { metin: tel, oran: 1.1 }], kopya: 1, hata: ''
      }] };
    }
    var liste = [];
    document.querySelectorAll('.kalem-satiri').forEach(function (s) {
      if (!s.querySelector('.kalem-sec').checked) { return; }
      var adMetni = s.querySelector('.kalem-ad').value.trim();
      var gramaj = s.querySelector('.kalem-gramaj').value.trim();
      var adetMetni = s.querySelector('.kalem-adet').value.trim();
      var adet = Number(adetMetni);
      var hata = '';
      if (!adMetni) { hata = 'Ürün adı boş olamaz'; }
      else if (adetMetni === '' || !isFinite(adet) || adet < 1 || Math.floor(adet) !== adet) { hata = 'Adet 1 veya daha büyük bir sayı olmalı'; }
      else if (adet > 200) { hata = 'Adet çok büyük (en fazla 200)'; }
      liste.push({
        ozet: [adMetni, gramaj].filter(Boolean).join(' '),
        bloklar: [{ metin: adMetni, oran: 1 }, { metin: gramaj, oran: 1.6 }], kopya: adet, hata: hata
      });
    });
    return { bilgi: liste.length ? '' : 'Etiket için en az bir ürün seçin', liste: liste };
  }

  function kart(sinif, ...cocuklar) {
    var k = el('div', { class: 'onizleme-karti rounded-xl border p-2 ' + sinif });
    cocuklar.forEach(function (c) { k.appendChild(c); });
    return k;
  }

  function onizlemeyiCiz() {
    var liste = $('onizleme-listesi');
    liste.textContent = '';
    durum.etiketler = [];
    $('ayar-hata').classList.add('hidden');
    var tanim = etiketTanimlari();
    var ayar;
    try { ayar = Y.ayarDogrula(ayarOku()); }
    catch (h) {
      $('ayar-hata').textContent = h.message;
      $('ayar-hata').classList.remove('hidden');
      durum.yazdirilabilir = false;
      $('onizleme-adet').textContent = '';
      dugmeleriGuncelle();
      return;
    }
    var hepsiUygun = tanim.liste.length > 0;
    var toplam = 0;
    if (tanim.bilgi) { liste.appendChild(el('p', { class: 'text-sm text-gray-600 dark:text-gray-300' }, tanim.bilgi)); }
    tanim.liste.forEach(function (t) {
      if (t.hata) {
        hepsiUygun = false;
        liste.appendChild(kart('border-red-400 bg-red-50 text-red-800 dark:border-red-700 dark:bg-red-950 dark:text-red-200',
          el('p', { class: 'text-sm font-medium' }, (t.ozet || 'Etiket') + ': ' + t.hata)));
        return;
      }
      var e = etiketOlustur(t.bloklar, ayar);
      var resim = bitKanvasi(e.bayt);
      resim.className = 'etiket-resmi w-full max-w-md rounded bg-white ring-1 ring-gray-400';
      resim.setAttribute('aria-label', 'Etiket önizlemesi: ' + t.ozet);
      var notlar = [];
      var sinif = 'border-gray-300 dark:border-gray-700';
      if (!e.sonuc.sigdi) {
        hepsiUygun = false;
        sinif = 'border-red-500 bg-red-50 dark:border-red-600 dark:bg-red-950';
        notlar.push(el('p', { class: 'mt-1 text-sm font-medium text-red-700 dark:text-red-300' },
          'Metin etikete sığmıyor: yazıyı kısaltın veya boyutu küçültün. Bu etiket basılamaz.'));
      } else if (e.sonuc.kuculdu) {
        notlar.push(el('p', { class: 'mt-1 text-sm text-amber-700 dark:text-amber-300' },
          'Yazı sığması için ' + e.sonuc.punto + ' puntoya küçültüldü.'));
      }
      notlar.push(el('p', { class: 'mt-1 text-sm text-gray-600 dark:text-gray-300' }, t.kopya + ' adet'));
      liste.appendChild(kart.apply(null, [sinif, resim].concat(notlar)));
      durum.etiketler.push({ ozet: t.ozet, bayt: e.bayt, kopya: t.kopya, resim: resim });
      toplam += t.kopya;
    });
    $('onizleme-adet').textContent = toplam ? '(' + toplam + ' etiket)' : '';
    durum.yazdirilabilir = hepsiUygun && durum.etiketler.length > 0;
    dugmeleriGuncelle();
  }

  // Alan degisince kisa gecikmeyle yeniden ciz (her tus vurusunda degil)
  function yenile() {
    clearTimeout(durum.zamanlayici);
    durum.zamanlayici = setTimeout(function () {
      if (!durum.fontlarHazir || durum.sekme === 'whatsapp') { return; }
      try { onizlemeyiCiz(); } catch (h) { hataGoster('Önizleme hazırlanamadı: ' + h.message); }
    }, 120);
  }

  // ---- Tarayici ile yazdirma: ayni resim, 58x40 mm ----
  function tarayicidanYazdir() {
    if (!durum.yazdirilabilir) { throw new Error('Etiketlerde düzeltilecek yerler var, önizlemeye bakın.'); }
    return new Promise(function (coz) {
      var cerceve = document.createElement('iframe');
      cerceve.style.cssText = 'position:fixed;width:0;height:0;border:0;visibility:hidden';
      document.body.appendChild(cerceve);
      var doc = cerceve.contentDocument;
      var stil = doc.createElement('style');
      stil.textContent = '@page{size:58mm 40mm;margin:0}html,body{margin:0;padding:0}' +
        'img{display:block;width:58mm;height:40mm;page-break-after:always;break-after:page;image-rendering:pixelated}';
      doc.head.appendChild(stil);
      durum.etiketler.forEach(function (e) {
        var adres = e.resim.toDataURL('image/png');
        for (var i = 0; i < e.kopya; i++) {
          var img = doc.createElement('img');
          img.src = adres;
          doc.body.appendChild(img);
        }
      });
      setTimeout(function () {
        cerceve.contentWindow.focus();
        cerceve.contentWindow.print();
        setTimeout(function () { cerceve.remove(); }, 60000);
        coz();
      }, 150);
    });
  }

  // ---- Yaziciya gonder (baski kuyrugu) ----
  function baskiDurumuYaz(metin) {
    var k = $('baski-durumu');
    k.textContent = metin;
    k.classList.remove('hidden');
  }

  function koprUyarisi(bagli) {
    var k = $('kopru-uyarisi');
    if (bagli) { k.classList.add('hidden'); return; }
    k.textContent = 'Yazıcı bilgisayarına bağlanılamıyor. Dükkandaki bilgisayarda köprü programı açık mı? İsterseniz "Yazdır (tarayıcı)" ile de basabilirsiniz.';
    k.classList.remove('hidden');
  }

  function durumYokla(isIdleri, deneme) {
    clearTimeout(durum.yoklama);
    Promise.all(isIdleri.map(function (id) { return istek('/api/etiket-ekrani/is/' + id); })).then(function (d) {
      koprUyarisi(d.every(function (x) { return x.kopru_bagli; }));
      var hatali = d.filter(function (x) { return x.durum === 'hata'; })[0];
      if (hatali) { baskiDurumuYaz('❌ Hata: ' + hatali.hata_mesaji); return; }
      if (d.every(function (x) { return x.durum === 'basildi'; })) { baskiDurumuYaz('✅ Basıldı'); return; }
      var basiliyor = d.some(function (x) { return x.durum === 'basiliyor'; });
      baskiDurumuYaz(basiliyor ? '⏳ Basılıyor...' : '⏳ Kuyrukta, yazıcı bekleniyor...');
      if (deneme < 90) { durum.yoklama = setTimeout(function () { durumYokla(isIdleri, deneme + 1); }, 2000); }
      else { baskiDurumuYaz('Hâlâ basılmadı. Köprü programı ve yazıcıyı kontrol edin.'); }
    }).catch(function (h) { hataGoster(h.message); });
  }

  function yaziciyaGonder() {
    if (!durum.yazdirilabilir) { throw new Error('Etiketlerde düzeltilecek yerler var, önizlemeye bakın.'); }
    var govde = {
      anahtar: durum.siparis ? durum.siparis.anahtar : 'serbest',
      tur: ayarTuru(),
      etiketler: durum.etiketler.map(function (e) { return { ozet: e.ozet, bitmap: base64Yap(e.bayt), kopya: e.kopya }; })
    };
    return istek('/api/etiket-ekrani/bas', govde).then(function (v) {
      baskiDurumuYaz('⏳ Kuyruğa eklendi (' + v.adet + ' etiket)');
      durumYokla(v.is_idleri, 0);
    });
  }

  // ---- Varsayilan ayari kaydet ----
  function ayariKaydet() {
    var tur = ayarTuru();
    return istek('/api/etiket-ekrani/ayarlar', { tur: tur, ayar: ayarOku() }).then(function (kaydedilen) {
      durum.ayarlar[tur] = kaydedilen;
      baskiDurumuYaz('✅ Yazı ayarları varsayılan olarak kaydedildi');
    });
  }

  // ---- Manuel musteri bilgisi (dagitik mesajdan doldurma dahil) ----
  function whatsappDuzenle() {
    return istek('/api/etiket-ekrani/ayristir', { metin: $('wa-metin').value }).then(function (v) {
      $('wa-ad').value = v.ad_soyad;
      $('wa-adres').value = v.adres;
      $('wa-telefon').value = v.telefon;
    });
  }

  function koliyeAktar() {
    $('koli-ad').value = $('wa-ad').value;
    $('koli-adres').value = $('wa-adres').value;
    $('koli-telefon').value = $('wa-telefon').value;
    sekmeGoster('koli');
  }

  // ---- Baslat ----
  function baslat() {
    document.querySelectorAll('.sekme-dugme').forEach(function (d) {
      d.addEventListener('click', function () { sekmeGoster(d.dataset.sekme); });
    });
    document.querySelectorAll('.ayar-boyut').forEach(function (d) {
      d.addEventListener('click', function () { durum.ayarlar[ayarTuru()].boyut = d.dataset.boyut; ayarDegisti(); });
    });
    document.querySelectorAll('.ayar-hizalama').forEach(function (d) {
      d.addEventListener('click', function () { durum.ayarlar[ayarTuru()].hizalama = d.dataset.hizalama; ayarDegisti(); });
    });
    ['ayar-yazitipi', 'ayar-punto', 'ayar-kalin'].forEach(function (id) {
      $(id).addEventListener('input', ayarDegisti);
      $(id).addEventListener('change', ayarDegisti);
    });
    ['sekme-urun', 'sekme-koli'].forEach(function (id) {
      $(id).addEventListener('input', yenile);
      $(id).addEventListener('change', yenile);
    });
    $('serbest-ekle').addEventListener('click', function () {
      $('kalem-listesi').appendChild(kalemSatiri({ ad: '', gramaj: '', adet: 1 }, true));
      yenile();
    });
    $('dugme-tarayici').addEventListener('click', function (o) { mesgul(o.currentTarget, 'Yazdırma hazırlanıyor', tarayicidanYazdir); });
    $('dugme-yazici').addEventListener('click', function (o) { mesgul(o.currentTarget, 'Yazıcıya gönderiliyor', yaziciyaGonder); });
    $('ayar-kaydet').addEventListener('click', function (o) { mesgul(o.currentTarget, 'Ayarlar kaydediliyor', ayariKaydet); });
    $('wa-duzenle').addEventListener('click', function (o) { mesgul(o.currentTarget, 'Metin düzenleniyor', whatsappDuzenle); });
    $('wa-aktar').addEventListener('click', koliyeAktar);

    showLoading('Etiket ekranı hazırlanıyor');
    Promise.all([
      istek('/api/etiket-ekrani/siparisler'),
      istek('/api/etiket-ekrani/ayarlar'),
      fontlariYukle()
    ]).then(function (sonuclar) {
      durum.siparisler = sonuclar[0];
      durum.ayarlar = sonuclar[1];
      durum.fontlarHazir = true;
      siparisleriCiz();
      sekmeGoster('urun');
    }).catch(function (h) { hataGoster(h.message); }).then(hideLoading);
    dugmeleriGuncelle();
  }

  document.addEventListener('DOMContentLoaded', baslat);
}());
