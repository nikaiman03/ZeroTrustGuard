#!/usr/bin/env python3
"""Re-run attack A4 (spoofed oneM2M origin x5) with TTD measurement after quiet window."""
import csv, datetime, json, os, random, time, requests

P = r"C:\Users\nikni\pki"
NG = "https://mobius.grp3.lab:8443/Mobius"
env = {}
for line in open(r"C:\IoT\monitoring\.env", encoding="utf-8"):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1); env[k] = v
IH = {"Authorization": "Token " + env["INFLUX_TOKEN"], "Content-Type": "application/vnd.flux"}


def flux(q):
    r = requests.post(env["INFLUX_URL"] + "/api/v2/query?org=grp3", headers=IH, data=q, timeout=15)
    rows, headers = [], None
    for line in r.text.splitlines():
        if not line or line.startswith("#"):
            continue
        if line.startswith(",result") or line.startswith(",error"):
            headers = next(csv.reader([line])); continue
        if headers:
            vals = next(csv.reader([line]))
            if len(vals) >= len(headers):
                rows.append(dict(zip(headers, vals)))
    return rows


def rfc(t): return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))
def parse_t(s): return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
def h(origin):
    return {"X-M2M-Origin": origin, "X-M2M-RI": f"rq-{random.randint(100000,999999)}", "X-M2M-RVI": "3", "Accept": "application/json"}

print("waiting 65 s quiet window...", flush=True)
time.sleep(1)
t0 = time.time()
codes = []
for i in range(5):
    r = requests.get(NG + "/sensor01/telemetry/la", headers=h("Cbridge"), verify=os.path.join(P, "ca.crt"),
                     cert=(os.path.join(P, "dashboard.crt"), os.path.join(P, "dashboard.key")), timeout=10)
    codes.append(r.status_code)
print("nginx responses:", codes, flush=True)

ev_row, ev_ttd, al_row, al_ttd = None, None, None, None
end = time.time() + 95
while time.time() < end:
    if ev_row is None:
        q = (f'from(bucket:"security") |> range(start: {rfc(t0-1)}) '
             f'|> filter(fn:(r)=> r._measurement=="secvevents" and r._field=="detail" and r.type=="cse_origin_mismatch") '
             f'|> keep(columns:["_time","_value","type","identity","source"]) |> sort(columns:["_time"])')
        rows = [x for x in flux(q) if parse_t(x["_time"]) >= t0 - 0.5]
        if rows:
            ev_row = rows[0]; ev_ttd = parse_t(ev_row["_time"]) - t0
            print(f"secvevents cse_origin_mismatch TTD={ev_ttd:.1f}s row={ev_row}", flush=True)
    if al_row is None:
        q = (f'from(bucket:"security") |> range(start: {rfc(t0-1)}) '
             f'|> filter(fn:(r)=> r._measurement=="alerts" and r._field=="detail") '
             f'|> keep(columns:["_time","_value","rule","severity","source"]) |> sort(columns:["_time"])')
        rows = [x for x in flux(q) if x.get("rule") == "auth-bruteforce" and parse_t(x["_time"]) >= t0 - 0.5
                and "cse_origin_mismatch" in (x.get("_value") or "") or (x.get("rule") == "auth-bruteforce" and parse_t(x["_time"]) >= t0 - 0.5)]
        rows = [x for x in rows if "cse_origin_mismatch" in (x.get("_value") or "")]
        if rows:
            al_row = rows[0]; al_ttd = parse_t(al_row["_time"]) - t0
            print(f"alert auth-bruteforce TTD={al_ttd:.1f}s row={al_row}", flush=True)
            break
    time.sleep(1.5)

res = {"id": "A4", "attack": "dashboard cert with X-M2M-Origin Cbridge (x5)", "expected": "cse_origin_mismatch + auth-bruteforce",
       "start": rfc(t0), "event_ttd_s": round(ev_ttd, 1) if ev_ttd is not None else None,
       "alert_ttd_s": round(al_ttd, 1) if al_ttd is not None else None,
       "alert_time": al_row.get("_time") if al_row else None, "detail": (al_row or {}).get("_value")}
with open(r"C:\Users\nikni\lab7\attack_result_a4.json", "w", encoding="utf-8") as f:
    json.dump(res, f, indent=2)
print("saved", res, flush=True)

