'use strict';

const byId = id => document.getElementById(id);
const titles = new Map(catalog);
const labelFor = id => titles.get(id) || 'YouTube video ' + id;
const videoUrl = id => 'https://www.youtube.com/watch?v=' + id;
const featured = ['Haw1gmRlq0U', 'tz4sNpUjLVI', 'Q_zYuHfmh5s', 'jy6fa9IjLVc', 'NJ8hrtYTND8', 'qNssnVqT7fk',
  'zXaaKLBqYA0', 'v6W8gpIdfqQ', '8GMI053Sv4g', 'AynR7GTmkEE', 'BAH8HR5BLQY', 'CVJpdNZnxHI'];
const latest = catalog.slice(0, 3).map(([id]) => id);
const videoIds = [...new Set([...latest, ...featured.filter(id => titles.has(id)), ...titles.keys()])];
const pageSize = 12;
const search = byId('search');
const results = document.querySelector('.catalog-grid');
const pages = document.querySelector('.pagination');
const requestPanel = byId('request');
const orderForm = byId('order-form');
const lines = orderForm.querySelector('.items');
const jump = document.querySelector('.jump');
const preview = byId('email-preview');
const message = preview.querySelector('textarea');
const compose = preview.querySelector('.compose');
const recipient = byId('recipient').textContent.trim();
const emailSubject = 'Artwork order request — Arts by Vero';
let items = savedItems();
let matches = videoIds;
let page = 0;
let panelVisible = false;

// Only the video ID is used. Share tracking data and unrelated URLs stay out of the email.
function readVideoId(input) {
  try {
    const url = new URL(input.includes('://') ? input : 'https://' + input);
    if (!['https:', 'http:'].includes(url.protocol) || url.username || url.password) return null;
    const domain = url.hostname.replace(/^(www\.|m\.|music\.)/, '');
    const parts = url.pathname.split('/').filter(Boolean);
    let id;
    if (domain === 'youtu.be') id = parts[0];
    if (domain === 'youtube.com' || domain === 'youtube-nocookie.com') {
      if (parts[0] === 'watch') id = url.searchParams.get('v');
      if (['shorts','embed','live'].includes(parts[0])) id = parts[1];
    }
    return id && videoPattern.test(id) ? id : null;
  } catch {
    return null;
  }
}

function videoPreview(link, id) {
  link.href = videoUrl(id);
  link.setAttribute('aria-label', 'Watch ' + labelFor(id) + ' on YouTube');
  if (titles.has(id)) {
    const image = new Image();
    image.alt = labelFor(id);
    image.loading = 'lazy';
    loadArtwork(image, 'assets/catalog/' + id + '.webp');
    link.prepend(image);
  } else {
    link.classList.add('unlisted');
    link.append(document.createTextNode('YouTube'));
  }
}

function updateButtons() {
  for (const button of results.querySelectorAll('.add-item')) {
    const id = button.dataset.video;
    const selected = items.some(item => item.id === id);
    button.classList.toggle('added', selected);
    button.querySelector('use').setAttribute('href', selected ? '#check' : '#plus');
    button.querySelector('span').textContent = selected ? 'Added' : 'Add';
    button.setAttribute('aria-label', (selected ? 'Review ' : 'Add ') + labelFor(id));
  }
}

function renderPage() {
  const offset = page * pageSize;
  const ids = matches.slice(offset, offset + pageSize);
  const count = matches.length;
  const customLink = count === 1 && !titles.has(ids[0]);
  byId('results-count').textContent = customLink ? 'Linked video' :
    count === 1 ? '1 video' : (count > pageSize ? (offset + 1) + '–' + (offset + ids.length) + ' of ' : '') + count + ' videos';
  byId('no-results').hidden = count > 0;
  pages.hidden = count <= pageSize;
  pages.querySelector('.previous').disabled = page === 0;
  pages.querySelector('.next').disabled = offset + pageSize >= count;
  pages.querySelector('span').textContent = 'Page ' + (page + 1) + ' of ' + Math.ceil(count / pageSize);
  results.replaceChildren(...ids.map(id => {
    const product = byId('product').content.firstElementChild.cloneNode(true);
    product.querySelector('h3').textContent = labelFor(id);
    videoPreview(product.querySelector('a'), id);
    const button = product.querySelector('button');
    button.dataset.video = id;
    button.addEventListener('click', () => {
      if (items.some(item => item.id === id)) {
        goToRequest();
      } else {
        appendItem(id);
      }
    });
    return product;
  }));
  updateButtons();
}

function findProjects() {
  const query = search.value.trim();
  const id = readVideoId(query);
  const seemsLink = /:\/\/|youtu\.be\/|youtube\.com\//i.test(query);
  const terms = query.toLowerCase().split(/\s+/);
  matches = id ? [id] : videoIds.filter(key => {
    const title = labelFor(key).toLowerCase();
    return key === query || terms.every(term => title.includes(term));
  });
  byId('no-results').querySelector('p').textContent = seemsLink
    ? 'Paste the full link to an individual YouTube video or Short.'
    : 'No matching artwork. Try a shorter search or paste the video link from YouTube.';
  page = 0;
  renderPage();
}

function browse() {
  search.value = '';
  findProjects();
  search.focus({ preventScroll: true });
  byId('browse').scrollIntoView();
}

function goToRequest() {
  requestPanel.focus({ preventScroll: true });
  requestPanel.scrollIntoView({ block: 'start' });
}

search.addEventListener('input', findProjects);
for (const button of document.querySelectorAll('.browse-more, #no-results button')) {
  button.addEventListener('click', browse);
}
for (const button of pages.querySelectorAll('button')) {
  button.addEventListener('click', () => {
    page += button.classList.contains('previous') ? -1 : 1;
    renderPage();
    results.querySelector('a').focus({ preventScroll: true });
    byId('browse').scrollIntoView();
  });
}

function updateJump() {
  jump.hidden = !items.length || panelVisible;
  jump.querySelector('span').textContent = 'View request · ' + byId('item-total').textContent;
}
new IntersectionObserver(([entry]) => {
  panelVisible = entry.isIntersecting;
  updateJump();
}, { rootMargin: '0px 0px -72px 0px' }).observe(requestPanel);

function saveItems() {
  try {
    sessionStorage.setItem(basketKey, JSON.stringify(items));
  } catch {
    // The current request remains usable if the browser blocks storage.
  }
  updateCount(items);
  const total = items.reduce((sum, item) => sum + item.quantity, 0);
  byId('item-total').textContent = total + (total === 1 ? ' item' : ' items');
  updateJump();
}

function itemRow(item) {
  const row = byId('line').content.firstElementChild.cloneNode(true);
  const name = labelFor(item.id);
  const input = row.querySelector('input[type="number"]');
  const notes = row.querySelector('.details');
  const less = row.querySelector('.less');
  const increase = row.querySelector('.increase');
  const remove = row.querySelector('.remove');
  videoPreview(row.querySelector('a'), item.id);
  row.querySelector('h3').textContent = name;
  input.value = item.quantity;
  notes.value = item.details;
  input.setAttribute('aria-label', 'Quantity for ' + name);
  notes.setAttribute('aria-label', 'Item details for ' + name);
  less.setAttribute('aria-label', 'Decrease quantity for ' + name);
  increase.setAttribute('aria-label', 'Increase quantity for ' + name);
  remove.setAttribute('aria-label', 'Remove ' + name);
  function setQuantity() {
    if (!input.validity.valid) return;
    item.quantity = input.valueAsNumber;
    less.disabled = item.quantity === 1;
    increase.disabled = item.quantity === 999;
    saveItems();
  }
  less.disabled = item.quantity === 1;
  increase.disabled = item.quantity === 999;
  for (const button of [less, increase]) {
    button.addEventListener('click', () => {
      input.value = item.quantity + (button === less ? -1 : 1);
      setQuantity();
    });
  }
  input.addEventListener('input', setQuantity);
  notes.addEventListener('input', () => {
    item.details = notes.value;
    saveItems();
  });
  row.querySelector('.another-design').addEventListener('click', () => {
    const added = appendItem(item.id);
    added.querySelector('.details').focus();
  });
  remove.addEventListener('click', () => {
    items = items.filter(other => other !== item);
    row.remove();
    refreshRequest();
    byId('change').textContent = name + ' removed.';
    (lines.querySelector('.remove') || byId('empty').querySelector('button')).focus({preventScroll:true});
  });
  return row;
}

function refreshRequest() {
  byId('empty').hidden = items.length > 0;
  orderForm.hidden = !items.length;
  saveItems();
  updateButtons();
}

function appendItem(id) {
  const item = { id, quantity: 1, details: '' };
  items.push(item);
  const row = itemRow(item);
  lines.append(row);
  lines.scrollTop = lines.scrollHeight;
  refreshRequest();
  byId('change').textContent = labelFor(id) + ' added to your request.';
  return row;
}

function draft() {
  const body = ['Hi Veronica,', '', 'Could you let me know the price, availability and delivery options for these items?', ''];
  items.forEach(({id, quantity, details}, i) => {
    body.push((i + 1) + '. ' + labelFor(id) + ' × ' + quantity, videoUrl(id));
    if (details.trim()) body.push('Details: ' + details.trim());
    body.push('');
  });
  if (byId('area').value.trim()) body.push('Delivery area: ' + byId('area').value.trim(), '');
  body.push('Thank you,', byId('customer').value.trim(), 'Reply to: ' + byId('reply').value.trim());
  return body.join('\r\n');
}

orderForm.addEventListener('submit', event => {
  event.preventDefault();
  if (!items.length) return;
  const body = draft();
  const base = 'mailto:' + recipient + '?subject=' + encodeURIComponent(emailSubject);
  const draftLink = base + '&body=' + encodeURIComponent(body);
  // Large mailto links may be silently truncated by a browser or mail client.
  const needsPaste = draftLink.length > 1800;
  compose.href = needsPaste ? base : draftLink;
  message.value = body;
  message.scrollTop = 0;
  byId('instructions').textContent = needsPaste
    ? 'This request is long. Copy it first, then open your email app, paste the text, and send it.'
    : 'Open your email app to send this draft. If it doesn’t open, copy the request and email it to the address above.';
  byId('email-status').textContent = '';
  preview.classList.toggle('long-request', needsPaste);
  preview.showModal();
});

preview.querySelector('.copy').addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(message.value);
    byId('email-status').textContent = 'Copied. Paste the request into your email.';
  } catch {
    message.focus();
    message.select();
    byId('email-status').textContent = 'The request is selected. Use Copy on your device, then paste it into an email.';
  }
});
preview.querySelector('.close').addEventListener('click', () => preview.close());
preview.querySelector('.edit').addEventListener('click', () => preview.close());
preview.addEventListener('click', event => {
  if (event.target === preview) {
    const rect = preview.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) preview.close();
  }
});

function restore() {
  lines.replaceChildren(...items.map(itemRow));
  refreshRequest();
}
renderPage();
restore();
const initialVideo = new URLSearchParams(location.search).get('video');
if (titles.has(initialVideo)) {
  if (!items.some(item => item.id === initialVideo)) appendItem(initialVideo);
  // A reload after removing an item shouldn't add it back.
  history.replaceState(null, '', 'order.html#request');
}
window.addEventListener('pageshow', event => {
  if (event.persisted) {
    items = savedItems();
    restore();
  }
});
