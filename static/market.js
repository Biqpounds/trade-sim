/* Public market refresh and presentation only. Python makes every trade decision. */
(() => {
  'use strict';
  const panel = document.querySelector('[data-market-panel]');
  if (panel) {
    const form = panel.querySelector('[data-market-refresh]');
    const message = panel.querySelector('[data-refresh-message]');
    const symbol = panel.dataset.symbol;
    const statusURL = '/market/status' + (symbol ? '?symbol=' + encodeURIComponent(symbol) : '');
    let busy = false;
    let lastAttempt = 0;
    const signature = (body) => JSON.stringify(body.companies.map(row => [row.symbol, row.checked_at, row.attempted_at, row.error, row.retry_after]));
    async function status() {
      const response = await fetch(statusURL, {credentials: 'same-origin'});
      if (!response.ok) throw new Error('Status unavailable');
      return response.json();
    }
    async function refresh(manual = false) {
      if (busy || document.hidden || (!manual && Date.now() - lastAttempt < 60000)) return;
      busy = true; lastAttempt = Date.now();
      try {
        const before = await status();
        const response = await fetch(form.action, {method: 'POST', body: new FormData(form),
          credentials: 'same-origin', headers: {'Accept': 'application/json'}});
        if (!response.ok) throw new Error('Refresh unavailable');
        const result = await response.json();
        message.textContent = result.message;
        if (result.status === 'pending') {
          for (let attempt = 0; attempt < 60 && !document.hidden; attempt++) {
            await new Promise(resolve => window.setTimeout(resolve, 2000));
            if (document.hidden) break;
            const after = await status();
            if (!after.companies.some(row => row.pending) && signature(after) !== signature(before)) {
              window.location.reload(); return;
            }
          }
          message.textContent = 'The check may still be running. Use Refresh prices to check again.';
        } else if (manual) {
          window.location.reload(); return;
        }
      } catch (_) {
        message.textContent = 'Could not check prices. Saved values remain visible with their timestamps. Try again later.';
      } finally { busy = false; }
    }
    form.addEventListener('submit', event => {event.preventDefault(); refresh(true);});
    document.addEventListener('visibilitychange', () => {if (!document.hidden) refresh();});
    window.setInterval(() => refresh(), 60000);
    refresh();
  }

  const chartData = document.querySelector('#chart-data');
  const canvas = document.querySelector('#price-chart');
  if (chartData && canvas && window.Chart) {
    const data = JSON.parse(chartData.textContent);
    new Chart(canvas, {
      type: 'line',
      data: {labels: data.points.map(point => point.date), datasets: [{label: data.symbol + ' daily Close (USD)',
        data: data.points.map(point => point.close_cents / 100), borderColor: '#93c5fd',
        backgroundColor: '#93c5fd20', fill: true, tension: 0, pointRadius: data.points.length < 5 ? 4 : 1,
        pointHitRadius: 12, spanGaps: false}]},
      options: {responsive: true, maintainAspectRatio: false, animation: false,
        interaction: {mode: 'index', intersect: false},
        plugins: {legend: {labels: {color: '#e2e8f0'}}, tooltip: {callbacks: {
          label: item => 'Close: $' + item.parsed.y.toFixed(2) + (data.points[item.dataIndex].complete ? '' : ' (provisional)')
        }}},
        scales: {x: {title: {display: true, text: 'Trading date', color: '#cbd5e1'},
          ticks: {color: '#cbd5e1', maxTicksLimit: 3, maxRotation: 0}, grid: {color: '#334155'}},
          y: {title: {display: true, text: 'USD', color: '#cbd5e1'}, ticks: {color: '#cbd5e1'}, grid: {color: '#334155'}}}
      }
    });
  }

  const order = document.querySelector('[data-trade-estimate]');
  if (order) {
    const quantity = order.querySelector('[name="shares"]');
    const total = order.querySelector('[data-total-estimate]');
    const profit = order.querySelector('[data-profit-estimate]');
    const allocated = order.querySelector('[data-cost-estimate]');
    function money(value) {
      const negative = value < 0n;
      const absolute = negative ? -value : value;
      return (negative ? '-' : '') + '$' + (absolute / 100n).toLocaleString('en-US') + '.' + (absolute % 100n).toString().padStart(2, '0');
    }
    function estimate() {
      if (!/^[1-9][0-9]{0,4}$/.test(quantity.value) || Number(quantity.value) > 10000) {
        total.textContent = 'Enter 1–10,000 whole shares';
        if (profit) profit.textContent = 'Unavailable';
        if (allocated) allocated.textContent = 'Unavailable';
        return;
      }
      const shares = BigInt(quantity.value);
      const proceeds = shares * BigInt(order.dataset.price);
      total.textContent = money(proceeds);
      if (profit) {
        const owned = BigInt(order.dataset.owned);
        allocated.textContent = shares > owned || owned === 0n ? 'Unavailable' : money(BigInt(order.dataset.cost) * shares / owned);
        profit.textContent = shares > owned || owned === 0n ? 'You do not own enough shares' :
          money(proceeds - BigInt(order.dataset.cost) * shares / owned);
      }
    }
    quantity.addEventListener('input', estimate);
    estimate();
  }
})();
