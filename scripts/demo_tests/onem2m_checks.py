#!/usr/bin/env python3
"""ZeroTrustGuard grp3 - oneM2M / nginx Zero-Trust demo checks (run on Windows laptop)."""
import json
import os
import socket
import sys

import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

PKI = r"C:\Users\nikni\pki"
CA = os.path.join(PKI, "ca.crt")
BASE = "https://mobius.grp3.lab:8443"


def line(title, result, expected):
    print(f"\n[{title}]\n  result  : {result}\n  expected: {expected}")


def main():
    # 1. No client certificate -> nginx rejects
    try:
        r = requests.get(BASE + "/Mobius", verify=CA, timeout=8)
        line("1) nginx :8443 tanpa client cert", f"HTTP {r.status_code} | {r.text[:90]}", "400 / TLS handshake ditolak")
    except Exception as e:
        line("1) nginx :8443 tanpa client cert", f"SSL/HTTP error: {type(e).__name__}: {str(e)[:110]}", "TLS handshake ditolak (certificate required)")

    # 2. Wrong origin binding: dashboard cert but origin Cbridge
    try:
        r = requests.get(BASE + "/Mobius", verify=CA,
                         cert=(os.path.join(PKI, "dashboard.crt"), os.path.join(PKI, "dashboard.key")),
                         headers={"X-M2M-Origin": "Cbridge", "X-M2M-RI": "demo-origin-1", "X-M2M-RVI": "3",
                                  "Accept": "application/json"}, timeout=8)
        line("2) Cert dashboard + X-M2M-Origin: Cbridge (origin mismatch)",
             f"HTTP {r.status_code} | X-M2M-RSC={r.headers.get('X-M2M-RSC')} | {r.text[:90]}",
             "HTTP 403 (ditolak nginx origin binding, tiada RSC)")
    except Exception as e:
        line("2) Cert dashboard + X-M2M-Origin: Cbridge", f"error: {e}", "HTTP 403")

    # 3. Valid origin (Cdashboard) but ACP denies CREATE on sensor01/telemetry
    body = {"m2m:cin": {"con": json.dumps({"device": "sensor01", "temp_c": 1.0, "note": "acp-demo"})}}
    try:
        r = requests.post(BASE + "/Mobius/sensor01/telemetry", verify=CA,
                          cert=(os.path.join(PKI, "dashboard.crt"), os.path.join(PKI, "dashboard.key")),
                          headers={"X-M2M-Origin": "Cdashboard", "X-M2M-RI": "demo-acp-1", "X-M2M-RVI": "3",
                                   "Accept": "application/json", "Content-Type": "application/json;ty=4"},
                          json=body, timeout=8)
        line("3) Cert dashboard + origin Cdashboard POST sensor01/telemetry (ACP)",
             f"HTTP {r.status_code} | X-M2M-RSC={r.headers.get('X-M2M-RSC')} | {r.text[:120]}",
             "HTTP 403 / RSC 4103 (ACP: Cdashboard tiada CREATE)")
    except Exception as e:
        line("3) ACP deny test", f"error: {e}", "HTTP 403 / 4103")

    # 4. Cdashboard allowed read (acop 34 = R + DISC)
    try:
        r = requests.get(BASE + "/Mobius/sensor01/telemetry/la", verify=CA,
                         cert=(os.path.join(PKI, "dashboard.crt"), os.path.join(PKI, "dashboard.key")),
                         headers={"X-M2M-Origin": "Cdashboard", "X-M2M-RI": "demo-read-1", "X-M2M-RVI": "3",
                                  "Accept": "application/json"}, timeout=8)
        line("4) Cert dashboard + origin Cdashboard GET latest CIN (dibenarkan ACP)",
             f"HTTP {r.status_code} | X-M2M-RSC={r.headers.get('X-M2M-RSC')} | body {len(r.content)} bytes",
             "HTTP 200 / RSC 2000 (R + discovery dibenarkan)")
    except Exception as e:
        line("4) Cdashboard read test", f"error: {e}", "HTTP 200")

    # 5. Direct Mobius :7579 must not be reachable from Wi-Fi IP (bound 127.0.0.1)
    try:
        target = None
        # find current Wi-Fi IP via socket trick
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            target = s.getsockname()[0]
        finally:
            s.close()
        c = socket.socket()
        c.settimeout(2.0)
        rc = c.connect_ex((target, 7579))
        c.close()
        line(f"5) Sambungan terus Mobius :7579 melalui {target}",
             f"connect_ex={rc} ({'DISAMBUNG' if rc == 0 else 'gagal/timeout'})",
             "gagal (Mobius bind 127.0.0.1 sahaja; hanya laluan nginx 8443)")
    except Exception as e:
        line("5) Direct Mobius :7579", f"error: {e}", "gagal")


if __name__ == "__main__":
    main()
