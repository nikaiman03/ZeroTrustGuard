# Lab 7 Part E - Response drill: sensor02 compromised (16 Dec 2026)

Scenario: sensor02 is assumed compromised/stolen. Layered revocation executed and timed.

| Step | Phase | Action / command | Result |
|---|---|---|---|
| T1 | Transport | On security laptop `C:\Users\nikni\pki`: `openssl ca -config ca.cnf -revoke sensor02.crt` then `openssl ca -config ca.cnf -gencrl -out crl.pem` | sensor02 serial `062A0A24...ED5D9D` revoked; CRL number 1000, next update +30 days; `openssl verify -crl_check` -> sensor02 `certificate revoked`, sensor01/sensor02b `OK` |
| T2 | Transport | CRL installed on gateway `/etc/mosquitto/certs/crl.pem` (644 mosquitto), `crlfile /etc/mosquitto/certs/crl.pem` under `listener 8883` in `/etc/mosquitto/conf.d/lab3-secure.conf`, `systemctl restart mosquitto` | mosquitto active; listener 8883 uses CRL |
| T3 | Transport | CRL copied to nginx `C:/IoT/nginx/conf/pki/crl.pem`, `ssl_crl` added, nginx reloaded | nginx active on 8443 |
| T4 | Service | `DELETE /Mobius/sensor02` (Sgrp3admin, loopback) and `DELETE /Mobius/acp-sensor02` | HTTP 200 RSC 2002 (deleted) for both; GET sensor02 -> 4004; sensor01 still exists |
| T5 | Network | `sudo ufw insert 1 deny from 192.168.50.50` (placeholder IP for the real sensor02 device; simulator ran on gateway loopback) | Rule `[1] Anywhere DENY IN 192.168.50.50` inserted; ufw active |
| T6 | Verify | MQTT publish with sensor02 cert; nginx request with sensor02 cert; sensor01 publish + Mobius read | sensor02 MQTT: rc 7 "The connection was lost" (TLS rejected, revoked); sensor02 nginx: HTTP 400 (revoked client cert rejected); sensor01: MQTT rc 0 and Mobius latest contentInstance HTTP 200 / RSC 2000 |
| T7 | Recover | Issue replacement `sensor02b` (CN=sensor02b, serial `062A0A24...ED5DA5`, CRL check OK); copy cert/key to gateway `~/pki`; create AE `sensor02b`, container `telemetry` + `config`, attach `acp-telemetry` (2004); `sensor_sim.py sensor02b 1` | sensor02b connects MQTT (ACL `campus/sensor02b/telemetry`), bridge posts to `/Mobius/sensor02b/telemetry`; latest contentInstance HTTP 200 / RSC 2000 |
| T8 | Close | Update certificate inventory (sensor02 REVOKED, sensor02b active) and Grafana certificate panel; record timeline | Drill complete; sensor01 unaffected throughout |

## Incident log (detection -> containment -> eradication -> recovery -> lessons learned)

- Detection: simulation of compromised sensor02; dashboard alerts (`cse_acl_deny`, `auth-bruteforce`, `acp-changed`) and certificate inventory identify the identity.
- Containment: T1-T5 (CRL at broker and nginx, AE/ACP removal, ufw deny). Actuator safety: sensor node only observes (no actuator in the current testbed); if an actuator existed it would be left in its safe state before revocation.
- Eradication: certificate revoked and device identity removed; old key can no longer authenticate at either TLS entry point.
- Recovery: T7 replacement device sensor02b with new keys; data flow to Mobius confirmed; monitoring continues.
- Lessons learned: document CRL install path and certificate inventory in the playbook; test CRL expiry renewal (30 days); whitelist admin IP in fail2ban; add ufw rule for real device IP at deployment.

## Commands used (summary)

```
openssl ca -config ca.cnf -revoke sensor02.crt
openssl ca -config ca.cnf -gencrl -out crl.pem
openssl verify -crl_check -CAfile ca.crt -CRLfile crl.pem sensor02.crt   # certificate revoked
sudo install -m 644 -o mosquitto -g mosquitto ~/pki/crl.pem /etc/mosquitto/certs/crl.pem
sudo sed -i '/^listener 8883$/a crlfile /etc/mosquitto/certs/crl.pem' /etc/mosquitto/conf.d/lab3-secure.conf
sudo systemctl restart mosquitto
sudo ufw insert 1 deny from 192.168.50.50
openssl req -new -nodes -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -keyout sensor02b.key -out sensor02b.csr -subj "/O=UniKL MIIT/OU=grp3/CN=sensor02b"
openssl x509 -req -in sensor02b.csr -CA ca.crt -CAkey ca.key -CAserial ca.srl -out sensor02b.crt -days 365 -sha256 -extfile client.ext
```
