// Besucherzähler ohne Cookies und ohne Speicherung im Browser (GoatCounter).
(function () {
  'use strict';

  var ENDPOINT = 'https://hms-hartmann.goatcounter.com/count';
  var LIVE_HOST = 'www.hms-hartmann.de';

  // Vorschau, Testbrowser und Besucher mit Widerspruchssignal (GPC) nicht zählen.
  if (location.hostname !== LIVE_HOST || navigator.webdriver || navigator.globalPrivacyControl) return;

  function send(fields) {
    var params = new URLSearchParams(fields);
    params.set('rnd', Math.random().toString(36).slice(2, 7));
    var url = ENDPOINT + '?' + params;
    if (navigator.sendBeacon && navigator.sendBeacon(url)) return;
    new Image().src = url;
  }

  var page = { p: location.pathname.replace(/index\.html$/, ''), t: document.title };
  if (document.referrer) page.r = document.referrer.split(/[?#]/)[0];
  send(page);

  document.addEventListener('click', function (event) {
    var target = event.target.closest('[data-klick]');
    if (target) send({ p: target.dataset.klick, t: target.dataset.klick, e: 'true' });
  });

  // Klick-Demo: Beginn und Abschluss eines Ablaufs zählen.
  document.addEventListener('hms-zaehlen', function (event) {
    send({ p: event.detail, t: event.detail, e: 'true' });
  });

  // Filmstart je Film einmal pro Seitenaufruf zählen.
  document.querySelectorAll('video[data-film]').forEach(function (video) {
    video.addEventListener('play', function () {
      send({ p: video.dataset.film, t: video.dataset.film, e: 'true' });
    }, { once: true });
  });
})();
