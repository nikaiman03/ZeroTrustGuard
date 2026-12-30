#!/usr/bin/env python3
"""Build Lab 6 (Milestone 2) artefacts for grp3: register, Threat Dragon JSON, HTML report."""
import html
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))

# id, element, stride, scenario, L, I, treatment, req, after
THREATS = [
    ("TH-01", "DF1 - MQTT telemetry (ESP32 -> Mosquitto)", "T, I",
     "Attacker on the IoT Wi-Fi reads or alters telemetry sent on the plaintext broker port 1883 (allow_anonymous).",
     4, 3,
     "Reduce: mTLS on 8883 with a client certificate per device, 1883 closed, TLS 1.2+ only. Evidence: Lab 3 T3/T5, lab3_tls.pcapng (0 MQTT frames), nmap after (1883 closed).",
     "SR-02 / Lab 3", "Low 4"),
    ("TH-02", "Process 1.0 - ESP32 firmware / D3 NVS", "S",
     "Rogue device or attacker uses a stolen or duplicated sensor01 certificate and key to impersonate the sensor and publish false readings.",
     4, 4,
     "Reduce: unique X.509 certificate per device (CN = device id) stored in NVS, mTLS required, certificate inventory for revocation, flash encryption + secure boot on ESP32. Evidence: Lab 3 Part A PKI, T3/T6, inventory.",
     "SR-01 / Lab 3 Part A", "Medium 8"),
    ("TH-03", "Process 2.0 - Mosquitto broker (ACL)", "S, T",
     "Compromised sensor01 publishes to another device's topic campus/sensor02/telemetry (lateral spoofing).",
     4, 3,
     "Reduce: ACL pattern write campus/%u/telemetry + use_identity_as_username true (CN = username). Evidence: Lab 3 T4 broker log 'Denied PUBLISH ... campus/sensor02/telemetry', subscriber empty.",
     "SR-04 / Lab 3 Part B", "Low 3"),
    ("TH-04", "Process 4.0 - Mobius CSE / ACP", "S, E",
     "Anyone who can reach the CSE sends a command (X-M2M-Origin Cintruder, or spoofed CuserApp) to an actuator control container; 201/2001 and the light switches.",
     4, 4,
     "Reduce: ACP created and attached by the device AE (pv: Cbulb2 acop 63, CuserApp acop 35 = C+R+DISC); verified Cintruder -> HTTP 403 / RSC 4103 ACCESS DENIED and bulb2 hidden from discovery (Lab 5A Part F). Residual: origin header self-asserted until TLS client-cert origin binding (Lab 5 hardening).",
     "SR-05 / Lab 5A Part F, Lab 5", "Medium 8"),
    ("TH-05", "DF4 - bridge -> Mobius HTTP 7579", "I, T",
     "Attacker on the same network reads or alters the plaintext HTTP oneM2M traffic between the bridge and Mobius.",
     3, 3,
     "Reduce: traffic on host-only VMnet1 192.168.50.0/24; Windows firewall allows TCP 7579 only from 192.168.50.10 (Mobius-from-GW) and blocks other subnets; TLS 8443 planned in Lab 5.",
     "SR-02 / Lab 4 Part E", "Low 6"),
    ("TH-06", "DF7 - SSH admin -> gateway", "S",
     "Attacker brute-forces the SSH password on the gateway or guesses default credentials to obtain admin access.",
     4, 4,
     "Reduce: 10-hardening.conf (PasswordAuthentication no, PermitRootLogin no, MaxAuthTries 3, LoginGraceTime 30, AllowGroups sudo, X11Forwarding no), ed25519 keys only, fail2ban sshd 5 retries/10m -> 30m ban, named accounts. Evidence: Lab 4 Parts B,C.",
     "SR-03 / Lab 4 Part B,C", "Low 4"),
    ("TH-07", "Process 7.0 - Gateway OS services", "D, E",
     "Unused services (avahi-daemon, cups/cups-browsed, bluetooth, ModemManager) expose extra listeners that expand the attack surface.",
     3, 3,
     "Reduce: services disabled (inactive), sockets closed (631/5353), ufw default deny (nmap 65532 filtered), Lynis 58 -> 69. Evidence: Lab 4 Parts D,G.",
     "SR-08 / Lab 4 Part D", "Low 3"),
    ("TH-08", "Process 3.0 - bridge service", "E, D",
     "A flaw in the bridge (or its MQTT/HTTP client) is exploited; if it ran as root the attacker gains the whole gateway.",
     3, 5,
     "Reduce: dedicated system user bridge (nologin), systemd NoNewPrivileges=true, ProtectSystem=strict, ProtectHome=true, /opt/bridge key 600, Restart=on-failure. Evidence: Lab 4 Part F.",
     "SR-06 / Lab 4 Part F", "Low 4"),
    ("TH-09", "Data store D1 - MySQL mobiusdb", "T, I",
     "Attacker reads or alters oneM2M resources or credentials in mobiusdb if MySQL is reachable on the network or uses weak credentials.",
     3, 4,
     "Reduce: MySQL bind-address 127.0.0.1 only (3306 loopback), root password stored in sealed conf.json, firewall never opens 3306, access only through Mobius ACP.",
     "SR-07 / Lab 1, Lab 4 Part E", "Low 3"),
    ("TH-10", "Data store D2 - logs (broker/journal/audit)", "T, R",
     "Attacker modifies or deletes security logs to hide intrusion activity (repudiation).",
     3, 4,
     "Reduce: dedicated logshipper identity (write secmon/#), ACL limits, auditor read-only (adm+systemd-journal, no sudo), retention 90 days; hash-chained audit log planned Lab 7.",
     "SR-09 / Lab 4 Part F, Lab 7", "Medium 6"),
    ("TH-11", "External entity E1/E2 - operator/admin", "R",
     "An administrator or operator denies having issued a command or changed configuration because actions are not attributable.",
     2, 3,
     "Reduce: named accounts with SSH keys (no shared accounts), X-M2M-Origin per application (CuserApp), Mobius access log + gateway journal.",
     "SR-10 / Lab 4 Part B", "Low 2"),
    ("TH-12", "Update flow (vendor -> ESP32 config/firmware)", "T, S",
     "Attacker supplies tampered configuration/firmware or rolls back to an old vulnerable version and the device applies it.",
     3, 5,
     "Reduce: ECDSA P-256 SHA-256 signature verified before apply + version anti-rollback (CURRENT_VERSION=2). Evidence: Lab 3 Part E (valid v3 ACCEPTED, tampered REJECTED invalid signature, signed v1 REJECTED rollback attempt). Gap: not yet integrated into ESP32 firmware.",
     "SR-04 / Lab 3 Part E", "Medium 6"),
    ("TH-13", "Device / physical (Process 1.0, tamper button)", "T, D",
     "Physical tampering or pressing the tamper button triggers a false alarm, or a stolen device is used for replay/impersonation.",
     3, 3,
     "Reduce: tamper button triggers local red LED + buzzer (fail-safe), NVS ring buffer 200 events, certificate inventory enables revocation; theft residual retained.",
     "SR-01 / design", "Low 4"),
    ("TH-14", "Any zone - availability (DF1/DF3/DF4)", "D",
     "Denial of service: flood the broker/CSE or exhaust the ESP32 (battery/Wi-Fi) so telemetry and commands stop.",
     3, 3,
     "Retain/partially reduce: ufw default deny, Mosquitto connection limits, Restart=on-failure, keepalive; monitoring and alerting in Lab 7 dashboard. Residual retained with monitoring (risk owner sign-off).",
     "SR-11 / Lab 7", "Medium 6 (retained)"),
    ("TH-15", "Privacy - occupancy sensor (LINDDUN)", "I / privacy (Detectability, T-P-4)",
     "Continuous distance readings could reveal occupancy / presence-absence patterns of a room (re-identification).",
     2, 3,
     "Reduce: raw distance reduced to a binary threshold (~6 cm) on the device, no personal data stored, retention 30 days raw / 12 months aggregates, DPIA trigger Clause 6.2(c)(iv) (PDPA 2010 + 2024 amendments).",
     "T-P-4 / privacy design", "Low 2"),
    ("TH-16", "Process 5.0 - Dashboard (Lab 7)", "S, E",
     "Stolen operator credential or compromised dashboard session lets an attacker view telemetry or issue commands.",
     3, 4,
     "Reduce: named operator account + MFA where possible, dashboard uses its own mTLS cert with read-only ACL, ACP acop 34 (R+DISC) for status views, viewer role, alerts via secmon/#.",
     "SR-05 / Lab 4 RBAC, Lab 7", "Medium 6"),
]


def rating(score):
    if score <= 4:
        return "Very Low"
    if score <= 9:
        return "Low"
    if score <= 12:
        return "Medium"
    if score <= 16:
        return "High"
    return "Very High"


def risk_text(l, i):
    s = l * i
    return f"{s} {rating(s)}"


# ---------- Threat Dragon model (v2 format) ----------
STRIDE_MAP = {"S": "Spoofing", "T": "Tampering", "R": "Repudiation", "I": "Information Disclosure",
              "D": "Denial of Service", "E": "Elevation of Privilege"}


def td_threat(t):
    tid, elem, stride, scenario, l, i, treatment, req, after = t
    stype = ", ".join(STRIDE_MAP[s.strip()] for s in stride.split(",") if s.strip() in STRIDE_MAP) or "Tampering"
    sev = rating(l * i)
    status = "Mitigated" if after.startswith(("Very Low", "Low")) else "Open"
    return {"id": tid, "title": scenario[:120], "type": stype, "status": status,
            "description": scenario, "mitigation": treatment, "severity": sev,
            "likelihood": str(l), "impact": str(i)}


def cell(cid, ctype, x, y, w, h, name, desc="", threats=None, extra=None):
    data = {"type": ctype, "name": name, "description": desc, "outOfScope": False,
            "reasonOutOfScope": "", "threats": threats or [], "hasOpenThreats": bool(threats)}
    if extra:
        data.update(extra)
    return {"id": cid, "type": ctype, "position": {"x": x, "y": y},
            "size": {"width": w, "height": h}, "data": data}


def flow(cid, name, src, tgt, desc=""):
    return {"id": cid, "type": "tm.Flow", "position": {"x": 0, "y": 0}, "size": {"width": 0, "height": 0},
            "data": {"type": "tm.Flow", "name": name, "description": desc, "outOfScope": False,
                     "reasonOutOfScope": "", "threats": [], "hasOpenThreats": False,
                     "isBidirectional": False, "source": src, "target": tgt}}


T = {t[0]: td_threat(t) for t in THREATS}
cells = [
    cell("tb1", "tm.Boundary", 20, 40, 280, 380, "TB1 Device / physical zone"),
    cell("tb2", "tm.Boundary", 320, 40, 380, 440, "TB2 IoT network + Gateway zone 192.168.50.10"),
    cell("tb3", "tm.Boundary", 720, 40, 380, 440, "TB3 Server zone 192.168.50.1"),
    cell("tb4", "tm.Boundary", 20, 500, 1080, 380, "TB4 People / Admin & user zone"),
    cell("e1", "tm.Actor", 40, 560, 120, 60, "Operator / userApp", "CuserApp with ACP acop 35"),
    cell("e2", "tm.Actor", 180, 560, 130, 60, "Platform admin", "Named user + SSH key, sudo group", [T["TH-11"]]),
    cell("e3", "tm.Actor", 340, 560, 120, 60, "Auditor", "adm + systemd-journal, no sudo"),
    cell("e4", "tm.Actor", 760, 120, 140, 60, "Attacker / rogue device", "Spoofed origin, stolen cert, brute force"),
    cell("p_esp", "tm.Process", 60, 110, 140, 110, "1.0 ESP32 sensor01 firmware", "DHT11, HC-SR04, IR, tamper button, LEDs, buzzer", [T["TH-02"], T["TH-13"], T["TH-15"]]),
    cell("d_nvs", "tm.Store", 60, 260, 150, 70, "D3 ESP32 NVS", "sensor01 cert+key, ring buffer 200 events"),
    cell("p_mosq", "tm.Process", 360, 110, 150, 100, "2.0 Mosquitto broker", "mTLS 8883, PSK 8884, ACL per CN", [T["TH-03"], T["TH-14"]]),
    cell("p_bridge", "tm.Process", 370, 340, 140, 90, "3.0 bridge.service", "user bridge, systemd sandbox", [T["TH-08"]]),
    cell("p_gwos", "tm.Process", 540, 340, 140, 90, "7.0 Gateway OS", "sshd key-only, ufw, fail2ban", [T["TH-07"]]),
    cell("d_logs", "tm.Store", 560, 110, 130, 80, "D2 Logs", "mosquitto.log, journal, audit", [T["TH-10"]]),
    cell("p_mobius", "tm.Process", 760, 110, 150, 110, "4.0 Mobius CSE + ACP", "AE, container, group, ACP", [T["TH-04"]]),
    cell("d_mysql", "tm.Store", 940, 100, 130, 80, "D1 MySQL mobiusdb", "127.0.0.1:3306 only", [T["TH-09"]]),
    cell("d_state", "tm.Store", 940, 300, 130, 80, "D4 Platform state", "conf.json + seal, ACPs, audit"),
    cell("p_dash", "tm.Process", 500, 560, 130, 80, "5.0 Dashboard", "mTLS dashboard cert, viewer", [T["TH-16"]]),
    cell("p_ca", "tm.Actor", 60, 680, 150, 70, "8.0 Offline group CA", "grp3-IoT-CA, ca.key offline only"),
    cell("p_vendor", "tm.Actor", 320, 680, 140, 60, "Vendor / update source", "fw_sign.key (vendor side)"),
    cell("e_auditor2", "tm.Actor", 700, 680, 130, 60, "Auditor (read logs)", "adm + systemd-journal"),
    flow("f1", "DF1 MQTT/TLS 8883 telemetry campus/sensor01/telemetry (mTLS)", "p_esp", "p_mosq", "DF1"),
    flow("f2", "DF2 MQTT cmd campus/sensor01/cmd (mTLS, ACL read own)", "p_mosq", "p_esp"),
    flow("f3", "DF3 campus/+/telemetry (mTLS bridge cert)", "p_mosq", "p_bridge"),
    flow("f4", "DF4 oneM2M HTTP POST /Mobius/<dev>/telemetry TCP 7579", "p_bridge", "p_mobius", "DF4"),
    flow("f5", "DF5 MySQL 3306 loopback", "p_mobius", "d_mysql"),
    flow("f6", "DF6 broker/audit log", "p_mosq", "d_logs"),
    flow("f7", "DF7 SSH 22 ed25519 key only", "e2", "p_gwos"),
    flow("f8", "DF8 admin HTTP 7579", "e2", "p_mobius"),
    flow("f9", "DF9 subscribe campus/+/telemetry secmon/# (mTLS dashboard cert)", "p_dash", "p_mosq"),
    flow("f10", "DF10 operator session", "e1", "p_dash"),
    flow("f12", "DF12 cert/key provisioning out-of-band one-time", "p_ca", "p_esp"),
    flow("f13", "DF13 signed config/firmware update (ECDSA P-256, anti-rollback)", "p_vendor", "p_esp"),
]
# attach flow-level threats
for c in cells:
    if c["id"] == "f1":
        c["data"]["threats"] = [T["TH-01"]]
    if c["id"] == "f4":
        c["data"]["threats"] = [T["TH-05"]]
    if c["id"] == "f7":
        c["data"]["threats"] = [T["TH-06"]]
    if c["id"] == "f13":
        c["data"]["threats"] = [T["TH-12"]]
    c["data"]["hasOpenThreats"] = bool(c["data"]["threats"])

model = {
    "version": "2.0.0",
    "summary": "ZeroTrustGuard (grp3) — IoT rogue-device detection with zero-trust; STRIDE threat model (Lab 6 / Milestone 2)",
    "detail": "Devices: ESP32 sensor nodes with X.509 certs in NVS; gateway Ubuntu VM 192.168.50.10 running Mosquitto (mTLS 8883, PSK 8884, ACL) and bridge.service (user bridge); platform Windows host 192.168.50.1 running Mobius 3.0.1 CSE + ACP and MySQL mobiusdb; dashboard (Lab 7), offline CA on security officer laptop. See threat_register.md for the rated register.",
    "diagrams": [{
        "version": "2.0.0", "title": "ZeroTrustGuard STRIDE DFD", "diagramType": "STRIDE", "id": 0,
        "description": "DFD with trust boundaries TB1-TB4 (see dfd.png)",
        "cells": cells, "thumbnails": []
    }]
}
os.makedirs(os.path.join(BASE, "threatmodel"), exist_ok=True)
with open(os.path.join(BASE, "threatmodel", "grp3-threat-model.json"), "w", encoding="utf-8") as f:
    json.dump(model, f, indent=2)

# ---------- Markdown register ----------
lines = ["# Lab 6 - Threat and Risk Register (ZeroTrustGuard, grp3)", "",
         "MTSFB 5x5: L x I. Rating: 1-4 Very Low, 5-9 Low, 10-12 Medium, 15-16 High, 20-25 Very High.",
         "Treatment: MTSFB IoT SSP Table 13 (Reduce, Avoid, Transfer, Retain), Clause 8.3.", "",
         "| ID | DFD element | STRIDE | Threat scenario | L | I | Risk (before) | Treatment and mitigation | Req / Lab | Risk after |",
         "|---|---|---|---|---|---|---|---|---|---|"]
for t in THREATS:
    tid, elem, stride, scen, l, i, treat, req, after = t
    lines.append(f"| {tid} | {elem} | {stride} | {scen} | {l} | {i} | {risk_text(l,i)} | {treat} | {req} | {after} |")
lines += ["", "## Part D - Attack tree (TH-04, highest risk)", "See attack_tree.png (root goal, 3 OR branches, mitigation at every leaf, cheapest path marked red).", "",
          "## Part E - Validation tests on the testbed", "",
          "| Threat | Test performed | Result on baseline (Lab 1) | Result now | Control |",
          "|---|---|---|---|---|",
          "| TH-01 | Sniff 1883/8883 with Wireshark while a sensor publishes | 1883 allow_anonymous true; MQTT readable | lab3_tls.pcapng: 44 frames, 0 MQTT frames, 0 frames contain campus/sensor01; nmap after: 1883 closed, 65532 filtered | mTLS 8883 + close 1883 (Lab 3) |",
          "| TH-03 | Replay/credential misuse: publish with sensor01 cert to campus/sensor02/telemetry | Anonymous client could publish any topic | Broker log (debug): Denied PUBLISH ... campus/sensor02/telemetry; dashboard subscriber empty (T4) | ACL pattern campus/%u + use_identity_as_username (Lab 3) |",
          "| TH-04 | Spoof X-M2M-Origin: Cintruder POST command to bulb2/control | 201/2001, bulb2 switched OFF; discovery listed all 4 containers | After ACP: HTTP 403 RSC 4103 ACCESS DENIED; discovery hides bulb2; userApp group command still 2001 per member (Lab 5A Part F) | ACP on container, acop 63/35; residual origin binding in Lab 5 |",
          "| TH-06 | SSH password brute force / password login on gateway | PasswordAuthentication yes | ssh -o PubkeyAuthentication=no -> Permission denied (publickey); MaxAuthTries 3; fail2ban sshd active 5/10m/30m (Lab 4 Parts B,C) | key-only SSH, AllowGroups sudo, fail2ban, ufw |",
          "| TH-02 | Device certificate validation: no cert / rogue CA / hostname mismatch | Anonymous 1883 with no identity | T3 peer did not return a certificate; T6 certificate verify failed/bad certificate; T7 certificate verify failed (Lab 3) | mTLS require_certificate true, CA-signed per-device certs (Lab 3) |",
          "",
          "## Part F - Secure-by-default review", "",
          "| Decision | Status | Gap / action |",
          "|---|---|---|",
          "| No universal or default credentials anywhere | Pass (mostly) | Named accounts (nikaiman, danish, haziq, hadi), no pi, key-only SSH, random MySQL password; GAP: shared superuser origin Sgrp3admin + dbpass in conf.json - rotate superuser origin before demo, keep conf.json owner-only, secrets gitignored |",
          "| Every plaintext port is closed | Partial | Gateway: 1883 closed, ufw filters all but 22/8883/8884; GAP: Windows host baseline Mosquitto still listens on 1883 (used by Mobius internal notifications) and Mobius 7579 is plain HTTP (restricted by firewall rule to GW IP only); action: bind Windows Mosquitto to 127.0.0.1, enable TLS 8443 in Lab 5 |",
          "| Deny by default in ACLs, ACPs and firewalls | Partial | ufw deny incoming; Mosquitto allow_anonymous false + ACL default deny; ACP verified in Lab 5A; GAP: Mobius permissive config (no allowedAeIds / acpiAttachPolicy) and Lab 5A ACP was demo/cleaned; action: enable Mobius hardening, attach ACP to every actuator container |",
          "| Updates are signed and the device rejects rollback | Pass in software, gap on device | Lab 3 Part E: valid v3 ACCEPTED, tampered REJECTED invalid signature, signed v1 REJECTED rollback; GAP: not yet integrated in ESP32 firmware (task T-01) |",
          "| Only the minimum personal data is collected; retention defined | Pass by design | No personal data; occupancy distance reduced to binary ~6 cm threshold; retention 30d raw / 12 months aggregates+security / 90d broker logs / 7d DB backup / NVS 200 events; GAP: automated retention job + DPIA trigger note (Lab 7) |",
          "| The system fails safe when connectivity or verification fails | Pass (mostly) | Tamper button -> red LED + buzzer; TLS failure -> no publish; bridge Restart=on-failure; ufw default deny; GAP: bridge behaviour when Mobius unreachable (messages dropped after timeout) - add bounded buffer + offline test (Lab 7) |",
          "",
          "New tasks added to the project plan: T-01 integrate signed-update verification into ESP32 (Danish); T-02 Mobius hardening: allowedAeIds, acpiAttachPolicy, TLS 8443 + client-cert origin binding (Hadi); T-03 secure Windows host Mosquitto 1883 + rotate superuser origin (Nik); T-04 attach ACP to all actuator containers (Nik/Haqiq); T-05 retention/audit job and dashboard (Lab 7, Hadi); T-06 dashboard RBAC + MFA (Lab 7).",
          "",
          "## Reflection questions (short answers)", "",
          "1. Most threats sit on the TB1/TB2 and TB2/TB3 boundaries: the IoT network + gateway zone must terminate untrusted device traffic (mTLS, ACL) and reach the server zone (bridge -> Mobius), so it concentrates network, identity and host-management threats (TH-01..03, TH-06..08, TH-14).",
          "2. Retained threat TH-14 (DoS, residual Medium 6): on the isolated host-only lab subnet likelihood is low (3) and impact is availability-only (3); full mitigation (DDoS protection/HA) is disproportionate for a prototype; retained with monitoring in Lab 7 and ufw/Mosquitto limits (risk owner sign-off).",
          "3. Validation lowered likelihood where controls were measured: TH-01 4->2 (1883 closed, TLS-only capture), TH-03 4->1 (Denied PUBLISH), TH-06 4->2 (publickey-only + fail2ban); TH-04 stayed at Medium because the 4103 result proves ACP works but the origin header is still self-asserted without TLS binding.",
          "4. Lab 7 dashboard must detect what cannot be fully prevented: missing telemetry / availability drops (TH-14), unknown or rogue device identities and Denied PUBLISH spikes (TH-02/TH-03), 4103 ACCESS DENIED bursts from unexpected originators (TH-04), SSH brute force / fail2ban events (TH-06), tampered or rolled-back update attempts (TH-12), log tampering (TH-10) and service/port drift (TH-07).",
          ]
with open(os.path.join(BASE, "threat_register.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

# ---------- HTML report ----------
def esc(x):
    return html.escape(str(x))


rows = "\n".join(
    f"<tr><td>{esc(t[0])}</td><td>{esc(t[1])}</td><td>{esc(t[2])}</td><td>{esc(t[3])}</td>"
    f"<td class=c>{t[4]}</td><td class=c>{t[5]}</td><td class=c>{esc(risk_text(t[4],t[5]))}</td>"
    f"<td>{esc(t[6])}</td><td>{esc(t[7])}</td><td class=c>{esc(t[8])}</td></tr>" for t in THREATS)

html_doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Lab 6 - Threat Modelling - ZeroTrustGuard (grp3)</title>
<style>
@page {{ size: A4 landscape; margin: 12mm; }}
body {{ font-family: 'Segoe UI', Arial, sans-serif; font-size: 9.5pt; color: #111; line-height: 1.35; }}
h1 {{ font-size: 17pt; margin: 0 0 4px 0; }}
h2 {{ font-size: 12.5pt; margin: 16px 0 6px 0; border-bottom: 2px solid #1d4ed8; padding-bottom: 2px; color:#1e3a8a; }}
h3 {{ font-size: 10.5pt; margin: 10px 0 4px 0; color:#166534; }}
.meta {{ font-size: 9pt; color: #444; margin-bottom: 8px; }}
table {{ border-collapse: collapse; width: 100%; margin: 6px 0 10px 0; }}
th, td {{ border: 1px solid #94a3b8; padding: 4px 5px; vertical-align: top; font-size: 8.3pt; }}
th {{ background: #dbeafe; text-align: left; }}
tr:nth-child(even) td {{ background: #f8fafc; }}
td.c {{ text-align: center; white-space: nowrap; }}
img {{ max-width: 100%; border: 1px solid #cbd5e1; }}
.small {{ font-size: 8.5pt; color:#334155; }}
.pagebreak {{ page-break-before: always; }}
ul {{ margin: 4px 0 8px 18px; padding: 0; }}
li {{ margin: 2px 0; }}
</style></head><body>
<h1>Lab 6 — Threat Modelling Your IoT Application (Milestone 2)</h1>
<div class="meta"><b>IIB20804 IoT Application Security · Group 3 (grp3) — ZeroTrustGuard:</b> Nik Muhammad Aiman Hakimi (52215124056), Muhammad Danish Mikhail (52215225192), Muhammad Haziq Afifi (52215124638), Muhammad Hadi Hanafi (52215124080) · 16 Dec 2026</div>

<h2>Part A — Data Flow Diagram with trust boundaries</h2>
<img src="dfd.png" alt="DFD with trust boundaries">
<p class="small">Elements: external entities E1 Operator/userApp, E2 Platform admin, E3 Auditor, E4 Attacker/rogue device; processes 1.0 ESP32 firmware, 2.0 Mosquitto (mTLS 8883/PSK 8884/ACL), 3.0 bridge.service (user bridge), 4.0 Mobius CSE + ACP, 5.0 Dashboard, 7.0 Gateway OS, 8.0 Offline CA; data stores D1 MySQL mobiusdb, D2 logs, D3 ESP32 NVS, D4 platform state. Trust boundaries TB1 device zone, TB2 IoT network + gateway zone, TB3 server zone, TB4 people/admin zone, TB5 untrusted/attacker zone. Model JSON: threatmodel/grp3-threat-model.json.</p>

<h2>Part B &amp; C — STRIDE per element + MTSFB risk rating and treatment</h2>
<table>
<tr><th>ID</th><th>DFD element</th><th>STRIDE</th><th>Threat scenario</th><th>L</th><th>I</th><th>Risk (before)</th><th>Treatment and mitigation</th><th>Req / Lab</th><th>Risk after</th></tr>
{rows}
</table>
<p class="small">MTSFB 5×5 scale (L×I): 1–4 Very Low, 5–9 Low, 10–12 Medium, 15–16 High, 20–25 Very High. 16 threats cover all six STRIDE categories and 11 DFD elements/flows. Treatments follow MTSFB IoT SSP Table 13 (Reduce / Avoid / Transfer / Retain, Clause 8.3).</p>

<div class="pagebreak"></div>
<h2>Part D — Attack tree for the highest risk (TH-04: unauthorised actuator command)</h2>
<img src="attack_tree.png" alt="Attack tree TH-04">
<p class="small">Highest-risk threats: TH-02, TH-04, TH-06 (16 High). TH-04 was chosen because it directly operates a physical actuator. Three OR branches (direct CSE attack, device-identity compromise, gateway compromise); the cheapest path (B1 → 1.1: no ACP on the control container) is marked in red and is mitigated by the device-created ACP (Lab 5A: 403 / RSC 4103).</p>

<h2>Part E — Validation tests on the testbed (baseline vs secured)</h2>
<table>
<tr><th>Threat</th><th>Test performed</th><th>Result on baseline (Lab 1)</th><th>Result now</th><th>Control that made the difference</th></tr>
<tr><td>TH-01</td><td>Sniff port 1883/8883 with Wireshark while a sensor publishes</td><td>1883 allow_anonymous true; MQTT payload readable</td><td>lab3_tls.pcapng: 44 frames, 0 MQTT frames, 0 frames contain campus/sensor01; nmap after: 1883 closed, 65532 filtered</td><td>mTLS 8883 + 1883 closed (Lab 3)</td></tr>
<tr><td>TH-03</td><td>Replay / credential misuse: publish with sensor01 cert to campus/sensor02/telemetry</td><td>Anonymous client could publish any topic</td><td>Broker log: Denied PUBLISH ... campus/sensor02/telemetry; dashboard subscriber empty (T4)</td><td>ACL pattern campus/%u + use_identity_as_username (Lab 3)</td></tr>
<tr><td>TH-04</td><td>Spoof X-M2M-Origin: Cintruder POST command to bulb2/control</td><td>201/2001, bulb2 switched OFF; discovery listed all 4 containers</td><td>After ACP: HTTP 403 RSC 4103 ACCESS DENIED; discovery hides bulb2; userApp group command still 2001 per member</td><td>ACP acop 63/35 on control container (Lab 5A Part F); residual origin binding Lab 5</td></tr>
<tr><td>TH-06</td><td>SSH password brute force / password login on gateway</td><td>PasswordAuthentication yes, unlimited tries</td><td>ssh -o PubkeyAuthentication=no → Permission denied (publickey); MaxAuthTries 3; fail2ban sshd 5/10m/30m active</td><td>key-only SSH, AllowGroups sudo, fail2ban, ufw (Lab 4 Parts B,C)</td></tr>
<tr><td>TH-02</td><td>Device certificate validation: no cert / rogue CA / hostname mismatch (own test)</td><td>Anonymous 1883, no identity</td><td>T3 peer did not return a certificate; T6 certificate verify failed / bad certificate; T7 certificate verify failed</td><td>mTLS require_certificate true + CA-signed per-device certs (Lab 3)</td></tr>
</table>

<h2>Part F — Secure-by-default review</h2>
<table>
<tr><th>Secure-by-default decision</th><th>Status</th><th>Gap / action</th></tr>
<tr><td>No universal or default credentials anywhere (devices, gateway, Mobius, dashboard, Grafana)</td><td>Pass (mostly)</td><td>Named accounts (nikaiman, danish, haziq, hadi), no pi account, key-only SSH, random MySQL password; GAP: shared superuser origin Sgrp3admin and dbpass in conf.json — rotate superuser origin before demo, conf.json owner-only, secrets in .gitignore</td></tr>
<tr><td>Every plaintext port is closed, not just unused</td><td>Partial</td><td>Gateway: 1883 closed; ufw filters all but 22/8883/8884; GAP: Windows host baseline Mosquitto still listens on 1883 (used by Mobius internal notifications) and Mobius 7579 is plain HTTP (firewalled to GW IP only); action: bind Windows Mosquitto to 127.0.0.1, enable TLS 8443 in Lab 5</td></tr>
<tr><td>Deny by default in broker ACLs, oneM2M ACPs and host firewalls</td><td>Partial</td><td>ufw deny incoming; Mosquitto allow_anonymous false + ACL; ACP verified Lab 5A; GAP: Mobius permissive (no allowedAeIds / acpiAttachPolicy), Lab 5A ACP was demo only; action: enable Mobius hardening and attach ACP to every actuator container</td></tr>
<tr><td>Updates are signed and the device rejects rollback</td><td>Pass in software, gap on device</td><td>Lab 3 Part E: valid v3 ACCEPTED, tampered REJECTED invalid signature, signed v1 REJECTED rollback attempt; GAP: not yet integrated into ESP32 firmware (task T-01)</td></tr>
<tr><td>Only the minimum personal data is collected; retention is defined</td><td>Pass by design</td><td>No personal data; occupancy distance reduced to binary ~6 cm threshold; retention 30 d raw / 12 months aggregates + security events / 90 d broker logs / 7 d DB backup / NVS 200 events; GAP: automated retention job + DPIA trigger note (Clause 6.2(c)(iv)) in Lab 7</td></tr>
<tr><td>The system fails safe when connectivity or verification fails</td><td>Pass (mostly)</td><td>Tamper button → red LED + buzzer; TLS failure → no publish; bridge Restart=on-failure; ufw default deny; GAP: bridge drops messages after timeout when Mobius is unreachable — add bounded buffer + offline test (Lab 7)</td></tr>
</table>
<p class="small"><b>New tasks in the project plan:</b> T-01 integrate signed-update verification into ESP32 (Danish) · T-02 Mobius hardening: allowedAeIds, acpiAttachPolicy, TLS 8443 + client-cert origin binding (Hadi) · T-03 secure Windows host Mosquitto 1883 + rotate superuser origin (Nik) · T-04 attach ACP to all actuator containers (Nik/Haqiq) · T-05 retention/audit job + dashboard (Lab 7, Hadi) · T-06 dashboard RBAC + MFA (Lab 7).</p>

<h2>Reflection questions</h2>
<ol>
<li><b>Which trust boundary carries the most threats?</b> TB2 (IoT network + gateway zone) and the TB1/TB2 and TB2/TB3 crossings: the gateway terminates untrusted device traffic (mTLS, ACL) and forwards to the server zone (bridge → Mobius), concentrating network, identity and host-management threats (TH-01..03, TH-06..08, TH-14).</li>
<li><b>Retained threat:</b> TH-14 DoS (residual Medium 6). On the isolated host-only lab subnet likelihood is low (3) and impact is availability-only (3); full mitigation (DDoS protection/HA) is disproportionate for a prototype. Retained with monitoring (Lab 7) and ufw/Mosquitto limits; risk owner sign-off recorded.</li>
<li><b>How validation changed likelihood ratings:</b> TH-01 4→2 (1883 closed, TLS-only capture), TH-03 4→1 (Denied PUBLISH), TH-06 4→2 (publickey-only + fail2ban). TH-04 stayed Medium: 4103 proves the ACP works, but the origin header is still self-asserted without TLS client-cert binding (Lab 5 task).</li>
<li><b>What Lab 7 dashboard must detect:</b> missing telemetry / availability drops (TH-14), unknown device identities and Denied PUBLISH spikes (TH-02/TH-03), 4103 ACCESS DENIED bursts from unexpected originators (TH-04), SSH brute-force / fail2ban events (TH-06), tampered or rolled-back update attempts (TH-12), log tampering (TH-10) and service/port drift (TH-07).</li>
</ol>
</body></html>"""
with open(os.path.join(BASE, "Lab6_Threat_Model_grp3.html"), "w", encoding="utf-8") as f:
    f.write(html_doc)

print("built: threat_register.md, threatmodel/grp3-threat-model.json, Lab6_Threat_Model_grp3.html")
print("threats:", len(THREATS))
