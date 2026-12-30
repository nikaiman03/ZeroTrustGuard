# Lab 4 Evidence Summary (16 Dec 2026) - grp3

Environment: gateway = Ubuntu VM 192.168.50.10 (ens33 host-only 192.168.50.0/24; ens37 NAT for internet);
server = Windows host 192.168.50.1 (Mobius 7579, MySQL 3306 localhost).

## Part A - Baseline
- nmap -sV -p- 192.168.50.10 (gw_before.txt): open 22, 8883, 8884; 65532 closed
- Lynis before (lynis_before.txt): Hardening index 58; 253 tests; 1 warning FIRE-4590 (firewall not active); 49 suggestions
- ports_before.txt: sshd 22; mosquitto 8883/8884; cupsd 631 (localhost); systemd-resolve 53 (localhost); chronyd 323; avahi-daemon 5353; wsdd 3702 (gvfsd-wsdd user session)
- accounts_before.txt: root, nikaiman (groups: ... sudo ...)

## Part B - Accounts & SSH
- Windows SSH key: C:\Users\nikni\.ssh\id_ed25519 (ed25519, comment nik@grp3); public key in nikaiman ~/.ssh/authorized_keys
- Key login test: ssh nikaiman@192.168.50.10 "echo KEY_LOGIN_OK" -> KEY_LOGIN_OK (no password)
- Named admin accounts: nikaiman (existing personal), danish, haziq, hadi (all in sudo group; new accounts are key-only with --disabled-password); no 'pi' account exists
- /etc/ssh/sshd_config.d/10-hardening.conf:
  PasswordAuthentication no
  PermitRootLogin no
  KbdInteractiveAuthentication no
  MaxAuthTries 3
  LoginGraceTime 30
  AllowGroups sudo
  X11Forwarding no
- sshd -t -> OK; sshd -T: passwordauthentication no, permitrootlogin no, kbdinteractiveauthentication no, maxauthtries 3, logingracetime 30, x11forwarding no, allowgroups sudo
- Password SSH test: ssh -o PubkeyAuthentication=no nikaiman@192.168.50.10 -> Permission denied (publickey).

## Part C - Firewall & brute-force
- ufw: default deny incoming, allow outgoing; allow 22/tcp from 192.168.50.0/24 only; allow 8883/tcp; allow 8884/tcp; logging on (low); active
- /etc/fail2ban/jail.local [sshd]: enabled=true, backend=systemd, maxretry=5, findtime=10m, bantime=30m
- fail2ban active; sshd jail: Currently failed 0, Currently banned 0, Total banned 0

## Part D - Minimise services & patching
- Disabled (--now): avahi-daemon (+avahi-daemon.socket) - no mDNS needed, reduces exposure; bluetooth - no BT hardware; cups + cups-browsed - no printing; ModemManager - no WWAN modem
- Verified: systemctl is-active all -> inactive; ss finds no :631 or :5353 listeners
- unattended-upgrades installed/enabled; /etc/apt/apt.conf.d/20auto-upgrades: Update-Package-Lists "1"; Unattended-Upgrade "1"
- SBOM: sbom_gateway.txt = 1541 packages; sbom_python.txt = /opt/bridge/venv freeze (certifi 2026.11.20, charset-normalizer 3.5.3, idna 3.22, paho-mqtt 2.2.0, requests 2.34.2, urllib3 2.8.1)
- timedatectl: Asia/Kuala_Lumpur (+08); System clock synchronized yes; NTP service active

## Part E - Segment the platform (server = Windows host 192.168.50.1)
Windows Defender Firewall rules (netsh advfirewall, see fw_setup_log.txt):
  Mobius-from-GW        Allow TCP 7579 remote 192.168.50.10   (removed wide rule "Mobius 7579" Allow Any)
  Mobius-block-others   Block TCP 7579 remote 192.168.24.0/24, 192.168.0.0/24
  Grafana-admin-subnet  Allow TCP 3000 remote 192.168.50.0/24 (prep Lab 7)
Test: from gateway (192.168.50.10) GET http://192.168.50.1:7579/Mobius -> HTTP 200;
      bridge service (systemd) POST /Mobius/sensor01/telemetry -> 201 rsc=2001 (readings stored, cin rows increased).
Limitation (documented): guest->host traffic on VMware VMnet adapters is delivered locally by the vmnet driver
(WFP/Windows Firewall does not see/filter/log it: pfirewall.log empty; test python http.server port 9999 reachable from
both 192.168.50.1 and 192.168.24.1). On a separate device host, default-deny inbound + rules above block non-allowed sources.
Simulated-track Docker networks: not applicable (physical track used).

## Part F - RBAC
- System user bridge: home /opt/bridge, shell /usr/sbin/nologin; /opt/bridge owned bridge; bridge.key 600, bridge.crt/ca.crt 644
- /etc/systemd/system/bridge.service: User=bridge; WorkingDirectory=/opt/bridge; ExecStart=/opt/bridge/venv/bin/python /opt/bridge/bridge.py;
  Restart=on-failure; NoNewPrivileges=true; ProtectSystem=strict; ProtectHome=true; enabled + active (running)
- Proof: ps -o user,pid,cmd -p MainPID -> bridge 116955 /opt/bridge/venv/bin/python /opt/bridge/bridge.py
- Journal: [bridge] connected to gw.grp3.lab:8883; subscribed campus/+/telemetry; POST /Mobius/sensor01/telemetry 201 rsc=2001
- Auditor: user auditor; groups adm, users, systemd-journal (NOT sudo); sudo -l -> "I'm sorry auditor, I'm afraid I can't do that";
  can read journal (sudo -u auditor journalctl ... works)

RBAC matrix implemented:
| Role | Identity | Gateway | Broker ACL | Mobius (Lab 5) | Dashboard (Lab 7) |
|---|---|---|---|---|---|
| Device | X.509 cert per device | No login | Write campus/%u/telemetry, read campus/%u/cmd | No direct access (via bridge) | None |
| Bridge service | X.509 cert bridge | Non-root user bridge (systemd) | Read campus/+/telemetry | Create readings in telemetry containers | None |
| Operator | Named user | No login | None | Retrieve and discover | Viewer |
| Platform admin | Named user + SSH key | sudo group | Manage config files | Full via selfPrivileges | Admin |
| Auditor | Named user (auditor) | adm + systemd-journal (read logs) | None | Retrieve ACPs | Viewer of security panels |

Broker ACL (/etc/mosquitto/acl): pattern write campus/%u/telemetry; pattern read campus/%u/cmd;
user bridge topic read campus/+/telemetry; user dashboard read telemetry + secmon/#; user logshipper write secmon/#.
Mosquitto dynamic security plugin: optional extension, not used.

## Part G - Measure again
| Measure | Before | After | Explanation |
|---|---|---|---|
| Open TCP ports (nmap) | 22, 8883, 8884 open (65532 closed) | 22, 8883, 8884 open (65532 filtered) | ufw default-deny drops other ports |
| Lynis hardening index | 58 | 69 | firewall active, services disabled, updates enabled |
| Accounts with login shell | root, nikaiman | root, nikaiman, danish, haziq, hadi, auditor | named admin accounts + auditor; no shared/default accounts; password SSH disabled, AllowGroups sudo |
| Password SSH login possible? | Yes | No (Permission denied (publickey)) | PasswordAuthentication no, KbdInteractive no, AllowGroups sudo |
| Services running (network) | sshd, mosquitto, cupsd, avahi, wsdd | sshd, mosquitto (+ local resolver/chrony, wsdd session) | disabled avahi/bluetooth/cups/cups-browsed/ModemManager |

Evidence files (C:\Users\nikni\lab4): gw_before.txt, gw_after.txt, lynis_before.txt, lynis_after.txt,
ports_before.txt, ports_after.txt, accounts_before.txt, accounts_after.txt, sbom_gateway.txt, sbom_python.txt,
fw_setup_log.txt.
Checkpoint evidence: refused password SSH login, fail2ban sshd status (0 banned), bridge running as bridge user.
Baseline finding F5 marked FIXED (gateway hardening).
