#!/usr/bin/env python3
"""Lab 7 Part E attack drill: A1..A7 against own testbed with TTD measurement (SR-05 < 60 s)."""
import csv
import datetime
import json
import os
import random
import subprocess
import sys
import time

import requests

P = r"C:\Users\nikni\pki"
NG = "https://mobius.grp3.lab:8443/Mobius"
LO = "http://127.0.0.1:7579/Mobius"
NR = "http://127.0.0.1:1880"
PUB = r"C:\Program Files\mosquitto\mosquitto_pub.exe"
OUT = r"C:\Users\nikni\lab7"
os.makedirs(OUT, exist_ok=True)

env = {}
for line in open(r"C:\IoT\monitoring\.env", encoding="utf-8"):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        env[k] = v
IH = {"Authorization": "Token " + env["INFLUX_TOKEN"], "Content-Type": "application/vnd.flux"}


def flux(q):
    r = requests.post(env["INFLUX_URL"] + "/api/v2/query?org=grp3", headers=IH, data=q, timeout=15)
    rows, headers = [], None
    for line in r.text.splitlines():
        if not line or line.startswith("#"):
            continue
        if line.startswith(",result") or line.startswith(",error"):
            headers = next(csv.reader([line]))
            continue
        if headers:
            vals = next(csv.reader([line]))
            if len(vals) >= len(headers):
                rows.append(dict(zip(headers, vals)))
    return rows


def rfc(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def parse_t(s):
    return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def wait_alert(t0, rule, timeout=70, poll=1.0):
    end = time.time() + timeout
    while time.time() < end:
        q = (f'from(bucket:"security") |> range(start: {rfc(t0-1)}) '
             f'|> filter(fn:(r)=> r._measurement=="alerts" and r._field=="detail") '
             f'|> keep(columns:["_time","_value","severity","rule","source"]) |> sort(columns:["_time"])')
        for row in flux(q):
            if row.get("rule") == rule and parse_t(row["_time"]) >= t0 - 0.5:
                return row, parse_t(row["_time"]) - t0
        time.sleep(poll)
    return None, None


def wait_event(t0, etype, timeout=40, poll=1.0):
    end = time.time() + timeout
    while time.time() < end:
        q = (f'from(bucket:"security") |> range(start: {rfc(t0-1)}) '
             f'|> filter(fn:(r)=> r._measurement=="secvevents" and r._field=="detail" and r.type=="{etype}") '
             f'|> keep(columns:["_time","_value","type","identity","source"]) |> sort(columns:["_time"])')
        for row in flux(q):
            if parse_t(row["_time"]) >= t0 - 0.5:
                return row, parse_t(row["_time"]) - t0
        time.sleep(poll)
    return None, None


def mqtt_pub(payload, topic="campus/sensor01/telemetry", cert="sensor01"):
    subprocess.run([PUB, "-h", "gw.grp3.lab", "-p", "8883", "--cafile", os.path.join(P, "ca.crt"),
                    "--cert", os.path.join(P, cert + ".crt"), "--key", os.path.join(P, cert + ".key"),
                    "-t", topic, "-m", json.dumps(payload)], capture_output=True, text=True, timeout=15)


def nr_token():
    r = requests.post(NR + "/auth/token", json={"client_id": "node-red-admin", "grant_type": "password",
                                                "scope": "*", "username": "secadmin", "password": "CHANGE_ME_NODERED_PASSWORD"}, timeout=10)
    return r.json()["access_token"]


def inject_tick():
    tok = nr_token()
    return requests.post(NR + "/inject/inject_tick", headers={"Authorization": "Bearer " + tok}, timeout=10)


def ng(method, path, origin, cert, ty=None, body=None):
    h = {"X-M2M-Origin": origin, "X-M2M-RI": f"rq-{random.randint(100000,999999)}", "X-M2M-RVI": "3", "Accept": "application/json"}
    if ty is not None:
        h["Content-Type"] = f"application/json;ty={ty}"
    return requests.request(method, NG + path, headers=h, json=body, verify=os.path.join(P, "ca.crt"),
                            cert=(os.path.join(P, cert + ".crt"), os.path.join(P, cert + ".key")), timeout=10)


RES = []


def record(aid, desc, expected, t0, row, ttd):
    RES.append({"id": aid, "attack": desc, "expected": expected, "start": rfc(t0),
                "alert": row.get("_time") if row else None, "ttd_s": round(ttd, 1) if ttd is not None else None,
                "detail": (row or {}).get("_value") or (row or {}).get("detail"),
                "rule": (row or {}).get("rule") or (row or {}).get("type")})
    print(f"[{aid}] TTD={ttd if ttd is None else round(ttd,1)}s row={str(row)[:140]}", flush=True)


mode = sys.argv[1] if len(sys.argv) > 1 else "fast"

if mode == "fast":
    # A1 MQTT clients without certificate (10x)
    t0 = time.time()
    for i in range(10):
        subprocess.run([PUB, "-h", "gw.grp3.lab", "-p", "8883", "--cafile", os.path.join(P, "ca.crt"),
                        "-t", "campus/sensor01/telemetry", "-m", "x"], capture_output=True, text=True, timeout=15)
    row, ttd = wait_alert(t0, "auth-bruteforce", timeout=70)
    record("A1", "MQTT clients without a certificate (x10)", "auth-bruteforce (mqtt_tls_fail)", t0, row, ttd)

    # A2 Device publishes to another device's topic (x5)
    t0 = time.time()
    for i in range(5):
        mqtt_pub({"device": "spoof", "temp_c": 25.0, "ts": int(time.time())}, topic="campus/sensor02/telemetry", cert="sensor01")
    row, ttd = wait_event(t0, "mqtt_acl_deny", timeout=40)
    record("A2", "sensor01 publishes to campus/sensor02/telemetry (x5)", "mqtt_acl_deny panel", t0, row, ttd)

    # A4 Spoofed oneM2M origin (dashboard cert + X-M2M-Origin Cbridge, x5)
    t0 = time.time()
    codes = []
    for i in range(5):
        r = ng("GET", "/sensor01/telemetry/la", "Cbridge", "dashboard")
        codes.append(r.status_code)
    row, ttd = wait_alert(t0, "auth-bruteforce", timeout=60)
    record("A4", f"dashboard cert with X-M2M-Origin Cbridge (x5, HTTP {codes})", "cse_origin_mismatch + auth-bruteforce", t0, row, ttd)

    # A5 Unauthorised ACP change: superuser PUT on acp-telemetry (notification -> acp-changed)
    #    plus a temp ACP PUT via nginx admin cert to generate a cse_acp_change access-log event
    t0 = time.time()
    r = ng("POST", "", "CAdmin", "admin", 1, {"m2m:acp": {"rn": "acp-temp-a5", "pv": {"acr": [{"acor": ["CAdmin"], "acop": 63}]}, "pvs": {"acr": [{"acor": ["CAdmin"], "acop": 63}]}}})
    r2 = ng("PUT", "/acp-temp-a5", "CAdmin", "admin", 1, {"m2m:acp": {"pv": {"acr": [{"acor": ["CAdmin"], "acop": 63}]}}})
    h = {"X-M2M-Origin": "Sgrp3admin", "X-M2M-RI": f"rq-{random.randint(100000,999999)}", "X-M2M-RVI": "3", "Accept": "application/json", "Content-Type": "application/json;ty=1"}
    r3 = requests.put(LO + "/acp-telemetry", headers=h, json={"m2m:acp": {"pv": {"acr": [{"acor": ["Cbridge"], "acop": 1}, {"acor": ["Cdashboard"], "acop": 34}, {"acor": ["CAdmin"], "acop": 63}]}}}, timeout=10)
    print("A5: create acp-temp", r.status_code, "put acp-temp", r2.status_code, "superuser put acp-telemetry", r3.status_code, r3.headers.get("X-M2M-RSC"), flush=True)
    row, ttd = wait_alert(t0, "acp-changed", timeout=40)
    record("A5", "ACP change (superuser PUT acp-telemetry; plus admin PUT acp-temp-a5 via nginx)", "critical acp-changed (+ cse_acp_change)", t0, row, ttd)
    ng("DELETE", "/acp-temp-a5", "CAdmin", "admin")

    # A6 Implausible sensor value
    t0 = time.time()
    mqtt_pub({"device": "sensor01", "temp_c": 99.9, "distance_cm": 12.0, "ts": int(time.time())})
    row, ttd = wait_alert(t0, "implausible-value", timeout=40)
    record("A6", "Implausible sensor value temp=99.9 as sensor01", "implausible-value", t0, row, ttd)

    # A7 SSH password guessing (x6)
    time.sleep(2)
    t0 = time.time()
    for i in range(6):
        subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "PubkeyAuthentication=no", "-o", "PreferredAuthentications=password",
                        "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=4", f"guess{i}@192.168.50.10", "true"],
                       capture_output=True, text=True, timeout=15)
    row, ttd = wait_alert(t0, "auth-bruteforce", timeout=60)
    record("A7", "SSH password guessing wronguser x6", "ssh events + fail2ban + auth-bruteforce", t0, row, ttd)

    with open(os.path.join(OUT, "attack_results_fast.json"), "w", encoding="utf-8") as f:
        json.dump(RES, f, indent=2)
    print("saved attack_results_fast.json")

elif mode == "a3":
    # A3 telemetry flood - seed Welford baseline first (>=5 tick samples with small variance)
    # ensure sensor01 is known to flow 4
    mqtt_pub({"device": "sensor01", "temp_c": 26.0, "distance_cm": 10.0, "ts": int(time.time())})
    time.sleep(1)
    inject_tick(); time.sleep(1.2)
    for n in (0, 2, 1, 1):
        for i in range(n):
            mqtt_pub({"device": "sensor01", "temp_c": 26.0, "distance_cm": 10.0, "ts": int(time.time())})
        time.sleep(0.3)
        inject_tick(); time.sleep(1.2)
    q = 'from(bucket:"security") |> range(start: -15m) |> filter(fn:(r)=> r._measurement=="rates" and r._field=="rate" and r.device=="sensor01") |> keep(columns:["_time","_value"]) |> sort(columns:["_time"])'
    print("baseline rate samples:", [(r["_time"][-15:], r["_value"]) for r in flux(q)], flush=True)
    t0 = time.time()
    flood = subprocess.Popen(["ssh", "-i", r"C:\Users\nikni\.ssh\id_ed25519", "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes",
                              "nikaiman@192.168.50.10",
                              "cd ~/Iot_Project && INTERVAL=0.05 python3 sensor_sim.py sensor01 2400"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(3)
    inject_tick()  # equivalent of the 60 s tick arriving (manual trigger) -> rate sample ~60 msgs/3s
    row, ttd = wait_alert(t0, "rate-anomaly", timeout=40)
    if row is None:
        # wait for the next automatic 60 s tick if manual one came too early / no variance
        row, ttd = wait_alert(t0, "rate-anomaly", timeout=65)
    flood.terminate()
    subprocess.run(["ssh", "-i", r"C:\Users\nikni\.ssh\id_ed25519", "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes",
                    "nikaiman@192.168.50.10", "pkill -f sensor_sim.py || true"], capture_output=True, text=True)
    record("A3", "Telemetry flood from compromised node (20 msg/s for 2 min)", "rate anomaly (z-score)", t0, row, ttd)
    with open(os.path.join(OUT, "attack_results_a3.json"), "w", encoding="utf-8") as f:
        json.dump(RES, f, indent=2)
    print("saved attack_results_a3.json")
