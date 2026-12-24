'use strict';

const grid = document.querySelector('#artworks');
const filters = document.querySelector('.filters');
const more = document.querySelector('.more');
const statusText = document.querySelector('#gallery-status');
const viewer = document.querySelector('#viewer');
const fullArt = viewer.querySelector('.full-art img');
const watch = viewer.querySelector('a');
const artName = viewer.querySelector('#art-name');
const counter = viewer.querySelector('.counter');
const previewCount = 4;
// Each print links directly to its Short until the interactive viewer is ready.
const works = Array.from(grid.children, link => {
  const button = document.createElement('button');
  const title = link.lastElementChild.textContent;
  const category = link.dataset.category;
  button.className = 'print';
  button.setAttribute('aria-haspopup', 'dialog');
  button.setAttribute('aria-label', 'View ' + title + ', ' + category.toLowerCase());
  button.append(...link.children);
  const work = { id: link.pathname.split('/').pop(), title, category, button };
  button.addEventListener('click', () => {
    showWork(selection.indexOf(work));
    viewer.showModal();
  });
  return work;
});

let selection = works;
let current = 0;

function showWork(index) {
  current = (index + selection.length) % selection.length;
  const work = selection[current];
  const image = work.button.querySelector('img');
  fullArt.src = image.src;
  fullArt.alt = image.alt;
  artName.textContent = work.title;
  counter.textContent = work.category + '  ·  ' + (current + 1) + ' of ' + selection.length;
  watch.href = 'https://www.youtube.com/shorts/' + work.id;
}

function renderGallery(expanded = false) {
  const displayed = expanded ? selection : selection.slice(0, previewCount);
  grid.replaceChildren(...displayed.map(work => work.button));
  more.hidden = selection.length <= previewCount;
  more.setAttribute('aria-expanded', String(expanded));
  more.querySelector('span').textContent = expanded ? 'Show less art' : 'Show more art';
  statusText.textContent = 'Showing ' + displayed.length + ' of ' + selection.length + ' artworks.';
}

filters.addEventListener('click', event => {
  const target = event.target.closest('[data-filter]');
  if (!target || target.getAttribute('aria-pressed') === 'true') return;
  for (const button of filters.children) {
    button.setAttribute('aria-pressed', String(button === target));
  }
  const category = target.dataset.filter;
  selection = category === 'All' ? works : works.filter(item => item.category === category);
  renderGallery();
});

more.addEventListener('click', () => {
  const expand = more.getAttribute('aria-expanded') === 'false';
  renderGallery(expand);
  if (expand) {
    const nextPrint = grid.children[previewCount];
    nextPrint.focus({ preventScroll: true });
    nextPrint.scrollIntoView({ block: 'center' });
  } else {
    document.querySelector('#gallery').scrollIntoView();
  }
});

viewer.querySelector('.close').addEventListener('click', () => viewer.close());
viewer.querySelector('.previous').addEventListener('click', () => showWork(current - 1));
viewer.querySelector('.next').addEventListener('click', () => showWork(current + 1));
viewer.addEventListener('click', event => {
  if (event.target === viewer) viewer.close();
});
viewer.addEventListener('keydown', event => {
  if (event.key === 'ArrowRight') showWork(current + 1);
  if (event.key === 'ArrowLeft') showWork(current - 1);
});

let touchStart;
fullArt.addEventListener('touchstart', event => {
  touchStart = event.touches.length === 1 ? event.touches[0] : null;
}, { passive: true });
fullArt.addEventListener('touchend', event => {
  if (!touchStart) return;
  const distance = event.changedTouches[0].clientX - touchStart.clientX;
  const vertical = event.changedTouches[0].clientY - touchStart.clientY;
  if (Math.abs(distance) > 45 && Math.abs(distance) > Math.abs(vertical)) {
    showWork(current + (distance < 0 ? 1 : -1));
  }
  touchStart = null;
});

viewer.querySelector('.order-piece').addEventListener('click', () => {
  viewer.close();
  location.href = 'order.html?video=' + selection[current].id + '#request';
});

filters.hidden = false;
renderGallery();
