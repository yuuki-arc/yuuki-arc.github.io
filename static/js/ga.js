/*
 * Google Analytics 4 の初期化（yuukiar.co）
 * CSP でページ内のスクリプトを禁止しているため、初期化コードをこのファイルに置く。
 * 測定 ID は読み込み元の <script data-id="G-..."> から受け取る。
 * 本番のドメイン以外（手元の hugo server など）では何もしない。
 */
(function () {
  var self = document.currentScript;
  var id = self && self.getAttribute('data-id');
  if (!id || location.hostname !== 'yuukiar.co') return;
  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  gtag('js', new Date());
  gtag('config', id);
  var s = document.createElement('script');
  s.async = true;
  s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(id);
  document.head.appendChild(s);
})();
