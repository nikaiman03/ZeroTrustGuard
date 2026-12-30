import random, time, requests
CSE = "http://localhost:7579/Mobius"
def hdr(origin, ty=None):
    h = {"X-M2M-Origin": origin, "X-M2M-RI": f"rq-{random.randint(100000,999999)}", "X-M2M-RVI": "3", "Accept": "application/json"}
    if ty is not None: h["Content-Type"] = f"application/json;ty={ty}"
    return h
def put(p,o,ty,b): return requests.put(CSE+p, headers=hdr(o,ty), json=b, timeout=10)
def delete(p,o): return requests.delete(CSE+p, headers=hdr(o), timeout=10)
def get(p,o): return requests.get(CSE+p, headers=hdr(o), timeout=10)
def show(label, r):
    print(f"\n### {label}\nHTTP {r.status_code}  X-M2M-RSC={r.headers.get('X-M2M-RSC')}\n{r.text[:300]}")

print("===== CLEAN-UP (folder 9) =====")
for dev in ("bulb1", "bulb2"):
    for cnt in ("control", "status"):
        r = put(f"/{dev}/{cnt}", "C" + dev, 3, {"m2m:cnt": {"acpi": []}}); show(f"{dev} unlink ACP from {cnt}", r)
    r = delete(f"/{dev}/acp-{dev}", "C" + dev); show(f"DELETE /{dev}/acp-{dev}", r)
r = delete("/userApp", "CuserApp"); show("DELETE /userApp (and groups)", r)
r = get("/userApp", "CuserApp"); show("verify userApp gone (expect 4004)", r)
r = get("/bulb2", "Cbulb2"); show("verify bulb2 still exists (expect 2000)", r)
