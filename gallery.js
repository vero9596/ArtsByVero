'use strict';

const grid = document.querySelector('#artworks');
const filters = document.querySelector('.filters');
const more = document.querySelector('.more');
const statusText = document.querySelector('#gallery-status');
const viewer = document.querySelector('#viewer');
const fullArt = viewer.querySelector('.full-art img');
const watch = viewer.querySelector('.viewer-actions a');
const artName = viewer.querySelector('#art-name');
const postLinks = viewer.querySelector('.post-links');
const counter = viewer.querySelector('.counter');
const orderPiece = viewer.querySelector('.order-piece');
const previewCount = 4;

// Keep the handpicked artwork, captions and full-size images in their original order.
const works = Array.from(grid.children, link => {
  const image = link.querySelector('img');
  return {
    id: link.pathname.split('/').pop(),
    title: link.lastElementChild.textContent,
    category: link.dataset.category,
    kind: link.pathname.startsWith('/post/') ? 'post' : 'short',
    href: link.href,
    src: image.src,
    alt: image.alt,
    link
  };
});
const included = new Set(works.map(work => work.id));
const postsByVideo = new Map();
const uploads = typeof catalog === 'undefined' ? [] : catalog;
for (const [id, title, kind, category = 'Art', ...posts] of uploads) {
  if (posts.length) postsByVideo.set(id, posts);
  if (included.has(id)) continue;
  included.add(id);
  const path = kind === 'short' ? 'shorts/' : 'watch?v=';
  works.push({
    id, title, kind, category,
    href: 'https://www.youtube.com/' + path + id,
    src: 'assets/catalog/' + id + '.webp',
    alt: title
  });
}

// Create the extra prints only when someone expands the gallery or uses a filter.
function printFor(work) {
  if (work.button) return work.button;
  const button = document.createElement('button');
  button.className = 'print';
  button.setAttribute('aria-haspopup', 'dialog');
  button.setAttribute('aria-label', 'View ' + work.title + ', ' + work.category.toLowerCase());
  if (work.link) {
    button.append(...work.link.children);
  } else {
    const preview = document.createElement('span');
    preview.className = 'art-preview';
    const image = new Image();
    image.loading = 'lazy';
    image.decoding = 'async';
    image.alt = work.alt;
    if (work.kind === 'video') image.className = 'wide';
    loadArtwork(image, work.src);
    preview.append(image);
    const label = document.createElement('span');
    label.textContent = work.title;
    button.append(preview, label);
  }
  button.addEventListener('click', () => {
    showWork(selection.indexOf(work));
    viewer.showModal();
  });
  work.button = button;
  return button;
}

let selection = works;
let current = 0;

function showWork(index) {
  current = (index + selection.length) % selection.length;
  const work = selection[current];
  loadArtwork(fullArt, work.src);
  fullArt.alt = work.alt;
  fullArt.parentElement.classList.toggle('wide', work.kind === 'video');
  fullArt.parentElement.classList.toggle('post', work.kind === 'post');
  artName.textContent = work.title;
  const posts = postsByVideo.get(work.id) || [];
  postLinks.replaceChildren(...posts.map((id, index) => {
    const link = document.createElement('a');
    link.className = 'link';
    link.href = 'https://www.youtube.com/post/' + id;
    link.target = '_blank';
    link.rel = 'noopener';
    link.textContent = (posts.length > 1 ? 'View post ' + (index + 1) : 'View post') + ' ↗';
    return link;
  }));
  counter.textContent = work.category + '  ·  ' + (current + 1) + ' of ' + selection.length;
  watch.href = work.href;
  watch.querySelector('span').textContent = work.kind === 'post' ? 'View post' : 'Watch video';
  orderPiece.hidden = work.kind === 'post';
}

function renderGallery(expanded = false) {
  const displayed = expanded ? selection : selection.slice(0, previewCount);
  grid.replaceChildren(...displayed.map(printFor));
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
  renderGallery(more.getAttribute('aria-expanded') === 'true');
});

more.addEventListener('click', () => {
  const expand = more.getAttribute('aria-expanded') === 'false';
  renderGallery(expand);
  if (expand) {
    const nextPrint = grid.children[previewCount];
    nextPrint.focus({ preventScroll: true });
    const tall = nextPrint.getBoundingClientRect().height >= window.innerHeight;
    nextPrint.scrollIntoView({ block: tall ? 'start' : 'center' });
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

orderPiece.addEventListener('click', () => {
  viewer.close();
  location.href = 'order.html?video=' + selection[current].id + '#request';
});

filters.hidden = false;
renderGallery();
