/* Self-contained. The closing replay never reads the opening switch or the
   revised quote. Both scorecards start with exactly the original offers. */
(() => {
  'use strict';
  const cards = [...document.querySelectorAll('.cr-score')];
  if (!cards.length) return;
  const offers = [...cards[0].querySelectorAll('.sc-row')].map(row => ({
    id: row.dataset.firm,
    quote: Number(row.querySelector('.sc-quote').textContent.slice(1)),
    quality: Number(row.querySelector('.sc-quality').textContent),
    expired: row.hasAttribute('data-expired')
  }));

  function rank(filter = false, cQuote = 40) {
    const active = offers.filter(o => !filter || !o.expired);
    const quote = o => o.id === 'C' ? cQuote : o.quote;
    const low = Math.min(...active.map(quote));
    const scores = active.map(o => {
      const points = 50 * low / quote(o);
      return { id: o.id, price: points, total: o.quality + points };
    });
    const [first, next] = [...scores].sort((a, b) => b.total - a.total);
    const margin = first.total - next.total;
    const lead = margin === 0
      ? 'A and B tie at ' + first.total + '.'
      : first.id + ' leads by ' + margin + (margin === 1 ? ' point.' : ' points.');
    return { scores, low, lead, winner: margin ? first.id : null };
  }

  function scorecard(card) {
    const original = rank().scores;
    const control = card.querySelector('input');
    const rows = [...card.querySelectorAll('.sc-row')];
    function update() {
      const filtered = control.checked;
      const { scores, low, lead, winner } = rank(filtered);
      card.classList.toggle('sc-filtered', filtered);
      rows.forEach((row, i) => {
        const o = offers[i];
        const score = scores.find(entry => entry.id === o.id);
        const label = 'Supplier ' + o.id + ', €' + o.quote + (o.expired ? ', expired accreditation' : '');
        row.classList.toggle('sc-winner', winner === o.id);
        if (!score) {
          row.setAttribute('aria-label', label + ', excluded from ranking');
          return;
        }
        row.style.setProperty('--price', score.price + '%');
        row.querySelector('.sc-price').textContent = score.price;
        const change = score.total - original[i].total;
        row.querySelector('.sc-change').textContent = change ? '+' + change : '';
        row.querySelector('.sc-total b').textContent = score.total;
        row.setAttribute('aria-label', label + ', quality ' + o.quality +
          ', price ' + score.price + ', total ' + score.total);
      });
      card.querySelector('.sc-base').textContent = '€' + low;
      card.querySelector('.cr-result').textContent = lead;
    }
    control.checked = false;
    control.addEventListener('change', update);
    update();
    card.querySelector('.cr-switch').hidden = false;
  }

  function reviewPaths(figure) {
    const options = figure.querySelector('.rp-choice');
    const buttons = options.querySelectorAll('button');
    const on = figure.querySelector('.rp-on');
    function review(method) {
      const bySupplier = method === 'supplier';
      figure.dataset.review = method;
      buttons.forEach(el => el.setAttribute('aria-pressed', String(el.dataset.method === method)));
      on.querySelector('.rp-b small').textContent = bySupplier ? 'Approved' : 'Rejected';
      on.querySelector('.rp-name').textContent = bySupplier ? 'B' : 'A';
      on.querySelector('.rp-price').textContent = bySupplier ? '€80' : '€100';
      on.querySelector('.rp-term').textContent = bySupplier ? '12 months' : '24 months';
      on.setAttribute('aria-label', bySupplier
        ? 'Filter on. B passes in round one. The order costs €80 with a 12-month warranty.'
        : 'Filter on. B is rejected, then A passes in round two. The order costs €100 with a 24-month warranty.');
      figure.querySelector('.cr-result').textContent = bySupplier
        ? 'One round each. Only A complies.' : 'Same purchase, one extra round.';
    }
    buttons.forEach(el => el.addEventListener('click', () => review(el.dataset.method)));
    review('supplier');
    options.hidden = false;
    figure.querySelector('.rp-fixed').hidden = true;
    figure.hidden = false;
  }

  function revisedQuote(figure) {
    const range = figure.querySelector('input');
    const graph = figure.querySelector('.cq-graph');
    const min = Number(range.min), max = Number(range.max);
    const y = points => 100 * (80 - points) / (80 - 62);
    const left = rank(false, min), right = rank(false, max);
    function label(container, value, height, id) {
      const text = document.createElement('span');
      text.textContent = value;
      text.style.top = y(height) + '%';
      if (id) text.dataset.firm = id;
      graph.querySelector(container).append(text);
    }
    [64, 68, 72, 76, 80].forEach(n => label('.cq-grid', n, n));
    const marks = right.scores.map(({ id, total }, i) => {
      const selector = '[data-firm="' + id + '"]';
      // C is the cheapest throughout €40–€60. Each score is affine on this interval.
      const line = graph.querySelector('path' + selector);
      line.setAttribute('d', 'M0 ' + y(left.scores[i].total) + ' L100 ' + y(total));
      label('.cq-ends', id, total, id);
      return { value: figure.querySelector('.cq-legend ' + selector + ' b'), dot: graph.querySelector('i' + selector) };
    });

    function update() {
      const bid = range.valueAsNumber;
      const { scores, lead, winner } = rank(false, bid);
      graph.style.setProperty('--bid', (bid - min) / (max - min) * 100 + '%');
      graph.classList.toggle('cq-tie', !winner);
      const quote = '€' + bid;
      figure.querySelector('output').textContent = quote;
      range.setAttribute('aria-valuetext', quote + '. ' + lead);
      marks.forEach(({ value, dot }, i) => {
        value.textContent = scores[i].total;
        dot.style.top = y(scores[i].total) + '%';
      });
      figure.querySelector('.cr-result').textContent = lead;
    }

    function pointAt(event) {
      const bounds = graph.getBoundingClientRect();
      const fraction = Math.max(0, Math.min(1, (event.clientX - bounds.left) / bounds.width));
      range.value = Math.round(min + (max - min) * fraction);
      update();
    }
    graph.addEventListener('pointerdown', event => {
      if (!event.isPrimary || event.button !== 0) return;
      graph.setPointerCapture(event.pointerId);
      pointAt(event);
    });
    graph.addEventListener('pointermove', event => {
      if (graph.hasPointerCapture(event.pointerId)) pointAt(event);
    });
    range.value = max;
    range.addEventListener('input', update);
    update();
    const table = figure.previousElementSibling;
    if (table?.classList.contains('cr-static-quote')) table.hidden = true;
    figure.hidden = false;
  }

  cards.forEach(scorecard);
  document.querySelectorAll('.cr-paths[data-review="supplier"]').forEach(reviewPaths);
  document.querySelectorAll('.cr-quote').forEach(revisedQuote);
})();
