import json, random, requests, sys
CSE = "http://localhost:7579/Mobius"
def hdr(origin, ty=None):
    h = {"X-M2M-Origin": origin, "X-M2M-RI": f"rq-{random.randint(100000,999999)}", "X-M2M-RVI": "3", "Accept": "application/json"}
    if ty is not None: h["Content-Type"] = f"application/json;ty={ty}"
    return h
def post(path, origin, ty, body):
    return requests.post(CSE+path, headers=hdr(origin,ty), json=body, timeout=10)
def get(path, origin):
    return requests.get(CSE+path, headers=hdr(origin), timeout=10)
def show(label, r):
    print(f"\n### {label}\nHTTP {r.status_code}  X-M2M-RSC={r.headers.get('X-M2M-RSC')}\n{r.text[:600]}")

print("===== PART C =====")
r = post("", "CuserApp", 2, {"m2m:ae": {"rn": "userApp", "api": "Ngrp3.userApp", "rr": True, "srv": ["3"]}})
show("C0 CREATE AE userApp (CuserApp, ty=2)", r)
r = get("?fu=1&ty=3&lbl=status", "CuserApp"); show("2.1 discovery status containers (fu=1&ty=3&lbl=status)", r)
r = get("?fu=1&ty=3&lbl=control", "CuserApp"); show("2.2 discovery control containers (fu=1&ty=3&lbl=control)", r)
r = get("?fu=1&ty=3&lbl=status&lim=1", "CuserApp"); show("2.3 discovery lim=1", r)
r = get("/bulb1/status/la", "CuserApp"); show("3.1 current status bulb1/status/la", r)
r = get("/bulb1?rcn=4", "CuserApp"); show("3.2 tree view bulb1?rcn=4", r)

print("\n===== PART D =====")
r = post("/userApp", "CuserApp", 9, {"m2m:grp": {"rn": "grpStatus", "mt": 3, "mnm": 2, "mid": ["Mobius/bulb1/status", "Mobius/bulb2/status"]}})
show("4.1 CREATE grpStatus", r)
r = post("/userApp", "CuserApp", 9, {"m2m:grp": {"rn": "grpControl", "mt": 3, "mnm": 2, "mid": ["Mobius/bulb1/control", "Mobius/bulb2/control"]}})
show("4.2 CREATE grpControl", r)
r = post("/userApp", "CuserApp", 9, {"m2m:grp": {"rn": "grpLatest", "mt": 0, "mnm": 2, "mid": ["Mobius/bulb1/status/la", "Mobius/bulb2/status/la"]}})
show("4.3 CREATE grpLatest", r)
r = get("/userApp/grpStatus/fopt", "CuserApp"); show("5.1 fan-out grpStatus/fopt", r)
r = get("/userApp/grpLatest/fopt", "CuserApp"); show("5.2 fan-out grpLatest/fopt", r)
