// Etiket ekrani: duz JavaScript + fetch. Kullanici verisi hep textContent ile basilir (innerHTML yok).
(function () {
  'use strict';

  var ETIKET_GENISLIK_NOKTA = 464;   // 58 mm, 203 dpi
  var ETIKET_YUKSEKLIK_NOKTA = 320;  // 40 mm
  var durum = { siparis: null, sekme: 'urun', siparisler: [], yoklama: null };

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
    dugme.textContent = '⏳ ...';
    showLoading(isAdi);
    hataTemizle();
    return Promise.resolve().then(islem).catch(function (h) { hataGoster(h.message); }).then(function () {
      hideLoading();
      dugme.disabled = false;
      dugme.textContent = eski;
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
    onizlemeTemizle();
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
      sil.addEventListener('click', function () { satir.remove(); });
      satir.appendChild(sil);
    }
    return satir;
  }

  function kalemleriCiz(urunler) {
    var liste = $('kalem-listesi');
    liste.textContent = '';
    urunler.forEach(function (u) { liste.appendChild(kalemSatiri(u, false)); });
  }

  function seciliKalemler() {
    var kalemler = [];
    document.querySelectorAll('.kalem-satiri').forEach(function (s) {
      if (!s.querySelector('.kalem-sec').checked) { return; }
      kalemler.push({
        ad: s.querySelector('.kalem-ad').value,
        gramaj: s.querySelector('.kalem-gramaj').value,
        adet: s.querySelector('.kalem-adet').value === '' ? null : Number(s.querySelector('.kalem-adet').value)
      });
    });
    return kalemler;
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
    // WhatsApp sekmesi etiket basmaz: islem cubugu yalniz urun/koli icin
    $('islem-cubugu').classList.toggle('hidden', ad === 'whatsapp');
    onizlemeTemizle();
  }

  // ---- Etiket govdesi ----
  function etiketGovdesi() {
    if (durum.sekme === 'urun') {
      return { tur: 'urun', kalemler: seciliKalemler() };
    }
    return {
      tur: 'koli',
      ad_soyad: $('koli-ad').value,
      adres: $('koli-adres').value,
      telefon: $('koli-telefon').value
    };
  }

  // ---- Onizleme ve yazdirma icin etiket cizimi (ZPL ile ayni koordinatlar) ----
  function etiketCiz(etiket, olcek, birim) {
    var kagit = el('div', { class: 'etiket-kagit bg-white text-black shadow ring-1 ring-gray-400' });
    kagit.style.width = (ETIKET_GENISLIK_NOKTA * olcek) + birim;
    kagit.style.height = (ETIKET_YUKSEKLIK_NOKTA * olcek) + birim;
    etiket.satirlar.forEach(function (s) {
      var satir = el('div', { class: 'etiket-satir' }, s.metin);
      satir.style.left = (16 * olcek) + birim;
      satir.style.top = (s.y * olcek) + birim;
      satir.style.fontSize = (s.yukseklik * 0.85 * olcek) + birim;
      kagit.appendChild(satir);
    });
    return kagit;
  }

  function onizlemeCiz(etiketler) {
    var liste = $('onizleme-listesi');
    liste.textContent = '';
    etiketler.forEach(function (e) { liste.appendChild(etiketCiz(e, 0.6, 'px')); });
    $('onizleme-adet').textContent = '(' + etiketler.length + ' etiket)';
    $('onizleme-alani').classList.remove('hidden');
  }

  function onizlemeTemizle() {
    $('onizleme-listesi').textContent = '';
    $('onizleme-alani').classList.add('hidden');
  }

  function onizle() {
    return istek('/api/etiket-ekrani/onizleme', etiketGovdesi()).then(function (v) {
      onizlemeCiz(v.etiketler);
      return v;
    });
  }

  // ---- Tarayici ile yazdirma: gizli iframe, yalniz etiketler ----
  function tarayicidanYazdir() {
    return onizle().then(function (v) {
      var cerceve = document.createElement('iframe');
      cerceve.style.cssText = 'position:fixed;width:0;height:0;border:0;visibility:hidden';
      document.body.appendChild(cerceve);
      var doc = cerceve.contentDocument;
      var stil = doc.createElement('style');
      stil.textContent = '@page{size:58mm 40mm;margin:0}html,body{margin:0;padding:0}' +
        '.etiket-baski{position:relative;width:58mm;height:40mm;overflow:hidden;page-break-after:always;break-after:page}' +
        '.etiket-satir{position:absolute;white-space:nowrap;line-height:1;font-family:Arial,Helvetica,sans-serif}';
      doc.head.appendChild(stil);
      v.etiketler.forEach(function (e) {
        var kagit = etiketCiz(e, 1 / 8, 'mm');
        kagit.className = 'etiket-baski';
        kagit.style.width = '';
        kagit.style.height = '';
        kagit.querySelectorAll('.etiket-satir').forEach(function (s) { s.style.position = 'absolute'; });
        doc.body.appendChild(kagit);
      });
      cerceve.contentWindow.focus();
      cerceve.contentWindow.print();
      setTimeout(function () { cerceve.remove(); }, 60000);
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

  function durumYokla(isId, deneme) {
    clearTimeout(durum.yoklama);
    istek('/api/etiket-ekrani/is/' + isId).then(function (d) {
      koprUyarisi(d.kopru_bagli);
      if (d.durum === 'basildi') { baskiDurumuYaz('✅ Basıldı'); return; }
      if (d.durum === 'hata') { baskiDurumuYaz('❌ Hata: ' + d.hata_mesaji); return; }
      baskiDurumuYaz(d.durum === 'basiliyor' ? '⏳ Basılıyor...' : '⏳ Kuyrukta, yazıcı bekleniyor...');
      if (deneme < 90) { durum.yoklama = setTimeout(function () { durumYokla(isId, deneme + 1); }, 2000); }
      else { baskiDurumuYaz('Hâlâ basılmadı. Köprü programı ve yazıcıyı kontrol edin.'); }
    }).catch(function (h) { hataGoster(h.message); });
  }

  function yaziciyaGonder() {
    var govde = etiketGovdesi();
    govde.anahtar = durum.siparis ? durum.siparis.anahtar : 'serbest';
    return istek('/api/etiket-ekrani/bas', govde).then(function (v) {
      baskiDurumuYaz('⏳ Kuyruğa eklendi (' + v.adet + ' etiket)');
      durumYokla(v.is_id, 0);
    });
  }

  // ---- WhatsApp ----
  function whatsappDuzenle() {
    return istek('/api/etiket-ekrani/ayristir', { metin: $('wa-metin').value }).then(function (v) {
      $('wa-ad').value = v.ad_soyad;
      $('wa-adres').value = v.adres;
      $('wa-telefon').value = v.telefon;
      $('wa-sonuc').classList.remove('hidden');
    });
  }

  function koliyeAktar() {
    $('koli-ad').value = $('wa-ad').value;
    $('koli-adres').value = $('wa-adres').value;
    $('koli-telefon').value = $('wa-telefon').value;
    sekmeGoster('koli');
    onizle().catch(function (h) { hataGoster(h.message); });
  }

  // ---- Baslat ----
  function baslat() {
    document.querySelectorAll('.sekme-dugme').forEach(function (d) {
      d.addEventListener('click', function () { sekmeGoster(d.dataset.sekme); });
    });
    $('serbest-ekle').addEventListener('click', function () {
      $('kalem-listesi').appendChild(kalemSatiri({ ad: '', gramaj: '', adet: 1 }, true));
    });
    $('dugme-onizle').addEventListener('click', function (o) { mesgul(o.currentTarget, 'Önizleme hazırlanıyor', onizle); });
    $('dugme-tarayici').addEventListener('click', function (o) { mesgul(o.currentTarget, 'Yazdırma hazırlanıyor', tarayicidanYazdir); });
    $('dugme-yazici').addEventListener('click', function (o) { mesgul(o.currentTarget, 'Yazıcıya gönderiliyor', yaziciyaGonder); });
    $('wa-duzenle').addEventListener('click', function (o) { mesgul(o.currentTarget, 'Metin düzenleniyor', whatsappDuzenle); });
    $('wa-aktar').addEventListener('click', koliyeAktar);
    sekmeGoster('urun');
    showLoading('Siparişler yükleniyor');
    istek('/api/etiket-ekrani/siparisler').then(function (liste) {
      durum.siparisler = liste;
      siparisleriCiz();
    }).catch(function (h) { hataGoster(h.message); }).then(hideLoading);
  }

  document.addEventListener('DOMContentLoaded', baslat);
}());
