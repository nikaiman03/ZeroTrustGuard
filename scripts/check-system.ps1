# ZeroTrustGuard grp3 - System health check (read-only)
$ErrorActionPreference = "SilentlyContinue"
$ok = 0; $warn = 0; $fail = 0
function Pass($m) { Write-Host ("[OK]   " + $m) -ForegroundColor Green; $script:ok++ }
function Warn($m) { Write-Host ("[WARN] " + $m) -ForegroundColor Yellow; $script:warn++ }
function Fail($m) { Write-Host ("[FAIL] " + $m) -ForegroundColor Red; $script:fail++ }
function Test-Port([int]$port) { return [bool](Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue) }

Write-Host "================ ZeroTrustGuard health check ================" -ForegroundColor Cyan

# --- Network / secrets / cert match ---
$ssid = (netsh wlan show interfaces | Select-String -Pattern "^\s*SSID\s*:" | Select-Object -First 1).ToString().Split(':')[1].Trim()
$wifiIp = (Get-NetIPAddress -AddressFamily IPv4 -InterfaceAlias "Wi-Fi" -ErrorAction SilentlyContinue | Select-Object -First 1).IPAddress
Write-Host "Wi-Fi SSID : $ssid"
Write-Host "Wi-Fi IP   : $wifiIp"
$sec = Get-Content "C:\Users\nikni\Documents\Project Arduino\iot-project\secrets.h" -Raw
$fSsid = ([regex]::Match($sec, '#define\s+WIFI_SSID\s+"([^"]+)"')).Groups[1].Value
$fHost = ([regex]::Match($sec, '#define\s+MQTT_HOST\s+"([^"]+)"')).Groups[1].Value
if ($fSsid -eq $ssid) { Pass "Firmware SSID matches current Wi-Fi ($fSsid)" } else { Fail "Firmware SSID '$fSsid' != current Wi-Fi '$ssid' (need edit secrets.h + reflash)" }
if ($fHost -eq $wifiIp) { Pass "Firmware MQTT_HOST matches laptop IP ($fHost)" } else { Fail "Firmware MQTT_HOST '$fHost' != laptop IP '$wifiIp' (need edit secrets.h + reflash)" }
$san = & "C:\Program Files\OpenSSL-Win64\bin\openssl.exe" x509 -in "C:\Users\nikni\pki\server.crt" -noout -ext subjectAltName 2>$null | Out-String
if ($san -match [regex]::Escape($wifiIp)) { Pass "Server cert SAN includes $wifiIp" } else { Fail "Server cert SAN missing $wifiIp (reissue + deploy to VM)" }
$rule = Get-NetFirewallRule -DisplayName "MQTT-TLS-8883-ESP32" -ErrorAction SilentlyContinue
if ($rule) {
  $ra = (Get-NetFirewallRule -DisplayName "MQTT-TLS-8883-ESP32" | Get-NetFirewallAddressFilter).RemoteAddress -join ','
  $prefix = ($wifiIp -replace '\.\d+$', '.0/24')
  if ($ra -like "*$prefix*" -or ($ra -replace '/255.255.255.0','') -like "*$($wifiIp -replace '\.\d+$','.0')*") { Pass "Windows Firewall rule allows subnet $prefix" } else { Warn "Firewall rule RemoteAddress ($ra) may not include subnet $prefix" }
} else { Fail "Firewall rule MQTT-TLS-8883-ESP32 missing" }

# --- Gateway VM ---
if (Test-Connection -ComputerName 192.168.50.10 -Count 1 -Quiet) {
  Pass "Ubuntu VM 192.168.50.10 reachable"
  $st = & "C:\Windows\System32\OpenSSH\ssh.exe" -o BatchMode=yes -o ConnectTimeout=6 nikaiman@192.168.50.10 "systemctl is-active mosquitto bridge logshipper | tr '\n' ' '" 2>$null
  if ($st -match "active active active") { Pass "VM services active: mosquitto, bridge, logshipper" } else { Fail "VM services status: $st" }
} else { Fail "Ubuntu VM 192.168.50.10 NOT reachable (start VM in VMware)" }

# --- Windows services / ports ---
$svcs = @(
  @{n="MySQL 8.4"; p=3306},
  @{n="Mobius CSE"; p=7579},
  @{n="nginx mTLS"; p=8443},
  @{n="InfluxDB"; p=8086},
  @{n="Node-RED"; p=1880},
  @{n="Grafana"; p=3000},
  @{n="Dashboard web"; p=8090},
  @{n="VMware NAT MQTT 8883"; p=8883}
)
foreach ($s in $svcs) {
  if (Test-Port $s.p) { Pass ("{0} listening :{1}" -f $s.n, $s.p) } else { Fail ("{0} NOT listening :{1}" -f $s.n, $s.p) }
}
$av = Get-Service "avast! Firewall" -ErrorAction SilentlyContinue
if ($av) { Write-Host "[INFO] Avast Firewall service exists - make sure Avast Firewall shield is OFF or allows vmnat.exe / TCP 8883" -ForegroundColor DarkYellow }

# --- Live telemetry freshness ---
try {
  $r = Invoke-RestMethod -Uri "http://127.0.0.1:8090/api/overview" -TimeoutSec 12
  if ($r.sensor -and $r.sensor.latest) {
    $age = $r.sensor.age_s
    $stTxt = "device={0} temp={1} hum={2} dist={3} ir={4} state={5} tamper={6} age={7}s" -f $r.sensor.latest.device, $r.sensor.latest.temp_c, $r.sensor.latest.humidity, $r.sensor.latest.distance_cm, $r.sensor.latest.ir, $r.sensor.latest.state, $r.sensor.latest.tamper, $age
    if ($age -ne $null -and $age -le 20) { Pass ("Telemetry live: " + $stTxt) } else { Fail ("Telemetry STALE: " + $stTxt + " (check ESP32 power/USB, hotspot, Avast, IP)") }
    if ($r.errors -and $r.errors.Count -gt 0) { Warn ("Dashboard API errors: " + ($r.errors -join " | ")) }
  } else { Fail "No sensor01 data from dashboard API" }
  Write-Host ("[INFO] alerts(24h)={0} recent={1} | events(24h)={2} | nginx tail={3}" -f $r.alert_summary.Count, $r.alerts.Count, $r.event_summary.Count, $r.nginx.Count) -ForegroundColor DarkCyan
} catch { Fail ("Dashboard API not reachable: " + $_.Exception.Message) }

Write-Host ("=============================================================") -ForegroundColor Cyan
Write-Host ("RESULT: OK={0}  WARN={1}  FAIL={2}" -f $ok, $warn, $fail)
if ($fail -eq 0) { Write-Host "SYSTEM READY FOR DEMO" -ForegroundColor Green } else { Write-Host "FIX THE [FAIL] ITEMS ABOVE BEFORE DEMO" -ForegroundColor Red }
