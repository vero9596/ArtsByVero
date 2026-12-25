'use strict';

(() => {
  const shorts = catalog.filter(([, , kind]) => kind === 'short');
  if (!shorts.length) return;

  const slider = document.querySelector('.shorts-slider');
  const track = slider.querySelector('.shorts-track');
  const controls = slider.querySelector('.shorts-controls');
  const [previous, next] = controls.querySelectorAll('button');
  const range = controls.querySelector('input');
  const count = controls.querySelector('.shorts-count');
  const template = document.getElementById('short-card');
  const cards = shorts.map(([id, title], index) => {
    const card = template.content.firstElementChild.cloneNode(true);
    const watch = card.querySelector('.short-watch');
    const order = card.querySelector('.short-order');
    card.setAttribute('aria-label', (index + 1) + ' of ' + shorts.length);
    watch.href = 'https://www.youtube.com/shorts/' + id;
    watch.setAttribute('aria-label', 'Watch ' + title + ' on YouTube');
    loadArtwork(watch.querySelector('img'), 'assets/catalog/' + id + '.webp');
    watch.querySelector('.short-title').textContent = title;
    order.href = 'order.html?video=' + id + '#request';
    order.setAttribute('aria-label', 'Order from ' + title);
    order.title = 'Order from this Short';
    // Only the cards in view belong in the keyboard tab order.
    watch.tabIndex = order.tabIndex = -1;
    return card;
  });

  track.append(...cards);
  slider.hidden = false;

  let first = 0;
  let visible = 0;
  let step = 0;
  let lastStart = 0;

  function setTabOrder(start, length, tabIndex) {
    for (const card of cards.slice(start, start + length)) {
      for (const link of card.querySelectorAll('a')) link.tabIndex = tabIndex;
    }
  }

  function update() {
    const size = cards.length - lastStart;
    const start = Math.max(0, Math.min(lastStart, Math.round(track.scrollLeft / step)));
    if (first === start && visible === size) return;
    setTabOrder(first, visible, -1);
    first = start;
    visible = size;
    setTabOrder(first, visible, 0);

    controls.hidden = lastStart === 0;
    previous.disabled = first === 0;
    next.disabled = first === lastStart;
    range.max = lastStart + 1;
    range.value = first + 1;
    range.style.setProperty('--progress', 100 * first / (lastStart || 1) + '%');
    count.textContent = (first + 1) + '–' + (first + visible) + ' of ' + cards.length;
    range.setAttribute('aria-valuetext', 'Shorts ' + count.textContent);
  }

  function measure() {
    const style = getComputedStyle(track);
    const size = Number(style.getPropertyValue('--per-row'));
    lastStart = Math.max(0, cards.length - size);
    step = (track.getBoundingClientRect().width + parseFloat(style.columnGap)) / size;
    update();
  }

  function moveTo(index, behavior = 'auto') {
    track.scrollTo({ left: Math.max(0, Math.min(lastStart, index)) * step, behavior });
  }

  previous.addEventListener('click', () => moveTo(first - visible));
  next.addEventListener('click', () => moveTo(first + visible));
  range.addEventListener('input', () => moveTo(range.valueAsNumber - 1, 'instant'));
  track.addEventListener('scroll', update, { passive: true });
  track.addEventListener('keydown', event => {
    const card = event.target.closest('.short-card');
    if (!card || event.altKey || event.metaKey || event.ctrlKey) return;
    const index = cards.indexOf(card);
    const target = { ArrowLeft: index - 1, ArrowRight: index + 1, Home: 0, End: cards.length - 1 }[event.key];
    if (target === undefined) return;
    event.preventDefault();
    if (!cards[target]) return;
    if (target < first) moveTo(target, 'instant');
    if (target >= first + visible) moveTo(target - visible + 1, 'instant');
    const selector = event.target.matches('.short-order') ? '.short-order' : '.short-watch';
    cards[target].querySelector(selector).focus({ preventScroll: true });
  });

  new ResizeObserver(measure).observe(track);
  measure();
})();
