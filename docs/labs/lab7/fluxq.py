#!/usr/bin/env python3
"""Tiny Flux query runner: python fluxq.py "<flux>" -> print CSV rows."""
import csv
import sys
import requests

env = {}
for line in open(r"C:\IoT\monitoring\.env", encoding="utf-8"):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        env[k] = v
q = sys.argv[1] if len(sys.argv) > 1 else sys.stdin.read()
r = requests.post(env["INFLUX_URL"] + "/api/v2/query?org=grp3",
                  headers={"Authorization": "Token " + env["INFLUX_TOKEN"], "Content-Type": "application/vnd.flux"},
                  data=q, timeout=20)
if r.status_code != 200:
    print("HTTP", r.status_code, r.text[:500])
    sys.exit(1)
for line in r.text.splitlines():
    if line and not line.startswith("#"):
        print(line)
