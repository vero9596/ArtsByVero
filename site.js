'use strict';

// Keep the paper frame in place while each new thumbnail or viewer image loads.
function loadArtwork(image, src) {
  if (src) image.src = src;
  image.classList.toggle('pending-art', !image.complete);
  if (image.complete) return;
  image.onload = image.onerror = () => {
    image.classList.remove('pending-art');
    image.onload = image.onerror = null;
  };
}

for (const image of document.images) loadArtwork(image);

document.addEventListener('DOMContentLoaded', async () => {
  // Deferred scripts have built the gallery, slider and order catalog by now.
  await document.fonts.ready;
  await new Promise(requestAnimationFrame);
  const visible = Array.from(document.images).filter(image => {
    const rect = image.getBoundingClientRect();
    return rect.bottom > 0 && rect.top < innerHeight && rect.right > 0 && rect.left < innerWidth;
  });
  await Promise.allSettled(visible.map(image => image.decode()));
  document.documentElement.classList.remove('is-loading');
});

const menu = document.querySelector('nav');
const toggle = document.querySelector('.menu-toggle');
const links = [...menu.querySelectorAll('a')];

// Mobile Safari can also send a native pinch gesture independently of touch events.
document.addEventListener('gesturestart', event => {
  if (window.matchMedia('(pointer: coarse)').matches) event.preventDefault();
}, { passive: false });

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

const snowToggle = document.querySelector('#snow-toggle');
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const snow = document.createElement('div');
snow.className = 'snowfall';
snow.setAttribute('aria-hidden', 'true');
let snowHidden = false;

function startSnow() {
  if (snow.isConnected) return;
  const count = Math.min(96, Math.max(25, Math.round(innerWidth * innerHeight / 15000)));
  for (let i = 0; i < count; i++) {
    const flake = document.createElement('span');
    const depth = Math.random();
    const seconds = 10 + (1 - depth) * 12;
    // Stagger the starting heights so snow is already falling when the page opens.
    flake.style.left = (i + Math.random()) / count * 100 + '%';
    flake.style.width = 3 + depth * 5 + 'px';
    flake.style.opacity = 0.42 + depth * 0.42;
    flake.style.animationDuration = seconds + 's, ' + (3 + Math.random() * 4) + 's';
    flake.style.animationDelay = `${-Math.random() * seconds}s, ${-Math.random() * 6}s`;
    snow.append(flake);
  }
  document.body.append(snow);
}

function updateSnow() {
  snowToggle.textContent = snowHidden ? 'Show snow' : 'Hide snow';
  if (snowToggle.hidden || snowHidden) {
    snow.remove();
    snow.replaceChildren();
  } else {
    startSnow();
  }
}

snowToggle.addEventListener('click', () => {
  snowHidden = !snowHidden;
  try {
    sessionStorage.setItem('arts-by-vero-hide-snow', snowHidden ? 'yes' : 'no');
  } catch {
    // Keep the in-memory preference.
  }
  updateSnow();
});

// Use each visitor's calendar, including when a tab stays open over midnight.
let midnightTimer;
function syncCalendar() {
  clearTimeout(midnightTimer);
  const now = new Date();
  document.querySelector('#year').textContent = now.getFullYear();
  snowToggle.hidden = reducedMotion.matches || now.getMonth() !== 11 || now.getDate() > 25;
  if (!snowToggle.hidden) {
    // Pick up changes on the other page when navigating back to a cached tab.
    try {
      snowHidden = sessionStorage.getItem('arts-by-vero-hide-snow') === 'yes';
    } catch {
      // Use the current page's preference when storage is unavailable.
    }
  }
  updateSnow();
  const midnight = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1);
  midnightTimer = setTimeout(syncCalendar, midnight - now);
}

syncCalendar();
reducedMotion.addEventListener('change', syncCalendar);
window.addEventListener('pageshow', syncCalendar);
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) syncCalendar();
});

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
