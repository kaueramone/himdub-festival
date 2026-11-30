(() => {
  const card = document.querySelector('[data-festival-highlight]');
  if (!card) return;
  const key = 'himdub-highlight-' + card.dataset.version;
  try { if (sessionStorage.getItem(key)) return; } catch (_) {}
  const close = () => { card.hidden = true; };
  card.querySelector('[data-highlight-close]').addEventListener('click', close);
  document.addEventListener('keydown', event => { if (event.key === 'Escape') close(); });
  const show = () => {
    if (!card.isConnected) return;
    if (document.hidden || document.querySelector('dialog[open], .audience-consent:not([hidden])')) {
      window.setTimeout(show, 1500); return;
    }
    card.hidden = false;
    try { sessionStorage.setItem(key, 'shown'); } catch (_) {}
  };
  window.setTimeout(show, 1600);
})();
