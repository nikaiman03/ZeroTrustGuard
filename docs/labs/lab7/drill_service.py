import requests, random
LO = "http://127.0.0.1:7579/Mobius"
def d(method, path, origin):
    h = {"X-M2M-Origin": origin, "X-M2M-RI": f"rq-{random.randint(100000,999999)}", "X-M2M-RVI": "3", "Accept": "application/json"}
    return requests.request(method, LO + path, headers=h, timeout=10)
for label, method, path, origin in [
    ("DELETE AE sensor02 (superuser)", "DELETE", "/sensor02", "Sgrp3admin"),
    ("DELETE acp-sensor02 (superuser)", "DELETE", "/acp-sensor02", "Sgrp3admin"),
    ("check sensor02 gone", "GET", "/sensor02", "Sgrp3admin"),
    ("check sensor01 still exists", "GET", "/sensor01", "Sgrp3admin"),
]:
    r = d(method, path, origin)
    print(f"{label:38s} HTTP {r.status_code} RSC={r.headers.get('X-M2M-RSC')} {r.text[:80].replace(chr(10),' ')}")
