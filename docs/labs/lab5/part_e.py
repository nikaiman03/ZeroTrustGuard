import random, time, requests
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
    print(f"\n### {label}\nHTTP {r.status_code}  X-M2M-RSC={r.headers.get('X-M2M-RSC')}\n{r.text[:700]}")

print("===== PART E =====")
r = post("/bulb1/control", "CuserApp", 4, {"m2m:cin": {"con": "on"}}); show("6.1 single switch bulb1/control con=on", r)
time.sleep(2)
r = post("/userApp/grpControl/fopt", "CuserApp", 4, {"m2m:cin": {"con": "off"}}); show("6.2 group switch grpControl/fopt con=off", r)
time.sleep(2)
r = post("/userApp/grpControl/fopt", "CuserApp", 4, {"m2m:cin": {"con": "on"}}); show("6.3 group switch grpControl/fopt con=on", r)
time.sleep(2)
r = get("/userApp/grpLatest/fopt", "CuserApp"); show("6.4 check grpLatest/fopt", r)
