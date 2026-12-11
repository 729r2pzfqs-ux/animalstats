/* Top bar: mobile menu toggle and closing the desktop "Animals" dropdown on outside click or Escape. */
(function () {
  'use strict';
  var btn = document.querySelector('[data-menu-toggle]');
  var menu = document.querySelector('[data-menu]');
  function setMenu(open) {
    if (!btn || !menu) return;
    menu.classList.toggle('hidden', !open);
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    btn.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    btn.querySelector('[data-menu-open]').classList.toggle('hidden', open);
    btn.querySelector('[data-menu-close]').classList.toggle('hidden', !open);
  }
  if (btn && menu) btn.addEventListener('click', function () { setMenu(menu.classList.contains('hidden')); });

  var drops = document.querySelectorAll('[data-dropdown]');
  document.addEventListener('click', function (e) {
    for (var i = 0; i < drops.length; i++) if (drops[i].open && !drops[i].contains(e.target)) drops[i].open = false;
  });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    for (var i = 0; i < drops.length; i++) drops[i].open = false;
    if (menu && !menu.classList.contains('hidden')) { setMenu(false); btn.focus(); }
  });
})();
