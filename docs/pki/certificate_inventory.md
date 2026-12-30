# Certificate Inventory - grp3 IoT PKI (Lab 3)
Generated: 15 Dec 2026. All certificates: EC P-256, sha256, valid 365 days, expire 15 Dec 2027 GMT.

CA: grp3-IoT-CA (O=UniKL MIIT, OU=grp3, CN=grp3-IoT-CA)
CA private key: C:\Users\nikni\pki\ca.key ONLY (security officer laptop; never copied to gateway/devices).

| Identity     | Serial (hex)                        | Expires (UTC)          | Private key location                              | Installed / used at |
|--------------|-------------------------------------|------------------------|---------------------------------------------------|---------------------|
| grp3-IoT-CA  | 05196754C42DB98B5B637159D0B7ED52A5427FF8 | Dec 15 05:02:59 2027 | Windows C:\Users\nikni\pki\ca.key (offline)       | ca.crt: gateway /etc/mosquitto/certs/ca.crt, ~/pki, Windows pki |
| gw.grp3.lab  | 062A0A241729845057FBB8ADF1CC759E29ED5D9D | Dec 15 05:02:59 2027 | gateway /etc/mosquitto/certs/server.key (mosquitto:mosquitto 600) | TLS listener 8883 (SAN: DNS gw.grp3.lab, IP 192.168.50.10) |
| sensor01     | 062A0A241729845057FBB8ADF1CC759E29ED5D9E | Dec 15 05:02:59 2027 | Windows pki + gateway ~/pki/sensor01.key          | Lab 3 tests, sensor_sim.py (ESP32 NVS in later step) |
| sensor02     | 062A0A241729845057FBB8ADF1CC759E29ED5D9F | Dec 15 05:02:59 2027 | Windows pki + gateway ~/pki/sensor02.key          | sensor_sim.py |
| bridge       | 062A0A241729845057FBB8ADF1CC759E29ED5DA0 | Dec 15 05:03:00 2027 | gateway ~/pki/bridge.key                          | bridge.py (subscribes campus/+/telemetry) |
| dashboard    | 062A0A241729845057FBB8ADF1CC759E29ED5DA1 | Dec 15 05:03:00 2027 | Windows pki                                     | mosquitto_sub tests / dashboard client (later) |
| logshipper   | 062A0A241729845057FBB8ADF1CC759E29ED5DA2 | Dec 15 05:03:00 2027 | Windows pki                                     | mosquitto_pub tests (logshipper service later) |

## Update 16 Dec 2026 - Lab 7 revocation drill
- sensor02 (serial 062A0A24...ED5D9D): REVOKED via OpenSSL CRL (CRL number 1000, next update +30 days). CRL installed on Mosquitto (/etc/mosquitto/certs/crl.pem, listener 8883 crlfile) and nginx (C:/IoT/nginx/conf/pki/crl.pem, ssl_crl).
- sensor02 AE and acp-sensor02 deleted from Mobius; ufw rule added deny from 192.168.50.50 (placeholder device IP).
- Replacement device sensor02b: CN=sensor02b, serial 062A0A241729845057FBB8ADF1CC759E29ED5DA5, issued 16 Dec 2026 (365 days), CRL check OK; AE sensor02b + telemetry/config containers created, acp-telemetry attached; data flow verified.
