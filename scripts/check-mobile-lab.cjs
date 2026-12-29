'use strict';
// Exercise the real script against both published question sets, without a browser.
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const read = file => readFileSync(path.resolve(__dirname, '..', file), 'utf8');
const script = new vm.Script(read('assets/mobile-lab.js'), { filename: 'mobile-lab.js' });

function node(children = {}, dataset = {}, hidden = false) {
  const classes = new Set();
  return {
    dataset, hidden, classes,
    classList: {
      toggle(key, on) { if (on) classes.add(key); else classes.delete(key); },
      remove(key) { classes.delete(key); },
    },
    querySelector(key) { return children[key]; },
    querySelectorAll(key) { return children[key]; },
    addEventListener(event, callback) { assert.equal(event, 'click'); this.click = callback; },
    setAttribute(key, value) { this[key] = value; },
    removeAttribute(key) {
      if (key === 'data-outcome') delete dataset.outcome;
      else delete this[key];
    },
  };
}

for (const prefix of ['', 'en/']) {
  const html = read(prefix + 'chapters/26-mobile-attack.html');
  assert.match(html, /assets\/mobile-lab\.js/);
  const lab = html.match(/id="mobile-practice">([\s\S]*?)<\/section>/)[1];
  assert.match(lab, /href="21-open-source-intelligence\.html#source-picker"/);
  assert.match(lab, /class="ml-nav" hidden/);
  if (prefix) assert.doesNotMatch(lab, /\p{Script=Han}/u);
  const [, yes, no] = lab.match(/class="ml-board" data-yes="([^"]+)" data-no="([^"]+)"/);
  assert.match(no, prefix ? /Try again/i : /再試/);
  const steps = Array.from(lab.split('class="ml-case"')[0].matchAll(/<button\b/g), () => node());
  let focused;
  const panels = Array.from(lab.matchAll(/class="ml-case" data-correct="(\d+)">([\s\S]*?)<\/details>/g),
    ([, correct, body], index) => {
      assert.match(body, /class="ml-options" hidden/);
      const title = body.match(/<h3 tabindex="-1">(.+?)<\/h3>/)[1];
      assert.match(title, prefix ? /[A-Za-z]/ : /\p{Script=Han}/u);
      const answers = [...body.matchAll(/data-answer="(\d+)"><b[^>]*>.<\/b>(.+?)<\/button>/g)];
      assert.deepEqual(answers.map(a => a[1]), ['0', '1', '2']);
      const [, answer, textContent] = body.match(/<\/summary>\s*<strong>(.+?)<\/strong><p>(.+?)<\/p>/);
      assert.equal(answers[correct][2], answer, 'Interactive answer must match the static guide');
      const choices = answers.map(([, id]) => node({}, { answer: id }));
      return node({
        '.ml-options': node({ '[data-answer]': choices }, {}, true),
        '[data-answer]': choices, details: { hidden: false }, 'details p': { textContent },
        h3: { focus() { focused = index; } },
      }, { correct });
    });
  assert.equal(steps.length, 4);
  assert.equal(panels.length, 4);
  const choices = panels.map(panel => panel.querySelectorAll('[data-answer]'));
  const score = {}, feedback = node(), next = node({}, {}, true), reset = node();
  const nav = node({ button: steps, '[data-score]': score }, {}, true);
  const finish = node({ button: reset }, {}, true);
  const board = node({
    '.ml-case': panels, '.ml-nav': nav, '.ml-next': next, '.ml-feedback': feedback,
    '.ml-finish': finish, '[data-answer]': choices.flat(),
  }, { yes, no });
  script.runInNewContext({ document: node({ '.ml-board': board }) });

  function expect(index, count) {
    assert.equal(score.textContent, count + ' / 4');
    assert.equal(finish.hidden, count !== 4);
    assert.equal(next.hidden, count === 4 || !steps[index].classes.has('ml-done'));
    assert.equal(steps.filter(step => step.classes.has('ml-done')).length, count);
    panels.forEach((panel, i) => {
      assert.equal(panel.hidden, i !== index);
      assert.equal(steps[i]['aria-current'], i === index ? 'step' : 'false');
    });
  }
  assert.equal(nav.hidden, false);
  assert.ok(panels.every(p => p.querySelector('details').hidden && !p.querySelector('.ml-options').hidden));
  choices[1][panels[1].dataset.correct].click(); // A hidden question cannot earn credit.
  expect(0, 0);
  // Run in order, then jump ahead and wrap past completed questions.
  for (const [order, jump] of [[[0, 1, 2, 3], null], [[0, 3, 1, 2], 3]]) {
    for (const [count, i] of order.entries()) {
      if (i === jump) steps[i].click();
      else if (count) next.click();
      if (count) assert.equal(focused, i);
      expect(i, count);
      assert.equal(feedback.textContent, '');
      const right = choices[i][panels[i].dataset.correct];
      const wrong = choices[i].find(c => c !== right);
      const reason = panels[i].querySelector('details p').textContent;
      wrong.click();
      expect(i, count);
      assert.equal(wrong.dataset.outcome, 'retry');
      assert.equal(feedback.textContent, no + ' · ' + reason);
      right.click();
      wrong.click(); // Completed decisions stay locked.
      expect(i, count + 1);
      assert.equal(wrong.dataset.outcome, undefined);
      assert.equal(right.dataset.outcome, 'pass');
      assert.equal(feedback.textContent, yes + ' · ' + reason);
      assert.ok(choices[i].every(c => c['aria-disabled'] === 'true'));
    }
    reset.click();
    expect(0, 0);
    assert.equal(focused, 0);
    assert.ok(choices.flat().every(c => !c['aria-disabled'] && !c.dataset.outcome));
  }
}
console.log('Mobile lab passed in zh-Hant and en. Checked answers, retries, navigation, progress and reset.');
