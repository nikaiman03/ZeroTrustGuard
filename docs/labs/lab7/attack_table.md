# Lab 7 Part E - Attack, detect, respond (grp3, 16 Dec 2026)

Testbed: gateway Ubuntu VM 192.168.50.10 (Mosquitto mTLS 8883, bridge.service, logshipper.service) -> nginx mTLS 8443 (Windows) -> Mobius 3.0.1 (Windows, 127.0.0.1:7579) -> Node-RED -> InfluxDB (`security`) -> Grafana `grp3 IoT Security Centre`.
TTD = alert time - attack start time (target < 60 s, SR-05).

| # | Attack (own testbed only) | How | Expected detection | Start (UTC) | Alert/event time (UTC) | TTD (s) | Detection rule / evidence |
|---|---|---|---|---|---|---|---|
| A1 | MQTT clients without a certificate | 10x `mosquitto_pub -h gw.grp3.lab -p 8883 --cafile ca.crt -t campus/sensor01/telemetry -m x` (no --cert) | auth-bruteforce (`mqtt_tls_fail`) | 13:50:54 | 13:50:54.641 | 0.3 | alert `auth-bruteforce`: "5 failures in 60 s (mqtt_tls_fail)" |
| A2 | Device publishes to another device's topic | sensor01 cert publishes `campus/sensor02/telemetry` x5 | mqtt_acl_deny panel | 13:50:54 | 13:50:54.979 | 0.2 | secvevent `mqtt_acl_deny` detail: `Denied PUBLISH from auto-... 'campus/sensor02/telemetry'` |
| A3 | Telemetry flood from a compromised node | `sensor_sim.py sensor01 2400` with `INTERVAL=0.05` (~20 msg/s for 2 min) | rate anomaly (z-score) | 14:17:19 | 14:17:22.072 | 3.0 | alert `rate-anomaly`: "rate=25 mean=0.36 z=39.7" (Welford baseline, 5 samples seeded) |
| A4 | Spoofed oneM2M origin | dashboard cert + `X-M2M-Origin: Cbridge` x5 to nginx 8443 | cse_origin_mismatch + brute force | 14:00:29 | +0.9 | 0.9 | secvevent `cse_origin_mismatch` (nginx 403 no rsc) -> alert `auth-bruteforce`: "5 failures in 60 s (cse_origin_mismatch)" |
| A5 | Unauthorised ACP change | superuser `PUT /Mobius/acp-telemetry` (loopback) + admin `PUT /Mobius/acp-temp-a5` via nginx | critical acp-changed | 13:51:56 | 13:51:56.133 | 0.1 | alert `acp-changed` severity critical, source Mobius/acp-telemetry/sub-acp, detail net=1 |
| A6 | Implausible sensor value | sensor01 cert publishes `temp_c=99.9` | implausible-value | 13:51:57 | 13:51:57.257 | 0.1 | alert `implausible-value` detail "temp=99.9" |
| A7 | SSH password guessing | `ssh -o PubkeyAuthentication=no guessN@192.168.50.10` x6 | ssh events, fail2ban ban, auth-bruteforce | 13:51:59 | 13:52:00.037 | 0.8 | alert `auth-bruteforce`: "5 failures in 60 s (ssh_invalid_user)"; fail2ban banned 192.168.50.1 (Total banned 1) |

Result: 7/7 attacks detected, **TTD between 0.1 s and 3.0 s** - all below the 60 s SR-05 target.

Notes / lessons:
- A7 caused fail2ban to ban the administrator IP 192.168.50.1 (proves the control works); it was unbanned with `sudo fail2ban-client set sshd unbanip 192.168.50.1`. Operational action: whitelist the admin IP (`ignoreip`) or use a jump host.
- A4 initially gave no alert because the `auth-bruteforce` rule (`t.length !== 5`) was already consumed by A7 from the same source IP inside the same 60 s window; re-running A4 after a quiet window measured 0.9 s. Improvement: alert once per burst (`>= 5` with an alerted flag) instead of exactly `== 5`.
- Node-RED `mqtt in` datatype must be `json` (not `auto`) so `normalise-gw` receives an object.
- node-red-node-tail on Windows needed `useWatchFile: true, interval: 1000` (polling) because `fs.watch` did not reliably fire on nginx log appends.
- Node-RED credentials for InfluxDB are only persisted to `flows_cred.json` when `credentialSecret` is set in settings.js.
