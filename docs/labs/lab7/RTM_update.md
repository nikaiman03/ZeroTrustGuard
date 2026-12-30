# RTM update - Lab 7 (monitoring requirements verified)

Updated 16 Dec 2026 after Lab 7 Part E attacks and revocation drill.

| Req | Requirement (Mini Project / lab requirement addressed) | Status | Evidence | Notes |
|---|---|---|---|---|
| SR-05 | Security alert on suspicious activity within 60 s | **Verified** | Attack table A1-A7: TTD 0.1-3.0 s (all < 60 s); Grafana "Recent alerts" and panels; InfluxDB `alerts` | TTD measured from attack start to alert timestamp in InfluxDB |
| SSP control 2 | Revocable identities | **Verified** | Revocation drill: `openssl ca -revoke sensor02.crt` + CRL (`crlfile` on Mosquitto 8883, `ssl_crl` on nginx 8443), ACP/AE removal, ufw deny; sensor02 rejected (MQTT rc 7, nginx 400), sensor01 unaffected; replacement sensor02b active | CRL valid 30 days - schedule renewal; add real device IP to ufw |
| SSP control 15 | Audit | **Verified** | `secvevents` in InfluxDB from gateway (Mosquitto, SSH, UFW, fail2ban) and nginx oneM2M JSON log (`cse_denied`, `cse_origin_mismatch`, `cse_acp_change`, `cse_delete`, `tls_no_client_cert`); `alerts` measurement; auditor account read-only | Node-RED "debug" + Grafana event feed; retention 30 days for bucket `security` |
| SSP control 17 | Logging and monitoring | **Verified** | InfluxDB 2.7.11 org `grp3` bucket `security` (30 d), Node-RED 4 processing flows, Grafana dashboard `grp3 IoT Security Centre` (9 panels), RBAC (secadmin Admin, operator/auditor Viewer - API save test returned 403) | Components run as native Windows services in this testbed (no Docker/WSL); reference docker-compose.yml supplied |
| SSP control 20 | Incident response | **Verified** | Incident response playbook (1 page) + response drill timeline (detect -> analyse -> contain -> eradicate -> recover -> lessons learned) + attack/response rehearsal timings | Playbook follows NIST SP 800-61 and MTSFB control 20 |
| Control 20 note | Event log tampering (Lab 6 TH-10) | **Improved** | logshipper user (unprivileged, supplementary groups adm/systemd-journal/mosquitto); dashboard/operator Viewer role; auditor can read logs but cannot sudo; gateway logs forwarded off-host to InfluxDB | Residual: log hash-chaining not yet implemented (future work) |
| SR-01 / SR-04 | Per-device identity, ACL and least privilege (re-verified with monitoring) | Verified (Lab 3/5) | mTLS 8883 + ACL; ACP `acp-telemetry`; nginx origin binding; verified again during A2/A4/A5 attacks | - |
| Lab 6 TH-14 | DoS / availability | Partially verified / retained | Rate anomaly rule (Welford z-score) now detects telemetry flood (A3, TTD 3.0 s) | Residual risk retained (Medium 6) with detection + monitoring; no rate-limiting/HA yet |
| Lab 6 TH-12 | Signed updates | Verified in software (Lab 3 Part E), integration pending | Accepted v3 / rejected invalid signature / rejected rollback | Not yet integrated into ESP32 firmware (project task T-01) |

## Requirement traceability summary
- Lab 7 mini project outputs: security dashboard with events from **>= 2 layers** (gateway: Mosquitto/SSH/UFW/fail2ban; server/oneM2M: nginx access log + Mobius notifications; telemetry layer), **>= 3 alert rules with one statistical** (auth-bruteforce, implausible-value, acp-changed, rate-anomaly z-score), **attack-and-response rehearsal with timings** (A1-A7 + revocation drill), and an **incident playbook**.
