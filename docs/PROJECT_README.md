# ZeroTrustGuard — Rogue Device Detection Using a Zero-Trust Security Approach for IoT Networks

**Course:** IIB20804 IoT Application Security — Semester 7, 2026/2027 (OCT)  
**Institution:** UniKL MIIT  


## 1. What is ZeroTrustGuard?

ZeroTrustGuard is a working prototype of an **IoT security monitoring and enforcement system** built around the **Zero-Trust** model: *never trust, always verify*. Instead of assuming that devices inside the network are safe, every device must prove its identity with a cryptographic certificate, is limited to the minimum topics/resources it needs, and all activity is continuously monitored and alerted.

The prototype detects **rogue or misbehaving devices** through three complementary layers:

1. **Identity enforcement** — mutual TLS (mTLS) with a per-device X.509 certificate, certificate revocation (CRL), and ACLs at the MQTT broker.
2. **Application-layer authorisation** — oneM2M access control policies (ACP) and TLS client-certificate **origin binding** at the reverse proxy in front of the Mobius CSE.
3. **Continuous monitoring** — gateway security logs and telemetry are processed by Node-RED rules and stored in InfluxDB, visualised in Grafana and in a custom web dashboard; a physical tamper button triggers an immediate alert.

The physical sensor node is an **ESP32 DevKit** with a DHT11 (temperature/humidity), HC-SR04 ultrasonic distance sensor, IR obstacle sensor, status LEDs, buzzer and a tamper push button. It publishes telemetry over **MQTT/TLS 8883** using its own certificate (`sensor01`).

---

## 2. Architecture

```
┌─────────────────────────── IoT Network (phone hotspot, 2.4 GHz) ───────────────────────────┐
│                                                                                             │
│   ESP32 sensor01  (Wi-Fi, DHCP 10.231.228.x)                                                │
│     DHT11 (GPIO14) · HC-SR04 (TRIG 5, ECHO 17) · IR (GPIO4)                                 │
│     LEDs 18/19/23 · Buzzer 21 · Tamper button 13                                            │
│        │                                                                                    │
│        │ MQTT/TLS 8883, client cert sensor01 (CN=sensor01)                                  │
│        ▼                                                                                    │
│   Laptop Wi-Fi IP 10.231.228.246 :8883  (VMware NAT port-forward)                           │
└───────────────────────────────┬─────────────────────────────────────────────────────────────┘
                                │
┌───────────────────────────────▼─────────────────────────┐   ┌───────────────────────────────────────────┐
│  UBUNTU VM — IoT GATEWAY  (192.168.50.10, VMnet1)       │   │  WINDOWS LAPTOP — SERVER + MONITORING     │
│                                                         │   │                                           │
│  Mosquitto 2.0.22 :8883 (mTLS + ACL + CRL)              │   │  nginx 1.28.1 :8443 (mTLS, cert whitelist,│
│  Mosquitto :8884 (PSK)                                  │   │      origin binding, CRL)                 │
│    │                                                    │   │        │                                  │
│  bridge.service (user bridge, origin Cbridge)           │   │        ▼                                  │
│    └── HTTPS mTLS 8443 ─────────────────────────────────┼───┼─► Mobius 3.0.1 (oneM2M CSE) 127.0.0.1:7579│
│                                                         │   │        │                                  │
│  logshipper.service ── secmon/<host>/events (MQTT) ─────┼───┼─► MySQL 8.4.13 (mobiusdb) 127.0.0.1:3306 │
│                                                         │   │        │                                  │
│  SSH key-only · ufw · fail2ban · Lynis                  │   │        ▼                                  │
│  systemd hardening (NoNewPrivileges, ProtectSystem)     │   │  Node-RED 5.0.10 :1880                    │
└─────────────────────────────────────────────────────────┘   │        │                                  │
                                                              │        ▼                                  │
                                                              │  InfluxDB 2.7.11 :8086 (bucket security)  │
                                                              │        │                                  │
                                                              │        ▼                                  │
                                                              │  Grafana 11.2.0 :3000 (RBAC)              │
                                                              │  Custom dashboard :8090                   │
                                                              │  MySQL Workbench (client)                 │
                                                              └───────────────────────────────────────────┘
```

### Network layout
| Segment | Interface / address | Purpose |
|---|---|---|
| IoT network | Phone hotspot (SSID `<YOUR_WIFI_SSID>`, 2.4 GHz) | ESP32 + laptop Wi-Fi (`10.231.228.246`) |
| VMware NAT | VM `ens37` `192.168.24.131`, host `192.168.24.1` | VM internet access + host port-forward `8883 → VM:8883` |
| Host-only (VMnet1) | Host `192.168.50.1`, VM `ens33` `192.168.50.10` | Gateway ↔ server internal traffic (nginx `:8443`, etc.) |
| Localhost-only services | Mobius `127.0.0.1:7579`, MySQL `127.0.0.1:3306`, Influx `127.0.0.1:8086`, Grafana `127.0.0.1:3000`, Node-RED `127.0.0.1:1880` | Not directly reachable from the network |

Hostnames (hosts files): `gw.grp3.lab → 192.168.50.10` (broker), `mobius.grp3.lab → 192.168.50.1` (nginx).

---

## 3. Components and technologies

### Hardware (physical IoT node)
| Component | Detail | ESP32 GPIO |
|---|---|---|
| Board | ESP32 DevKit (CP210x USB-UART, COM4) | — |
| Temperature / humidity | DHT11 | 14 |
| Ultrasonic distance | HC-SR04 (TRIG / ECHO) | 5 / 17 |
| IR obstacle sensor | digital (LOW = obstacle) | 4 |
| Status LEDs | green = secure, yellow = warning, red = rogue | 18 / 23 / 19 |
| Active buzzer | rogue alert | 21 |
| Tamper / rogue emulation button | toggle manual rogue state | 13 |

### Software stack
| Layer | Product / library | Notes |
|---|---|---|
| Firmware | ESP32 Arduino core 3.3.12, PubSubClient 2.8, DHT sensor library 1.4.7 | sketch `iot-project.ino` + `secrets.h` + `certs.h` |
| Gateway OS | Ubuntu (VMware Workstation VM "Ubuntu 64-bit 2") | hostname `nikaiman-VMware-Virtual-Platform` |
| MQTT broker | Mosquitto 2.0.22 (Ubuntu) + Mosquitto 2.1.2 (Windows internal) | TLS 8883 mTLS; 8884 PSK |
| Bridge | Python 3 (paho-mqtt, requests), systemd `bridge.service` | MQTT → oneM2M CIN POST |
| Log shipper | Python 3, systemd `logshipper.service` | gateway logs → MQTT `secmon/<host>/events` |
| Reverse proxy | nginx 1.28.1 (Windows) | TLS 8443, client cert whitelist, origin binding, CRL |
| oneM2M CSE | Mobius 3.0.1 (Node.js 24.24.0) | CSE base `Mobius`, CSE-ID `/Mobius2`, port 7579 (loopback) |
| Database | MySQL 8.4.13 | schema `mobiusdb` (+ reporting views) |
| Flow engine | Node-RED 5.0.10 | `node-red-contrib-influxdb`, `node-red-node-tail` |
| Time-series DB | InfluxDB 2.7.11 | org `grp3`, bucket `security` (30-day retention) |
| Visualisation | Grafana 11.2.0 | dashboard `grp3-security` "grp3 IoT Security Centre" (9 panels) |
| Custom dashboard | Node.js + Express + mysql2, vanilla HTML/CSS/JS | http://127.0.0.1:8090 |
| DB client | MySQL Workbench 26.10.1 | connection to local `mobiusdb` |
| PKI | OpenSSL (EC P-256) | CA `grp3-IoT-CA` |

### PKI — certificates
| Certificate | CN / identity | Use | Status |
|---|---|---|---|
| `ca.crt` | grp3-IoT-CA | Root CA (EC P-256, valid to Dec 2027) | trust anchor |
| `server.crt` | gw.grp3.lab | Mosquitto server cert, SAN with DNS + laptop/VM/hotspot IPs | active |
| `sensor01` | sensor01 | ESP32 client identity (mTLS, ACL username) | active |
| `sensor02` | sensor02 | Lab revocation drill | **REVOKED** (in CRL) |
| `sensor02b` | sensor02b | Replacement device after revocation | active |
| `bridge` | bridge | `bridge.service` MQTT identity + nginx client cert | active |
| `dashboard` | dashboard | Node-RED MQTT subscriber + nginx client cert | active |
| `admin` | admin | Administrative oneM2M operations (origin `C*`) | active |
| `logshipper` | logshipper | Gateway log publisher (`secmon/#`) | active |
| `mobius.crt` | mobius.grp3.lab | nginx server certificate for `:8443` | active |

The CA private key stays offline on the laptop; CRL is distributed to Mosquitto and nginx.

---

## 4. End-to-end data flow

1. **Sensing (ESP32).** Every second the firmware reads DHT11 (2 s interval), HC-SR04 distance and IR state, checks the tamper button, drives the local LEDs/buzzer and builds a JSON payload:
   ```json
   {"device":"sensor01","temp_c":33.4,"humidity":55.2,"distance_cm":23.1,
    "ir":0,"tamper":false,"state":"secure","ts":1797434838}
   ```
   `state` = `secure` / `warning` (IR blocked or distance < 6 cm) / `rogue` (manual button or IR blocked AND distance < 3 cm).
2. **Device identity + transport (ESP32 → Mosquitto).** The ESP32 connects with `WiFiClientSecure` using the embedded CA, `sensor01` certificate and private key. Mosquitto (`lab3-secure.conf`): TLS 1.2+, `require_certificate true`, `use_identity_as_username true`, `allow_anonymous false`, `acl_file`, `crlfile`. Port 1883 is closed; only 8883 (mTLS) and 8884 (PSK test) are open.
3. **Authorisation at the broker (ACL).** ACL patterns allow a device to write only `campus/<CN>/telemetry` and read only `campus/<CN>/cmd`. `bridge` may read `campus/+/telemetry`; `dashboard` reads `campus/+/telemetry` and `secmon/#`; `logshipper` writes `secmon/#`.
4. **MQTT → oneM2M (bridge service).** `bridge.py` subscribes to `campus/+/telemetry`, validates JSON, and POSTs an oneM2M contentInstance (`ty=4`) to `https://mobius.grp3.lab:8443/Mobius/<device>/telemetry` with `X-M2M-Origin: Cbridge` over mTLS using `bridge.crt`.
5. **Proxy enforcement (nginx :8443).** nginx terminates TLS, requires a client certificate (`ssl_verify_client on`), checks the CRL, whitelists CN `bridge|dashboard|admin`, and enforces **origin binding**: `bridge` may only send `Cbridge`, `dashboard` only `Cdashboard`, `admin` may send any `C*`. Every request is written to `onem2m.json`.
6. **oneM2M CSE + ACP (Mobius).** Mobius is bound to `127.0.0.1:7579`. The `sensor01/telemetry` container has `acp-telemetry` attached: `Cbridge` has `acop 1` (CREATE), `Cdashboard` has `acop 34` (RETRIEVE + DISCOVERY), `CAdmin` has `acop 63`. Anything else receives HTTP 403 / RSC 4103. Mobius stores the CIN in MySQL (`cin` table). Subscriptions (`sub-readings`, `sub-acp`) notify `http://127.0.0.1:1880/onem2m/notify`.
7. **Monitoring pipeline (Node-RED → InfluxDB → Grafana/dashboard).**
   - Flow 4 reads `campus/+/telemetry`: counts rate per device (per minute), computes a Welford z-score for rate anomalies, checks temperature plausibility, detects `tamper=true` (`physical-tamper`, 60 s debounce), and writes `telemetry`/`rates`/`alerts` to InfluxDB.
   - Flow 1 reads `secmon/+/events` (gateway logs from `logshipper`), Flow 2 tails the nginx JSON log, Flow 3 receives Mobius ACP notifications (`acp-changed`). Events become `secvevents`; failure bursts become `auth-bruteforce` alerts.
   - Grafana reads InfluxDB and renders the security dashboard; the custom dashboard aggregates MySQL + InfluxDB + nginx log + TCP service probes.
8. **Audit & revocation.** Login/SSH/UFW/fail2ban/Mosquitto denials are forwarded off-host by `logshipper`. Revoking a certificate in the CRL blocks it at both Mosquitto and nginx; the rogue AE/container can then be removed from Mobius.

---

## 5. Zero-Trust controls implemented

| Zero-Trust principle | Implementation in ZeroTrustGuard | How it is demonstrated |
|---|---|---|
| **Verify explicitly — every device has identity** | Unique X.509 certificate per device (CN = device id), mTLS required at 8883, `use_identity_as_username` | MQTT without cert → `protocol error`; wrong server identity → SAN mismatch failure |
| **Verify explicitly — server identity** | Server certificate SAN includes broker/gateway IPs; ESP32 verifies CA + hostname | `mosquitto_pub` to 127.0.0.1 fails SAN check |
| **Revocable trust** | CRL enforced by Mosquitto (`crlfile`) and nginx (`ssl_crl`); sensor02 revoked, sensor02b issued | `mosquitto_pub` with sensor02 cert → connection lost; nginx returns 400/403 |
| **Least privilege — transport** | Mosquitto ACL: `pattern write campus/%u/telemetry`, read `campus/%u/cmd`; 1883 closed | sensor01 publishing to `campus/sensor02/telemetry` → `Denied PUBLISH`, event `mqtt_acl_deny` |
| **Least privilege — application (oneM2M)** | ACP `acp-telemetry` (Cbridge CREATE only; Cdashboard R+DISC; CAdmin full) | Cdashboard POST → 403 / RSC 4103; Cdashboard GET latest → 200 / 2000 |
| **Least privilege — proxy** | nginx client-cert CN whitelist + origin binding per CN; TLS 1.2/1.3 | dashboard cert + origin `Cbridge` → 403 (no RSC) |
| **Micro-segmentation / reduce attack surface** | Mobius/MySQL/Influx/Grafana/Node-RED bind loopback; VM host-only network; ufw default deny; unused services disabled; SSH key-only + fail2ban | Direct Mobius :7579 unreachable; VM 1883 closed; SSH password login → `Permission denied (publickey)` |
| **Assume breach — monitoring & detection** | `logshipper` forwards gateway logs off-host; Node-RED rules: `auth-bruteforce`, `implausible-value`, `rate-anomaly` (Welford z-score), `acp-changed`, `physical-tamper`; InfluxDB + Grafana + custom dashboard | Tamper button → alert in <1 s; Lab 7 attacks A1–A7 detected in 0.1–3.0 s (< 60 s target) |
| **Accountability / RBAC** | Named accounts; Grafana RBAC: `secadmin` Admin, `operator`/`auditor` Viewer; `acp_audit` trail | Viewer edit attempt → 403 Forbidden |
| **Fail-safe physical behaviour** | Tamper button / critical IR+distance → red LED + buzzer; telemetry marks `state=rogue` and alert raised | Press button → red LED, buzzer, dashboard `TAMPER / ROGUE STATE` |

Events collected: `mqtt_tls_fail`, `mqtt_acl_deny`, `mqtt_connect`, `ssh_fail`, `ssh_invalid_user`, `ssh_login`, `fw_block`, `f2b_ban`, `tls_no_client_cert`, `cse_origin_mismatch`, `cse_denied`, `cse_delete`, `cse_acp_change`.

---

## 6. Data storage and logging

| Data | Location | Viewer |
|---|---|---|
| oneM2M resources (`ae`, `cnt`, `acp`, `sub`), content instances (`cin`), `acp_audit` | MySQL `mobiusdb` at `127.0.0.1:3306` | MySQL Workbench, custom dashboard |
| Columnised sensor readings | MySQL views `v_sensor_telemetry`, `v_sensor_latest` | MySQL Workbench |
| Security events (`secvevents`), alerts, rates, telemetry time-series | InfluxDB `security` bucket (30-day retention) | Grafana, custom dashboard |
| Raw broker log | Ubuntu VM `/var/log/mosquitto/mosquitto.log` | SSH |
| SSH/UFW/fail2ban journal | Ubuntu VM systemd journal | SSH / forwarded via logshipper |
| oneM2M API access log (JSON) | `C:\IoT\nginx\logs\onem2m.json` | Dashboard tail, file |
| Service logs | `C:\IoT\monitoring\*.log` | Text files |

MySQL Workbench is only a **client**; it does not store any logs. The database itself is MySQL on the laptop.

---

## 7. Lab-to-project mapping

| Lab | Topic | Artefact in ZeroTrustGuard |
|---|---|---|
| Lab 3 | MQTT TLS/mTLS, PKI, ACL, PSK, signed updates with anti-rollback | Mosquitto 8883 mTLS + ACL + CRL; PKI; `updater.py` verification demo (valid v3 accepted, tampered rejected, rollback rejected) |
| Lab 4 | Host hardening, SSH key-only, ufw, fail2ban, Lynis, systemd sandboxing, SBOM | Ubuntu gateway hardening (Lynis 58→69), `bridge.service`/`logshipper.service` hardening |
| Lab 5 / 5A | oneM2M security on Mobius: AE/container/ACP/subscription, ACP enforcement, nginx mTLS + origin binding | `acp-telemetry`, `acp-sensor01`, `acp-admin`, nginx `:8443` config and logs |
| Lab 6 | Threat modelling (DFD, STRIDE, MTSFB risk register, attack tree) | 16 threats TH-01…TH-16, attack tree for TH-04, validation tests, secure-by-default review |
| Lab 7 | Monitoring: log shipping, Node-RED processing, InfluxDB, Grafana, alerts, RBAC, incident playbook | `logshipper.service`, Node-RED flows, Grafana dashboard, 5 alert rules, playbook, attack/response rehearsal (A1–A7 TTD 0.1–3.0 s) |

---

## 8. Evidence and current status (17 Dec 2026)

- Physical ESP32 streaming live: `sensor01` on phone hotspot → MQTT mTLS → bridge → Mobius → MySQL → InfluxDB → Grafana/dashboard.
- Health check (`C:\Users\nikni\lab_esp32\check-system.ps1`): 15 OK, 0 FAIL (`SYSTEM READY FOR DEMO`).
- MySQL: 5,000+ telemetry rows, 6 AE, 8 containers, 3 ACP, 4 subscriptions, 30 ACP-audit rows.
- Revocation drill: sensor02 rejected (MQTT exit 7 / connection lost; nginx 400), sensor01 unaffected, `sensor02b` replacement active.
- Attack detection timings (Lab 7 Part E): A1 0.3 s, A2 0.2 s, A3 3.0 s, A4 0.9 s, A5 0.1 s, A6 0.1 s, A7 0.8 s (all < 60 s).

---

## 9. Limitations and future work

- ESP32 signed-update verification is proven in software (`updater.py`) but not yet integrated into the ESP32 firmware (Lab 6 task T-01).
- Log hash-chaining / tamper-evident audit log (Lab 6 TH-10) is not implemented; logs are forwarded off-host and protected by access control.
- MFA for Grafana/oneM2M administration is not implemented (Lab 6 TH-16).
- No rate limiting/HA against DoS (TH-14 retained, mitigated by detection and ufw/Mosquitto limits).
- Legacy `bulb1`/`bulb2` AEs remain in Mobius for cleanup.
- The Windows host runs an internal Mosquitto 1883 for Mobius notifications; binding it to loopback is recommended hardening (T-03).
- The phone-hotspot IP of the laptop may change when the hotspot restarts; the server certificate SAN, `secrets.h` `MQTT_HOST`, firewall subnet and firmware must then be updated (procedure in the private runbook).

---

## 10. Project files (key locations)

| Path | Content |
|---|---|
| `C:\Users\nikni\Documents\Project Arduino\iot-project\` | ESP32 firmware: `iot-project.ino`, `secrets.h`, `certs.h` |
| `C:\IoT\Mobius\` | Mobius 3.0.1, `conf.json`, MySQL helper scripts |
| `C:\IoT\nginx\` | nginx config, PKI, `logs\onem2m.json` |
| `C:\IoT\monitoring\` | InfluxDB/Grafana/Node-RED runtime, `.env`, `build_flows.py` |
| `C:\IoT\monitoring\dashboard\` | Custom web dashboard (`server.js`, `public\`) |
| `C:\Users\nikni\pki\` | CA, certificates, CRL, `certificate_inventory.md` |
| `C:\Users\nikni\lab_esp32\` | Integration scripts, `start-all.ps1`, `check-system.ps1`, demo tests, runbook |
| `C:\Users\nikni\lab6\`, `lab7\`, `lab5\`, `lab4\` | Lab artefacts (threat model, reports, attack results, playbooks) |

> Demo instructions: see **`DEMO_GUIDE.md`** (English) and the internal operations checklist `DEMO_RUNBOOK.md`.
