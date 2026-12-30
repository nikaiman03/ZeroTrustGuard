@echo off
netsh advfirewall firewall delete rule name="Mobius 7579" >nul 2>&1
netsh advfirewall firewall delete rule name="Mobius-from-GW" >nul 2>&1
netsh advfirewall firewall delete rule name="Mobius-block-others" >nul 2>&1
netsh advfirewall firewall delete rule name="Grafana-admin-subnet" >nul 2>&1
netsh advfirewall firewall add rule name="Mobius-from-GW" dir=in action=allow protocol=TCP localport=7579 remoteip=192.168.50.10 profile=any > "C:\Users\nikni\lab4\fw_setup_log.txt" 2>&1
netsh advfirewall firewall add rule name="Mobius-block-others" dir=in action=block protocol=TCP localport=7579 remoteip=192.168.24.0/24,192.168.0.0/24 profile=any >> "C:\Users\nikni\lab4\fw_setup_log.txt" 2>&1
netsh advfirewall firewall add rule name="Grafana-admin-subnet" dir=in action=allow protocol=TCP localport=3000 remoteip=192.168.50.0/24 profile=any >> "C:\Users\nikni\lab4\fw_setup_log.txt" 2>&1
netsh advfirewall firewall show rule name="Mobius-from-GW" >> "C:\Users\nikni\lab4\fw_setup_log.txt" 2>&1
netsh advfirewall firewall show rule name="Mobius-block-others" >> "C:\Users\nikni\lab4\fw_setup_log.txt" 2>&1
netsh advfirewall firewall show rule name="Grafana-admin-subnet" >> "C:\Users\nikni\lab4\fw_setup_log.txt" 2>&1
echo DONE >> "C:\Users\nikni\lab4\fw_setup_log.txt"
