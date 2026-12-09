// Calistirma: node --test tests/test_yerlesim.js
const test = require('node:test');
const assert = require('node:assert');
const Y = require('../static/etiket_yerlesim.js');

// Sahte olcer: her karakter punto-noktasinin yarisi kadar genis; kalin %10 daha genis.
const olc = (metin, puntoNokta, kalin) => metin.length * puntoNokta * 0.5 * (kalin ? 1.1 : 1);
const TEMEL = { yaziTipi: 'normal', boyut: 'normal', punto: null, kalin: false, hizalama: 'sola' };
const ayar = (ek) => Object.assign({}, TEMEL, ek || {});

test('satirlaraBol: kelimeleri genislige gore satirlara boler, paragraf sonunu isaretler', () => {
  const satirlar = Y.satirlaraBol('aaa bbb ccc ddd', (m) => m.length * 10, 80);
  assert.deepStrictEqual(satirlar.map((s) => s.metin), ['aaa bbb', 'ccc ddd']);
  assert.deepStrictEqual(satirlar.map((s) => s.sonSatir), [false, true]);
});

test('satirlaraBol: genislikten uzun tek kelimeyi karakterden boler, kayip yok', () => {
  const satirlar = Y.satirlaraBol('abcdefghijkl', (m) => m.length * 10, 50);
  assert.ok(satirlar.length >= 3);
  assert.strictEqual(satirlar.map((s) => s.metin).join(''), 'abcdefghijkl');
  satirlar.forEach((s) => assert.ok(s.metin.length * 10 <= 50));
});

test('satirlaraBol: yeni satir karakteri paragraf ayirir; bos metin bos liste', () => {
  const s = Y.satirlaraBol('ab\ncd', (m) => m.length * 10, 100);
  assert.deepStrictEqual(s.map((x) => [x.metin, x.sonSatir]), [['ab', true], ['cd', true]]);
  assert.deepStrictEqual(Y.satirlaraBol('   ', (m) => m.length, 100), []);
});

test('ayarDogrula: punto 6-40 disini, bilinmeyen secenekleri reddeder (Turkce mesaj)', () => {
  assert.throws(() => Y.ayarDogrula(ayar({ punto: 5 })), /punto/i);
  assert.throws(() => Y.ayarDogrula(ayar({ punto: 41 })), /punto/i);
  assert.throws(() => Y.ayarDogrula(ayar({ hizalama: 'sag' })), /hizalama/i);
  assert.throws(() => Y.ayarDogrula(ayar({ yaziTipi: 'comic' })), /yazı tipi/i);
  assert.throws(() => Y.ayarDogrula(ayar({ boyut: 'dev' })), /boyut/i);
  assert.deepStrictEqual(Y.ayarDogrula(ayar({ punto: 6 })).punto, 6);
});

test('tabanPunto: boyut on ayari; ozel punto onceliklidir', () => {
  assert.strictEqual(Y.tabanPunto(ayar({ boyut: 'kucuk' })), 8);
  assert.strictEqual(Y.tabanPunto(ayar({ boyut: 'normal' })), 10);
  assert.strictEqual(Y.tabanPunto(ayar({ boyut: 'buyuk' })), 13);
  assert.strictEqual(Y.tabanPunto(ayar({ boyut: 'ozel', punto: 12 })), 12);
});

test('sigdir: urun etiketinde gramaj, ad punto degerinin 1.6 kati', () => {
  const r = Y.sigdir([{ metin: 'Bal', oran: 1 }, { metin: '250 g', oran: 1.6 }], ayar(), olc);
  assert.ok(r.sigdi);
  const [ad, gr] = r.satirlar;
  assert.ok(Math.abs(gr.puntoNokta / ad.puntoNokta - 1.6) < 0.05);
});

test('sigdir sola: satir sol kenar bosluguna yaslanir', () => {
  const r = Y.sigdir([{ metin: 'Ali Veli', oran: 1 }], ayar({ hizalama: 'sola' }), olc);
  assert.strictEqual(r.satirlar[0].parcalar[0].x, Y.KENAR);
});

test('sigdir ortala: sol ve sag bosluk esit (+-1 nokta)', () => {
  const r = Y.sigdir([{ metin: 'Ali Veli', oran: 1 }], ayar({ hizalama: 'orta' }), olc);
  const s = r.satirlar[0];
  const sol = s.parcalar[0].x;
  const sag = Y.GENISLIK - (sol + s.genislik);
  assert.ok(Math.abs(sol - sag) <= 1, `sol ${sol} sag ${sag}`);
});

test('sigdir iki yana yasla: ara satirlar iki kenara yaslanir, son satir solda', () => {
  const metin = 'Ornek Mahallesi Deneme Sokak No 12 Daire 4 Cankaya Ankara Turkiye';
  const r = Y.sigdir([{ metin, oran: 1 }], ayar({ hizalama: 'iki', punto: 10, boyut: 'ozel' }), olc);
  assert.ok(r.satirlar.length >= 3, 'birden fazla satir bekleniyordu');
  r.satirlar.forEach((s, i) => {
    const ilk = s.parcalar[0].x;
    const son = s.parcalar[s.parcalar.length - 1];
    const sag = son.x + olc(son.metin, s.puntoNokta, s.kalin);
    if (i < r.satirlar.length - 1 && s.parcalar.length > 1) {
      assert.strictEqual(ilk, Y.KENAR);
      assert.ok(Math.abs(sag - (Y.GENISLIK - Y.KENAR)) <= 1, `satir ${i} sag kenar ${sag}`);
    } else if (i === r.satirlar.length - 1) {
      assert.strictEqual(ilk, Y.KENAR);
      assert.strictEqual(s.parcalar.length, 1, 'son satir tek parca, kelime araligi acilmaz');
    }
  });
});

test('sigdir iki yana yasla: tek satirlik metin sola yasli kalir', () => {
  const r = Y.sigdir([{ metin: 'Ali Veli', oran: 1 }], ayar({ hizalama: 'iki' }), olc);
  assert.strictEqual(r.satirlar[0].parcalar.length, 1);
  assert.strictEqual(r.satirlar[0].parcalar[0].x, Y.KENAR);
});

test('sigdir: orta uzunlukta metin otomatik kuculur ve sigar', () => {
  const metin = 'Cok uzun bir adres satiri '.repeat(7);
  const r = Y.sigdir([{ metin, oran: 1 }], ayar({ boyut: 'buyuk' }), olc);
  assert.ok(r.sigdi);
  assert.ok(r.kuculdu);
  assert.ok(r.punto < 13 && r.punto >= 7);
});

test('sigdir: hicbir punto ile sigmayan metin sigdi=false doner, sessizce kesmez', () => {
  const metin = 'Cok uzun bir adres satiri '.repeat(60);
  const r = Y.sigdir([{ metin, oran: 1 }], ayar(), olc);
  assert.strictEqual(r.sigdi, false);
  assert.strictEqual(r.punto, 7);
});

test('sigdir: kalin ayari satirlara gecer ve olcumu genisletir', () => {
  const a = Y.sigdir([{ metin: 'Ali Veli', oran: 1 }], ayar({ kalin: false }), olc).satirlar[0];
  const b = Y.sigdir([{ metin: 'Ali Veli', oran: 1 }], ayar({ kalin: true }), olc).satirlar[0];
  assert.strictEqual(a.kalin, false);
  assert.strictEqual(b.kalin, true);
  assert.ok(b.genislik > a.genislik);
});

test('sigdir: bos bloklar atlanir, hic metin yoksa satir yok ve sigdi=true', () => {
  const r = Y.sigdir([{ metin: ' ', oran: 1 }], ayar(), olc);
  assert.deepStrictEqual(r.satirlar, []);
  assert.strictEqual(r.sigdi, true);
});

test('sigdir: satirlar etiket yuksekligini asmaz', () => {
  const r = Y.sigdir([{ metin: 'Ad', oran: 1.2 }, { metin: 'Adres adres adres', oran: 1 }, { metin: '0532', oran: 1.1 }],
    ayar({ boyut: 'buyuk' }), olc);
  const son = r.satirlar[r.satirlar.length - 1];
  assert.ok(son.y + son.satirYuksekligi <= Y.YUKSEKLIK - Y.KENAR + 1);
});

test('bitmapPaketle: koyu pikseller 1 bit, soldan saga MSB once', () => {
  // 8x1: yalniz ilk ve son piksel koyu
  const rgba = new Uint8ClampedArray(8 * 4).fill(255);
  [0, 7].forEach((p) => { rgba[p * 4] = 0; rgba[p * 4 + 1] = 0; rgba[p * 4 + 2] = 0; });
  assert.deepStrictEqual(Array.from(Y.bitmapPaketle(rgba, 8, 1)), [0b10000001]);
});

test('bitmapPaketle: seffaf piksel beyaz sayilir; 464x320 tam 18560 bayt', () => {
  const rgba = new Uint8ClampedArray(Y.GENISLIK * Y.YUKSEKLIK * 4); // hepsi seffaf siyah (0,0,0,0)
  const b = Y.bitmapPaketle(rgba, Y.GENISLIK, Y.YUKSEKLIK);
  assert.strictEqual(b.length, 18560);
  assert.ok(b.every((x) => x === 0));
});

test('bitmapPaketle: genislik 8 in kati degilse satir sonu beyazla doldurulur', () => {
  const rgba = new Uint8ClampedArray(10 * 4).fill(0);
  for (let p = 0; p < 10; p++) rgba[p * 4 + 3] = 255; // opak siyah, 10 piksel
  assert.deepStrictEqual(Array.from(Y.bitmapPaketle(rgba, 10, 1)), [0xff, 0b11000000]);
});
