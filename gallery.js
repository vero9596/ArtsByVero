'use strict';

// Each local image uses the video ID of its original YouTube Short.
const works = [
  { id: 'Haw1gmRlq0U', title: 'Boho portrait', category: 'Painting', alt: 'Woman in a red wrap and sunglasses against bold shapes and leaves' },
  { id: 'tz4sNpUjLVI', title: 'Eye of the tiger', category: 'Drawing', alt: 'Close-up of a white tiger with black stripes and a vivid blue eye' },
  { id: 'Q_zYuHfmh5s', title: 'Lion at sunset', category: 'Painting', alt: 'A lion silhouetted on a cliff against an orange and yellow sunset' },
  { id: 'qNssnVqT7fk', title: 'Paper stars', category: 'Paper craft', alt: 'Folded blue and green stars with a light dusting of glitter' },
  { id: 'NJ8hrtYTND8', title: 'Spring in Japan', category: 'Drawing', alt: 'A pagoda, pink blossoms and a snow-capped mountain in a sketchbook' },
  { id: '8GMI053Sv4g', title: 'Flight of ideas', category: 'Drawing', alt: 'Birds emerging from a pencil in a graphite sketch' },
  { id: 'v6W8gpIdfqQ', title: 'Two worlds, one sky', category: 'Painting', alt: 'A bright sun and pink clouds beside a starry blue sky with a crescent moon' },
  { id: 'AynR7GTmkEE', title: 'Honeycomb bauble', category: 'Paper craft', alt: 'Pink and red paper folded into a round hanging decoration' },
  { id: 'BAH8HR5BLQY', title: 'Golden silhouette', category: 'Painting', alt: 'A woman in profile framed by a gold circle and draped gold fabric' },
  { id: '67UrRPOqwo0', title: 'In bloom', category: 'Drawing', alt: 'A delicate flower drawn in a single shade of red' },
  { id: 'xOLZJ05rKjc', title: 'Wild Africa', category: 'Painting', alt: 'A giraffe, rhino, elephant and lion at sunset inside the outline of Africa' },
  { id: '4MVdDbFsn7E', title: 'Paper poinsettia', category: 'Paper craft', alt: 'Handmade poinsettia with folded red petals and green leaves' },
  { id: 'KaagmXzeDIk', title: 'A sea of dreams', category: 'Drawing', alt: 'A blue mermaid tail surrounded by shells and underwater plants' },
  { id: 'LtmaHErH_bI', title: 'A wild gaze', category: 'Drawing', alt: 'A tiger sketched in pencil with one multicolored eye' },
  { id: 'w0r6HOImGw0', title: 'Autumn deer', category: 'Painting', alt: 'A black deer with branching antlers against two orange circles' },
  { id: 'nFRDEe7Seo8', title: 'A little tree', category: 'Paper craft', alt: 'Folded blue paper Christmas tree topped with a gold star' },
];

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
let selection = works;
let current = 0;

function showWork(index) {
  current = (index + selection.length) % selection.length;
  const work = selection[current];
  fullArt.src = 'assets/art/' + work.id + '.webp';
  fullArt.alt = work.alt;
  artName.textContent = work.title;
  counter.textContent = work.category + '  ·  ' + (current + 1) + ' of ' + selection.length;
  watch.href = 'https://www.youtube.com/shorts/' + work.id;
}

function makePrint(work, index) {
  const button = document.createElement('button');
  button.className = 'print';
  button.setAttribute('aria-haspopup', 'dialog');
  button.setAttribute('aria-label', 'View ' + work.title + ', ' + work.category.toLowerCase());

  const frame = document.createElement('span');
  frame.className = 'art-preview';
  const image = new Image(840, 1493);
  image.alt = work.alt;
  image.loading = 'lazy';
  image.src = 'assets/art/' + work.id + '.webp';
  frame.append(image);

  const title = document.createElement('span');
  title.textContent = work.title;
  button.append(frame, title);
  button.addEventListener('click', () => {
    showWork(index);
    viewer.showModal();
  });
  return button;
}

function renderGallery(expanded = false) {
  const displayed = expanded ? selection : selection.slice(0, previewCount);
  grid.replaceChildren(...displayed.map(makePrint));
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
