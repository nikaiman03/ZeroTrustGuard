# ZeroTrustGuard (grp3) — Runbook Demo Penuh (dari laptop restart hingga habis)

Tarikh: 17 Dec 2026 · ESP32 fizikal guna **phone hotspot**

---

## 0. Ringkasan sistem & akaun

```
ESP32 sensor01 (Wi-Fi hotspot phone)
  │ MQTT/TLS 8883 mTLS (cert sensor01, ACL)
  ▼
Laptop port 8883 (VMware NAT) → Ubuntu VM Mosquitto (mTLS + ACL + CRL)
  │ bridge.service (mTLS, origin Cbridge)
  ▼
Laptop nginx :8443 (mTLS + origin binding) → Mobius 3.0.1 :7579 → MySQL mobiusdb
  │                                                    │
  │                                                    └→ Node-RED :1880 → InfluxDB :8086 → Grafana :3000
  └ logshipper (secmon/#) ──► Node-RED ──► InfluxDB (security events)
Dashboard web custom :8090 (MySQL + Influx + nginx log + TCP probe servis)
```

| Item | Nilai |
|---|---|
| Phone hotspot SSID | `<YOUR_WIFI_SSID>` (2.4 GHz) |
| Laptop IP pada hotspot | `10.231.228.246` |
| Firmware ESP32 | `C:\Users\nikni\Documents\Project Arduino\iot-project\` (`iot-project.ino`, `secrets.h`, `certs.h`) |
| COM port ESP32 | `COM4` (CP210x) |
| Dashboard web | http://127.0.0.1:8090 |
| Grafana | http://127.0.0.1:3000 → `secadmin` / `CHANGE_ME_GRAFANA_PASSWORD` (Viewer: `operator` / `CHANGE_ME_OPERATOR_PASSWORD`, `auditor` / `CHANGE_ME_AUDITOR_PASSWORD`) |
| MySQL Workbench | connection `ZeroTrustGuard Mobius` → `127.0.0.1:3306`, user `root`, pass `CHANGE_ME_DB_PASSWORD`, schema `mobiusdb` |
| VM Ubuntu | `192.168.50.10` (VMware "Ubuntu 64-bit 2", user `nikaiman`, key-only SSH) |

---

## 1. SEBELUM restart laptop (2 minit)

- [ ] **Phone hotspot ON** — SSID `<YOUR_WIFI_SSID>`, password `CHANGE_ME_WIFI_PASSWORD`, band 2.4 GHz. Jangan tutup/restart hotspot semasa demo.
- [ ] ESP32 disambung ke laptop dengan **kabel USB data** (COM4), LED hijau menyala.
- [ ] Laptop connect ke Wi-Fi hotspot phone tersebut.
- [ ] **Avast Firewall OFF** (Avast → Settings → Protection → Firewall) — Windows Firewall tak block, Avast yang block.
- [ ] Pastikan Grafana/MySQL/VM semua berjalan sekarang: buka shortcut Desktop **`Start ZeroTrustGuard Demo`** (atau run `check-system.ps1`) → mesti `SYSTEM READY FOR DEMO`.

---

## 2. SELEPAS laptop restart — hidupkan sistem (3–5 minit)

1. Hidupkan **phone hotspot** (kalau belum) dan pastikan laptop auto-connect ke `<YOUR_WIFI_SSID>`.  
   Semak IP laptop: `ipconfig` → Wi-Fi mesti **10.231.228.246**. Jika berubah, lihat Bahagian 6.
2. Double-click shortcut Desktop **`Start ZeroTrustGuard Demo`** (jalankan `C:\Users\nikni\lab_esp32\start-all.ps1`).  
   Skrip ini akan:
   - pastikan servis Windows `MySQL84`, `mosquitto`, `VMware NAT Service` hidup,
   - hidupkan VM Ubuntu (`vmrun`) jika belum dan tunggu `192.168.50.10`,
   - hidupkan Mobius, nginx, InfluxDB, Node-RED, Grafana, dashboard :8090 (skip jika sudah hidup),
   - terus jalankan `check-system.ps1`.
3. Tunggu output berakhir dengan:
   ```
   RESULT: OK=15  WARN=0  FAIL=0
   SYSTEM READY FOR DEMO
   ```
   Jika ada `[FAIL]`, betulkan ikut Bahagian 5 sebelum mula demo.
4. (Disyorkan) Buka dalam browser:  
   - Dashboard: http://127.0.0.1:8090  
   - Grafana: http://127.0.0.1:3000  
   - MySQL Workbench (connection `ZeroTrustGuard Mobius`)  
   - Folder VM di VMware Workstation (biar nampak VM hidup untuk tunjuk pensyarah)

---

## 3. Aliran demo (cadangan 15–20 minit)

### Langkah 1 — Pengenalan & seni bina (1–2 min)
- Tunjuk ESP32 fizikal + label sensor: **DHT11 (GPIO14)**, **HC-SR04 (TRIG5/ECHO17)**, **IR (GPIO4)**, **LED hijau/kuning/merah (18/19/23)**, **buzzer (21)**, **butang tamper (13)**.
- Terangkan: ESP32 = sensor + tamper alarm; enforcement di **Mosquitto (mTLS+ACL)** dan **Mobius (ACP)**; monitoring di Windows.
- Sebut trust boundary: IoT network (hotspot) → gateway zone (Ubuntu VM) → server zone (Windows).

### Langkah 2 — Tunjuk data live (3–4 min)
1. Buka **dashboard custom** http://127.0.0.1:8090:
   - Banner hijau `SYSTEM SECURE`; KPI: state SECURE, temp ~33 °C, humidity ~55%, distance, IR CLEAR, last telemetry 0s.
   - Tunjuk graf Live Sensor History bergerak setiap 3 saat.
   - Tunjuk **Services Status** (7 servis UP), **oneM2M/MySQL Resources** (AE/CNT/ACP/SUB/CIN), **Recent Readings**, **oneM2M API Access Log** (`cn=bridge, origin=Cbridge, POST /Mobius/sensor01/telemetry, 201/2001`).
2. Buka **MySQL Workbench** dan run:
   ```sql
   USE mobiusdb;
   SELECT * FROM v_sensor_latest;
   SELECT device, temp_c, humidity, distance_cm, ir, state, tamper, reading_time, creator
   FROM v_sensor_telemetry WHERE device='sensor01' ORDER BY ts_epoch DESC LIMIT 15;
   SELECT (SELECT COUNT(*) FROM ae) ae, (SELECT COUNT(*) FROM cnt) cnt, (SELECT COUNT(*) FROM acp) acp,
          (SELECT COUNT(*) FROM sub) sub, (SELECT COUNT(*) FROM cin) cin;
   ```
   Jelaskan: ESP32 → MQTT → bridge → Mobius → `cin` (JSON) → view parse jadi kolum. `sensor02b` = data simulator lama.
3. (Optional) Tunjuk Serial Monitor ESP32 (`[PUB OK] secure dist=.. ir=CLEAR temp=..`).

### Langkah 3 — Grafana + RBAC (2–3 min)
1. Login `secadmin` / `CHANGE_ME_GRAFANA_PASSWORD` → dashboard **“grp3 IoT Security Centre”** (`grp3-security`) — tunjuk panel telemetry, rates, alerts, security events.
2. (Optional RBAC) Logout → login `operator` / `CHANGE_ME_OPERATOR_PASSWORD` → cuba edit/save dashboard → **403 Forbidden** (Viewer read-only).

### Langkah 4 — Demo keselamatan LIVE (5–8 min)
**A. Tamper fizikal (paling menarik):**
1. Tekan **butang GPIO13** pada ESP32 → LED merah + buzzer.
2. Dalam dashboard :8090 → banner merah **`TAMPER / ROGUE STATE`**, state `ROGUE`, KPI IR OBSTACLE, alert **`physical-tamper`** muncul (Influx).
3. MySQL Workbench → Run semula `v_sensor_telemetry` → baris terbaru `state=rogue`, `tamper=true`, `ir=1`.
4. Tekan butang lagi → kembali `secure`, LED hijau.

**B. Sensor anomali:**
- Halang IR / dekatkan objek < 6 cm → LED kuning, state `warning` (di Grafana jika implausible).
- Halang IR **dan** jarak < 3 cm → LED merah + buzzer, state `rogue`.

**C. MQTT tanpa sijil client (mesti ditolak):**
```powershell
& "C:\Program Files\mosquitto\mosquitto_pub.exe" -h 10.231.228.246 -p 8883 -t campus/sensor01/telemetry -m "test"
```
→ `Error: protocol error` (exit 14). Event `mqtt_tls_fail` dalam dashboard Gateway Events.

**D. ACL — peranti cuba tulis topik peranti lain (mesti ditolak):**
```powershell
& "C:\Program Files\mosquitto\mosquitto_pub.exe" -h 10.231.228.246 -p 8883 `
  --cafile C:\Users\nikni\pki\ca.crt --cert C:\Users\nikni\pki\sensor01.crt --key C:\Users\nikni\pki\sensor01.key `
  -t campus/sensor02/telemetry -m "test" -q 1
```
→ Broker log `Denied PUBLISH`; event **`mqtt_acl_deny`** dalam dashboard/Grafana; tiada data masuk Mobius. (Nota: `mosquitto_pub` boleh keluar exit 0 kerana PUBACK QoS1 — bukti penolakan ada dalam dashboard/event, bukan exit code.)

**E. oneM2M — nginx origin binding + ACP (lengkap dalam Seksyen 8.6):**
```powershell
python C:\Users\nikni\lab_esp32\demo_tests\onem2m_checks.py
```
→ tanpa cert 400; cert dashboard + origin palsu 403; Cdashboard POST (ACP) 403/4103; Cdashboard read 200/2000; port 7579 tak boleh dicapai terus.

> Semua command manual Zero-Trust (MQTT tanpa cert, cert revoked, hostname mismatch, ACL, port, SSH, RBAC) ada dalam **Seksyen 8** di bawah.

### Langkah 5 — Penutup (1 min)
- Ringkaskan Zero-Trust: **identity per device (X.509 mTLS + CRL)**, **least privilege (ACL + oneM2M ACP + nginx origin binding)**, **segmentation (host-only VMnet + ufw)**, **monitoring & audit (logshipper, Node-RED rules, InfluxDB, Grafana, dashboard)**, **tamper detection fizikal**.
- Sebut had/future work: hash-chain audit log, MFA, ESP32 secure boot/flash encryption, rate limiting/HA (Lab 6 TH-10/12/14/16).

---

## 4. Selepas demo
- Servis boleh dibiarkan hidup; untuk hentikan dashboard web sahaja guna `C:\IoT\monitoring\dashboard\stop-dashboard.cmd`.
- Jangan lupa **ON semula Avast Firewall** selepas demo (atau tambah allow rule `vmnat.exe` / TCP 8883 kekal).

---

## 5. Troubleshooting cepat

| Gejala | Punca biasa | Penyelesaian |
|---|---|---|
| Dashboard banner `NO FRESH TELEMETRY` | ESP32 tak connect / IP laptop berubah / Avast block / USB tercabut | Jalankan `check-system.ps1`; lihat bahagian FAIL; semak Serial Monitor COM4 115200 |
| `check-system` FAIL `Firmware MQTT_HOST != laptop IP` | Hotspot bagi IP baru | Bahagian 6 |
| FAIL `Server cert SAN missing IP` | IP baru | Reissue sijil (Bahagian 6) |
| FAIL `Windows Firewall rule ...` | Subnet baru | Tambah subnet (Bahagian 6) |
| Semua port FAIL selepas restart | Belum jalankan `Start ZeroTrustGuard Demo` | Jalankan shortcut Desktop; tunggu 2–3 min |
| Grafana/Mobius tak hidup | Port sudah dipakai proses zombie / log error | Lihat `C:\IoT\monitoring\grafana_err.log`, `C:\IoT\monitoring\mobius_err.log`; `check-system.ps1` |
| VM tak reachable | VM belum start | Buka VMware Workstation → Ubuntu 64-bit 2 → Power on; atau `start-all.ps1` cuba `vmrun` |
| MySQL `db.connect No Connection` | Dua proses mysqld | Jalankan `C:\IoT\Mobius\clean-start-mysql.cmd` (CMD) |
| Alert `rate-anomaly` muncul sekali-sekala | Welford baseline menyesuaikan dengan 1 Hz | Normal; bukan kegagalan sistem |

---

## 6. Kalau tukar Wi-Fi / hotspot beri IP laptop BARU

Perubahan diperlukan (semua mesti sepadan):
1. **`secrets.h`** → `WIFI_SSID`, `WIFI_PASS`, `MQTT_HOST` = IP laptop baru.
2. **Sijil server VM** → tambah IP laptop baru dalam SAN, deploy ke VM (restart mosquitto).
3. **Windows Firewall rule** `MQTT-TLS-8883-ESP32` → tambah subnet baru.
4. **Compile + upload** firmware ke ESP32 (COM4).

> Nota penting: edit `secrets.h`/`.ino` dan **Save sahaja TIDAK mengubah ESP32** — nilai itu dikompil ke dalam firmware. Kena **compile + flash semula**.
> Selepas edit: `arduino-cli compile --fqbn esp32:esp32:esp32 --output-dir C:\Users\nikni\lab_esp32\build "C:\Users\nikni\Documents\Project Arduino\iot-project"`  
> `arduino-cli upload -p COM4 -b esp32:esp32:esp32:UploadSpeed=230400 --input-dir C:\Users\nikni\lab_esp32\build`

---

## 7. Status kesiapan projek (semakan 17 Dec 2026)

**Siap 100% untuk demo teras:** ESP32 fizikal → MQTT mTLS → bridge → Mobius → MySQL → Node-RED/Influx → Grafana; dashboard custom; alert `physical-tamper`, `rate-anomaly`, `implausible-value`, `acp-changed`, `auth-bruteforce`; RBAC Grafana; Workbench views; skrip start/check.

**Optional (bukan penghalang demo):**
- Cleanup AE lama `bulb1` / `bulb2` dalam Mobius (kosmetik; perlu origin superuser direct loopback).
- Tambah panel Grafana khusus `humidity`/`ir`/`tamper`/`state` (dashboard custom sudah papar).
- Backup `mysqldump mobiusdb` sebelum demo (safety).
- Kemas laporan Lab 7 + Mini Project dengan screenshot terbaru (ESP32 fizikal, Workbench views, dashboard, alert tamper).

---

## 8. Manual Zero-Trust test commands (semua dah diuji 17 Dec 2026)

Jalankan dalam **PowerShell** di laptop. Jika IP laptop berubah, tukar `10.231.228.246` kepada IP semasa (`ipconfig` / `check-system.ps1`).

### 8.1 MQTT — tanpa sijil client (mesti ditolak)
```powershell
& "C:\Program Files\mosquitto\mosquitto_pub.exe" -h 10.231.228.246 -p 8883 `
  -t campus/sensor01/telemetry -m "test"
```
**Dijangka:** `Error: protocol error` (exit 14). Mesej tak masuk broker; dashboard Gateway Events → `mqtt_tls_fail`.

### 8.2 MQTT — sijil REVOKED sensor02 (CRL) mesti ditolak
```powershell
& "C:\Program Files\mosquitto\mosquitto_pub.exe" -h 10.231.228.246 -p 8883 `
  --cafile C:\Users\nikni\pki\ca.crt --cert C:\Users\nikni\pki\sensor02.crt --key C:\Users\nikni\pki\sensor02.key `
  -t campus/sensor02/telemetry -m "test"
```
**Dijangka:** `Error: The connection was lost` (exit 7) — broker tolak sebab sijil dalam CRL. Event `mqtt_tls_fail`.

### 8.3 MQTT — server identity check (SAN mismatch)
```powershell
& "C:\Program Files\mosquitto\mosquitto_pub.exe" -h 127.0.0.1 -p 8883 `
  --cafile C:\Users\nikni\pki\ca.crt --cert C:\Users\nikni\pki\sensor01.crt --key C:\Users\nikni\pki\sensor01.key `
  -t campus/sensor01/telemetry -m "test"
```
**Dijangka:** `Error: protocol error` (exit 14) — `127.0.0.1` tiada dalam SAN sijil server (SAN ada `10.231.228.246`). Tunjuk client sahkan identiti server.

### 8.4 MQTT — ACL: sensor01 cuba tulis topik sensor02
```powershell
& "C:\Program Files\mosquitto\mosquitto_pub.exe" -h 10.231.228.246 -p 8883 `
  --cafile C:\Users\nikni\pki\ca.crt --cert C:\Users\nikni\pki\sensor01.crt --key C:\Users\nikni\pki\sensor01.key `
  -t campus/sensor02/telemetry -m "test" -q 1
```
**Dijangka:** `mosquitto_pub` mungkin exit 0 (PUBACK QoS1 dihantar), **tetapi** broker log `Denied PUBLISH ... campus/sensor02/telemetry`; dashboard Gateway Events → **`mqtt_acl_deny`** (source: VM, detail termasuk topik); tiada rekod baharu untuk sensor02 dalam Mobius.
Semak log broker VM:
```powershell
& "C:\Windows\System32\OpenSSH\ssh.exe" nikaiman@192.168.50.10 "tail -n 30 /var/log/mosquitto/mosquitto.log | grep -i 'Denied PUBLISH'"
```

### 8.5 Gateway VM — port 1883 tutup, 8883 buka
```powershell
Test-NetConnection 192.168.50.10 -Port 1883 -InformationLevel Quiet   # False
Test-NetConnection 192.168.50.10 -Port 8883 -InformationLevel Quiet   # True
```
Optional (jika `nmap` dalam PATH, dari Lab 4):
```powershell
nmap -Pn -p 22,1883,3306,7579,8443,8883,8884 192.168.50.10
```
**Dijangka:** 22 open, 8883 open, 8884 open; 1883 closed, 3306 closed, 7579 closed.

> Nota: laptop sendiri ada **Windows Mosquitto 1883** (allow_anonymous, untuk notifikasi dalaman Mobius). Jangan uji "laptop:1883 tutup" — ia servis berasingan. Hardening pilihan: bind Windows Mosquitto ke `127.0.0.1` (future work T-03).

### 8.6 oneM2M — nginx mTLS, origin binding, ACP, port 7579
```powershell
python C:\Users\nikni\lab_esp32\demo_tests\onem2m_checks.py
```
**Output diuji:**
| # | Ujian | Hasil |
|---|---|---|
| 1 | GET `/Mobius` tanpa client cert | `HTTP 400 No required SSL certificate was sent` |
| 2 | Cert `dashboard` + `X-M2M-Origin: Cbridge` | `HTTP 403` (origin binding; tiada X-M2M-RSC) → `cse_origin_mismatch` |
| 3 | Cert `dashboard` + origin `Cdashboard` POST `sensor01/telemetry` | `HTTP 403` + `X-M2M-RSC=4103` `{"m2m:dbg":"ACCESS DENIED"}` (ACP: Cdashboard tiada CREATE) |
| 4 | Cert `dashboard` + origin `Cdashboard` GET latest CIN | `HTTP 200` / `X-M2M-RSC=2000` (R+DISC dibenarkan) |
| 5 | Sambungan terus Mobius `:7579` melalui IP laptop | gagal / timeout (`connect_ex=10035`) — Mobius bind `127.0.0.1` sahaja |

### 8.7 SSH gateway — login password ditolak (key-only)
```powershell
& "C:\Windows\System32\OpenSSH\ssh.exe" -o BatchMode=yes -o PubkeyAuthentication=no nikaiman@192.168.50.10 "echo test"
```
**Dijangka:** `nikaiman@192.168.50.10: Permission denied (publickey).` (exit 255). Jangan ulang >5 kali (fail2ban ban 30 minit).

### 8.8 Grafana RBAC (Viewer tak boleh edit)
1. Login `secadmin` / `CHANGE_ME_GRAFANA_PASSWORD` → Admin.
2. Logout → login `operator` / `CHANGE_ME_OPERATOR_PASSWORD` (Viewer) → buka dashboard `grp3-security` → cuba edit/save → **403 Forbidden**.
3. Login balik `secadmin`.

### 8.9 Tamper fizikal
Tekan butang GPIO13 ESP32 → LED merah + buzzer → dashboard banner `TAMPER / ROGUE STATE`, alert `physical-tamper`; Workbench `state=rogue`, `tamper=true`. Tekan lagi → `secure`.

---

## 9. MySQL Workbench — query untuk view databases & data

Sambung connection **`ZeroTrustGuard Mobius`** (127.0.0.1:3306, root, mobiusdb). Di panel kiri: **Schemas → mobiusdb → Tables / Views → klik kanan → Select Rows**.

```sql
-- Senarai database & objek
SHOW DATABASES;
USE mobiusdb;
SHOW FULL TABLES;              -- Tables + Views

-- View sensor (paling berguna untuk demo)
SELECT * FROM v_sensor_latest;

SELECT device, temp_c, humidity, distance_cm, ir, state, tamper,
       reading_time, ts_epoch, seq, creator
FROM v_sensor_telemetry
WHERE device = 'sensor01'
ORDER BY ts_epoch DESC
LIMIT 20;

-- Statistik bacaan
SELECT device, COUNT(*) AS readings,
       MIN(reading_time) AS first_reading,
       MAX(reading_time) AS last_reading
FROM v_sensor_telemetry
GROUP BY device;

-- Rekod rogue / tamper sahaja
SELECT device, temp_c, humidity, distance_cm, ir, state, tamper, reading_time
FROM v_sensor_telemetry
WHERE tamper = 'true'
ORDER BY ts_epoch DESC
LIMIT 20;

-- oneM2M resources (Mobius)
SELECT ri AS ae_path, aei, api FROM ae;
SELECT ri AS container_path, cr AS creator FROM cnt;
SELECT ri AS acp_path, LEFT(pv, 160) AS privileges FROM acp;
SELECT ri AS subscription_path, pi, nu, cr FROM sub;
SELECT COUNT(*) AS total_cin FROM cin;

-- Telemetry mentah (JSON) terkini dalam CIN
SELECT ri, con
FROM cin
WHERE pi = '/Mobius/sensor01/telemetry'
ORDER BY ri DESC
LIMIT 5;

-- Audit ACP (Lab 6 TH-04 / audit trail)
SELECT id, ts, op, ri, ty, origin, cr
FROM acp_audit
ORDER BY id DESC
LIMIT 20;

SELECT op, COUNT(*) AS jumlah FROM acp_audit GROUP BY op;

-- Ringkasan objek oneM2M
SELECT (SELECT COUNT(*) FROM ae)  AS ae,
       (SELECT COUNT(*) FROM cnt) AS cnt,
       (SELECT COUNT(*) FROM acp) AS acp,
       (SELECT COUNT(*) FROM sub) AS sub,
       (SELECT COUNT(*) FROM cin) AS cin;
```

---

## 10. Di mana semua log / data disimpan?

**MySQL Workbench hanyalah *client* paparan — ia tidak menyimpan log projek.** Data sebenar tersimpan di lokasi berikut:

| Data / log | Lokasi sebenar | Cara lihat |
|---|---|---|
| oneM2M resources (AE, container, ACP, subscription), CIN telemetry JSON, `acp_audit` | **MySQL 8.4** `mobiusdb` di Windows (`127.0.0.1:3306`) | MySQL Workbench / dashboard `:8090` |
| View bacaan sensor berkolum (`temp_c, humidity, distance_cm, ir, state, tamper`) | MySQL views `v_sensor_telemetry`, `v_sensor_latest` | MySQL Workbench / dashboard |
| Security events (`secvevents`: `mqtt_tls_fail`, `mqtt_acl_deny`, `fw_block`, `ssh_fail`, `f2b_ban`, `cse_denied`, …) | **InfluxDB** bucket `security` (Windows `127.0.0.1:8086`) | Grafana `:3000`, dashboard `:8090`, `fluxq.py` |
| Alerts (`auth-bruteforce`, `physical-tamper`, `rate-anomaly`, `implausible-value`, `acp-changed`) | InfluxDB `security` measurement `alerts` | Grafana / dashboard |
| Telemetry time-series (`telemetry`) & rate (`rates`) | InfluxDB `security` (retention 30 hari) | Grafana / dashboard |
| Log mentah Mosquitto gateway | Ubuntu VM: `/var/log/mosquitto/mosquitto.log` | `ssh nikaiman@192.168.50.10` |
| Log SSH / UFW / fail2ban / journal | Ubuntu VM: `journalctl` (systemd journal) | `ssh nikaiman@192.168.50.10 "journalctl ..."` |
| Log kemasukan `logshipper` | Dihantar ke MQTT `secmon/<host>/events` → Node-RED → InfluxDB `secvevents` | Dashboard Gateway Events / Grafana |
| Log akses oneM2M API (nginx mTLS, JSON) | `C:\IoT\nginx\logs\onem2m.json` (tail 12 baris dipapar di dashboard) | Dashboard / buka fail |
| Log servis monitoring | `C:\IoT\monitoring\*.log` (grafana, influx, nodered, mobius, dashboard) | Buka fail teks |
| Log gateway events (debug Node-RED) | Node-RED debug sidebar / `nodered.log` | UI Node-RED `127.0.0.1:1880` |

> Ringkas untuk pensyarah: **telemetry & oneM2M → MySQL (Workbench); security logs & alerts → InfluxDB (Grafana/dashboard); log mentah sistem → fail/log VM Ubuntu + `onem2m.json` nginx.**
