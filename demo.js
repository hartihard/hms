// Klick-Demo: Der Inhalt liegt verschlüsselt in demo/daten/ und wird mit dem Zugangscode erst im Browser geöffnet.
// Der Code wird nicht gespeichert und nicht übertragen.
(function () {
  'use strict';

  var demo = document.querySelector('[data-daten]');
  if (!demo) return;

  var SALZ = 'hms-demo-v1';
  var RUNDEN = 300000;

  var PC = { breite: 1040, hoehe: 800 };
  var HANDY = { breite: 412, hoehe: 760 };
  var AUSSCHNITT = { breite: 500, hoehe: 520 };   // auf schmalen Bildschirmen herangeholter Bereich
  var MENUE_BREITE = 236;

  var finde = function (auswahl) { return demo.querySelector(auswahl); };
  var sprache = document.documentElement.lang;
  var geschichten = [];
  var wahl = finde('.wahl'), buehne = finde('.buehne'), schirm = finde('.schirm'), bild = finde('.bild');
  var foto = bild.querySelector('img'), punkt = finde('.punkt');
  var stand = { geschichte: 0, schritt: 0 };

  function schritte() { return geschichten[stand.geschichte].schritte; }
  function zaehle(was) {
    var name = 'demo-' + geschichten[stand.geschichte].programm + '-' + geschichten[stand.geschichte].name + '-' + was;
    document.dispatchEvent(new CustomEvent('hms-zaehlen', { detail: name }));
  }

  function begrenze(wert, von, bis) { return Math.min(Math.max(wert, von), bis); }

  function richteAus() {
    var handy = geschichten[stand.geschichte].handy;
    var mass = handy ? HANDY : PC;
    var platz = buehne.clientWidth;
    var nah = !handy && platz < 700;
    var sicht = nah ? AUSSCHNITT : mass;
    var faktor = Math.min(platz / sicht.breite, handy ? 1 : 2);
    var k = schritte()[stand.schritt].klick;
    var x = 0, y = 0;
    if (nah) {
      x = begrenze(k ? k[0] + k[2] / 2 - sicht.breite / 2 : MENUE_BREITE, MENUE_BREITE, mass.breite - sicht.breite);
      y = begrenze(k ? k[1] + k[3] / 2 - sicht.hoehe / 2 : schritte()[stand.schritt].oben, 0, mass.hoehe - sicht.hoehe);
    }
    schirm.style.width = sicht.breite * faktor + 'px';
    schirm.style.height = sicht.hoehe * faktor + 'px';
    bild.style.width = mass.breite + 'px';
    bild.style.height = mass.hoehe + 'px';
    bild.style.transform = 'scale(' + faktor + ') translate(' + -x + 'px,' + -y + 'px)';
  }

  function zeige(mitFokus) {
    var liste = schritte(), li = liste[stand.schritt], k = li.klick, ende = !k;
    buehne.classList.toggle('handy', geschichten[stand.geschichte].handy);
    buehne.classList.toggle('ende', ende);
    foto.src = li.bild;
    finde('.hinweis b').textContent = (stand.schritt + 1) + '/' + liste.length;
    finde('.hinweis span').textContent = li.text[sprache];
    punkt.hidden = ende;
    if (k) {
      punkt.setAttribute('aria-label', li.text[sprache]);
      ['left', 'top', 'width', 'height'].forEach(function (feld, i) {
        punkt.style[feld] = k[i] + (i < 2 ? -6 : 12) + 'px';
      });
    }
    finde('.zurueck').disabled = stand.schritt === 0;
    finde('.weiter').hidden = !ende || geschichten.length < 2;
    wahl.querySelectorAll('button').forEach(function (b, i) { b.setAttribute('aria-pressed', String(i === stand.geschichte)); });
    richteAus();
    if (mitFokus) (ende ? finde('.weiter') : punkt).focus({ preventScroll: true });
  }

  function waehle(nummer, mitFokus) {
    stand = { geschichte: nummer % geschichten.length, schritt: 0 };
    zeige(mitFokus);
  }

  function baueAuswahl() {
    geschichten.forEach(function (geschichte, i) {
      var knopf = document.createElement('button');
      knopf.type = 'button';
      knopf.textContent = geschichte.titel[sprache];
      knopf.addEventListener('click', function () { waehle(i, false); });
      wahl.append(knopf);
    });
  }

  punkt.addEventListener('click', function (ereignis) {
    ereignis.stopPropagation();
    if (stand.schritt === 0) zaehle('start');
    stand = { geschichte: stand.geschichte, schritt: stand.schritt + 1 };
    if (!schritte()[stand.schritt].klick) zaehle('fertig');
    zeige(true);
  });

  // Daneben geklickt: die richtige Stelle kurz hervorheben.
  schirm.addEventListener('click', function () {
    punkt.classList.remove('hier');
    void punkt.offsetWidth;
    punkt.classList.add('hier');
  });

  finde('.zurueck').addEventListener('click', function () {
    stand = { geschichte: stand.geschichte, schritt: Math.max(0, stand.schritt - 1) };
    zeige(false);
  });
  finde('.neu').addEventListener('click', function () { waehle(stand.geschichte, false); });
  finde('.weiter').addEventListener('click', function () { waehle(stand.geschichte + 1, true); });
  window.addEventListener('resize', richteAus);

  // ---------------------------------------------------------------- Zugang
  var formular = document.querySelector('.zugang'), feld = formular.querySelector('input'), meldung = formular.querySelector('.meldung');
  function text(name) { return document.querySelector('[data-text="' + name + '"]').textContent; }
  function bytes(base64) { return Uint8Array.from(atob(base64), function (z) { return z.charCodeAt(0); }); }

  async function entschluessle(schluessel, daten) {
    var k = await crypto.subtle.importKey('raw', schluessel, 'AES-GCM', false, ['decrypt']);
    var klar = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: daten.slice(0, 12) }, k, daten.slice(12));
    return JSON.parse(new TextDecoder().decode(klar));
  }

  async function hole(datei) {
    var antwort = await fetch(demo.dataset.daten + datei, { cache: 'no-cache' });
    if (!antwort.ok) throw new Error(datei + ': ' + antwort.status);
    return antwort;
  }

  // Liefert die Schlüssel der freigegebenen Programme oder null bei unbekanntem Code.
  async function pruefe(code) {
    var kodierer = new TextEncoder();
    var basis = await crypto.subtle.importKey('raw', kodierer.encode(code), 'PBKDF2', false, ['deriveBits']);
    var bits = new Uint8Array(await crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt: kodierer.encode(SALZ), iterations: RUNDEN }, basis, 384));
    var kennung = Array.from(bits.slice(0, 16), function (b) { return b.toString(16).padStart(2, '0'); }).join('');
    var liste = await (await hole('zugaenge.json')).json();
    return Object.hasOwn(liste, kennung) ? entschluessle(bits.slice(16), bytes(liste[kennung])) : null;
  }

  async function lade(programm, schluessel) {
    var inhalt = await entschluessle(bytes(schluessel), new Uint8Array(await (await hole(programm + '.bin')).arrayBuffer()));
    return inhalt.map(function (g) {
      return Object.assign({}, g, { programm: programm, schritte: g.schritte.map(function (s) {
        return Object.assign({}, s, { bild: URL.createObjectURL(new Blob([bytes(s.bild)], { type: 'image/webp' })) });
      }) });
    });
  }

  async function oeffne() {
    var code = feld.value.toUpperCase().replace(/[^A-Z0-9]/g, '');
    var knopf = formular.querySelector('button');
    knopf.disabled = true;
    meldung.textContent = text('laden');
    try {
      var schluessel = await pruefe(code);
      if (!schluessel) { meldung.textContent = text('falsch'); return; }
      var teile = await Promise.all(Object.keys(schluessel).map(function (p) { return lade(p, schluessel[p]); }));
      geschichten = teile.flat();
      baueAuswahl();
      finde('.marke').textContent = text('zugang') + ' ' + code.slice(0, 4);
      formular.hidden = true;
      document.querySelector('.kein-code').hidden = true;
      demo.hidden = false;
      zeige(false);
      finde('#demo-title').focus({ preventScroll: true });
      demo.scrollIntoView();
    } catch (fehler) {
      console.error('Demo:', fehler);
      meldung.textContent = text('netz');
    } finally {
      knopf.disabled = false;
    }
  }

  formular.addEventListener('submit', function (ereignis) { ereignis.preventDefault(); oeffne(); });

  // Persönlicher Link: Der Code steht hinter # und wird deshalb nicht an den Server gesendet.
  if (location.hash.length > 16) {
    feld.value = decodeURIComponent(location.hash.slice(1));
    history.replaceState(null, '', location.pathname);
    oeffne();
  }
})();
