'use strict';

const menu = document.querySelector('nav');
const toggle = document.querySelector('.menu-toggle');
const links = [...menu.querySelectorAll('a')];

function setMenu(open) {
  toggle.setAttribute('aria-expanded', String(open));
  toggle.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
  menu.classList.toggle('open', open);
}

toggle.addEventListener('click', () => setMenu(!menu.classList.contains('open')));
document.addEventListener('click', event => {
  if (menu.classList.contains('open') && !toggle.contains(event.target)) setMenu(false);
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && menu.classList.contains('open')) {
    setMenu(false);
    toggle.focus();
  }
});
document.addEventListener('focusin', event => {
  if (menu.classList.contains('open') && !menu.contains(event.target) && !toggle.contains(event.target)) setMenu(false);
});

function updateLocation() {
  if (document.body.classList.contains('ordering')) return;
  for (const link of links) {
    if (link.hash === (location.hash || '#home')) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  }
}

window.addEventListener('hashchange', updateLocation);
document.querySelector('#year').textContent = new Date().getFullYear();

const bagCount = document.querySelector('.bag-count');
const basketKey = 'arts-by-vero-items';
const videoPattern = /^[A-Za-z0-9_-]{11}$/;

function savedItems() {
  try {
    const rows = JSON.parse(sessionStorage.getItem(basketKey));
    return Array.isArray(rows) ? rows.filter(row => row && typeof row.id === 'string' &&
      videoPattern.test(row.id) && Number.isSafeInteger(row.quantity) && row.quantity > 0 &&
      row.quantity <= 999 && typeof row.details === 'string') : [];
  } catch {
    return [];
  }
}

function updateCount(items) {
  const count = items.reduce((total, item) => total + item.quantity, 0);
  bagCount.textContent = count;
  bagCount.hidden = count === 0;
}

window.addEventListener('pageshow', () => updateCount(savedItems()));
updateLocation();
