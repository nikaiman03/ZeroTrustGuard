#!/usr/bin/env python3
"""Recovery step: provision replacement sensor02b in Mobius and confirm data flows."""
import json, os, random, time
import requests
P = r"C:\Users\nikni\pki"
NG = "https://mobius.grp3.lab:8443/Mobius"
def h(origin, ty=None):
    d = {"X-M2M-Origin": origin, "X-M2M-RI": f"rq-{random.randint(100000,999999)}", "X-M2M-RVI": "3", "Accept": "application/json"}
    if ty is not None: d["Content-Type"] = f"application/json;ty={ty}"
    return d
def ng(method, path, origin="CAdmin", cert="admin", ty=None, body=None):
    return requests.request(method, NG + path, headers=h(origin, ty), json=body, verify=os.path.join(P, "ca.crt"),
                            cert=(os.path.join(P, cert + ".crt"), os.path.join(P, cert + ".key")), timeout=10)
def show(label, r):
    print(f"{label:52s} HTTP {r.status_code} RSC={r.headers.get('X-M2M-RSC')} {r.text[:110].replace(chr(10),' ')}")

r = ng("POST", "", "CAdmin", "admin", 2, {"m2m:ae": {"rn": "sensor02b", "api": "Ngrp3.campus", "rr": True, "srv": ["3"]}}); show("CREATE AE sensor02b", r)
r = ng("POST", "/sensor02b", "CAdmin", "admin", 3, {"m2m:cnt": {"rn": "telemetry"}}); show("CREATE container sensor02b/telemetry", r)
r = ng("PUT", "/sensor02b/telemetry", "CAdmin", "admin", 3, {"m2m:cnt": {"acpi": ["/Mobius/acp-telemetry"]}}); show("attach acp-telemetry to sensor02b/telemetry", r)
r = ng("POST", "/sensor02b", "CAdmin", "admin", 3, {"m2m:cnt": {"rn": "config", "lbl": ["config"]}}); show("CREATE config container", r)
# publish from the replacement device simulator on the gateway
import subprocess
subprocess.run(["ssh", "-i", r"C:\Users\nikni\.ssh\id_ed25519", "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes",
                "nikaiman@192.168.50.10", "cd ~/Iot_Project && INTERVAL=1 python3 sensor_sim.py sensor02b 1"], timeout=30)
time.sleep(2)
r = ng("GET", "/sensor02b/telemetry/la", "CAdmin", "admin"); show("GET latest contentInstance sensor02b", r)
