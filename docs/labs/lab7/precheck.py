import requests
env={}
for line in open(r"C:\IoT\monitoring\.env",encoding="utf-8"):
    line=line.strip()
    if line and not line.startswith("#") and "=" in line:
        k,v=line.split("=",1); env[k]=v
H={"Authorization":"Token "+env["INFLUX_TOKEN"],"Content-Type":"application/vnd.flux"}
q='from(bucket:"security") |> range(start: -10m) |> filter(fn:(r)=> r._measurement=="secvevents" and r._field=="count") |> group(columns:["type"]) |> count()'
r=requests.post(env["INFLUX_URL"]+"/api/v2/query?org=grp3", headers=H, data=q, timeout=15)
print("== secvevents by type (10m) ==")
print("\n".join(l for l in r.text.splitlines() if l and not l.startswith("#"))[:1500])
q2='from(bucket:"security") |> range(start: -30m) |> filter(fn:(r)=> r._measurement=="rates" and r._field=="rate" and r.device=="sensor01") |> count()'
r=requests.post(env["INFLUX_URL"]+"/api/v2/query?org=grp3", headers=H, data=q2, timeout=15)
print("== rates samples sensor01 ==")
print("\n".join(l for l in r.text.splitlines() if l and not l.startswith("#"))[:400])
