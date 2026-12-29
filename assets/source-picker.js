// All seven guides are in the HTML. Enable the comparison only after initialisation.
(() => {
  'use strict';
  const picker = document.getElementById('source-picker');
  if (!picker) return;
  const choices = picker.querySelector('.source-choices');
  const question = picker.querySelector('[data-question]');
  const compare = picker.querySelector('[data-compare]');
  const results = picker.querySelector('.source-results');
  const status = picker.querySelector('.source-status');
  const cards = Array.from(results.children);
  const byKey = new Map(cards.map(card => [card.dataset.source, card]));
  let previous = 'kev';

  function render() {
    const key = question.value;
    const showAll = key === 'all';
    if (showAll) compare.value = '';
    // Swapping the two sources keeps both sides available for comparison.
    if (compare.value === key) compare.value = previous === 'all' ? '' : previous;
    previous = key;
    compare.disabled = showAll;
    for (const option of compare.options) option.disabled = option.value === key;

    const selected = showAll ? cards : [byKey.get(key), byKey.get(compare.value)].filter(Boolean);
    // Match reading and keyboard order to the selected question, including after a swap.
    results.replaceChildren(...selected);
    results.classList.toggle('single', selected.length === 1);
    status.textContent = selected.map(card => card.querySelector('h3').textContent).join(' · ');
  }

  question.value = previous;
  compare.value = 'epss';
  render();
  question.addEventListener('change', render);
  compare.addEventListener('change', render);
  choices.hidden = false;
})();
