#!/usr/bin/env python3
"""Lab 5A device application (ADN-AE) - simulated smart light bulb.

Usage: python3 bulb.py <CSE_BASE_URL> <name> <port> <laptop_ip>

Creates AE (CbulbN), containers status/control, initial status 'off',
and a subscription sub-ctrl on control. Listens on http://<laptop_ip>:<port>/notify
for oneM2M notifications; on con "on"/"off" it updates the status container.
"""
import itertools
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

import requests

CSE = sys.argv[1].rstrip("/")
NAME = sys.argv[2] if len(sys.argv) > 2 else "bulb1"
PORT = int(sys.argv[3]) if len(sys.argv) > 3 else 7001
LAPTOP_IP = sys.argv[4] if len(sys.argv) > 4 else "127.0.0.1"
ORIGIN = "C" + NAME
NU = f"http://{LAPTOP_IP}:{PORT}/notify"
_counter = itertools.count(1)


def hdr(ty=None):
    h = {"X-M2M-Origin": ORIGIN, "X-M2M-RI": f"ri-{NAME}-{next(_counter)}",
         "X-M2M-RVI": "3", "Accept": "application/json"}
    if ty is not None:
        h["Content-Type"] = f"application/json;ty={ty}"
    return h


def create(path, ty, body):
    r = requests.post(f"{CSE}{path}", headers=hdr(ty), json=body, timeout=10)
    print(f"CREATE {path or '/'} ty={ty} -> HTTP {r.status_code} RSC={r.headers.get('X-M2M-RSC')}", flush=True)
    return r


def set_status(state):
    create(f"/{NAME}/status", 4, {"m2m:cin": {"con": state}})
    print(f"*** LIGHT {state.upper()} ***", flush=True)


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length)
        con = None
        try:
            body = json.loads(raw)
            cin = body["m2m:sgn"]["nev"]["rep"]["m2m:cin"]
            con = cin.get("con")
        except Exception as e:
            print("bad notification:", e, raw[:200], flush=True)
        if con in ("on", "off"):
            set_status(con)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *a):
        pass


def main():
    print(f"[{NAME}] registering at {CSE} as {ORIGIN} (poa {NU})", flush=True)
    create("", 2, {"m2m:ae": {"rn": NAME, "api": "Nlightbulb", "rr": True, "poa": [NU], "srv": ["3"]}})
    create(f"/{NAME}", 3, {"m2m:cnt": {"rn": "status", "lbl": ["status", "light"]}})
    create(f"/{NAME}", 3, {"m2m:cnt": {"rn": "control", "lbl": ["control", "light"]}})
    create(f"/{NAME}/status", 4, {"m2m:cin": {"con": "off"}})
    create(f"/{NAME}/control", 23, {"m2m:sub": {"rn": "sub-ctrl", "nu": [NU], "nct": 1, "enc": {"net": [3]}}})
    srv = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"[{NAME}] ready, waiting for commands on port {PORT}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
