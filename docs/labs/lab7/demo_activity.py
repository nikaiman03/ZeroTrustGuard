#!/usr/bin/env python3
"""Generate representative activity for dashboard screenshots (telemetry + security events)."""
import json, os, random, subprocess, time
import requests
P = r"C:\Users\nikni\pki"
PUB = r"C:\Program Files\mosquitto\mosquitto_pub.exe"
NG = "https://mobius.grp3.lab:8443/Mobius"
LO = "http://127.0.0.1:7579/Mobius"

def pub(payload, cert="sensor01", topic="campus/sensor01/telemetry"):
    subprocess.run([PUB, "-h", "gw.grp3.lab", "-p", "8883", "--cafile", os.path.join(P, "ca.crt"),
                    "--cert", os.path.join(P, cert + ".crt"), "--key", os.path.join(P, cert + ".key"),
                    "-t", topic, "-m", json.dumps(payload)], capture_output=True, text=True, timeout=15)

for i in range(3):
    pub({"device": "sensor01", "temp_c": 26.0 + i * 0.4, "distance_cm": 9.0 + i, "ts": int(time.time())})
    time.sleep(0.4)
for i in range(2):
    pub({"device": "sensor02b", "temp_c": 24.5 + i * 0.5, "distance_cm": 20.0 + i, "ts": int(time.time())},
        cert="sensor02b", topic="campus/sensor02b/telemetry")
    time.sleep(0.4)
# two ACL denials (sensor01 -> sensor02 topic)
for i in range(2):
    pub({"device": "spoof", "temp_c": 25, "ts": int(time.time())}, cert="sensor01", topic="campus/sensor02/telemetry")
# two origin mismatches via nginx (dashboard cert + origin Cbridge)
for i in range(2):
    requests.get(NG + "/sensor01/telemetry/la", headers={"X-M2M-Origin": "Cbridge", "X-M2M-RI": f"dm{i}", "X-M2M-RVI": "3", "Accept": "application/json"},
                 verify=os.path.join(P, "ca.crt"), cert=(os.path.join(P, "dashboard.crt"), os.path.join(P, "dashboard.key")), timeout=10)
# one implausible value
pub({"device": "sensor01", "temp_c": 99.9, "distance_cm": 9.0, "ts": int(time.time())})
# one ssh failure
subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "PubkeyAuthentication=no", "-o", "PreferredAuthentications=password",
                "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=4", "demo-intruder@192.168.50.10", "true"],
               capture_output=True, text=True, timeout=15)
# one ACP update via superuser (acp-changed alert)
h = {"X-M2M-Origin": "Sgrp3admin", "X-M2M-RI": f"rq-{random.randint(100000,999999)}", "X-M2M-RVI": "3", "Accept": "application/json", "Content-Type": "application/json;ty=1"}
requests.put(LO + "/acp-telemetry", headers=h, json={"m2m:acp": {"pv": {"acr": [{"acor": ["Cbridge"], "acop": 1}, {"acor": ["Cdashboard"], "acop": 34}, {"acor": ["CAdmin"], "acop": 63}]}}}, timeout=10)
time.sleep(2)
print("activity generated")
