$ErrorActionPreference = "Continue"
$log = "C:\Users\nikni\lab_esp32\clean_mysql.log"
Start-Transcript -Path $log -Force | Out-Null
Write-Output "Before: $((Get-Process mysqld -ErrorAction SilentlyContinue | Measure-Object).Count) mysqld"
Stop-Service MySQL84 -Force -ErrorAction SilentlyContinue
Get-Process mysqld -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 3
Get-Process mysqld -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Service MySQL84 -ErrorAction SilentlyContinue
$t0=Get-Date; while(((Get-Date)-$t0).TotalSeconds -lt 30){ if(Get-NetTCPConnection -State Listen -LocalPort 3306 -ErrorAction SilentlyContinue){ break }; Start-Sleep -Milliseconds 500 }
Write-Output "After: $((Get-Process mysqld -ErrorAction SilentlyContinue | Measure-Object).Count) mysqld"
Get-NetTCPConnection -State Listen -LocalPort 3306 -ErrorAction SilentlyContinue | Format-Table LocalAddress,LocalPort,OwningProcess
Stop-Transcript | Out-Null
