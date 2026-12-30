/* ZeroTrustGuard grp3 - dashboard frontend */
(function () {
  const $ = (id) => document.getElementById(id);
  const REFRESH_MS = 1000;
  let lastOk = 0;
  let inFlight = false;

  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function fmtTime(t) {
    if (!t) return '--';
    const d = new Date(t);
    if (isNaN(d.getTime())) return esc(t);
    return d.toLocaleTimeString('en-GB', { hour12: false });
  }
  function fmtDateTime(t) {
    if (!t) return '--';
    const d = new Date(t);
    if (isNaN(d.getTime())) return esc(t);
    return d.toLocaleString('en-GB', { hour12: false });
  }
  function num(v, d = 1) {
    if (v === null || v === undefined || v === '' || isNaN(Number(v))) return '--';
    return Number(v).toFixed(d);
  }
  function stateBadge(s) {
    const v = String(s || 'unknown').toLowerCase();
    const cls = v === 'secure' ? 'badge-secure' : (v === 'warning' ? 'badge-warning' : (v === 'rogue' ? 'badge-rogue' : 'badge-low'));
    return '<span class="badge ' + cls + '">' + esc(v) + '</span>';
  }
  function sevBadge(s) {
    const v = String(s || '').toLowerCase();
    const cls = v === 'high' || v === 'critical' ? 'badge-high' : (v === 'medium' ? 'badge-medium' : 'badge-low');
    return '<span class="badge ' + cls + '">' + esc(v || '-') + '</span>';
  }
  function short(s, n) {
    s = String(s == null ? '' : s);
    return s.length > n ? s.slice(0, n - 1) + '\u2026' : s;
  }
  function ageText(s) {
    if (s === null || s === undefined) return '--';
    if (s < 60) return s + ' s ago';
    if (s < 3600) return Math.round(s / 60) + ' min ago';
    return Math.round(s / 3600) + ' h ago';
  }

  function drawChart(canvasId, values, color) {
    const cv = $(canvasId);
    if (!cv) return;
    const dpr = window.devicePixelRatio || 1;
    const w = cv.clientWidth || 400;
    const h = cv.clientHeight || 120;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) {
      cv.width = Math.round(w * dpr);
      cv.height = Math.round(h * dpr);
    }
    const ctx = cv.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    const pts = (values || []).map((v) => (v === null || v === undefined || isNaN(Number(v)) ? null : Number(v)));
    const valid = pts.filter((v) => v !== null);
    ctx.font = '10px "Segoe UI", sans-serif';
    if (valid.length === 0) {
      ctx.fillStyle = 'rgba(138,163,189,.8)';
      ctx.fillText('No data', 10, h / 2);
      return;
    }
    let min = Math.min(...valid), max = Math.max(...valid);
    if (min === max) { min -= 1; max += 1; }
    const pad = (max - min) * 0.12;
    min -= pad; max += pad;

    const left = 40, right = 8, top = 8, bottom = 14;
    const cw = w - left - right, ch = h - top - bottom;

    // grid + y labels
    ctx.strokeStyle = 'rgba(30,53,80,.55)';
    ctx.fillStyle = 'rgba(138,163,189,.85)';
    ctx.lineWidth = 1;
    for (let i = 0; i <= 3; i++) {
      const y = top + (ch * i) / 3;
      ctx.beginPath(); ctx.moveTo(left, y); ctx.lineTo(left + cw, y); ctx.stroke();
      const val = max - ((max - min) * i) / 3;
      ctx.fillText(val.toFixed(1), 4, y + 3);
    }

    const n = pts.length;
    const xOf = (i) => left + (n <= 1 ? cw / 2 : (cw * i) / (n - 1));
    const yOf = (v) => top + ch - ((v - min) / (max - min)) * ch;

    // line path (skip nulls)
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.lineJoin = 'round';
    ctx.beginPath();
    let started = false;
    pts.forEach((v, i) => {
      if (v === null) { started = false; return; }
      const x = xOf(i), y = yOf(v);
      if (!started) { ctx.moveTo(x, y); started = true; } else ctx.lineTo(x, y);
    });
    ctx.stroke();

    // area fill
    ctx.lineTo(xOf(n - 1), top + ch);
    ctx.lineTo(xOf(0), top + ch);
    ctx.closePath();
    const g = ctx.createLinearGradient(0, top, 0, top + ch);
    g.addColorStop(0, color + '44');
    g.addColorStop(1, color + '05');
    ctx.fillStyle = g;
    ctx.fill();

    // last valid dot
    for (let i = pts.length - 1; i >= 0; i--) {
      if (pts[i] !== null) {
        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.arc(xOf(i), yOf(pts[i]), 3, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = '#e6eef8';
        ctx.fillText(pts[i].toFixed(1), Math.min(xOf(i) + 6, w - 36), Math.max(yOf(pts[i]) - 5, 11));
        break;
      }
    }
  }

  function render(d) {
    const errs = (d.errors || []).slice();
    $('footerErr').textContent = errs.length ? 'Errors: ' + errs.join(' | ') : '';

    const latest = d.sensor && d.sensor.latest;
    const age = d.sensor ? d.sensor.age_s : null;
    const banner = $('banner');

    if (!latest) {
      banner.className = 'banner banner-danger';
      banner.textContent = 'NO TELEMETRY: sensor01 data unavailable - check ESP32 / MQTT / gateway.';
    } else if (age !== null && age > 20) {
      banner.className = 'banner banner-danger';
      banner.textContent = 'NO FRESH TELEMETRY: last reading ' + ageText(age) + ' - check ESP32 Wi-Fi, laptop IP, cert SAN, firewall (Avast).';
    } else if (String(latest.state).toLowerCase() === 'rogue' || latest.tamper === 'true' || latest.tamper === true) {
      banner.className = 'banner banner-danger';
      banner.textContent = 'TAMPER / ROGUE STATE on ' + latest.device + ': state=' + latest.state + ', IR=' + latest.ir + ', distance=' + num(latest.distance_cm) + ' cm';
    } else if (String(latest.state).toLowerCase() === 'warning') {
      banner.className = 'banner banner-warn';
      banner.textContent = 'ANOMALY WARNING on ' + latest.device + ': state=warning, IR=' + latest.ir + ', distance=' + num(latest.distance_cm) + ' cm';
    } else {
      banner.className = 'banner banner-secure';
      banner.textContent = 'SYSTEM SECURE - sensor01 streaming over mTLS 8883 (' + ageText(age) + ')';
    }

    // KPIs
    const st = latest ? String(latest.state || '').toLowerCase() : '';
    const kState = $('kpiState');
    kState.textContent = st ? st.toUpperCase() : '--';
    kState.className = 'kpi-value ' + (st === 'secure' ? 'green' : st === 'warning' ? 'amber' : st === 'rogue' ? 'red' : '');
    $('kpiStateSub').textContent = latest ? ('sensor01 &middot; ' + (latest.device || '')) : 'sensor01';

    $('kpiTemp').textContent = latest ? num(latest.temp_c) + ' °C' : '--';
    $('kpiHum').textContent = latest ? num(latest.humidity) + ' %' : '--';
    $('kpiDist').textContent = latest ? num(latest.distance_cm) + ' cm' : '--';
    const irEl = $('kpiIr');
    const irOn = latest && Number(latest.ir) === 1;
    irEl.textContent = latest ? (irOn ? 'OBSTACLE' : 'CLEAR') : '--';
    irEl.className = 'kpi-value ' + (irOn ? 'red' : 'green');
    $('kpiAge').textContent = ageText(age);
    $('kpiAge').className = 'kpi-value ' + (age !== null && age <= 20 ? 'teal' : 'red');
    $('kpiLastTs').textContent = latest ? fmtDateTime(latest.reading_time) : '--';

    // devices table
    const devices = (d.sensor && d.sensor.devices) || [];
    $('deviceBody').innerHTML = devices.length ? devices.map((r) => {
      const cur = r.device === 'sensor01';
      return '<tr' + (cur ? ' style="background:rgba(45,212,191,.05)"' : '') + '>' +
        '<td><b>' + esc(r.device) + '</b>' + (cur ? ' <span class="muted">(physical)</span>' : ' <span class="muted">(sim old)</span>') + '</td>' +
        '<td>' + num(r.temp_c) + '</td><td>' + num(r.humidity) + '</td><td>' + num(r.distance_cm) + '</td>' +
        '<td>' + (r.ir === null || r.ir === undefined || r.ir === '' ? '--' : Number(r.ir) === 1 ? 'OBSTACLE' : 'CLEAR') + '</td>' +
        '<td>' + (r.state ? stateBadge(r.state) : '--') + '</td>' +
        '<td>' + (r.tamper === null || r.tamper === undefined ? '--' : String(r.tamper)) + '</td>' +
        '<td>' + fmtDateTime(r.reading_time) + '</td>' +
        '<td>' + esc(r.creator || '-') + '</td></tr>';
    }).join('') : '<tr><td colspan="9" class="muted">No devices</td></tr>';

    // services
    const svcs = d.services || [];
    $('servicesGrid').innerHTML = svcs.map((s) => {
      const dot = s.up ? 'dot-ok' : 'dot-err';
      return '<div class="svc"><div><div class="name">' + esc(s.name) + '</div><div class="meta">' + esc(s.group) + ' &middot; :' + s.port + '</div></div>' +
        '<div style="text-align:right"><span class="dot ' + dot + '"></span> <span class="badge ' + (s.up ? 'badge-ok' : 'badge-fail') + '">' + (s.up ? 'UP' : 'DOWN') + '</span>' +
        '<div class="meta">' + s.ms + ' ms</div></div></div>';
    }).join('') || '<div class="muted">No services</div>';

    // alerts
    const alerts = d.alerts || [];
    const aSum = d.alert_summary || [];
    $('alertSummary').innerHTML = aSum.map((a) =>
      '<span class="chip ' + (a.severity === 'high' || a.severity === 'critical' ? 'chip-red' : 'chip-amber') + '">' + esc(a.rule) + '<b>' + a.count + '</b></span>'
    ).join('') || '<span class="muted">No alerts in last 24h</span>';
    $('alertInfo').textContent = alerts.length + ' recent (last 24h)';
    $('alertBody').innerHTML = alerts.length ? alerts.slice(0, 12).map((a) =>
      '<tr><td>' + fmtTime(a.time) + '</td><td><b>' + esc(a.rule) + '</b></td><td>' + sevBadge(a.severity) + '</td><td>' + esc(a.source) + '</td><td class="detail">' + esc(a.detail) + '</td></tr>'
    ).join('') : '<tr><td colspan="5" class="muted">No alerts</td></tr>';

    // events
    const evs = d.events || [];
    const eSum = d.event_summary || [];
    $('eventSummary').innerHTML = eSum.map((e) =>
      '<span class="chip">' + esc(e.type) + '<b>' + e.count + '</b></span>'
    ).join('') || '<span class="muted">No gateway events in last 24h</span>';
    $('eventBody').innerHTML = evs.length ? evs.slice(0, 12).map((e) =>
      '<tr><td>' + fmtTime(e.time) + '</td><td><span class="badge badge-type">' + esc(e.type) + '</span></td><td>' + esc(e.source) + '</td><td>' + esc(e.identity) + '</td><td class="detail" title="' + esc(e.detail) + '">' + esc(short(e.detail, 110)) + '</td></tr>'
    ).join('') : '<tr><td colspan="5" class="muted">No events</td></tr>';

    // recent readings
    const recent = (d.sensor && d.sensor.recent) || [];
    $('recentInfo').textContent = recent.length ? 'latest ' + recent.length + ' records' : '';
    $('recentBody').innerHTML = recent.length ? recent.map((r) =>
      '<tr><td>' + fmtDateTime(r.reading_time) + '</td><td>' + num(r.temp_c) + '</td><td>' + num(r.humidity) + '</td><td>' + num(r.distance_cm) + '</td>' +
      '<td>' + (r.ir === null || r.ir === undefined ? '--' : Number(r.ir) === 1 ? 'OBSTACLE' : 'CLEAR') + '</td><td>' + stateBadge(r.state) + '</td>' +
      '<td>' + (r.tamper === null || r.tamper === undefined ? '--' : String(r.tamper)) + '</td><td>' + esc(r.seq) + '</td></tr>'
    ).join('') : '<tr><td colspan="8" class="muted">No readings</td></tr>';

    // resources
    const res = d.resources || {};
    const cells = [
      ['AE', res.ae], ['Container', res.cnt], ['ACP', res.acp], ['Subscription', res.sub],
      ['CIN objects', res.cin], ['Telemetry rows', res.rows_total], ['Physical rows', res.rows_physical]
    ];
    $('resGrid').innerHTML = cells.map(([lbl, val]) =>
      '<div class="res"><div class="num">' + (val === undefined || val === null ? '--' : esc(val)) + '</div><div class="lbl">' + esc(lbl) + '</div></div>'
    ).join('');

    // nginx
    const ng = d.nginx || [];
    $('nginxBody').innerHTML = ng.length ? ng.map((n) =>
      '<tr><td>' + fmtTime(n.ts) + '</td><td>' + esc(n.cn || '-') + '</td><td>' + esc(n.origin || '-') + '</td><td>' + esc(n.method || '-') + '</td>' +
      '<td class="detail" style="max-width:280px">' + esc(n.uri || '-') + '</td><td>' + esc(n.status || '-') + '</td><td>' + esc(n.rsc === undefined ? '-' : n.rsc) + '</td></tr>'
    ).join('') : '<tr><td colspan="7" class="muted">No log lines</td></tr>';

    // charts
    const hist = (d.sensor && d.sensor.history) || [];
    $('histInfo').textContent = 'last ' + hist.length + ' samples';
    drawChart('chartTemp', hist.map((r) => r.temp_c), '#fbbf24');
    drawChart('chartHum', hist.map((r) => r.humidity), '#60a5fa');
    drawChart('chartDist', hist.map((r) => r.distance_cm), '#2dd4bf');
  }

  async function refresh() {
    if (inFlight) return;
    inFlight = true;
    const dot = $('statusDot');
    const st = $('refreshStatus');
    try {
      const ctrl = new AbortController();
      const to = setTimeout(() => ctrl.abort(), 9000);
      const res = await fetch('/api/overview', { cache: 'no-store', signal: ctrl.signal });
      clearTimeout(to);
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const data = await res.json();
      lastOk = Date.now();
      render(data);
      dot.className = 'dot dot-ok';
      st.textContent = 'Live · updated ' + new Date(lastOk).toLocaleTimeString('en-GB', { hour12: false });
    } catch (e) {
      dot.className = 'dot dot-err';
      st.textContent = 'Disconnected - ' + e.message;
    } finally {
      inFlight = false;
    }
  }

  function tickClock() {
    $('clock').textContent = new Date().toLocaleTimeString('en-GB', { hour12: false });
  }
  tickClock();
  setInterval(tickClock, 1000);
  $('refreshBtn').addEventListener('click', refresh);
  refresh();
  setInterval(refresh, REFRESH_MS);
})();
