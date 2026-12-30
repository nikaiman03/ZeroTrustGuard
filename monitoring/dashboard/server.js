// ZeroTrustGuard grp3 - local monitoring dashboard server (Windows)
// Serves UI at http://127.0.0.1:8090 and JSON at /api/overview
const fs = require('fs');
const path = require('path');
const net = require('net');
const express = require('C:/IoT/Mobius/node_modules/express');
const mysql = require('C:/IoT/Mobius/node_modules/mysql2/promise');

const PORT = 8090;
const HOST = '127.0.0.1';
const ENV_PATH = 'C:/IoT/monitoring/.env';
const NGINX_LOG = 'C:/IoT/nginx/logs/onem2m.json';

function loadEnv(p) {
  const env = {};
  try {
    for (const line of fs.readFileSync(p, 'utf8').split(/\r?\n/)) {
      const t = line.trim();
      if (!t || t.startsWith('#') || !t.includes('=')) continue;
      const i = t.indexOf('=');
      env[t.slice(0, i).trim()] = t.slice(i + 1).trim();
    }
  } catch (e) { /* ignore */ }
  return env;
}
const ENV = loadEnv(ENV_PATH);

const pool = mysql.createPool({
  host: '127.0.0.1', port: 3306, user: 'root', password: 'CHANGE_ME_DB_PASSWORD',
  database: 'mobiusdb', connectionLimit: 4, waitForConnections: true,
  ssl: { rejectUnauthorized: false } // MySQL 8.4 caching_sha2_password needs TLS after fresh start
});

function parseCsvLine(line) {
  const out = [];
  let cur = '';
  let inQ = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (inQ) {
      if (ch === '"') {
        if (line[i + 1] === '"') { cur += '"'; i++; }
        else inQ = false;
      } else cur += ch;
    } else if (ch === '"') inQ = true;
    else if (ch === ',') { out.push(cur); cur = ''; }
    else cur += ch;
  }
  out.push(cur);
  return out;
}

function parseAnnotatedCsv(text) {
  const lines = text.split(/\r?\n/);
  let header = null;
  const rows = [];
  for (const line of lines) {
    if (!line || line.startsWith('#')) continue;
    if (!header) { header = parseCsvLine(line); continue; }
    const cells = parseCsvLine(line);
    if (cells.length < header.length) continue;
    const row = {};
    for (let i = 0; i < header.length; i++) row[header[i]] = cells[i];
    rows.push(row);
  }
  return rows;
}

async function flux(q) {
  const url = (ENV.INFLUX_URL || 'http://127.0.0.1:8086') + '/api/v2/query?org=' + encodeURIComponent(ENV.INFLUX_ORG || 'grp3');
  const res = await fetch(url, {
    method: 'POST',
    headers: {
      'Authorization': 'Token ' + ENV.INFLUX_TOKEN,
      'Content-Type': 'application/vnd.flux',
      'Accept': 'application/csv'
    },
    body: q
  });
  const text = await res.text();
  if (!res.ok) throw new Error('Influx ' + res.status + ': ' + text.slice(0, 200));
  return parseAnnotatedCsv(text);
}

function tcpCheck(port, timeoutMs = 1200) {
  return new Promise((resolve) => {
    const t0 = Date.now();
    const s = new net.Socket();
    let done = false;
    const finish = (up) => {
      if (done) return;
      done = true;
      try { s.destroy(); } catch (e) {}
      resolve({ up, ms: Date.now() - t0 });
    };
    s.setTimeout(timeoutMs);
    s.once('connect', () => finish(true));
    s.once('timeout', () => finish(false));
    s.once('error', () => finish(false));
    s.connect(port, '127.0.0.1');
  });
}

function tailNginx() {
  try {
    const stat = fs.statSync(NGINX_LOG);
    const size = Math.min(stat.size, 96 * 1024);
    const fd = fs.openSync(NGINX_LOG, 'r');
    const buf = Buffer.alloc(size);
    fs.readSync(fd, buf, 0, size, stat.size - size);
    fs.closeSync(fd);
    const lines = buf.toString('utf8').split(/\r?\n/).filter(Boolean);
    const parsed = [];
    for (let i = lines.length - 1; i >= 0 && parsed.length < 12; i--) {
      try { parsed.push(JSON.parse(lines[i])); } catch (e) {}
    }
    return parsed;
  } catch (e) { return []; }
}

async function getOverview() {
  const errors = [];
  const out = { ts: Date.now(), errors };

  // ---- MySQL / oneM2M ----
  try {
    const [latestRows] = await pool.query(
      'SELECT device, ae_name, temp_c, humidity, distance_cm, ir, state, tamper, reading_time, ts_epoch, seq, creator FROM v_sensor_latest ORDER BY (device=\'sensor01\') DESC, device');
    const [histRows] = await pool.query(
      'SELECT ts_epoch, reading_time, temp_c, humidity, distance_cm, ir, state, tamper FROM v_sensor_telemetry WHERE device=\'sensor01\' ORDER BY ts_epoch DESC, seq DESC LIMIT 180');
    const history = histRows.reverse();
    const [recentRows] = await pool.query(
      'SELECT device, temp_c, humidity, distance_cm, ir, state, tamper, reading_time, ts_epoch, seq, creator FROM v_sensor_telemetry ORDER BY ts_epoch DESC, seq DESC LIMIT 15');
    const [countRows] = await pool.query(
      'SELECT device, COUNT(*) AS cnt, MIN(reading_time) AS first_reading, MAX(reading_time) AS last_reading FROM v_sensor_telemetry GROUP BY device');
    const [resRows] = await pool.query(
      'SELECT (SELECT COUNT(*) FROM ae) AS ae, (SELECT COUNT(*) FROM cnt) AS cnt, (SELECT COUNT(*) FROM acp) AS acp, (SELECT COUNT(*) FROM sub) AS sub, (SELECT COUNT(*) FROM cin) AS cin');
    const [totRows] = await pool.query(
      'SELECT COUNT(*) AS rows_total, SUM(device=\'sensor01\') AS rows_physical FROM v_sensor_telemetry');
    const sensor = latestRows.find(r => r.device === 'sensor01') || null;
    let ageS = null;
    if (sensor && sensor.ts_epoch) ageS = Math.max(0, Math.round(Date.now() / 1000 - Number(sensor.ts_epoch)));
    out.sensor = { latest: sensor, devices: latestRows, history, recent: recentRows, counts: countRows, age_s: ageS };
    out.resources = Object.assign({}, resRows[0] || {}, totRows[0] || {});
  } catch (e) {
    errors.push('MySQL: ' + e.message);
    out.sensor = { latest: null, devices: [], history: [], recent: [], counts: [], age_s: null };
    out.resources = {};
  }

  // ---- Services ----
  try {
    const svcDefs = [
      { name: 'MySQL 8.4', port: 3306, group: 'Server' },
      { name: 'Mobius CSE (oneM2M)', port: 7579, group: 'Server' },
      { name: 'nginx mTLS :8443', port: 8443, group: 'Server' },
      { name: 'Node-RED', port: 1880, group: 'Monitoring' },
      { name: 'InfluxDB 2.7', port: 8086, group: 'Monitoring' },
      { name: 'Grafana 11.2', port: 3000, group: 'Monitoring' },
      { name: 'VMware NAT MQTT :8883', port: 8883, group: 'Gateway path' }
    ];
    const results = await Promise.all(svcDefs.map(s => tcpCheck(s.port)));
    out.services = svcDefs.map((s, i) => ({ name: s.name, port: s.port, group: s.group, up: results[i].up, ms: results[i].ms }));
  } catch (e) { errors.push('Services: ' + e.message); out.services = []; }

  // ---- Influx: alerts & events ----
  try {
    const qAlerts = 'from(bucket:"security") |> range(start:-24h) |> filter(fn:(r)=>r._measurement=="alerts") ' +
      '|> pivot(rowKey:["_time"], columnKey:["_field"], valueColumn:"_value") |> sort(columns:["_time"], desc:true) |> limit(n:200)';
    const alertRows = await flux(qAlerts);
    out.alerts = alertRows.map(r => ({
      time: r._time, rule: r.rule || '-', severity: r.severity || '-', source: r.source || '-', detail: r.detail || '', count: r.count
    })).slice(0, 30);
    const summary = {};
    for (const a of alertRows) {
      const k = a.rule || 'unknown';
      if (!summary[k]) summary[k] = { rule: k, count: 0, severity: a.severity || '-' };
      summary[k].count++;
    }
    out.alert_summary = Object.values(summary).sort((a, b) => b.count - a.count);
  } catch (e) { errors.push('Influx alerts: ' + e.message); out.alerts = []; out.alert_summary = []; }

  try {
    const qEvents = 'from(bucket:"security") |> range(start:-24h) |> filter(fn:(r)=>r._measurement=="secvevents") ' +
      '|> pivot(rowKey:["_time"], columnKey:["_field"], valueColumn:"_value") |> sort(columns:["_time"], desc:true) |> limit(n:500)';
    const evRows = (await flux(qEvents)).filter(r => r.type && r.type !== 'type' && r.type !== '_value');
    out.events = evRows.slice(0, 25).map(r => ({
      time: r._time, type: r.type || '-', source: r.source || '-', identity: r.identity || '-', detail: r.detail || ''
    }));
    const es = {};
    for (const ev of evRows) {
      const k = ev.type || 'unknown';
      if (!es[k]) es[k] = { type: k, count: 0 };
      es[k].count++;
    }
    out.event_summary = Object.values(es).sort((a, b) => b.count - a.count);
  } catch (e) { errors.push('Influx events: ' + e.message); out.events = []; out.event_summary = []; }

  out.nginx = tailNginx();
  return out;
}

const app = express();
app.disable('x-powered-by');
app.use(express.static(path.join(__dirname, 'public')));
app.get('/api/overview', async (req, res) => {
  try {
    const data = await getOverview();
    res.set('Cache-Control', 'no-store');
    res.json(data);
  } catch (e) {
    res.status(500).json({ error: e.message });
  }
});
app.get('/api/health', (req, res) => res.json({ ok: true, ts: Date.now() }));

app.listen(PORT, HOST, () => {
  console.log(`[dashboard] listening on http://${HOST}:${PORT}`);
});
