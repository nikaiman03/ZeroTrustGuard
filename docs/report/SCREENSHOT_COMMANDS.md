# ZeroTrustGuard — Manual Screenshot Checklist (Report Sections 3, 5, 6, 7)

Auto-captured screenshots already embedded in the report:

| Figure | File | Captured |
|---|---|---|
| 5.1 | `figures/fig5_security_events.png` (ACL deny + event feed + cert inventory + device inventory, Lab 7) | from Lab 7 evidence |
| 6.1 | `figures/fig_grafana_dashboard.png` (live Grafana, 30 Dec 2026) | auto (Chrome headless + CDP) |
| 6.2 | `figures/fig_custom_dashboard.png` (live custom dashboard 8090, 30 Dec 2026) | auto (Chrome headless) |
| 6.3 | `figures/fig6_attack_panels.png` (recent alerts, auth failures, access denials, message rate) | from Lab 7 evidence |
| 3.1 | `figures/fig3_lab1_placeholder.png` | **placeholder — replace with Lab 1 originals** |

Save manual captures into:

```
C:\Users\nikni\lab_esp32\final_report\manual_figs\
```

Quick method: `Win + Shift + S` → drag the region/window → save with the filename below.
Full-screen PowerShell fallback (run it while the target window is visible):

```powershell
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
$bmp.Save("C:\Users\nikni\lab_esp32\final_report\manual_figs\screen.png", [System.Drawing.Imaging.ImageFormat]::Png)
```

---

## A. Lab 1 evidence (Section 3, Figure 3.1) — originals needed

The Lab 1 originals are not on disk anymore. Find them from the Lab 1 submission / group chat and replace the 7 placeholder boxes in Figure 3.1:

`A_sub_all.png` · `lab1_plain_mqtt.pcapng` · `injection.png` · `spoof_origin.png` · `nmap_gateway.txt` / `nmap_server.txt` · `sketch_review.png` · `conf_json.png`

(If they cannot be recovered, take a re-capture of the equivalent *current* negative test instead and label it as such.)

---

## B. Ubuntu VM terminal screenshots (run in the VM terminal, or SSH)

| Filename | Command to run | What it proves |
|---|---|---|
| `fig_man_ufw.png` | `sudo ufw status verbose` | default deny, 22 from 192.168.50.0/24, 8883/8884, deny 192.168.50.50 |
| `fig_man_fail2ban.png` | `sudo fail2ban-client status sshd` | fail2ban sshd jail active (banned list after A7 test) |
| `fig_man_mosquitto_log.png` | `sudo tail -n 25 /var/log/mosquitto/mosquitto.log` | mTLS publishes from `esp32-sensor01`, `secmon/.../events` from logshipper, TLS failures |
| `fig_man_ports.png` | `ss -tlnp \| grep -E ':(22\|1883\|8883\|8884)\\b'` | only 22, 8883, 8884 listening; 1883 closed |
| `fig_man_mosquitto_conf.png` | `sudo cat /etc/mosquitto/conf.d/lab3-secure.conf` | 8883: TLS 1.2, require_certificate, use_identity_as_username, allow_anonymous false, crlfile |
| `fig_man_acl.png` | `sudo cat /etc/mosquitto/acl` | ACL pattern `campus/%u/telemetry`, bridge/dashboard/logshipper rules |
| `fig_man_crl.png` | `sudo openssl crl -in /etc/mosquitto/certs/crl.pem -noout -lastupdate -nextupdate` | CRL active, next update date |
| `fig_man_services.png` | `systemctl status mosquitto bridge logshipper --no-pager -l` | all three services active/running |
| `fig_man_bridge_log.png` | `sudo journalctl -u bridge -n 10 --no-pager` | `[bridge] campus/sensor01/telemetry -> POST ... 201 rsc=2001` |

Optional live ACL-denial evidence (do this only if the demo has not ended):

```bash
# sensor01 certificate tries to publish to sensor02's topic (must be denied)
mosquitto_pub -h gw.grp3.lab -p 8883 --cafile ~/pki/ca.crt --cert ~/pki/sensor01.crt \
  --key ~/pki/sensor01.key -t campus/sensor02/telemetry -m '{"test":1}'
sudo tail -n 10 /var/log/mosquitto/mosquitto.log
```

Expected: `Denied PUBLISH from ... 'campus/sensor02/telemetry'` and an `mqtt_acl_deny` event in the security event feed.

To demonstrate fail2ban banning (optional, A7):

```bash
# 5 bad SSH attempts from host 192.168.50.1, then check status
ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password -o NumberOfPasswordPrompts=1 wronguser@192.168.50.10
sudo fail2ban-client status sshd
# unban the admin IP afterwards!
sudo fail2ban-client set sshd unbanip 192.168.50.1
```

---

## C. Windows host screenshots

| Filename | Command / action | What it proves |
|---|---|---|
| `fig_man_check_system.png` | PowerShell: `powershell -ExecutionPolicy Bypass -File C:\Users\nikni\lab_esp32\check-system.ps1` | `RESULT: OK=15 WARN=0 FAIL=0`, live telemetry row |
| `fig_man_mysql_latest.png` | MySQL Workbench: `USE mobiusdb; SELECT device, temp_c, humidity, distance_cm, ir, ir_status, state, tamper, reading_time FROM v_sensor_latest;` | physical reading stored in Mobius/MySQL = dashboard reading |
| `fig_man_acp.png` | PowerShell one-liner below | ACP `acp-telemetry` with `Cbridge acop 1`, `Cdashboard acop 34`, `CAdmin acop 63` |
| `fig_man_nginx_log.png` | PowerShell: `Get-Content C:\IoT\nginx\logs\onem2m.json -Tail 12` | 201 / rsc 2001 from `cn=bridge, origin=Cbridge`; 403 on origin mismatch |
| `fig_man_oled_button.png` | Press the physical button while photographing the board: red LED + buzzer ON, OLED 2×2 grid showing live Temp/Hum/Dist/IR, Serial Monitor shows `[TAMPER] Manual rogue mode = ON` | physical tamper + local fail-safe + OLED real-time physical readings |
| `fig_man_serial_oled.png` | Arduino IDE Serial Monitor 115200: `[OLED] SSD1306 128x64 ready (SDA=26 SCL=27)` and `[TAMPER] Manual rogue mode = ON` | OLED detected and button interrupt works |

ACP PowerShell one-liner:

```powershell
$h = @{ "X-M2M-Origin" = "Sgrp3admin"; "X-M2M-RI" = "r1"; "Accept" = "application/json" }
(Invoke-WebRequest "http://127.0.0.1:7579/Mobius/acp-telemetry" -Headers $h -UseBasicParsing).Content
```

---

## D. Re-run the automatic screenshots (if needed later)

Custom dashboard (no login):

```powershell
& "C:\Program Files\Google\Chrome\Application\chrome.exe" --headless=new --disable-gpu --hide-scrollbars `
  --no-first-run --user-data-dir="C:\Users\nikni\lab_esp32\final_report\chrome-prof2" `
  --window-size=1600,1700 --virtual-time-budget=7000 `
  --screenshot="C:\Users\nikni\lab_esp32\final_report\figures\fig_custom_dashboard.png" http://127.0.0.1:8090/
```

Grafana (needs a login cookie; script already in the folder):

```powershell
# 1) login and get cookie value
$s = $null
Invoke-WebRequest -Uri "http://127.0.0.1:3000/login" -Method POST -ContentType "application/json" `
  -Body '{"user":"secadmin","password":"CHANGE_ME_GRAFANA_PASSWORD"}' -SessionVariable s -UseBasicParsing | Out-Null
$c = ($s.Cookies.GetCookies("http://127.0.0.1:3000") | Where-Object { $_.Name -eq "grafana_session" }).Value
# 2) capture
& "C:\IoT\node-v24.24.0-win-x64\node.exe" "C:\Users\nikni\lab_esp32\final_report\shot_grafana.mjs" $c `
  "C:\Users\nikni\lab_esp32\final_report\figures\fig_grafana_dashboard.png" `
  "http://127.0.0.1:3000/d/grp3-security/grp3-iot-security-centre?orgId=1&from=now-1h&to=now&kiosk" 1600 1500 10000
```

Replace the figure in Word: click the image/placeholder → Insert → Picture → choose the new file; keep the same caption number.
