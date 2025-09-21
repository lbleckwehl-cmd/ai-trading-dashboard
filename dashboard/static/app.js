async function jget(url){
  const r = await fetch(url);
  const t = await r.text();
  try { return JSON.parse(t); } catch(e){ return []; }
}
function fmt(n, d=2){ if(n==null) return ""; return Number(n).toFixed(d); }

function mkLine(canvasId, labels, label, data){
  const ctx = document.getElementById(canvasId).getContext('2d');
  if(window[canvasId]) window[canvasId].destroy();
  const chart = new Chart(ctx, {
    type: 'line',
    data: { labels: labels, datasets: [{ label, data, fill:false }] },
    options: { responsive:true, maintainAspectRatio:false, scales:{ x:{ticks:{autoSkip:true,maxTicksLimit:8}} } }
  });
  window[canvasId] = chart;
  return chart;
}
function mkBar(canvasId, labels, label, data){
  const ctx = document.getElementById(canvasId).getContext('2d');
  if(window[canvasId]) window[canvasId].destroy();
  const chart = new Chart(ctx, {
    type: 'bar',
    data: { labels: labels, datasets: [{ label, data }] },
    options: { responsive:true, maintainAspectRatio:false, scales:{ x:{ticks:{autoSkip:true,maxTicksLimit:8}} } }
  });
  window[canvasId] = chart;
  return chart;
}

async function loadHourly(){
  const rows = await jget('/api/hourly');
  const labels = rows.map(r => (r.hour_start_local||"").slice(0,16).replace('T',' '));
  mkLine('netChart', labels, 'Net USD', rows.map(r => r.net_usd));
  mkBar('feesChart', labels, 'Fees USD', rows.map(r => r.fees_usd));
  mkLine('winChart', labels, 'Win-Rate %', rows.map(r => (r.win_rate||0)*100));
  mkLine('pfChart', labels, 'Profit Factor', rows.map(r => r.profit_factor));
}
async function loadTrades(){
  const rows = await jget('/api/trades?limit=200');
  const tb = document.querySelector('#tradesTable tbody');
  tb.innerHTML = '';
  rows.slice(-100).reverse().forEach(r => {
    const tr = document.createElement('tr');
    tr.innerHTML = `<td>${r.ts_iso||''}</td><td>${r.symbol||''}</td><td>${r.action||''}</td>
      <td>${r.side||''}</td><td>${fmt(r.qty,6)}</td><td>${fmt(r.price,2)}</td><td>${fmt(r.fee_usd,4)}</td>
      <td>${r.reason||r.ai_reasoning||''}</td>`;
    tb.appendChild(tr);
  });
}
async function loadTuner(){
  const rows = await jget('/api/aituner?limit=100');
  document.getElementById('tunerLog').textContent = rows.reverse().map(r => JSON.stringify(r,null,2)).join('\n\n');
}
async function loadParams(){
  const obj = await jget('/api/params');
  document.getElementById('paramsBox').textContent = JSON.stringify(obj, null, 2);
}
async function loadHealth(){
  const h = await jget('/api/health');
  document.getElementById('health').textContent = h.ok ? `Status: OK (${h.log_dir})` : 'Status: Fehlend';
}
async function refreshAll(){ await loadHealth(); await Promise.all([loadHourly(), loadTrades(), loadTuner(), loadParams()]); }
document.getElementById('refresh').addEventListener('click', refreshAll);
setInterval(refreshAll, 30000);
refreshAll().catch(console.error);
