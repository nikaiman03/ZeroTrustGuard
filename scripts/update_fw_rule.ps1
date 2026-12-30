$ErrorActionPreference = "Stop"
$log = "C:\Users\nikni\lab_esp32\update_fw_rule.log"
Start-Transcript -Path $log -Force | Out-Null
try {
  Set-NetFirewallRule -DisplayName "MQTT-TLS-8883-ESP32" -RemoteAddress @("10.103.110.0/24","10.239.234.0/24","10.231.228.0/24","192.168.0.0/24","192.168.1.0/24","192.168.137.0/24")
  Get-NetFirewallRule -DisplayName "MQTT-TLS-8883-ESP32" | Get-NetFirewallAddressFilter | Format-List RemoteAddress
  Write-Output "FW_RULE_UPDATED"
} catch { Write-Output ("ERROR: " + $_.Exception.Message) }
Stop-Transcript | Out-Null
