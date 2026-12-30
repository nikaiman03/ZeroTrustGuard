#!/usr/bin/env python3
"""Revocation drill verification: sensor02 must fail (revoked), sensor01 must still work."""
import json, os, random, subprocess, time
import requests
P = r"C:\Users\nikni\pki"
PUB = r"C:\Program Files\mosquitto\mosquitto_pub.exe"
res = {}
# 1) sensor02 MQTT publish (revoked) -> must fail
r = subprocess.run([PUB, "-h", "gw.grp3.lab", "-p", "8883", "--cafile", os.path.join(P, "ca.crt"),
                    "--cert", os.path.join(P, "sensor02.crt"), "--key", os.path.join(P, "sensor02.key"),
                    "-t", "campus/sensor02/telemetry", "-m", '{"device":"sensor02","temp_c":25,"ts":1}'],
                   capture_output=True, text=True, timeout=20)
res["sensor02_mqtt"] = {"rc": r.returncode, "stderr": (r.stderr or "").strip()[:300], "stdout": (r.stdout or "").strip()[:200]}
print("sensor02 MQTT revoked -> rc", r.returncode, (r.stderr or r.stdout).strip()[:200])
# 2) sensor02 nginx mTLS (revoked) -> must fail
try:
    r = requests.get("https://mobius.grp3.lab:8443/Mobius", headers={"X-M2M-Origin": "Csensor02", "X-M2M-RI": "rv1", "Accept": "application/json"},
                     verify=os.path.join(P, "ca.crt"),
                     cert=(os.path.join(P, "sensor02.crt"), os.path.join(P, "sensor02.key")), timeout=10)
    res["sensor02_nginx"] = {"http": r.status_code}
    print("sensor02 nginx -> HTTP", r.status_code)
except Exception as e:
    res["sensor02_nginx"] = {"error": type(e).__name__, "msg": str(e)[:200]}
    print("sensor02 nginx ->", type(e).__name__, str(e)[:160])
# 3) sensor01 still works (MQTT -> bridge -> nginx -> Mobius)
r = subprocess.run([PUB, "-h", "gw.grp3.lab", "-p", "8883", "--cafile", os.path.join(P, "ca.crt"),
                    "--cert", os.path.join(P, "sensor01.crt"), "--key", os.path.join(P, "sensor01.key"),
                    "-t", "campus/sensor01/telemetry", "-m", json.dumps({"device": "sensor01", "temp_c": 26.2, "distance_cm": 9.0, "ts": int(time.time())})],
                   capture_output=True, text=True, timeout=20)
print("sensor01 MQTT -> rc", r.returncode, (r.stderr or "").strip()[:100])
res["sensor01_mqtt_rc"] = r.returncode
time.sleep(2)
r = requests.get("https://mobius.grp3.lab:8443/Mobius/sensor01/telemetry/la",
                 headers={"X-M2M-Origin": "CAdmin", "X-M2M-RI": f"rq-{random.randint(1000,9999)}", "X-M2M-RVI": "3", "Accept": "application/json"},
                 verify=os.path.join(P, "ca.crt"), cert=(os.path.join(P, "admin.crt"), os.path.join(P, "admin.key")), timeout=10)
res["sensor01_mobius"] = {"http": r.status_code, "rsc": r.headers.get("X-M2M-RSC"), "body": r.text[:200]}
print("sensor01 Mobius latest -> HTTP", r.status_code, "RSC", r.headers.get("X-M2M-RSC"), r.text[:160].replace("\n", " "))
with open(r"C:\Users\nikni\lab7\drill_verify_results.json", "w", encoding="utf-8") as f:
    json.dump(res, f, indent=2)
