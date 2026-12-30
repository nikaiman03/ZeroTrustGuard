#!/usr/bin/env python3
"""Build & deploy Lab 7 Node-RED flows for grp3 (gateway events, nginx oneM2M log,
Mobius notifications, telemetry rate/plausibility) via the Node-RED Admin API."""
import json
import os
import sys
import requests

BASE = "http://127.0.0.1:1880"
USER = "secadmin"
PASS = "CHANGE_ME_NODERED_PASSWORD"

# --- read secrets from .env ---
env = {}
for line in open(r"C:\IoT\monitoring\.env", encoding="utf-8"):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        env[k] = v
TOKEN = env["INFLUX_TOKEN"]

FUNC_TO_INFLUX = """const ev = msg.event;
msg.measurement = "secvevents";
msg.payload = [{ count: 1, detail: ev.detail }, { type: ev.type, source: ev.source, identity: ev.identity }];
return msg;"""

FUNC_ALERT_OUT = """const a = msg.alert;
msg.measurement = "alerts";
msg.payload = [{ count: 1, detail: a.detail }, { severity: a.severity, rule: a.rule, source: String(a.source) }];
return msg;"""

FUNC_BRUTE = """const FAIL = ["mqtt_tls_fail","ssh_fail","ssh_invalid_user","tls_no_client_cert","cse_origin_mismatch","cse_denied"];
if (!msg.event || !FAIL.includes(msg.event.type)) return null;
const now = Date.now(), key = "f_" + msg.event.source;
const t = (context.get(key) || []).filter(x => now - x < 60000);
t.push(now); context.set(key, t);
if (t.length !== 5) return null;
return { alert: { severity: "high", rule: "auth-bruteforce", source: msg.event.source, detail: t.length + " failures in 60 s (" + msg.event.type + ")" } };"""

FUNC_NORM = """const e = msg.payload;
msg.event = { type: e.type, source: e.src || e.host, identity: e.id || "none", detail: e.raw };
return msg;"""

FUNC_CLASSIFY = """let e;
try { e = JSON.parse(msg.payload); } catch (err) { return null; }
const st = parseInt(e.status, 10);
const rsc = (e.rsc === undefined || e.rsc === null) ? "" : String(e.rsc);
let type = null;
if (st === 400 && !e.cn) type = "tls_no_client_cert";
else if (st === 403 && !rsc) type = "cse_origin_mismatch";
else if (rsc === "4103") type = "cse_denied";
else if (e.method === "DELETE") type = "cse_delete";
else if (e.method === "PUT" && /\\/acp/i.test(e.uri)) type = "cse_acp_change";
if (!type) return null;
msg.event = { type, source: e.src, identity: e.cn || "none", detail: `${e.origin} ${e.method} ${e.uri} -> ${e.status}/${e.rsc}` };
return msg;"""

FUNC_ACP = """msg.headers = { "X-M2M-RSC": "2000" };
const sgn = msg.payload && msg.payload["m2m:sgn"];
if (!sgn || sgn.vrq) { return [msg, null]; }
const sur = String(sgn.sur || "");
if (!/acp/i.test(sur)) { return [msg, null]; }
const alert = { payload: "", alert: { severity: "critical", rule: "acp-changed", source: sgn.sur, detail: "net=" + (sgn.nev && sgn.nev.net) } };
return [msg, alert];"""

FUNC_COUNT = """if (msg.topic === "tick") {
    const counts = context.get("counts") || {};
    const known = context.get("known") || [];
    context.set("counts", {});
    return [known.map(d => ({ payload: { device: d, rate: counts[d] || 0 }, topic: "rate" })), null, null];
}
const parts = (msg.topic || "").split("/");
if (parts.length !== 3) return null;
const d = parts[1];
const counts = context.get("counts") || {};
counts[d] = (counts[d] || 0) + 1;
context.set("counts", counts);
const known = context.get("known") || [];
if (!known.includes(d)) { known.push(d); context.set("known", known); }
let p;
try { p = typeof msg.payload === "string" ? JSON.parse(msg.payload) : msg.payload; } catch (e) { return null; }
const temp = (typeof p.temp_c === "number") ? p.temp_c : p.temp;
const dist = (typeof p.distance_cm === "number") ? p.distance_cm : (typeof p.distance === "number" ? p.distance : null);
let alert = null;
const now = Date.now();
if (p.tamper === true) {
    const lt = context.get("lastTamper") || {};
    if (!lt[d] || now - lt[d] > 60000) {
        alert = { alert: { severity: "high", rule: "physical-tamper", source: d, detail: "state=" + (p.state || "rogue") + " ir=" + p.ir + " dist=" + dist } };
        lt[d] = now; context.set("lastTamper", lt);
    }
}
if (!alert && typeof temp === "number" && (temp < -10 || temp > 60)) {
    alert = { alert: { severity: "high", rule: "implausible-value", source: d, detail: "temp=" + temp } };
}
let tele = null;
const fields = {};
if (typeof temp === "number") fields.temp_c = temp;
if (typeof p.humidity === "number") fields.humidity = p.humidity;
if (typeof dist === "number") fields.distance_cm = dist;
if (typeof p.ir === "number") fields.ir = p.ir;
else if (typeof p.ir === "boolean") fields.ir = p.ir ? 1 : 0;
fields.tamper = (p.tamper === true) ? 1 : 0;
if (typeof p.state === "string") fields.state = p.state;
if ((typeof temp === "number" || typeof dist === "number") && Object.keys(fields).length > 0) {
    tele = { measurement: "telemetry", payload: [fields, { device: d }] };
}
return [null, alert, tele];"""

FUNC_RATE_WRITER = """const p = msg.payload;
msg.measurement = "rates";
msg.payload = [{ rate: p.rate }, { device: p.device }];
return msg;"""

FUNC_ZSCORE = """const p = msg.payload || {};
const d = p.device, x = Number(p.rate || 0);
if (!d) return null;
const S = context.get("welford") || {};
const prev = S[d] || { n: 0, mean: 0, m2: 0 };
let alert = null;
if (prev.n >= 5) {
    const sd = Math.sqrt(prev.m2 / (prev.n - 1));
    if (sd > 0) {
        const z = (x - prev.mean) / sd;
        if (Math.abs(z) > 3) {
            alert = { alert: { severity: "high", rule: "rate-anomaly", source: d, detail: "rate=" + x + " mean=" + prev.mean.toFixed(2) + " z=" + z.toFixed(1) } };
        }
    }
}
const st = { n: prev.n + 1, mean: prev.mean, m2: prev.m2 };
const delta = x - st.mean;
st.mean += delta / st.n;
st.m2 += delta * (x - st.mean);
S[d] = st; context.set("welford", S);
return alert;"""


def fn(id_, z, name, func, x, y, wires, outputs=1):
    return {"id": id_, "type": "function", "z": z, "name": name, "func": func, "outputs": outputs,
            "timeout": 0, "noerr": 0, "initialize": "", "finalize": "", "libs": [], "x": x, "y": y, "wires": wires}


flows = [
    {"id": "tab_gw", "type": "tab", "label": "Flow 1 - Gateway events", "disabled": False, "info": ""},
    {"id": "tab_cse", "type": "tab", "label": "Flow 2 - oneM2M access log", "disabled": False, "info": ""},
    {"id": "tab_notify", "type": "tab", "label": "Flow 3 - Mobius notifications", "disabled": False, "info": ""},
    {"id": "tab_tele", "type": "tab", "label": "Flow 4 - Telemetry rate & plausibility", "disabled": False, "info": ""},
    {"id": "tab_shared", "type": "tab", "label": "Shared - Influx & alerts", "disabled": False, "info": ""},

    # config nodes
    {"id": "broker_gw", "type": "mqtt-broker", "name": "gateway Mosquitto 8883 (mTLS dashboard)",
     "broker": "gw.grp3.lab", "port": "8883", "clientid": "node-red-dashboard", "autoConnect": True,
     "usetls": True, "protocolVersion": "4", "keepalive": "60", "cleansession": True, "autoUnsubscribe": True,
     "birthTopic": "", "birthQos": "0", "birthRetain": "false", "birthPayload": "", "birthMsg": {},
     "closeTopic": "", "closeQos": "0", "closeRetain": "false", "closePayload": "", "closeMsg": {},
     "willTopic": "", "willQos": "0", "willRetain": "false", "willPayload": "", "willMsg": {},
     "userProps": "", "sessionExpiry": "", "tls": "tls_dash"},
    {"id": "tls_dash", "type": "tls-config", "name": "pki dashboard cert", "cert": "C:/Users/nikni/pki/dashboard.crt",
     "key": "C:/Users/nikni/pki/dashboard.key", "ca": "C:/Users/nikni/pki/ca.crt", "certname": "", "keyname": "",
     "caname": "", "servername": "gw.grp3.lab", "verifyservercert": True},
    {"id": "influx_cfg", "type": "influxdb", "name": "InfluxDB security (grp3)", "hostname": "127.0.0.1",
     "port": 8086, "protocol": "http", "database": "", "usetls": False, "influxdbVersion": "2.0",
     "url": "http://127.0.0.1:8086", "timeout": 10, "rejectUnauthorized": True},

    # Flow 1
    {"id": "mqtt_gw", "type": "mqtt in", "z": "tab_gw", "name": "secmon events", "topic": "secmon/+/events",
     "qos": "1", "datatype": "json", "broker": "broker_gw", "nl": False, "rap": True, "rh": 0, "inputs": 0,
     "x": 160, "y": 100, "wires": [["fn_norm"]]},
    fn("fn_norm", "tab_gw", "normalise-gw", FUNC_NORM, 380, 100, [["fn_to_influx", "fn_brute"]]),

    # Flow 2
    {"id": "tail_nginx", "type": "tail", "z": "tab_cse", "name": "nginx onem2m.json",
     "filename": "C:\\IoT\\nginx\\logs\\onem2m.json", "filetype": "text", "split": "\n", "waitforfile": True,
     "x": 180, "y": 100, "wires": [["fn_classify"]]},
    fn("fn_classify", "tab_cse", "classify-cse", FUNC_CLASSIFY, 400, 100, [["fn_to_influx", "fn_brute"]]),

    # Flow 3
    {"id": "http_notify", "type": "http in", "z": "tab_notify", "name": "mobius notify", "url": "/onem2m/notify",
     "method": "post", "upload": False, "swaggerDoc": "", "x": 170, "y": 100, "wires": [["fn_acp"]]},
    fn("fn_acp", "tab_notify", "acp-watch", FUNC_ACP, 380, 100, [["http_resp"], ["fn_alert_out"]], outputs=2),
    {"id": "http_resp", "type": "http response", "z": "tab_notify", "name": "", "statusCode": "", "headers": "",
     "x": 600, "y": 80, "wires": []},

    # Flow 4
    {"id": "mqtt_tele", "type": "mqtt in", "z": "tab_tele", "name": "campus telemetry", "topic": "campus/+/telemetry",
     "qos": "0", "datatype": "json", "broker": "broker_gw", "nl": False, "rap": True, "rh": 0, "inputs": 0,
     "x": 170, "y": 100, "wires": [["fn_count"]]},
    {"id": "inject_tick", "type": "inject", "z": "tab_tele", "name": "every 60 s", "props": [{"p": "payload"}, {"p": "topic", "vt": "str"}],
     "repeat": "60", "crontab": "", "once": False, "onceDelay": 0.1, "topic": "tick", "payload": "", "payloadType": "str",
     "x": 170, "y": 180, "wires": [["fn_count"]]},
    fn("fn_count", "tab_tele", "count", FUNC_COUNT, 390, 130, [["fn_rate_writer", "fn_zscore"], ["fn_alert_out"], ["influx_out_telemetry"]], outputs=3),
    fn("fn_zscore", "tab_tele", "zscore (Welford)", FUNC_ZSCORE, 620, 180, [["fn_alert_out"]]),
    fn("fn_rate_writer", "tab_tele", "rate-writer", FUNC_RATE_WRITER, 620, 100, [["influx_out_rates"]]),

    # Shared
    fn("fn_to_influx", "tab_shared", "to-influx", FUNC_TO_INFLUX, 180, 100, [["influx_out_events"]]),
    fn("fn_brute", "tab_shared", "rule-bruteforce", FUNC_BRUTE, 180, 200, [["fn_alert_out"]]),
    fn("fn_alert_out", "tab_shared", "alert-out", FUNC_ALERT_OUT, 400, 260, [["influx_out_alerts", "debug_alert"]]),
    {"id": "influx_out_events", "type": "influxdb out", "z": "tab_shared", "name": "secvevents", "influxdb": "influx_cfg",
     "measurement": "", "precision": "", "retentionPolicy": "", "database": "", "precisionV18FluxV20": "ms",
     "retentionPolicyV18Flux": "", "org": "grp3", "bucket": "security", "x": 430, "y": 90, "wires": []},
    {"id": "influx_out_alerts", "type": "influxdb out", "z": "tab_shared", "name": "alerts", "influxdb": "influx_cfg",
     "measurement": "", "precision": "", "retentionPolicy": "", "database": "", "precisionV18FluxV20": "ms",
     "retentionPolicyV18Flux": "", "org": "grp3", "bucket": "security", "x": 630, "y": 250, "wires": []},
    {"id": "influx_out_rates", "type": "influxdb out", "z": "tab_shared", "name": "rates", "influxdb": "influx_cfg",
     "measurement": "", "precision": "", "retentionPolicy": "", "database": "", "precisionV18FluxV20": "ms",
     "retentionPolicyV18Flux": "", "org": "grp3", "bucket": "security", "x": 830, "y": 100, "wires": []},
    {"id": "influx_out_telemetry", "type": "influxdb out", "z": "tab_shared", "name": "telemetry", "influxdb": "influx_cfg",
     "measurement": "", "precision": "", "retentionPolicy": "", "database": "", "precisionV18FluxV20": "ms",
     "retentionPolicyV18Flux": "", "org": "grp3", "bucket": "security", "x": 830, "y": 160, "wires": []},
    {"id": "debug_alert", "type": "debug", "z": "tab_shared", "name": "alert debug", "active": True, "tosidebar": True,
     "console": False, "tostatus": False, "complete": "alert", "targetType": "msg", "x": 640, "y": 300, "wires": []},
]

# login
r = requests.post(BASE + "/auth/token", json={"client_id": "node-red-admin", "grant_type": "password",
                                              "scope": "*", "username": USER, "password": PASS}, timeout=10)
print("auth:", r.status_code)
r.raise_for_status()
tok = r.json()["access_token"]
H = {"Authorization": "Bearer " + tok}

payload = {"flows": flows, "credentials": {"influx_cfg": {"token": TOKEN}}}
r = requests.post(BASE + "/flows", headers={**H, "Node-RED-API-Version": "v2"}, json=payload, timeout=20)
print("deploy flows:", r.status_code, r.text[:300])
r = requests.get(BASE + "/flows", headers=H, timeout=10)
fl = r.json()
print("flows on server:", len(fl), "nodes; by type:", sorted(set(n["type"] for n in fl)))
# save a credentials-free export for evidence
clean = []
for n in fl:
    n2 = dict(n)
    for k in ("credentials", "token", "password"):
        n2.pop(k, None)
    clean.append(n2)
with open(r"C:\Users\nikni\lab7\flows.json", "w", encoding="utf-8") as f:
    json.dump(clean, f, indent=2)
print("saved C:\\Users\\nikni\\lab7\\flows.json (credentials removed)")


