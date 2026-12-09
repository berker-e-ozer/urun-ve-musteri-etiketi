// Etiket yerlesimi: saf mantik (DOM yok). Tarayicida window.EtiketYerlesim, node'da require ile calisir.
// Olcum fonksiyonu disaridan verilir: olc(metin, puntoNokta, kalin) -> genislik (nokta).
(function (kok, fabrika) {
  if (typeof module === 'object' && module.exports) { module.exports = fabrika(); }
  else { kok.EtiketYerlesim = fabrika(); }
}(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var GENISLIK = 464;   // 58 mm @ 203 dpi
  var YUKSEKLIK = 320;  // 40 mm @ 203 dpi
  var KENAR = 16;
  var NOKTA_PUNTO = 203 / 72;
  var BOYUT_PUNTO = { kucuk: 8, normal: 10, buyuk: 13 };
  var EN_AZ_PUNTO = 6;
  var EN_COK_PUNTO = 40;
  var OTOMATIK_ALT_SINIR = 7;
  var YAZI_TIPLERI = ['normal', 'dar'];
  var HIZALAMALAR = ['sola', 'orta', 'iki'];
  var SATIR_ORANI = 1.2;
  var BLOK_BOSLUGU = 0.3;

  function puntoNokta(punto) { return Math.round(punto * NOKTA_PUNTO); }

  function ayarDogrula(ayar) {
    ayar = ayar || {};
    var boyut = ayar.boyut || 'normal';
    if (boyut !== 'ozel' && !BOYUT_PUNTO[boyut]) { throw new Error('Geçersiz boyut seçimi'); }
    var yaziTipi = ayar.yaziTipi || 'normal';
    if (YAZI_TIPLERI.indexOf(yaziTipi) < 0) { throw new Error('Geçersiz yazı tipi'); }
    var hizalama = ayar.hizalama || 'sola';
    if (HIZALAMALAR.indexOf(hizalama) < 0) { throw new Error('Geçersiz hizalama'); }
    var punto = ayar.punto === undefined || ayar.punto === null || ayar.punto === '' ? null : Number(ayar.punto);
    if (punto !== null && (!isFinite(punto) || punto < EN_AZ_PUNTO || punto > EN_COK_PUNTO)) {
      throw new Error('Punto ' + EN_AZ_PUNTO + ' ile ' + EN_COK_PUNTO + ' arasında olmalı');
    }
    if (boyut === 'ozel' && punto === null) { throw new Error('Özel boyut için punto girin'); }
    return { yaziTipi: yaziTipi, boyut: boyut, punto: punto, kalin: !!ayar.kalin, hizalama: hizalama };
  }

  function tabanPunto(ayar) {
    return ayar.boyut === 'ozel' ? Number(ayar.punto) : BOYUT_PUNTO[ayar.boyut];
  }

  // Metni verilen genislige gore satirlara boler. olc(metin) -> genislik.
  function satirlaraBol(metin, olc, genislik) {
    var sonuc = [];
    String(metin || '').split('\n').forEach(function (paragraf) {
      var kelimeler = paragraf.trim().split(/\s+/).filter(Boolean);
      if (!kelimeler.length) { return; }
      var satirlar = [];
      var gecerli = '';
      function bitir() { if (gecerli) { satirlar.push(gecerli); gecerli = ''; } }
      kelimeler.forEach(function (kelime) {
        var aday = gecerli ? gecerli + ' ' + kelime : kelime;
        if (olc(aday) <= genislik) { gecerli = aday; return; }
        bitir();
        if (olc(kelime) <= genislik) { gecerli = kelime; return; }
        // Tek kelime satira sigmiyor: karakterden bol (kayip yok)
        var parca = '';
        Array.from(kelime).forEach(function (k) {
          if (parca && olc(parca + k) > genislik) { satirlar.push(parca); parca = ''; }
          parca += k;
        });
        gecerli = parca;
      });
      bitir();
      satirlar.forEach(function (s, i) { sonuc.push({ metin: s, sonSatir: i === satirlar.length - 1 }); });
    });
    return sonuc;
  }

  function satirKonumla(satir, hizalama, pn, kalin, olc) {
    var genislik = olc(satir.metin, pn, kalin);
    var alan = GENISLIK - 2 * KENAR;
    var kelimeler = satir.metin.split(' ');
    var parcalar;
    if (hizalama === 'orta') {
      parcalar = [{ metin: satir.metin, x: Math.round((GENISLIK - genislik) / 2) }];
    } else if (hizalama === 'iki' && !satir.sonSatir && kelimeler.length > 1) {
      var toplam = 0;
      var olculer = kelimeler.map(function (k) { var w = olc(k, pn, kalin); toplam += w; return w; });
      var aralik = (alan - toplam) / (kelimeler.length - 1);
      var x = KENAR;
      parcalar = kelimeler.map(function (k, i) {
        var p = { metin: k, x: Math.round(x) };
        x += olculer[i] + aralik;
        return p;
      });
    } else {
      parcalar = [{ metin: satir.metin, x: KENAR }];
    }
    return { genislik: genislik, parcalar: parcalar };
  }

  function yerlestir(bloklar, ayar, punto, olc) {
    var alan = GENISLIK - 2 * KENAR;
    var y = KENAR;
    var satirlar = [];
    var ilk = true;
    bloklar.forEach(function (blok) {
      if (!String(blok.metin || '').trim()) { return; }
      var pn = puntoNokta(punto * (blok.oran || 1));
      var yukseklik = Math.round(pn * SATIR_ORANI);
      if (!ilk) { y += Math.round(pn * BLOK_BOSLUGU); }
      ilk = false;
      satirlaraBol(blok.metin, function (m) { return olc(m, pn, ayar.kalin); }, alan).forEach(function (s) {
        var k = satirKonumla(s, ayar.hizalama, pn, ayar.kalin, olc);
        satirlar.push({
          metin: s.metin, parcalar: k.parcalar, genislik: k.genislik, y: y, puntoNokta: pn,
          satirYuksekligi: yukseklik, kalin: ayar.kalin, sonSatir: s.sonSatir
        });
        y += yukseklik;
      });
    });
    return { satirlar: satirlar, alt: y };
  }

  // bloklar: [{metin, oran}]. Sigmazsa once otomatik kuculur; yine sigmazsa sigdi=false (sessiz kesme yok).
  function sigdir(bloklar, ayar, olc) {
    ayar = ayarDogrula(ayar);
    var taban = tabanPunto(ayar);
    var alt = Math.min(OTOMATIK_ALT_SINIR, taban);
    var son = null;
    for (var p = taban; p >= alt - 1e-9; p -= 0.5) {
      son = yerlestir(bloklar, ayar, p, olc);
      if (son.alt <= YUKSEKLIK - KENAR) {
        return { satirlar: son.satirlar, sigdi: true, punto: p, kuculdu: p < taban };
      }
    }
    return { satirlar: son.satirlar, sigdi: false, punto: alt, kuculdu: alt < taban };
  }

  // RGBA piksel dizisini ZPL ^GF icin 1-bit pakete cevirir: koyu = 1, soldan saga MSB once.
  function bitmapPaketle(rgba, genislik, yukseklik) {
    var satirBayt = Math.ceil(genislik / 8);
    var cikti = new Uint8Array(satirBayt * yukseklik);
    for (var y = 0; y < yukseklik; y++) {
      for (var x = 0; x < genislik; x++) {
        var i = (y * genislik + x) * 4;
        var koyu = rgba[i + 3] >= 128 && (rgba[i] * 0.299 + rgba[i + 1] * 0.587 + rgba[i + 2] * 0.114) < 128;
        if (koyu) { cikti[y * satirBayt + (x >> 3)] |= 0x80 >> (x & 7); }
      }
    }
    return cikti;
  }

  return {
    GENISLIK: GENISLIK, YUKSEKLIK: YUKSEKLIK, KENAR: KENAR, BOYUT_PUNTO: BOYUT_PUNTO,
    EN_AZ_PUNTO: EN_AZ_PUNTO, EN_COK_PUNTO: EN_COK_PUNTO,
    puntoNokta: puntoNokta, ayarDogrula: ayarDogrula, tabanPunto: tabanPunto,
    satirlaraBol: satirlaraBol, sigdir: sigdir, bitmapPaketle: bitmapPaketle
  };
}));
