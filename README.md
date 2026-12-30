# ZeroTrustGuard — Rogue Device Detection Using a Zero-Trust Security Approach for IoT Networks

![Course](https://img.shields.io/badge/Course-IIB20804%20IoT%20Application%20Security-blue)
![Institution](https://img.shields.io/badge/Institution-UniKL%20MIIT-darkblue)
![Semester](https://img.shields.io/badge/Semester-October%202026-orange)
![Status](https://img.shields.io/badge/Status-Working%20prototype-brightgreen)

**Group 3** · IIB20804 IoT Application Security · Semester October 2026 · UniKL MIIT

| Member | Student ID | Role |
|---|---|---|
| Nik Muhammad Aiman Hakimi bin Marzuki | 52215124056 | Group Lead — PKI, integration, documentation |
| Muhammad Danish Mikhail Bin Mohamed Akmal | 52215225192 | Device — ESP32 firmware & sensors |
| Muhammad Haziq Afifi Bin Muhamad Zahiri | 52215124638 | Broker & network security |
| Muhammad Hadi Hanafi Bin Muhammad Hassan | 52215124080 | oneM2M platform & monitoring |

> **Academic prototype.** Built for the IIB20804 Mini Project. Do not deploy it as-is on a production or campus-wide network. All credentials and private keys have been removed from this repository — see [Secrets and sanitisation](#secrets-and-sanitisation).

---

## Table of Contents

1. [What is ZeroTrustGuard?](#1-what-is-zerotrustguard)
2. [Architecture](#2-architecture)
3. [Repository structure](#3-repository-structure)
4. [Hardware and wiring](#4-hardware-and-wiring)
5. [End-to-end data flow](#5-end-to-end-data-flow)
6. [Security controls](#6-security-controls)
7. [Verification and results](#7-verification-and-results)
8. [Getting started](#8-getting-started)
9. [PKI and certificates](#9-pki-and-certificates)
10. [Firmware (ESP32)](#10-firmware-esp32)
11. [Gateway VM (Mosquitto, bridge, logshipper)](#11-gateway-vm-mosquitto-bridge-logshipper)
12. [Server and oneM2M platform](#12-server-and-onem2m-platform)
13. [Monitoring stack](#13-monitoring-stack)
14. [Documentation and report](#14-documentation-and-report)
15. [Known limitations and roadmap](#15-known-limitations-and-roadmap)
16. [Secrets and sanitisation](#16-secrets-and-sanitisation)
17. [References](#17-references)

---

## 1. What is ZeroTrustGuard?

ZeroTrustGuard is a working prototype of an **IoT security monitoring and enforcement system** built on the **Zero-Trust** principle *"never trust, always verify"*. Instead of trusting devices because they are inside the network, every device must:

- prove its identity with its own **X.509 certificate** (mutual TLS),
- be limited to the minimum topics and oneM2M resources it needs (**ACL** and **ACP**),
- be continuously monitored, with alerts raised when it misbehaves.

The system protects an ESP32 sensor node and detects **rogue or misbehaving devices** through three complementary layers:

1. **Identity enforcement** — mTLS on MQTT TCP 8883 with a unique certificate per device, certificate revocation (CRL) and topic ACLs at the Mosquitto broker.
2. **Application-layer authorisation** — oneM2M Access Control Policies (ACP) in Mobius, plus a reverse proxy (nginx) that binds the oneM2M origin to the TLS client-certificate identity.
3. **Continuous monitoring and response** — gateway security logs and telemetry are processed by Node-RED rules, stored in InfluxDB, shown in Grafana and a custom dashboard; detected incidents follow a NIST SP 800-61 incident-response playbook.

### Key features

- Mutual TLS (mTLS) MQTT on **TCP 8883**; plaintext port 1883 closed on the gateway.
- Per-device certificate (CN = device ID) issued by an offline **ECDSA P-256 CA**.
- Mosquitto **ACL** with default deny (`pattern write campus/%u/telemetry`).
- **CRL** enforced at both TLS entry points (Mosquitto and nginx); live revocation drill performed.
- **nginx :8443** reverse proxy in front of Mobius: client-certificate check, CRL, CN whitelist, **origin binding**, JSON access log.
- **oneM2M ACP** (`acp-telemetry`) with per-origin granted operations (Cbridge CREATE, Cdashboard RETRIEVE+DISCOVERY, CAdmin full).
- **Gateway security log shipper** (`logshipper.service`) publishing to `secmon/<host>/events` over mTLS.
- **Node-RED detection rules** including a statistical **Welford z-score** rate anomaly detector.
- **InfluxDB** bucket `security`, **Grafana** dashboard (9 panels, RBAC) and a **custom Node.js dashboard** (live, 1 s refresh).
- **ESP32 physical node**: DHT11, HC-SR04, IR obstacle sensor, 3 status LEDs, active buzzer, tamper button and a **0.96" SSD1306 OLED 2×2 live sensor grid**.
- Non-blocking firmware loop (interrupt-latched button, millis-based buzzer, non-blocking Wi-Fi retry).
- Incident-response playbook and timed **revocation drill** (`sensor02` revoked → replacement `sensor02b`).

---

## 2. Architecture

![Architecture overview](docs/diagrams/D1_overview.png)

```
ESP32 sensor01 (2.4 GHz Wi-Fi)
  DHT11 (GPIO14) · HC-SR04 (TRIG 5, ECHO 17) · IR (GPIO4)
  LEDs 18/19/23 · Buzzer 21 · Button 13 · OLED I2C SDA 26 / SCL 27
        │  MQTT/TLS 8883 (mTLS, client cert sensor01)
        ▼
Laptop Wi-Fi IP :8883  (VMware NAT port-forward)
        │
Ubuntu VM 192.168.50.10 (VMnet1 host-only)
  Mosquitto 2.0.22 :8883 (mTLS + ACL + CRL)  ·  :8884 (PSK test only)
  bridge.service  ── HTTPS 8443 (mTLS, bridge cert, origin Cbridge) ──►
  logshipper.service ── MQTT 8883 (secmon/<host>/events) ──► Node-RED
        │
Windows host 192.168.50.1
  nginx 1.28.1 :8443  (mTLS, CRL, CN whitelist, origin binding, JSON log)
        ├──► Mobius 3.0.1 127.0.0.1:7579  (CSE /Mobius, ACP)  ──► MySQL 8.4 mobiusdb 127.0.0.1:3306
        └──► Node-RED 127.0.0.1:1880 ──► InfluxDB 127.0.0.1:8086 (bucket security, 30 d)
                                              ├──► Grafana 127.0.0.1:3000 (dashboard grp3-security)
                                              └──► Custom dashboard 127.0.0.1:8090
```

### Network zones and ports

| Zone | Network | Components | Ports |
|---|---|---|---|
| Device / IoT Wi-Fi | Phone hotspot 2.4 GHz | ESP32 `sensor01` | outbound to host:8883 |
| Ingress (NAT) | VMware NAT `192.168.24.0/24` | VMware NAT port-forward (TCP 8883 → VM `192.168.24.131:8883`) | 8883 |
| Internal host-only | VMware VMnet1 `192.168.50.0/24` | Ubuntu gateway `192.168.50.10`, Windows host `192.168.50.1` | 8883, 8884, 22, 8443 |
| Server / platform | Loopback on Windows host | Mobius `127.0.0.1:7579`, MySQL `127.0.0.1:3306`, Node-RED `:1880`, InfluxDB `:8086`, Grafana `:3000`, custom dashboard `:8090` | loopback only |
| Public to internal subnet | nginx `0.0.0.0:8443` | mTLS entry to Mobius | 8443 |

### Software versions

| Layer | Software |
|---|---|
| Device | ESP32 DevKit v1, Arduino ESP32 core 3.3.12, PubSubClient 2.8, DHT sensor library 1.4.7, Adafruit GFX 2.0.1, Adafruit SSD1306 2.5.18, Adafruit BusIO 1.17.4 |
| Gateway OS | Ubuntu 64-bit VM ("Ubuntu 64-bit 2"), user `nikaiman` |
| Gateway broker | Mosquitto 2.0.22 (VM), 2.1.2 on Windows host for internal Mobius notifications only |
| Gateway services | `bridge.service`, `logshipper.service` (Python 3) |
| Reverse proxy | nginx 1.28.1 on Windows (`C:\IoT\nginx`) |
| oneM2M platform | Mobius 3.0.1 (CSE base `/Mobius`, SP-ID `//keti.re.kr`), MySQL 8.4.13 (`mobiusdb`) |
| Monitoring | Node-RED 5.0.10, InfluxDB 2.7.11, Grafana 11.2.0 |
| Custom dashboard | Node.js 24 + Express + mysql2 + vanilla HTML/CSS/JS |
| PKI | OpenSSL, CA `grp3-IoT-CA` (ECDSA P-256), CRL validity 30 days |

---

## 3. Repository structure

```
ZeroTrustGuard/
├── README.md                        ← this file
├── .gitignore
├── docs/
│   ├── PROJECT_README.md            ← detailed technical overview (mostly sanitised)
│   ├── DEMO_GUIDE.md                ← demo steps and talking points
│   ├── DEMO_RUNBOOK.md              ← full 15–20 min rehearsal runbook
│   ├── diagrams/                    ← D1–D8 diagrams (PNG/SVG) + ZeroTrustGuard_Diagrams_Light.pdf
│   ├── pki/                         ← certificate_inventory.md, ca.cnf, *.ext templates
│   ├── report/                      ← Mini Project Report (Sections 3,5,6,7) DOCX/PDF + figures + screenshot guide
│   └── labs/
│       ├── lab4/                    ← gateway hardening evidence (ports, lynis, SBOM, SUMMARY)
│       ├── lab5/                    ← oneM2M ACP / origin-binding test results
│       ├── lab6/                    ← DFD, attack tree, threat register, Lab 6 report
│       └── lab7/                    ← attack results, revocation timeline, incident playbook, RTM, flows, Grafana JSON, screenshots
├── firmware/
│   ├── iot-project.ino              ← ESP32 firmware (sensor + OLED + mTLS + tamper)
│   ├── secrets.h.example            ← Wi-Fi / MQTT host template (copy to secrets.h)
│   └── certs.h.example              ← certificate material template (copy to certs.h)
├── gateway/
│   ├── mosquitto/
│   │   ├── lab3-secure.conf         ← listener 8883 mTLS + CRL + ACL, listener 8884 PSK test
│   │   └── acl                      ← topic permissions
│   ├── bridge/
│   │   ├── bridge.py                ← MQTT → oneM2M bridge
│   │   └── bridge.service           ← systemd unit (hardened)
│   └── logshipper/
│       ├── logshipper.py            ← gateway security log publisher
│       └── logshipper.service       ← systemd unit (hardened)
├── monitoring/
│   ├── flows.json                   ← Node-RED flows (rules + Influx writes + alerts)
│   ├── build_flows.py               ← flow generator
│   ├── grafana_dashboard_grp3.json  ← Grafana dashboard (uid grp3-security, 9 panels)
│   ├── grafana_users_roles.txt      ← RBAC users/roles (no passwords)
│   ├── .env.example                 ← dashboard/Influx environment template
│   └── dashboard/                   ← custom Node.js dashboard (127.0.0.1:8090)
├── scripts/
│   ├── check-system.ps1             ← 15-point health check (read-only)
│   ├── start-all.ps1                ← start Windows stack with retries
│   ├── deploy_server_cert.sh        ← deploy reissued server cert to VM
│   ├── update_fw_rule.ps1 / update_fw_rule_hotspot.ps1
│   ├── setup_host_network.ps1, clean_mysql.ps1, mobius_preload.js, tamper_test.json
│   └── demo_tests/onem2m_checks.py  ← oneM2M API checks
└── server/
    └── nginx/nginx.conf             ← mTLS + CN whitelist + origin binding + JSON log
```

> Compiler build folders (`build/`, `build_scan/`, etc.), browser profiles, `video/`, private keys, real `secrets.h`/`certs.h` and `.env` files are intentionally excluded. See [Secrets and sanitisation](#16-secrets-and-sanitisation).

---

## 4. Hardware and wiring

### ESP32 DevKit v1 pinout used by `firmware/iot-project.ino`

| Component | Signal | ESP32 GPIO | Notes |
|---|---|---|---|
| DHT11 | Data | **GPIO 14** (D14) | Temperature 0–50 °C, humidity 20–90 %; read every 2 s |
| HC-SR04 | TRIG | **GPIO 5** (D5) | 10 µs trigger pulse |
| HC-SR04 | ECHO | **GPIO 17** (TX2) | `pulseIn()` 30 ms timeout; ideally use a 5 V→3.3 V divider on ECHO |
| IR obstacle sensor | OUT | **GPIO 4** (D4) | Digital; **LOW = obstacle**, HIGH = clear |
| LED green | — | **GPIO 18** (D18) | Secure state |
| LED red | — | **GPIO 19** (D19) | Rogue / tamper |
| LED yellow | — | **GPIO 23** (D23) | Warning / boot |
| Active buzzer | + | **GPIO 21** (D21) | 100 ms beep every 500 ms while rogue |
| Push button | — | **GPIO 13** (D13) | `INPUT_PULLUP`, active LOW, `attachInterrupt(FALLING)`; other leg to GND |
| OLED 0.96" SSD1306 | **SDA** | **GPIO 26** | I2C 400 kHz, address **0x3C** (code also tries 0x3D) |
| OLED 0.96" SSD1306 | **SCL** | **GPIO 27** | — |
| OLED 0.96" SSD1306 | VCC | **3V3** | Do not use 5 V |
| OLED 0.96" SSD1306 | GND | **GND** | Common ground |

- LEDs each need a 220 Ω series resistor to GND.
- All grounds must be common with the ESP32.
- HC-SR04 VCC to **VIN/5V**; ECHO ideally through a voltage divider (e.g. 1 kΩ + 2 kΩ) to GPIO 17.
- GPIO 21 is the buzzer, so I2C is remapped to GPIO 26/27 with `Wire.begin(26, 27)`.
- Avoid strapping pins (0, 2, 12, 15) and flash pins (6–11); the project does not use them.

### OLED layout (2×2 grid, 128×64)

```
┌──────────────────┬──────────────────┐
│   Temp Sensor    │   Hum Sensor     │
│  25.9C           │  52.0%           │
├──────────────────┼──────────────────┤
│   Dist Sensor    │   IR Sensor      │
│  50cm            │  Clear/Obstacle  │
└──────────────────┴──────────────────┘
```

The OLED reads the **live physical sensor variables** (`lastTemp`, `lastHum`, `lastDistance`, `lastIrBlocked`) directly in `loop()`. It does **not** fetch values from MQTT, oneM2M or the dashboard, so the screen can be compared with the dashboard to verify the data path.

### Sensor state logic

| Condition | State | Local indication |
|---|---|---|
| IR clear and distance ≥ 6 cm, normal | `secure` | Green LED on |
| IR blocked or distance < 6 cm (no tamper) | `warning` | Yellow LED on |
| Tamper button toggled, or IR blocked **and** distance < 3 cm | `rogue` | Red LED on, buzzer beeps |
| Tamper button pressed (GPIO13) | toggles manual rogue mode | `[TAMPER] Manual rogue mode = ON/OFF` on serial |

---

## 5. End-to-end data flow

1. **Sensing (ESP32).** Every second the firmware reads HC-SR04 distance and IR state, reads DHT11 every 2 s, checks the tamper button, drives LEDs/buzzer and the OLED, and builds a JSON payload:
   ```json
   {"device":"sensor01","temp_c":31.4,"humidity":58.0,"distance_cm":52.3,
    "ir":0,"tamper":false,"state":"secure","ts":1798599329}
   ```
2. **Identity + transport (ESP32 → Mosquitto).** The ESP32 connects with `WiFiClientSecure` using embedded CA certificate, `sensor01` client certificate and private key. Mosquitto 8883 enforces `require_certificate true`, `use_identity_as_username true`, `allow_anonymous false`, TLS 1.2+, CRL and ACL.
3. **Broker authorisation (ACL).** The certificate CN becomes the MQTT username. ACL patterns allow a device to write only `campus/<CN>/telemetry` and read only `campus/<CN>/cmd`. `bridge` reads `campus/+/telemetry`; `dashboard` reads `campus/+/telemetry` and `secmon/#`; `logshipper` writes `secmon/#`.
4. **MQTT → oneM2M (bridge).** `bridge.py` subscribes to `campus/+/telemetry`, validates JSON, and POSTs an oneM2M contentInstance (`ty=4`) to `https://mobius.grp3.lab:8443/Mobius/<device>/telemetry` with `X-M2M-Origin: Cbridge` over mTLS using `bridge.crt`.
5. **Proxy enforcement (nginx :8443).** nginx terminates TLS, verifies the client certificate against the CA and CRL, whitelists CN `bridge|dashboard|admin`, binds each CN to an allowed `X-M2M-Origin` (bridge→Cbridge, dashboard→Cdashboard, admin→C*), writes every request to `onem2m.json`, and proxies to Mobius on loopback.
6. **oneM2M CSE + ACP (Mobius).** Mobius binds to `127.0.0.1:7579`. Container `sensor01/telemetry` has ACP `acp-telemetry` attached: Cbridge acop **1** (CREATE), Cdashboard acop **34** (RETRIEVE + DISCOVERY), CAdmin acop **63**. Other origins get HTTP 403 / RSC 4103. Subscriptions (`sub-readings`, `sub-acp`) notify Node-RED at `http://127.0.0.1:1880/onem2m/notify`. ContentInstances are stored in MySQL `mobiusdb.cin`.
7. **Monitoring pipeline.** Node-RED consumes `secmon/+/events`, tails the nginx JSON log, receives Mobius ACP notifications and analyses telemetry. Rules include `auth-bruteforce`, `mqtt_acl_deny`, `implausible-value`, `rate-anomaly` (Welford z-score), `acp-changed`, `cse_origin_mismatch` and `physical-tamper`. Events/alerts go to InfluxDB bucket `security`; Grafana and the custom dashboard visualise them.
8. **Audit & revocation.** Gateway logs (Mosquitto, SSH, UFW, fail2ban) are forwarded off-host by `logshipper`. Revoking a certificate in the CRL blocks it at both Mosquitto and nginx; the rogue AE/ACP is deleted from Mobius and a replacement identity (`sensor02b`) can be issued.

### Useful MySQL views

`v_sensor_telemetry` parses the JSON contentInstance into columns (`ae_name, container, device, temp_c, humidity, distance_cm, ir, ir_status, state, tamper, reading_time, ts_epoch, seq, creator, resource_ri`).

`v_sensor_latest` returns the newest row per device (optimised using the `cin` primary key):

```sql
USE mobiusdb;
SELECT device, temp_c, humidity,
       distance_cm AS ultrasonic_hc_sr04_cm,
       ir, ir_status, state, tamper, reading_time
FROM v_sensor_latest;
```

Example result:

| device | temp_c | humidity | ultrasonic_hc_sr04_cm | ir | ir_status | state | tamper | reading_time |
|---|---|---|---|---|---|---|---|---|
| sensor01 | 31.60 | 58.00 | 52.30 | 0 | CLEAR | secure | false | 2026-12-30 10:55:28 |
| sensor02b | 25.00 | NULL | 21.00 | NULL | NULL | NULL | NULL | 2026-12-16 22:22:40 |

Semantics: `distance_cm` is the **HC-SR04 ultrasonic** reading only; `ir` is digital 0/1 (0 = CLEAR, 1 = OBSTACLE), not a distance. `sensor02b` is the old simulator (NULL humidity/ir/state/tamper).

---

## 6. Security controls

| Zero-Trust principle | Implementation | Demonstration |
|---|---|---|
| **Verify explicitly — device identity** | Unique X.509 certificate per device (CN = device ID), issued by `grp3-IoT-CA` (ECDSA P-256), mTLS required at 8883, `use_identity_as_username true` | MQTT without a certificate fails; unknown CN rejected |
| **Verify explicitly — server identity** | Server certificate SAN includes `gw.grp3.lab` and active gateway IPs; ESP32 checks CA + hostname; NTP synced before TLS | Wrong server name/SAN fails TLS validation |
| **Revocable trust** | CRL generated by CA and enforced by Mosquitto (`crlfile`) and nginx (`ssl_crl`) | Revoked `sensor02`: MQTT rc 7, nginx HTTP 400; `sensor01` unaffected |
| **Least privilege — transport** | Mosquitto ACL: `pattern write campus/%u/telemetry`, `pattern read campus/%u/cmd`; 1883 closed on gateway | `sensor01` publishing to `campus/sensor02/telemetry` → `Denied PUBLISH` + `mqtt_acl_deny` event |
| **Least privilege — application** | ACP `acp-telemetry`: Cbridge CREATE only; Cdashboard RETRIEVE+DISCOVERY; CAdmin full | Cdashboard POST → 403 / RSC 4103; bridge POST → 201 / RSC 2001 |
| **Least privilege — proxy** | nginx client-certificate CN whitelist + origin binding per CN; TLS 1.2/1.3; CRL; JSON access log | Dashboard cert with `X-M2M-Origin: Cbridge` → 403 + `cse_origin_mismatch` alert |
| **Network isolation** | Two VMware networks (VMnet1 host-only + NAT), ufw default-deny, Mobius/MySQL/Influx/Node-RED loopback-only, firewall scopes | Direct Mobius 7579 unreachable; nmap shows only 22/8883/8884 |
| **Host hardening** | ufw allow only 22 (from 192.168.50.0/24), 8883, 8884; key-only SSH (`PasswordAuthentication no`, `PermitRootLogin no`, `MaxAuthTries 3`); fail2ban sshd 5 retries/10 min → 30 min ban; unused services disabled; systemd sandboxing; Lynis 58→69; SBOM | Password SSH → `Permission denied (publickey)`; SSH brute force → ban + alert |
| **Logging & audit** | `logshipper.service` (unprivileged, groups adm/systemd-journal/mosquitto, `ProtectSystem=strict`) publishes `secmon/<host>/events`; nginx JSON log; InfluxDB 30-day bucket; Grafana separate Admin/Viewer roles | Event feed shows mqtt_connect, mqtt_acl_deny, ssh_invalid_user, cse_origin_mismatch; auditor is read-only |
| **Assume breach — monitoring** | Node-RED rules (auth-bruteforce, mqtt_acl_deny, implausible-value, rate-anomaly z-score, acp-changed, cse_origin_mismatch, physical-tamper); Grafana dashboard; custom dashboard; incident playbook (NIST SP 800-61) | 7/7 attacks detected, TTD 0.1–3.0 s; revocation drill completed |
| **Fail-safe physical** | GPIO13 button and IR+distance rule → local red LED + buzzer; state `rogue`/`tamper=true`; OLED live physical readings; non-blocking loop | Press button → red LED, buzzer, `[TAMPER] Manual rogue mode = ON`, physical-tamper alert; OLED matches dashboard |
| **Data minimisation / privacy** | No personal data; telemetry limited to device ID, temp, humidity, distance, binary IR, tamper, state, timestamp; defined retention | Context classification: PDPA 2010 not directly applicable; review trigger documented |

---

## 7. Verification and results

### System health check (`scripts/check-system.ps1`)

Latest run on 30 December 2026:

```
RESULT: OK=15  WARN=0  FAIL=0
SYSTEM READY FOR DEMO
```

Checks include firmware SSID/MQTT_HOST match, server cert SAN, Windows firewall subnet, VM reachability, VM services (`mosquitto`, `bridge`, `logshipper`), MySQL :3306, Mobius :7579, nginx :8443, InfluxDB :8086, Node-RED :1880, Grafana :3000, dashboard :8090, VMware NAT 8883, and live telemetry (e.g. `sensor01 temp=31.40 hum=58.00 dist=52.30 ir=0 state=secure tamper=false age=7s`).

### Attack-and-detect rehearsal (Lab 7, 16 Dec 2026)

`TTD` = alert time minus attack start time (target < 60 s).

| # | Attack simulated (own testbed only) | Expected detection | TTD (s) | Evidence |
|---|---|---|---|---|
| A1 | MQTT clients without a certificate (10× `mosquitto_pub` on 8883) | `auth-bruteforce` (`mqtt_tls_fail`) | 0.3 | alert "5 failures in 60 s (mqtt_tls_fail)" |
| A2 | `sensor01` cert publishes to `campus/sensor02/telemetry` (×5) | `mqtt_acl_deny` panel | 0.2 | `Denied PUBLISH ... 'campus/sensor02/telemetry'` |
| A3 | Telemetry flood from a compromised node (~20 msg/s for 2 min) | `rate-anomaly` (Welford z-score) | 3.0 | `rate=25 mean=0.36 z=39.7` |
| A4 | Dashboard cert with `X-M2M-Origin: Cbridge` (×5) to nginx 8443 | `cse_origin_mismatch` + `auth-bruteforce` | 0.9 | HTTP 403 ×5; alert auth-bruteforce |
| A5 | Unauthorised ACP change (superuser PUT; admin PUT via nginx) | `acp-changed` (critical) | 0.1 | source Mobius/acp-telemetry/sub-acp, net=1 |
| A6 | Implausible sensor value `temp_c=99.9` via `sensor01` cert | `implausible-value` | 0.1 | detail `temp=99.9` |
| A7 | SSH password guessing (6× invalid user) | SSH events + fail2ban ban + `auth-bruteforce` | 0.8 | `ssh_invalid_user`; fail2ban banned 192.168.50.1 (unbanned after drill) |

**Result: 7/7 detected, TTD 0.1–3.0 s** — all below the 60 s SR-05 target. Lessons recorded: the `auth-bruteforce` rule (`length == 5`) should become `>= 5` once per burst; the admin IP should be added to fail2ban `ignoreip`; Node-RED `node-red-node-tail` on Windows requires `useWatchFile: true`.

### Revocation drill (`docs/labs/lab7/revocation_timeline.md`)

Scenario: `sensor02` compromised.

| Step | Action | Result |
|---|---|---|
| T1 | `openssl ca -config ca.cnf -revoke sensor02.crt` + `openssl ca -gencrl -out crl.pem` | sensor02 serial revoked, new CRL valid 30 days |
| T2 | CRL installed in `/etc/mosquitto/certs/crl.pem`, Mosquitto restarted | 8883 uses CRL |
| T3 | CRL copied to nginx `conf/pki/crl.pem`, `ssl_crl` added, nginx reloaded | 8443 uses CRL |
| T4 | `DELETE /Mobius/sensor02` + `DELETE /Mobius/acp-sensor02` (superuser, loopback) | HTTP 200 / RSC 2002; GET → 4004 |
| T5 | `sudo ufw insert 1 deny from 192.168.50.50` | rule inserted; ufw active |
| T6 | Verify with sensor02 and sensor01 certs | sensor02: MQTT rc 7, nginx HTTP 400; sensor01 still OK |
| T7 | Issue `sensor02b`, create AE/containers, attach `acp-telemetry`, start simulator | telemetry reaches Mobius (HTTP 200 / RSC 2000) |
| T8 | Update certificate inventory and Grafana panel | drill complete |

---

## 8. Getting started

> The instructions below describe the lab testbed (Windows host + Ubuntu VM + ESP32). Adapt paths and IP addresses to your environment. All real credentials from the original build have been replaced with `CHANGE_ME_*` / `YOUR_*` placeholders.

### Prerequisites

- **Hardware**: ESP32 DevKit v1 (CP210x USB, flash via COM port), DHT11, HC-SR04, IR obstacle sensor, 3 LEDs + resistors, active buzzer, push button, SSD1306 0.96" I2C OLED, breadboard and jumper wires.
- **Host**: Windows 10/11 with VMware Workstation (VMnet1 host-only), Node.js 24, MySQL 8.4, nginx 1.28.1, OpenSSL, MySQL Workbench (optional), Arduino IDE or Arduino CLI with ESP32 core 3.3.12.
- **Gateway VM**: Ubuntu 24.04 with Mosquitto 2.0.22, Python 3, `paho-mqtt`, `requests`, ufw, fail2ban.
- **Monitoring**: Node-RED 5.0.10, InfluxDB 2.7.11, Grafana 11.2.0.
- **Network**: 2.4 GHz Wi-Fi hotspot for ESP32 (ESP32 does not support 5 GHz). Keep the hotspot on during the demo.

### Quick start (after everything is installed and configured)

```powershell
# 1. On Windows host: start stack (MySQL/Mobius/nginx/Node-RED/Influx/Grafana/dashboard)
powershell -ExecutionPolicy Bypass -File .\scripts\start-all.ps1

# 2. Health check (read-only)
powershell -ExecutionPolicy Bypass -File .\scripts\check-system.ps1

# 3. Open dashboards
#    Custom dashboard : http://127.0.0.1:8090
#    Grafana          : http://127.0.0.1:3000  (dashboard uid: grp3-security)
#    Node-RED         : http://127.0.0.1:1880
```

On the gateway VM:

```bash
sudo systemctl status mosquitto bridge logshipper
sudo tail -n 30 /var/log/mosquitto/mosquitto.log
sudo ufw status verbose
sudo fail2ban-client status sshd
```

---

## 9. PKI and certificates

The CA is **`grp3-IoT-CA`** (ECDSA P-256). The CA private key stays offline on the security laptop and is **not** in this repository. The certificate inventory is in [`docs/pki/certificate_inventory.md`](docs/pki/certificate_inventory.md).

| Certificate (CN) | Purpose | Status |
|---|---|---|
| `grp3-IoT-CA` | Root CA (valid to Dec 2027) | trust anchor |
| `gw.grp3.lab` | Mosquitto server certificate (SAN includes gateway IPs/DNS) | active |
| `sensor01` | ESP32 device identity (mTLS + ACL username) | active |
| `sensor02` | Lab revocation drill | **REVOKED** (in CRL) |
| `sensor02b` | Replacement device after revocation | active |
| `bridge` | `bridge.service` MQTT identity + nginx client certificate | active |
| `dashboard` | Node-RED MQTT subscriber + nginx client certificate | active |
| `logshipper` | Gateway log publisher (`secmon/#`) | active |
| `admin` | Administrative oneM2M operations (origin `C*`) | active |
| `mobius.grp3.lab` | nginx server certificate for `:8443` | active |

To recreate your own PKI, start from the templates in `docs/pki/` (`ca.cnf`, `server.ext`, `client.ext`, `mobius.ext`) and generate the CA, server, device and service certificates with OpenSSL (ECDSA P-256). Then update the CRL after any revocation and deploy it to both Mosquitto (`crlfile`) and nginx (`ssl_crl`).

```bash
# Example: revoke a compromised device certificate and regenerate the CRL
cd /path/to/your/pki
openssl ca -config ca.cnf -revoke sensor02.crt
openssl ca -config ca.cnf -gencrl -out crl.pem
sudo install -m 644 -o mosquitto -g mosquitto crl.pem /etc/mosquitto/certs/crl.pem
sudo systemctl restart mosquitto
# reload nginx after copying crl.pem to C:/IoT/nginx/conf/pki/crl.pem
```

---

## 10. Firmware (ESP32)

**Folder**: `firmware/`

1. Copy the templates:
   ```powershell
   cd firmware
   Copy-Item secrets.h.example secrets.h
   Copy-Item certs.h.example certs.h
   ```
2. Edit `secrets.h`: Wi-Fi SSID (2.4 GHz), password, and `MQTT_HOST` = IP of the laptop/host that forwards TCP 8883 to the gateway VM (the current laptop Wi-Fi IP).
3. Edit `certs.h`: paste your CA certificate, device certificate (`CN=sensor01`) and device private key. **Never commit `certs.h`, `secrets.h` or any `*.key` file.**
4. Compile and upload:

   ```powershell
   $cli = "$env:LOCALAPPDATA\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe"
   & $cli compile --fqbn esp32:esp32:esp32 --output-dir "$PWD\build" "$PWD\firmware"
   & $cli upload -p COM4 -b esp32:esp32:esp32:UploadSpeed=230400 --input-dir "$PWD\build"
   ```

   - Use **UploadSpeed 230400** (921600 was unreliable in testing).
   - Close Arduino IDE / Serial Monitor so COM4 is free.
   - If upload reports `Wrong boot mode detected`, hold **BOOT** → press/release **EN** → release **BOOT**, then upload again.
5. Serial Monitor (115200) expected messages: `[OLED] SSD1306 128x64 ready (SDA=26 SCL=27)`, `[MQTT] CONNECTED (mTLS verified)`, `[PUB OK] ...`, `[TAMPER] Manual rogue mode = ON/OFF`.

The sketch is non-blocking: the button is interrupt-latched (GPIO13 FALLING), the buzzer uses `millis()` (no `delay(60)` in loop), Wi-Fi reconnects are attempted once every 15 s without waiting, and publish scheduling is set after publish to avoid catch-up bursts. `WiFi.setSleep(false)` removes modem-sleep latency spikes.

> When the laptop Wi-Fi IP changes, the 4-step update is: edit `secrets.h` → reissue/deploy `server.crt` SAN (`scripts/deploy_server_cert.sh`) → update Windows firewall subnet → compile and flash the ESP32 again.

---

## 11. Gateway VM (Mosquitto, bridge, logshipper)

**Configuration files in this repo**: `gateway/mosquitto/` and `gateway/bridge/`, `gateway/logshipper/`.

- Install Mosquitto 2.0.22 on Ubuntu.
- Copy `lab3-secure.conf` to `/etc/mosquitto/conf.d/lab3-secure.conf` and `acl` to `/etc/mosquitto/acl`.
- Put your CA certificate, server certificate/key and CRL in `/etc/mosquitto/certs/` (`ca.crt`, `server.crt`, `server.key`, `crl.pem`; key permissions 600, owned by `mosquitto`).
- `bridge.service`: copy `bridge.py` and certificates to `/opt/bridge/`, create a `bridge` system user, create a venv with `paho-mqtt` and `requests`; install the unit to `/etc/systemd/system/bridge.service`.
- `logshipper.service`: copy `logshipper.py` and certificates to `/opt/logshipper/`, create user `logshipper` and add supplementary groups `adm systemd-journal mosquitto`; install the unit.
- Enable and start:

  ```bash
  sudo systemctl daemon-reload
  sudo systemctl enable --now mosquitto bridge logshipper
  ```

- Gateway firewall (ufw):

  ```bash
  sudo ufw default deny incoming
  sudo ufw allow from 192.168.50.0/24 to any port 22 proto tcp
  sudo ufw allow 8883/tcp
  sudo ufw allow 8884/tcp
  sudo ufw deny from 192.168.50.50
  sudo ufw enable
  ```

- SSH hardening: key-only (`PasswordAuthentication no`, `PermitRootLogin no`, `MaxAuthTries 3`, `AllowGroups sudo`), fail2ban sshd `maxretry 5`, `findtime 10m`, `bantime 30m`.
- `bridge.py` reads `campus/+/telemetry` from Mosquitto and POSTs to `https://mobius.grp3.lab:8443/Mobius/<device>/telemetry` with `X-M2M-Origin: Cbridge`.
- `logshipper.py` tails Mosquitto/SSH/UFW/fail2ban logs and publishes normalised events to `secmon/<host>/events` with `mqtt_tls_fail`, `mqtt_acl_deny`, `mqtt_connect`, `ssh_fail`, `ssh_invalid_user`, `ssh_login`, `fw_block`, `f2b_ban`.

---

## 12. Server and oneM2M platform

- **Mobius 3.0.1** (CSE base `/Mobius`, SP-ID `//keti.re.kr`): run with MySQL (`node mobius.js mysql`), bind to `127.0.0.1:7579`, restrict allowed AE IDs (`Csensor01,Csensor02,Cbridge,Cdashboard,CAdmin,Sgrp3admin`), keep the superuser only for loopback maintenance.
- **MySQL 8.4**: database `mobiusdb`, bound to `127.0.0.1:3306`. Create the `v_sensor_telemetry` and `v_sensor_latest` views (see `docs/PROJECT_README.md` for definitions).
- **ACP `acp-telemetry`** (container `sensor01/telemetry` has it attached):

  ```json
  {
    "m2m:acp": {
      "rn": "acp-telemetry",
      "pv": {
        "acr": [
          {"acor": ["Cbridge"],    "acop": 1},
          {"acor": ["Cdashboard"], "acop": 34},
          {"acor": ["CAdmin"],     "acop": 63}
        ]
      },
      "pvs": {"acr": [{"acor": ["CAdmin"], "acop": 63}]}
    }
  }
  ```

  `acop`: CREATE = 1, RETRIEVE = 2, DISCOVERY = 32, combined as listed. Anything else gets HTTP 403 / RSC 4103.
- **nginx 1.28.1** (`server/nginx/nginx.conf`): listen 8443 TLS; `ssl_verify_client on`; `ssl_client_certificate` CA; `ssl_crl` CRL; `map $ssl_client_s_dn` CN extraction; CN whitelist `bridge|dashboard|admin`; origin binding `map "$client_cn:$http_x_m2m_origin"`; JSON log `onem2m.json`; `proxy_pass http://127.0.0.1:7579`. Replace certificate paths with your own paths when deploying.
- **Windows host network**: add `192.168.50.10 gw.grp3.lab` and `192.168.50.1 mobius.grp3.lab` to `hosts`; allow TCP 8443 only from `192.168.50.0/24`; in VMware `vmnetnat.conf` under `[incomingtcp]` add `8883 = 192.168.24.131:8883` (adapt to your VM NAT IP). Make sure the host firewall (e.g. third-party firewall) allows `vmnat.exe` / TCP 8883 for the device ingress.

---

## 13. Monitoring stack

- **Node-RED 5.0.10** (`127.0.0.1:1880`): import `monitoring/flows.json` (or generate it with `monitoring/build_flows.py`; deploy header `Node-RED-API-Version: v2`). Set `credentialSecret` in `settings.js` before storing InfluxDB credentials; on Windows the tail node needs `useWatchFile: true, interval: 1000` for the nginx JSON log. Flows:
  1. Gateway events (`secmon/+/events`) → normalise → `secvevents` → alert rules.
  2. nginx JSON tail (`onem2m.json`) → classify CSE events.
  3. Mobius notify (`/onem2m/notify`) → `acp-changed` watch.
  4. Telemetry (`campus/+/telemetry`) → per-device rate and Welford z-score, plausibility check, tamper debounce, InfluxDB writes, alert output.
- **InfluxDB 2.7.11** (`127.0.0.1:8086`): org `grp3`, bucket `security` (30-day retention), measurements `telemetry`, `rates`, `alerts`, `secvevents`, `probe`.
- **Grafana 11.2.0** (`127.0.0.1:3000`): import `monitoring/grafana_dashboard_grp3.json` — dashboard uid `grp3-security`, "grp3 IoT Security Centre" (9 panels). Create RBAC users: `secadmin` Admin; `operator` and `auditor` Viewer (see `monitoring/grafana_users_roles.txt`; passwords are not in this repo).
- **Custom dashboard** (`monitoring/dashboard/`, `127.0.0.1:8090`): Node.js + Express + mysql2; `REFRESH_MS = 1000`; API `/api/overview`, `/api/health`; start with `start-dashboard.cmd`. Copy `.env.example` → `.env` and fill DB/Influx/MQTT settings (never commit `.env`). `monitoring/app.js`, `index.html`, `styles.css` are served from `monitoring/dashboard/public/`.
- **Alert thresholds in use**: `auth-bruteforce` 5 failures / 60 s; `implausible-value` (e.g. temp > 45 °C or out-of-range); `rate-anomaly` z > 3; `physical-tamper` 60 s debounce; `acp-changed`; `cse_origin_mismatch`; `mqtt_acl_deny`.

### Dashboard examples

| Custom dashboard (live) | Grafana (live) |
|---|---|
| ![Custom dashboard](docs/report/figures/fig_custom_dashboard.png) | ![Grafana](docs/report/figures/fig_grafana_dashboard.png) |

---

## 14. Documentation and report

| Document | Location |
|---|---|
| Mini Project Report (Sections 3, 5, 6, 7) — DOCX / PDF | [`docs/report/IIB20804_MiniProjectReport_Group3_Parts3-5-6-7.docx`](docs/report/IIB20804_MiniProjectReport_Group3_Parts3-5-6-7.docx) / [`.pdf`](docs/report/IIB20804_MiniProjectReport_Group3_Parts3-5-6-7.pdf) |
| Report figures (screenshots, composites) | `docs/report/figures/` |
| Screenshot capture commands (VM + Windows) | [`docs/report/SCREENSHOT_COMMANDS.md`](docs/report/SCREENSHOT_COMMANDS.md) |
| Project technical overview | [`docs/PROJECT_README.md`](docs/PROJECT_README.md) |
| Demo guide / runbook | [`docs/DEMO_GUIDE.md`](docs/DEMO_GUIDE.md) · [`docs/DEMO_RUNBOOK.md`](docs/DEMO_RUNBOOK.md) |
| Architecture diagrams D1–D8 (PNG/SVG) + PDF | `docs/diagrams/` |
| Certificate inventory | [`docs/pki/certificate_inventory.md`](docs/pki/certificate_inventory.md) |
| Lab 4 gateway hardening evidence | `docs/labs/lab4/` |
| Lab 5 oneM2M ACP / origin binding results | `docs/labs/lab5/` |
| Lab 6 DFD, attack tree, threat register, report | `docs/labs/lab6/` |
| Lab 7 attack results, revocation timeline, incident playbook, RTM, flow exports, screenshots, reports | `docs/labs/lab7/` |
| Health check / start scripts / cert deploy | `scripts/` |

The report sections included here are **3 (Baseline Security Assessment), 5 (Recommended Mitigations and Design Decisions), 6 (Implementation and Verification) and 7 (Residual Risk and Recommendations)**, written by Nik Muhammad Aiman Hakimi bin Marzuki. Formatted in Arial 11, justified, with Heading 1/2 styles for easy Table of Contents generation.

---

## 15. Known limitations and roadmap

| Area | Residual risk | Planned action |
|---|---|---|
| Device key protection | Private key stored in ESP32 firmware flash; no flash encryption/secure boot or secure element (TH-02) | Enable ESP32 flash encryption + secure boot; add ATECC608 secure element; rotate keys after theft |
| oneM2M origin | oneM2M `X-M2M-Origin` is self-asserted by protocol (nginx binds it to the TLS CN); legacy `bulb1`/`bulb2` AEs remain from earlier labs (TH-04) | Delete legacy AEs/ACPs; rotate superuser origin; periodic ACP review |
| Audit log integrity | No hash-chained audit log; retention manual (TH-10) | Hash-chain/WORM audit log; automated retention job; SIEM |
| OTA updates | ECDSA P-256 signature + anti-rollback proven in Lab 3 software but not integrated into ESP32 firmware (TH-12) | Integrate verifier and anti-rollback in firmware; secure OTA channel |
| Availability | No rate limiting/HA; single VM and laptop (TH-14) | Mosquitto/ufw rate limits; HA for broker/DB; load test |
| Dashboard credentials | No MFA for dashboard accounts (TH-16) | SSO/MFA or reverse-proxy auth; rotate passwords; session policy |
| Operational | Exposed credentials during development (now redacted here); IP/Wi-Fi changes need manual cert SAN + firewall + reflash; Windows Firewall does not filter VMnet traffic; third-party firewall must allow NAT 8883 | Rotate all credentials; static lab network/DNS; certificate automation; dedicated router/firewall |
| Monitoring rules | `auth-bruteforce` fires only when count == 5; fail2ban banned admin IP during A7; CRL renewal is manual (30 days) | Change rule to `>= 5` once per burst; add admin IP to fail2ban `ignoreip`; schedule CRL renewal |
| Privacy / safety | No personal data today; no automated retention job; non-safety-critical prototype | Add retention automation; review PDPA trigger if identifiable data is introduced |

See `docs/labs/lab7/incident_playbook.md`, `docs/labs/lab7/RTM_update.md` and `docs/labs/lab6/threat_register.md` for full detail.

---

## 16. Secrets and sanitisation

This repository is a **sanitised** copy of the working lab project. The following were removed or replaced before pushing:

- **Private keys** (`*.key`), real `firmware/certs.h`, real `firmware/secrets.h`, CA key material and `.env` files are **not included**.
- All passwords and Wi-Fi credentials that appeared in documentation/scripts were replaced with `CHANGE_ME_*` / `YOUR_*` placeholders.
- `firmware/secrets.h.example` and `firmware/certs.h.example` show the expected format; copy them and fill in your own values.
- `monitoring/.env.example` shows the required environment variables.

**Never commit** real `secrets.h`, `certs.h`, `*.key`, `.env`, database passwords, or Wi-Fi credentials. If a credential or key was ever shared in chat or a public place, rotate it.

---

## 17. References

1. Malaysian Technical Standards Forum Bhd. (MTSFB), *IoT Security and Safety Standards (IoT SSP)* — Management Code and companion codes G031, G045, G056.
2. ETSI, *ETSI EN 303 645 V2.1.1: Cyber Security for Consumer Internet of Things: Baseline Requirements*, 2020.
3. *Personal Data Protection Act 2010* (Act 709), Laws of Malaysia.
4. NIST, *Special Publication 800-61 Revision 2: Computer Security Incident Handling Guide*, 2012.
5. oneM2M, *TS-0001 Functional Architecture* (Access Control Policy / ACOP semantics).
6. OWASP, *OWASP Internet of Things Top Ten*, 2018.
7. IETF, *RFC 8446: The Transport Layer Security (TLS) Protocol Version 1.3*, 2018.

---

**ZeroTrustGuard — Group 3 · IIB20804 IoT Application Security · UniKL MIIT · Semester October 2026**
