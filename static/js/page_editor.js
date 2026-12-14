(() => {
  const editor = document.querySelector('[data-page-cards]');
  const list = editor.querySelector('[data-card-list]');
  const template = editor.querySelector('[data-card-template]');
  const addButton = editor.querySelector('[data-add-card]');
  const status = editor.querySelector('[data-card-status]');
  const maxCards = Number(editor.dataset.maxCards);

  function refreshCards() {
    const cards = [...list.children];
    cards.forEach((card, index) => {
      card.querySelector('[data-card-number]').textContent = index + 1;
      card.querySelector('[data-card-action="up"]').disabled = index === 0;
      card.querySelector('[data-card-action="down"]').disabled = index === cards.length - 1;
    });
    addButton.disabled = cards.length >= maxCards;
    status.textContent = addButton.disabled ? `Limite de ${maxCards} cartões atingido.` : '';
  }

  addButton.addEventListener('click', () => {
    if (list.children.length >= maxCards) return;
    const fragment = template.content.cloneNode(true);
    const title = fragment.querySelector('input');
    list.append(fragment);
    refreshCards();
    title.focus();
  });

  list.addEventListener('change', (event) => {
    if (event.target.name !== 'card_image') return;
    const card = event.target.closest('[data-page-card]');
    const hasImage = event.target.files.length || card.querySelector('[name="card_image_source"]').value;
    card.querySelector('[data-card-action="remove-image"]').hidden = !hasImage;
  });

  list.addEventListener('click', (event) => {
    const button = event.target.closest('[data-card-action]');
    if (!button) return;
    const card = button.closest('[data-page-card]');
    switch (button.dataset.cardAction) {
      case 'up':
        card.previousElementSibling.before(card);
        break;
      case 'down':
        card.nextElementSibling.after(card);
        break;
      case 'remove-image': {
        const file = card.querySelector('[name="card_image"]');
        file.value = '';
        card.querySelector('[name="card_image_source"]').value = '';
        card.querySelector('[name="card_image_alt"]').value = '';
        card.querySelector('[data-card-image-preview]')?.remove();
        button.hidden = true;
        file.focus();
        return;
      }
      case 'remove': {
        const neighbour = card.nextElementSibling || card.previousElementSibling;
        card.remove();
        refreshCards();
        (neighbour?.querySelector('input') || addButton).focus();
        return;
      }
    }
    refreshCards();
    (button.disabled ? card.querySelector('input') : button).focus();
  });

  refreshCards();
})();
