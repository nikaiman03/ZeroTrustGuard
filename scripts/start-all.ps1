# ZeroTrustGuard grp3 - Start all services (idempotent)
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File C:\Users\nikni\lab_esp32\start-all.ps1
$ErrorActionPreference = "Continue"
$log = "C:\Users\nikni\lab_esp32\start-all.log"
function Log($m) {
  $line = "[{0}] {1}" -f (Get-Date).ToString("HH:mm:ss"), $m
  Write-Host $line
  Add-Content -Path $log -Value $line -Encoding ASCII
}
function Test-Port([int]$port) {
  return [bool](Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue)
}
function Wait-Port([int]$port, [int]$timeout = 60) {
  $t0 = Get-Date
  while (((Get-Date) - $t0).TotalSeconds -lt $timeout) {
    if (Test-Port $port) { return $true }
    Start-Sleep -Milliseconds 700
  }
  return $false
}
function Test-HostPing($ip) {
  try { return (Test-Connection -ComputerName $ip -Count 1 -Quiet -ErrorAction SilentlyContinue) } catch { return $false }
}

Log "=== ZeroTrustGuard start-all ==="

# 1) Windows automatic services
foreach ($svc in @("MySQL84", "mosquitto", "VMware NAT Service")) {
  $s = Get-Service -Name $svc -ErrorAction SilentlyContinue
  if (-not $s) { Log "Service $svc NOT FOUND"; continue }
  if ($s.Status -ne "Running") {
    try { Start-Service -Name $svc -ErrorAction Stop; Log "Started service $svc" }
    catch { Log "WARN could not start $svc (need admin?): $($_.Exception.Message)" }
  } else { Log "Service $svc already running" }
}

# 2) Ubuntu VM (gateway)
if (-not (Test-HostPing "192.168.50.10")) {
  $vmrun = "C:\Program Files\VMware\VMware Workstation\vmrun.exe"
  $vmx = "C:\Users\nikni\Documents\Virtual Machines\Ubuntu 64-bit 2\Ubuntu 64-bit 2.vmx"
  if ((Test-Path $vmrun) -and (Test-Path $vmx)) {
    Log "Starting Ubuntu VM via vmrun..."
    try { & $vmrun start $vmx nogui 2>&1 | Out-Null } catch { Log "WARN vmrun: $($_.Exception.Message)" }
  } else { Log "WARN vmrun/vmx not found" }
  $t0 = Get-Date
  while (((Get-Date) - $t0).TotalSeconds -lt 90) {
    if (Test-HostPing "192.168.50.10") { break }
    Start-Sleep -Seconds 2
  }
}
if (Test-HostPing "192.168.50.10") {
  Log "Ubuntu VM reachable (192.168.50.10)"
  $ssh = "C:\Windows\System32\OpenSSH\ssh.exe"
  try {
    $st = & $ssh -o BatchMode=yes -o ConnectTimeout=6 nikaiman@192.168.50.10 "systemctl is-active mosquitto bridge logshipper | tr '\n' ' '" 2>&1
    Log "VM services (mosquitto bridge logshipper): $st"
  } catch { Log "WARN ssh check failed: $($_.Exception.Message)" }
} else { Log "WARN Ubuntu VM still not reachable - start it manually in VMware Workstation" }

# 3) Mobius (oneM2M CSE) - single instance only, retry if transient DB error
if (-not (Test-Port 7579)) {
  $mobUp = $false
  for ($attempt = 1; $attempt -le 5 -and -not $mobUp; $attempt++) {
    Log "Starting Mobius (attempt $attempt/5)..."
    $mp = Start-Process -FilePath "C:\IoT\node-v24.24.0-win-x64\node.exe" `
      -ArgumentList "-r", "C:\Users\nikni\lab_esp32\mobius_preload.js", "mobius.js", "mysql" `
      -WorkingDirectory "C:\IoT\Mobius" -WindowStyle Hidden `
      -RedirectStandardOutput "C:\IoT\monitoring\mobius.log" -RedirectStandardError "C:\IoT\monitoring\mobius_err.log" -PassThru
    $t0 = Get-Date
    while (((Get-Date) - $t0).TotalSeconds -lt 20) {
      if (Test-Port 7579) { $mobUp = $true; break }
      if ($mp.HasExited) { break }
      Start-Sleep -Milliseconds 500
    }
    if ($mobUp) {
      Log "Mobius UP on 7579 (attempt $attempt)"
    } else {
      $errTail = (Get-Content "C:\IoT\monitoring\mobius_err.log" -Encoding UTF8 -ErrorAction SilentlyContinue | Select-Object -Last 2) -join " | "
      $outTail = (Get-Content "C:\IoT\monitoring\mobius.log" -Encoding UTF8 -ErrorAction SilentlyContinue | Select-Object -Last 3) -join " | "
      Log "Mobius attempt $attempt failed. err: $errTail ; out: $outTail"
      Start-Sleep -Seconds 3
    }
  }
  if (-not $mobUp) { Log "ERROR Mobius did not open 7579 after 5 attempts (see C:\IoT\monitoring\mobius_err.log / mobius.log)" }
} else { Log "Mobius already running on 7579" }

# 4) nginx mTLS reverse proxy (8443)
if (-not (Test-Port 8443)) {
  Log "Starting nginx..."
  Start-Process -FilePath "C:\IoT\nginx\nginx.exe" -ArgumentList "-p", "C:\IoT\nginx", "-c", "conf\nginx.conf" `
    -WorkingDirectory "C:\IoT\nginx" -WindowStyle Hidden | Out-Null
  if (Wait-Port 8443 15) { Log "nginx UP on 8443" } else { Log "ERROR nginx did not open 8443" }
} else { Log "nginx already running on 8443" }

# 5) InfluxDB (8086) via start-influx.cmd
if (-not (Test-Port 8086)) {
  Log "Starting InfluxDB..."
  Start-Process -FilePath "cmd.exe" -ArgumentList "/c", "C:\IoT\monitoring\start-influx.cmd" `
    -WorkingDirectory "C:\IoT\monitoring" -WindowStyle Hidden `
    -RedirectStandardOutput "C:\IoT\monitoring\influx.log" -RedirectStandardError "C:\IoT\monitoring\influx_err.log" | Out-Null
  if (Wait-Port 8086 75) { Log "InfluxDB UP on 8086" } else { Log "ERROR InfluxDB did not open 8086" }
} else { Log "InfluxDB already running on 8086" }

# 6) Node-RED (1880)
if (-not (Test-Port 1880)) {
  Log "Starting Node-RED..."
  Start-Process -FilePath "C:\IoT\node-v24.24.0-win-x64\node.exe" `
    -ArgumentList "C:\IoT\monitoring\node-red\node_modules\node-red\red.js", "--userDir", "C:\IoT\monitoring\nodered-data" `
    -WorkingDirectory "C:\IoT\monitoring" -WindowStyle Hidden `
    -RedirectStandardOutput "C:\IoT\monitoring\nodered.log" -RedirectStandardError "C:\IoT\monitoring\nodered_err.log" | Out-Null
  if (Wait-Port 1880 90) { Log "Node-RED UP on 1880" } else { Log "ERROR Node-RED did not open 1880" }
} else { Log "Node-RED already running on 1880" }

# 7) Grafana (3000)
if (-not (Test-Port 3000)) {
  Log "Starting Grafana..."
  Start-Process -FilePath "C:\IoT\monitoring\grafana-v11.2.0\bin\grafana-server.exe" `
    -ArgumentList "--homepath", "C:\IoT\monitoring\grafana-v11.2.0" `
    -WorkingDirectory "C:\IoT\monitoring\grafana-v11.2.0" -WindowStyle Hidden `
    -RedirectStandardOutput "C:\IoT\monitoring\grafana.log" -RedirectStandardError "C:\IoT\monitoring\grafana_err.log" | Out-Null
  if (Wait-Port 3000 120) { Log "Grafana UP on 3000" } else { Log "ERROR Grafana did not open 3000" }
} else { Log "Grafana already running on 3000" }

# 8) Custom web dashboard (8090)
if (-not (Test-Port 8090)) {
  Log "Starting dashboard server (8090)..."
  Start-Process -FilePath "C:\IoT\node-v24.24.0-win-x64\node.exe" -ArgumentList "server.js" `
    -WorkingDirectory "C:\IoT\monitoring\dashboard" -WindowStyle Hidden `
    -RedirectStandardOutput "C:\IoT\monitoring\dashboard\server.log" -RedirectStandardError "C:\IoT\monitoring\dashboard\server.err.log" | Out-Null
  if (Wait-Port 8090 20) { Log "Dashboard UP on 8090" } else { Log "ERROR dashboard did not open 8090" }
} else { Log "Dashboard already running on 8090" }

Log "=== start-all complete - running health check ==="
Start-Sleep -Seconds 2
& "C:\Users\nikni\lab_esp32\check-system.ps1"
