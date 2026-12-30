import random, time, requests
CSE = "http://localhost:7579/Mobius"
def hdr(origin, ty=None):
    h = {"X-M2M-Origin": origin, "X-M2M-RI": f"rq-{random.randint(100000,999999)}", "X-M2M-RVI": "3", "Accept": "application/json"}
    if ty is not None: h["Content-Type"] = f"application/json;ty={ty}"
    return h
def post(p,o,ty,b): return requests.post(CSE+p, headers=hdr(o,ty), json=b, timeout=10)
def put(p,o,ty,b): return requests.put(CSE+p, headers=hdr(o,ty), json=b, timeout=10)
def get(p,o): return requests.get(CSE+p, headers=hdr(o), timeout=10)
def show(label, r):
    print(f"\n### {label}\nHTTP {r.status_code}  X-M2M-RSC={r.headers.get('X-M2M-RSC')}\n{r.text[:700]}")

print("===== PART F (before ACP) =====")
r = post("/bulb2/control", "Cintruder", 4, {"m2m:cin": {"con": "off"}}); show("7.1 Cintruder command bulb2/control con=off", r)
time.sleep(1.5)
r = get("?fu=1&ty=3&lbl=control", "Cintruder"); show("7.2 Cintruder discovery control containers", r)
r = get("?fu=1&ty=3", "Cintruder"); show("7.2b Cintruder discovery all containers", r)

print("\n===== 7.3 bulb2 creates ACP and attaches =====")
acp = {"m2m:acp": {"rn": "acp-bulb2", "pv": {"acr": [{"acor": ["Cbulb2"], "acop": 63}, {"acor": ["CuserApp"], "acop": 35}]}, "pvs": {"acr": [{"acor": ["Cbulb2"], "acop": 63}]}}}
r = post("/bulb2", "Cbulb2", 1, acp); show("7.3 CREATE acp-bulb2 (ty=1)", r)
r = put("/bulb2/control", "Cbulb2", 3, {"m2m:cnt": {"acpi": ["Mobius/bulb2/acp-bulb2"]}}); show("7.3 PUT bulb2/control acpi", r)
r = put("/bulb2/status", "Cbulb2", 3, {"m2m:cnt": {"acpi": ["Mobius/bulb2/acp-bulb2"]}}); show("7.3 PUT bulb2/status acpi", r)

print("\n===== PART F (after ACP) =====")
r = post("/bulb2/control", "Cintruder", 4, {"m2m:cin": {"con": "on"}}); show("8.1 Cintruder command bulb2/control (expect 4103)", r)
r = get("?fu=1&ty=3&lbl=control", "Cintruder"); show("8.2 Cintruder discovery control (expect bulb2 hidden)", r)
r = get("?fu=1&ty=3", "Cintruder"); show("8.2b Cintruder discovery all containers", r)
time.sleep(1)
r = post("/userApp/grpControl/fopt", "CuserApp", 4, {"m2m:cin": {"con": "off"}}); show("8.3 userApp group command after ACP", r)
time.sleep(1.5)
r = get("/userApp/grpLatest/fopt", "CuserApp"); show("8.4 grpLatest after group command", r)

print("\n===== Q3: protect bulb1 the same way =====")
acp1 = {"m2m:acp": {"rn": "acp-bulb1", "pv": {"acr": [{"acor": ["Cbulb1"], "acop": 63}, {"acor": ["CuserApp"], "acop": 35}]}, "pvs": {"acr": [{"acor": ["Cbulb1"], "acop": 63}]}}}
r = post("/bulb1", "Cbulb1", 1, acp1); show("Q3 CREATE acp-bulb1", r)
r = put("/bulb1/control", "Cbulb1", 3, {"m2m:cnt": {"acpi": ["Mobius/bulb1/acp-bulb1"]}}); show("Q3 PUT bulb1/control acpi", r)
r = put("/bulb1/status", "Cbulb1", 3, {"m2m:cnt": {"acpi": ["Mobius/bulb1/acp-bulb1"]}}); show("Q3 PUT bulb1/status acpi", r)
r = post("/bulb1/control", "Cintruder", 4, {"m2m:cin": {"con": "on"}}); show("Q3 Cintruder command bulb1/control (expect 4103)", r)
r = get("?fu=1&ty=3&lbl=control", "Cintruder"); show("Q3 Cintruder discovery (expect empty uril)", r)
