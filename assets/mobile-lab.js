// Start with a readable, server-rendered exercise. Keep decisions in this tab only.
(() => {
  'use strict';
  const board = document.querySelector('.ml-board');
  if (!board) return;
  const cases = Array.from(board.querySelectorAll('.ml-case'));
  const nav = board.querySelector('.ml-nav');
  const steps = Array.from(nav.querySelectorAll('button'));
  const score = nav.querySelector('[data-score]');
  const feedback = board.querySelector('.ml-feedback');
  const next = board.querySelector('.ml-next');
  const finish = board.querySelector('.ml-finish');
  const completed = new Set();
  let current = 0;

  function respond(correct, show) {
    const explanation = cases[current].querySelector('details p').textContent;
    feedback.classList.toggle('ml-ok', correct);
    feedback.textContent = show ? (correct ? board.dataset.yes : board.dataset.no) + ' · ' + explanation : '';
    score.textContent = completed.size + ' / ' + cases.length;
    steps[current].classList.toggle('ml-done', completed.has(current));
    next.hidden = !correct || completed.size === cases.length;
    finish.hidden = completed.size !== cases.length;
  }

  function display(index, moveFocus) {
    current = index;
    cases.forEach((panel, i) => {
      panel.hidden = i !== current;
      steps[i].setAttribute('aria-current', i === current ? 'step' : 'false');
      if (!completed.has(i)) {
        for (const choice of panel.querySelectorAll('[data-answer]')) choice.removeAttribute('data-outcome');
      }
    });
    respond(completed.has(index), completed.has(index));
    if (moveFocus) cases[index].querySelector('h3').focus();
  }

  cases.forEach((panel, i) => {
    steps[i].addEventListener('click', () => display(i, true));
    const options = panel.querySelector('.ml-options');
    const choices = Array.from(options.querySelectorAll('[data-answer]'));
    for (const choice of choices) {
      choice.addEventListener('click', () => {
        if (i !== current || completed.has(i)) return;
        const correct = choice.dataset.answer === panel.dataset.correct;
        for (const other of choices) other.removeAttribute('data-outcome');
        choice.dataset.outcome = correct ? 'pass' : 'retry';
        if (correct) {
          completed.add(i);
          for (const other of choices) other.setAttribute('aria-disabled', 'true');
        }
        respond(correct, true);
      });
    }
    options.hidden = false;
    panel.querySelector('details').hidden = true;
  });
  next.addEventListener('click', () => {
    for (let n = 1; n <= cases.length; n++) {
      const index = (current + n) % cases.length;
      if (!completed.has(index)) return display(index, true);
    }
  });
  finish.querySelector('button').addEventListener('click', () => {
    completed.clear();
    steps.forEach(step => step.classList.remove('ml-done'));
    board.querySelectorAll('[data-answer]').forEach(choice => choice.removeAttribute('aria-disabled'));
    display(0, true);
  });
  display(0, false);
  nav.hidden = false;
})();
