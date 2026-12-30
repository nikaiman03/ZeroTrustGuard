$ErrorActionPreference = "Stop"
$log = "C:\Users\nikni\lab_esp32\setup_host_network.log"
Start-Transcript -Path $log -Force | Out-Null
try {
  $nat = "C:\ProgramData\VMware\vmnetnat.conf"
  Copy-Item $nat "$nat.bak_esp32" -Force
  $c = Get-Content $nat -Raw
  if ($c -notmatch '(?m)^8883\s*=') {
    $c = $c -replace '\[incomingtcp\]', "[incomingtcp]`r`n8883 = 192.168.24.131:8883"
    Set-Content -Path $nat -Value $c -NoNewline -Encoding ASCII
    Write-Output "Added NAT forward 8883 -> 192.168.24.131:8883"
  } else { Write-Output "NAT forward already present" }
  Restart-Service "VMware NAT Service"
  Start-Sleep -Seconds 3
  Get-Service "VMware NAT Service" | Format-Table Name,Status
  $rule = Get-NetFirewallRule -DisplayName "MQTT-TLS-8883-ESP32" -ErrorAction SilentlyContinue
  if ($rule) { Remove-NetFirewallRule -DisplayName "MQTT-TLS-8883-ESP32" -ErrorAction SilentlyContinue }
  New-NetFirewallRule -DisplayName "MQTT-TLS-8883-ESP32" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8883 -RemoteAddress 192.168.1.0/24,192.168.137.0/24 -Profile Any | Format-Table DisplayName,Enabled,Action
  Start-Sleep -Seconds 2
  Get-NetTCPConnection -State Listen -LocalPort 8883 -ErrorAction SilentlyContinue | Format-Table LocalAddress,LocalPort,OwningProcess
  Write-Output "DONE_HOST_NETWORK"
} catch { Write-Output ("ERROR: " + $_.Exception.Message) }
Stop-Transcript | Out-Null
