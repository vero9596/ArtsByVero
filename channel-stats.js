'use strict';

(() => {
  const updated = document.getElementById('stats-updated');
  const subscribers = document.getElementById('stats-subscribers');
  const views = document.getElementById('stats-views');
  const videos = document.getElementById('stats-videos');
  const dateFormat = new Intl.DateTimeFormat('en-GB', {
    day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit'
  });
  const numberFormat = new Intl.NumberFormat('en-GB');
  const minute = 60_000;
  let pending = false;

  function showTime() {
    const date = new Date(updated.dateTime);
    updated.textContent = dateFormat.format(date);
    updated.title = date.toUTCString();
  }

  function display(stats) {
    if (stats?.channelId !== 'UCBxh86kQfC00sU_fNF3b-jQ' ||
        typeof stats.subscribers !== 'string' || !/^\d{1,3}(?:\.\d{1,2})?[KMB]?$/.test(stats.subscribers) ||
        ![stats.views, stats.videos].every(value => Number.isSafeInteger(value) && value >= 0) ||
        typeof stats.updatedAt !== 'string' || !(Date.parse(stats.updatedAt) > Date.parse(updated.dateTime))) return;

    subscribers.textContent = stats.subscribers;
    views.textContent = numberFormat.format(stats.views);
    videos.textContent = numberFormat.format(stats.videos);
    updated.dateTime = stats.updatedAt;
    showTime();
  }

  async function refresh() {
    if (pending || document.hidden || !navigator.onLine) return;
    pending = true;
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 10_000);
    try {
      // Share a cache key across visitors for each minute.
      const response = await fetch('channel-stats.json?t=' + Math.floor(Date.now() / minute), {
        cache: 'no-cache', signal: controller.signal
      });
      if (response.ok) display(await response.json());
    } catch {
      // The last published figures and update time remain visible while offline.
    } finally {
      clearTimeout(timeout);
      pending = false;
    }
  }

  showTime();
  if (location.protocol === 'file:') return;
  window.addEventListener('pageshow', refresh);
  window.addEventListener('online', refresh);
  document.addEventListener('visibilitychange', refresh);
  setInterval(refresh, minute);
})();
