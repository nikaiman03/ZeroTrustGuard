# ZeroTrustGuard — Live Demo Guide (English)

**Duration:** 15–20 minutes · **Audience:** lecturers / evaluators  
**Goal:** show that ZeroTrustGuard enforces Zero-Trust at the device, broker, API (oneM2M) and monitoring layers — not just on paper.

> Credentials for the testbed accounts are kept in the private operations file `DEMO_RUNBOOK.md` (not duplicated here).
> Replace the laptop IP `10.231.228.246` if `check-system.ps1` reports a different IP.

---

## 1. Before you start (checklist)

| Item | Requirement |
|---|---|
| Phone hotspot | ON · SSID `<YOUR_WIFI_SSID>` · 2.4 GHz band · laptop connected to it |
| Laptop IP | `10.231.228.246` on Wi-Fi (`ipconfig`). If different, follow Section 6 of `DEMO_RUNBOOK.md` |
| ESP32 | Connected via USB **data** cable on `COM4`, powered, green LED on, physical sensor board visible |
| Avast Firewall | **OFF** (Avast → Settings → Protection → Firewall) — otherwise inbound from ESP32 to laptop is blocked |
| Services | Run Desktop shortcut **`Start ZeroTrustGuard Demo`** (or `start-all.ps1`) and wait for `RESULT: OK=15  WARN=0  FAIL=0` / `SYSTEM READY FOR DEMO` |
| Windows open | Browser tabs: `http://127.0.0.1:8090` (dashboard), `http://127.0.0.1:3000` (Grafana), MySQL Workbench connection **`ZeroTrustGuard Mobius`** |

Health check (optional manual run):
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\nikni\lab_esp32\check-system.ps1
```
Expected tail: `RESULT: OK=15  WARN=0  FAIL=0` / `SYSTEM READY FOR DEMO`.

---

## 2. Demo flow at a glance

| # | Step | Zero-Trust principle shown | Time |
|---|---|---|---|
| 1 | Architecture & physical ESP32 | Never trust, verify every device | 2 min |
| 2 | Live telemetry: dashboard + MySQL Workbench + Grafana | Continuous verification & visibility | 3 min |
| 3 | MQTT identity: no cert, server SAN, revoked cert | Strong device & server authentication, revocable trust | 3 min |
| 4 | MQTT ACL: cross-device publish denied | Least privilege | 2 min |
| 5 | oneM2M: nginx origin binding + ACP + loopback-only CSE | Defence in depth, least privilege | 3 min |
| 6 | Live physical tamper → alert | Assume breach, detect & respond | 2 min |
| 7 | Gateway hardening: SSH key-only, closed port 1883 | Reduce attack surface | 1 min |
| 8 | RBAC + audit | Accountability | 1 min |
| 9 | Summary | Zero-Trust mapping | 1 min |

---

## 3. Step-by-step script

### Step 1 — Architecture and physical device (2 min)

1. Point to the ESP32 board and name the sensors and pins:
   - DHT11 temperature/humidity → GPIO14
   - HC-SR04 ultrasonic (TRIG 5, ECHO 17)
   - IR obstacle sensor → GPIO4
   - LEDs: green 18, red 19, yellow 23; buzzer 21; tamper button 13.
2. Explain the architecture in one sentence:  
   *"The ESP32 is only a sensor and tamper alarm. Enforcement happens at the Mosquitto broker on the Ubuntu gateway (mTLS + ACL + CRL), at nginx (mTLS + origin binding) and in Mobius (oneM2M ACP). Windows hosts the Mobius CSE, MySQL, Node-RED, InfluxDB, Grafana and the dashboard."*
3. Show the physical data path: ESP32 → phone hotspot → laptop port 8883 (VMware NAT forward) → Ubuntu VM Mosquitto → bridge service → nginx 8443 → Mobius → MySQL → InfluxDB/Grafana.

### Step 2 — Live telemetry and storage (3 min)

1. **Custom dashboard** `http://127.0.0.1:8090`
   - Green banner `SYSTEM SECURE`, `Last telemetry 0 s ago`.
   - KPI cards: state SECURE, temperature ~33 °C, humidity ~55 %, distance, IR CLEAR.
   - Live charts for temperature, humidity, distance (refresh every 3 s).
   - **Services Status**: 7 services UP (MySQL, Mobius, nginx, Node-RED, InfluxDB, Grafana, VMware NAT MQTT 8883).
   - **oneM2M / MySQL Resources**: AE, containers, ACP, subscriptions, CIN count, telemetry rows.
   - **oneM2M API Access Log**: entries like `cn=bridge, origin=Cbridge, POST /Mobius/sensor01/telemetry, 201/2001`.
2. **MySQL Workbench** — run:
   ```sql
   USE mobiusdb;
   SELECT * FROM v_sensor_latest;
   SELECT device, temp_c, humidity, distance_cm, ir, state, tamper,
          reading_time, seq, creator
   FROM v_sensor_telemetry
   WHERE device = 'sensor01'
   ORDER BY ts_epoch DESC
   LIMIT 15;
   ```
   Explain: the JSON stored in Mobius `cin` is exposed as columns by `v_sensor_telemetry`; `creator=Cbridge` proves the message came through the bridge. Mention `sensor02b` is legacy simulator data.
3. **Grafana** `http://127.0.0.1:3000` — login as `secadmin` (Admin; password in private runbook) → dashboard **"grp3 IoT Security Centre"** (`grp3-security`): telemetry, rates, alerts, security events panels.

### Step 3 — Verify device and server identity (3 min)

**3.1 No client certificate → rejected**
```powershell
& "C:\Program Files\mosquitto\mosquitto_pub.exe" -h 10.231.228.246 -p 8883 `
  -t campus/sensor01/telemetry -m "test"
```
Expected: `Error: protocol error` (exit 14). In dashboard **Gateway Events** a `mqtt_tls_fail` event appears (forwarded by `logshipper`).  
Talking point: no certificate = no session; anonymous access is disabled.

**3.2 Server identity / SAN check → rejected**
```powershell
& "C:\Program Files\mosquitto\mosquitto_pub.exe" -h 127.0.0.1 -p 8883 `
  --cafile C:\Users\nikni\pki\ca.crt --cert C:\Users\nikni\pki\sensor01.crt --key C:\Users\nikni\pki\sensor01.key `
  -t campus/sensor01/telemetry -m "test"
```
Expected: `Error: protocol error` (exit 14) because `127.0.0.1` is not in the broker certificate SAN. The ESP32 connects to `10.231.228.246`, which is in the SAN.

**3.3 Revoked certificate (CRL) → rejected**
```powershell
& "C:\Program Files\mosquitto\mosquitto_pub.exe" -h 10.231.228.246 -p 8883 `
  --cafile C:\Users\nikni\pki\ca.crt --cert C:\Users\nikni\pki\sensor02.crt --key C:\Users\nikni\pki\sensor02.key `
  -t campus/sensor02/telemetry -m "test"
```
Expected: `Error: The connection was lost` (exit 7) — `sensor02` is in the CRL; broker and nginx reject it. Replacement `sensor02b` is active.

### Step 4 — Least privilege at the broker (ACL) (2 min)

With the valid `sensor01` certificate, try to publish to another device's topic:
```powershell
& "C:\Program Files\mosquitto\mosquitto_pub.exe" -h 10.231.228.246 -p 8883 `
  --cafile C:\Users\nikni\pki\ca.crt --cert C:\Users\nikni\pki\sensor01.crt --key C:\Users\nikni\pki\sensor01.key `
  -t campus/sensor02/telemetry -m "test" -q 1
```
Expected: the broker log records `Denied PUBLISH ... campus/sensor02/telemetry`; dashboard **Gateway Events** shows `mqtt_acl_deny`; nothing is stored in Mobius for sensor02.  
Note: `mosquitto_pub` may return exit code 0 because the QoS-1 PUBACK is sent before the ACL denial is logged — show the event in the dashboard as proof.

Optional broker log check:
```powershell
& "C:\Windows\System32\OpenSSH\ssh.exe" nikaiman@192.168.50.10 "tail -n 30 /var/log/mosquitto/mosquitto.log | grep -i 'Denied PUBLISH'"
```

Show only 8883/8884 are open on the gateway:
```powershell
Test-NetConnection 192.168.50.10 -Port 1883 -InformationLevel Quiet   # False (closed)
Test-NetConnection 192.168.50.10 -Port 8883 -InformationLevel Quiet   # True  (mTLS)
```

### Step 5 — oneM2M: nginx origin binding, ACP, loopback-only CSE (3 min)

Run the prepared script:
```powershell
python C:\Users\nikni\lab_esp32\demo_tests\onem2m_checks.py
```
Expected results (tested):

| # | Test | Expected result | What it proves |
|---|---|---|---|
| 1 | GET `/Mobius` without client cert | `HTTP 400 No required SSL certificate was sent` | nginx requires mTLS |
| 2 | `dashboard` cert + `X-M2M-Origin: Cbridge` | `HTTP 403` (no X-M2M-RSC) | origin binding: cert CN must match origin |
| 3 | `dashboard` cert + origin `Cdashboard` POST `sensor01/telemetry` | `HTTP 403` / `X-M2M-RSC=4103` ACCESS DENIED | oneM2M ACP: Cdashboard has R+DISC only, no CREATE |
| 4 | `dashboard` cert + origin `Cdashboard` GET latest CIN | `HTTP 200` / `RSC 2000` | least privilege allows read/discovery |
| 5 | Direct TCP to Mobius `:7579` via laptop IP | timeout / failed (`connect_ex=10035`) | Mobius bound to loopback; only path is nginx `:8443` |

Talking point: three independent checks must all pass before a resource is created — nginx certificate whitelist, origin binding, and Mobius ACP.

### Step 6 — Live physical tamper → detection & response (2 min)

1. Press the **GPIO13 button** on the ESP32.
2. Observe: red LED + buzzer on the device.
3. Dashboard `:8090`: banner turns red **`TAMPER / ROGUE STATE`**, state `ROGUE`, IR OBSTACLE, alert **`physical-tamper`** appears (via InfluxDB).
4. MySQL Workbench: re-run the `v_sensor_telemetry` query → newest row shows `state=rogue`, `tamper=true`, `ir=1`.
5. Press the button again → back to `secure`, green LED.
6. Mention the other automated rules already proven in Lab 7: `implausible-value` (temperature out of range), `rate-anomaly` (Welford z-score; detected an ESP32 burst in 3.0 s), `auth-bruteforce` (repeated TLS/SSH failures), `acp-changed` (Mobius subscription notification). All attack tests A1–A7 had time-to-detect 0.1–3.0 s, within the < 60 s requirement.

### Step 7 — Gateway hardening (1 min)

Password login to the Ubuntu gateway must fail:
```powershell
& "C:\Windows\System32\OpenSSH\ssh.exe" -o BatchMode=yes -o PubkeyAuthentication=no nikaiman@192.168.50.10 "echo test"
```
Expected: `Permission denied (publickey).`  
Mention: key-only SSH, `AllowGroups sudo`, `MaxAuthTries 3`, fail2ban (5 failures / 10 min → 30 min ban), ufw default deny (only 22/8883/8884), unused services disabled, Lynis score improved 58 → 69, systemd hardening on `bridge`/`logshipper`.

### Step 8 — Accountability / RBAC (1 min)

1. In Grafana, login as `secadmin` → can edit dashboards.
2. Logout, login as `operator` (Viewer; password in private runbook) → open dashboard → attempt to edit/save → **403 Forbidden**.
3. Mention `auditor` (Viewer) and the `acp_audit` table in MySQL as an audit trail.

### Step 9 — Closing summary (1 min)

Use this mapping to close the demo:

| Zero-Trust principle | What the audience saw |
|---|---|
| Verify explicitly | No certificate → rejected; server SAN checked; mTLS required |
| Revocable trust | Revoked `sensor02` rejected by CRL |
| Least privilege | ACL blocks cross-device publish; ACP blocks Cdashboard CREATE; nginx origin binding blocks wrong origin |
| Assume breach / monitor | Physical tamper detected end-to-end in under a second; alerts in InfluxDB/Grafana; logs forwarded off-host |
| Reduce attack surface | 1883 closed; 7579 loopback-only; SSH key-only; ufw; loopback services |
| Accountability | Named accounts, Grafana RBAC (Viewer 403), `acp_audit` |
| Fail-safe | Tamper button drives red LED + buzzer and marks telemetry rogue |

Then state future work honestly: ESP32 signed-update integration, log hash-chaining, MFA, rate limiting/HA, cleanup of legacy bulb AEs.

---

## 4. MySQL Workbench quick queries for the demo

```sql
USE mobiusdb;
SHOW FULL TABLES;

-- Latest values per device
SELECT * FROM v_sensor_latest;

-- Last 20 physical sensor readings
SELECT device, temp_c, humidity, distance_cm, ir, state, tamper,
       reading_time, seq, creator
FROM v_sensor_telemetry
WHERE device = 'sensor01'
ORDER BY ts_epoch DESC
LIMIT 20;

-- Rogue / tamper rows only
SELECT device, temp_c, distance_cm, ir, state, tamper, reading_time
FROM v_sensor_telemetry
WHERE tamper = 'true'
ORDER BY ts_epoch DESC
LIMIT 20;

-- oneM2M resources
SELECT ri AS ae_path, aei, api FROM ae;
SELECT ri AS container_path, cr AS creator FROM cnt;
SELECT ri AS acp_path, LEFT(pv, 160) AS privileges FROM acp;
SELECT ri AS subscription_path, pi, nu, cr FROM sub;
SELECT COUNT(*) AS total_cin FROM cin;

-- Raw JSON in a CIN (latest 5)
SELECT ri, con FROM cin
WHERE pi = '/Mobius/sensor01/telemetry'
ORDER BY ri DESC LIMIT 5;

-- ACP audit trail
SELECT id, ts, op, ri, ty, origin, cr
FROM acp_audit ORDER BY id DESC LIMIT 20;
```

---

## 5. Where the logs live (if asked)

| Question | Answer |
|---|---|
| "Is everything in Workbench?" | No — Workbench is only a MySQL client. |
| oneM2M resources, telemetry CIN, ACP audit | MySQL `mobiusdb` (laptop, `127.0.0.1:3306`) → Workbench / dashboard |
| Security events, alerts, rates, time-series | InfluxDB bucket `security` (laptop, `127.0.0.1:8086`) → Grafana / dashboard |
| Raw broker log, SSH/UFW/fail2ban journal | Ubuntu VM (`/var/log/mosquitto/mosquitto.log`, `journalctl`), forwarded by `logshipper` to MQTT `secmon/<host>/events` → Node-RED → InfluxDB |
| oneM2M API access log | `C:\IoT\nginx\logs\onem2m.json` (JSON lines) |
| Service logs | `C:\IoT\monitoring\*.log` |

---

## 6. Likely Q&A

**Q: Why is enforcement not done on the ESP32?**  
ESP32s are resource-constrained and can be physically tampered with; a Zero-Trust design treats the device as untrusted and enforces policy at the gateway broker and the CSE/proxy.

**Q: Why two layers (Mosquitto ACL + oneM2M ACP + nginx)?**  
Defence in depth: compromise of one layer does not remove the others. nginx also binds the TLS client identity to the oneM2M origin header, closing the "self-asserted origin" gap.

**Q: What happens if someone steals `sensor01`'s certificate?**  
The certificate inventory allows revocation via CRL (demonstrated with sensor02). Detection rules (`mqtt_acl_deny`, rate anomaly, tamper) give additional signals. Future work includes flash encryption/secure boot.

**Q: How fast are alerts?**  
Measured 0.1–3.0 s across attacks A1–A7 (requirement: < 60 s).

**Q: Why is there an Ubuntu VM?**  
It is the gateway zone: Mosquitto broker, bridge service, logshipper and host hardening. The Windows side is the server/monitoring zone.

**Q: Why did the IP matter?**  
The ESP32 verifies the server certificate SAN against the laptop IP, and the Windows firewall port-forward/queue depends on the hotspot subnet. A helper script (`check-system.ps1`) verifies SSID, IP, SAN, firewall and telemetry freshness.

---

## 7. After the demo

- Re-enable **Avast Firewall** (or add a permanent allow rule for `vmnat.exe` / TCP 8883 inbound).
- Leave services running or stop the custom dashboard with `C:\IoT\monitoring\dashboard\stop-dashboard.cmd`.
- Do not restart the phone hotspot during the demo — its DHCP range/IP may change.
