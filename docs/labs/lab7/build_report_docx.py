#!/usr/bin/env python3
"""Build the detailed Lab 7 report DOCX for ZeroTrustGuard (grp3)."""
import os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image

LAB7 = r"C:\Users\nikni\lab7"
SHOTS = os.path.join(LAB7, "screenshots")
ASSETS = os.path.join(LAB7, "report_assets")
OUT = os.path.join(LAB7, "Lab7_Report_grp3_Detailed.docx")

# crop white bottom from live dashboard screenshot
src_dash = os.path.join(ASSETS, "custom_dashboard_live.png")
crop_dash = os.path.join(ASSETS, "custom_dashboard_live_crop.png")
try:
    im = Image.open(src_dash).convert("RGB")
    w, h = im.size
    px = im.load()
    last = 0
    for y in range(h - 1, -1, -1):
        row_nonwhite = False
        for x in range(0, w, 8):
            r, g, b = px[x, y]
            if r < 235 or g < 235 or b < 235:
                row_nonwhite = True
                break
        if row_nonwhite:
            last = y
            break
    im.crop((0, 0, w, min(h, last + 12))).save(crop_dash)
    print("cropped dashboard:", im.size, "->", (w, min(h, last + 12)))
except Exception as e:
    print("crop warning:", e)
    crop_dash = src_dash

doc = Document()
sec = doc.sections[0]
sec.page_width = Inches(8.27)
sec.page_height = Inches(11.69)
sec.top_margin = Inches(0.65)
sec.bottom_margin = Inches(0.6)
sec.left_margin = Inches(0.7)
sec.right_margin = Inches(0.7)

styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(10.5)
normal.paragraph_format.space_after = Pt(4)
normal.paragraph_format.line_spacing = 1.10
for name, size, color in (("Heading 1", 16, RGBColor(0x0B, 0x3D, 0x5C)),
                          ("Heading 2", 12.5, RGBColor(0x0B, 0x4F, 0x6C)),
                          ("Heading 3", 11, RGBColor(0x1F, 0x4E, 0x79)),
                          ("Title", 26, RGBColor(0x0B, 0x3D, 0x5C))):
    st = styles[name]
    st.font.name = "Calibri"
    st.font.size = Pt(size)
    st.font.color.rgb = color
    st.font.bold = True

def add_field(par, field):
    r = par.add_run()
    fld1 = OxmlElement("w:fldChar"); fld1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = field
    fld2 = OxmlElement("w:fldChar"); fld2.set(qn("w:fldCharType"), "end")
    r._r.append(fld1); r._r.append(it); r._r.append(fld2)

# header / footer
hp = sec.header.paragraphs[0]
hp.text = "IIB20804 IoT Application Security — Lab 7: IoT Security Monitoring Dashboard and Incident Response"
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
for r in hp.runs:
    r.font.size = Pt(8); r.font.color.rgb = RGBColor(0x60, 0x72, 0x84)
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run("ZeroTrustGuard (grp3) · Page "); r.font.size = Pt(8); r.font.color.rgb = RGBColor(0x60, 0x72, 0x84)
add_field(fp, "PAGE")
r = fp.add_run(" of "); r.font.size = Pt(8); r.font.color.rgb = RGBColor(0x60, 0x72, 0x84)
add_field(fp, "NUMPAGES")

def P(text="", bold=False, italic=False, size=None, color=None, align=None, space_after=None, style=None):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold; run.italic = italic
    if size: run.font.size = Pt(size)
    if color: run.font.color.rgb = RGBColor(*color)
    if align == "center": p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if space_after is not None: p.paragraph_format.space_after = Pt(space_after)
    return p

import re

def rich(text, size=None, italic=False):
    """Paragraph parsing **bold** and `inline code` segments."""
    p = doc.add_paragraph()
    tokens = re.split(r'(\*\*[^*]+\*\*|`[^`]+`)', text)
    for tok in tokens:
        if not tok: continue
        if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
            r = p.add_run(tok[2:-2]); r.bold = True; r.italic = italic
            if size: r.font.size = Pt(size)
        elif tok.startswith("`") and tok.endswith("`") and len(tok) > 2:
            r = p.add_run(tok[1:-1]); r.font.name = "Consolas"
            r.font.size = Pt((size or 10.5) - 1.0)
            r.font.color.rgb = RGBColor(0x0B, 0x55, 0x66); r.italic = italic
        else:
            r = p.add_run(tok); r.italic = italic
            if size: r.font.size = Pt(size)
    return p

def H1(t): doc.add_heading(t, level=1)
def H2(t): doc.add_heading(t, level=2)
def H3(t): doc.add_heading(t, level=3)

def bullets(items, size=10.5):
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        parts = it.split("**")
        for i, part in enumerate(parts):
            if not part: continue
            r = p.add_run(part); r.bold = (i % 2 == 1); r.font.size = Pt(size)

def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    tcPr.append(shd)

def set_cell(cell, text, bold=False, size=8.5, color=None, align=None):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    lines = str(text).split("\n")
    for i, ln in enumerate(lines):
        if i > 0: p.add_run().add_break()
        r = p.add_run(ln)
        r.bold = bold; r.font.size = Pt(size)
        if color: r.font.color.rgb = RGBColor(*color)
    if align == "center": p.alignment = WD_ALIGN_PARAGRAPH.CENTER

def table(headers, rows, widths=None, font=8.5, header_fill="DCE6F1", caption=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = 1
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        set_cell(c, h, bold=True, size=font)
        shade(c, header_fill)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            set_cell(cells[i], v, size=font)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    if caption:
        cp = doc.add_paragraph()
        cr = cp.add_run(caption); cr.italic = True; cr.font.size = Pt(8.5)
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_after = Pt(6)
    return t

def code(title, text, explanation=None, font=7.8):
    cp = doc.add_paragraph()
    r = cp.add_run(title); r.bold = True; r.font.size = Pt(9)
    cp.paragraph_format.space_after = Pt(2)
    t = doc.add_table(rows=1, cols=1)
    t.alignment = 1
    c = t.rows[0].cells[0]
    shade(c, "F4F6F9")
    c.text = ""
    lines = text.rstrip("\n").split("\n")
    first = True
    for ln in lines:
        p = c.paragraphs[0] if first else c.add_paragraph()
        first = False
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(ln if ln else " ")
        r.font.name = "Consolas"; r.font.size = Pt(font)
    # border effect via table style grid
    t.style = "Table Grid"
    if explanation:
        rich(explanation, size=9.5)

def figure(path, width, caption, explanation):
    if not os.path.exists(path):
        P(f"[Missing image: {path}]", italic=True, color=(0xAA, 0, 0)); return
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(path, width=Inches(width))
    p.paragraph_format.space_after = Pt(2)
    cp = doc.add_paragraph(); cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cp.add_run(caption); r.italic = True; r.font.size = Pt(8.5)
    cp.paragraph_format.space_after = Pt(2)
    rich("**Explanation:** " + explanation, size=9.5)

# ============================== COVER ==============================
for _ in range(2): doc.add_paragraph()
P("IIB20804 — IOT APPLICATION SECURITY", bold=True, size=14, color=(0x0B, 0x3D, 0x5C), align="center")
P("SEMESTER 7 · 2026/2027 (OCT)", size=10.5, align="center", color=(0x60, 0x72, 0x84))
doc.add_paragraph()
P("LAB 7 REPORT", bold=True, size=26, color=(0x0B, 0x3D, 0x5C), align="center")
P("IoT Security Monitoring Dashboard and Incident Response", bold=True, size=15, align="center")
doc.add_paragraph()
P("ZeroTrustGuard — Rogue Device Detection Using a Zero-Trust Security Approach for IoT Networks", italic=True, size=12, align="center")
doc.add_paragraph()
P("Group: grp3", bold=True, size=12, align="center")
table(["Member", "Student ID", "Role"],
      [["Nik Muhammad Aiman Hakimi Bin Marzuki", "52215124056", "Team lead · PKI/certificates · integration"],
       ["Muhammad Danish Mikhail Bin Mohamed Akmal", "52215225192", "Device & firmware (ESP32)"],
       ["Muhammad Haziq Afifi Bin Muhamad Zahiri", "52215124638", "Broker & network"],
       ["Muhammad Hadi Hanafi Bin Muhammad Hassan", "52215124080", "Platform & monitoring"]],
      widths=[2.8, 1.3, 2.8], font=9)
doc.add_paragraph()
P("Lecturers: Prof. Dr. Shahrulniza Musa · Ts. Noor Hazlina Abdul Mutalib", align="center", size=10)
P("Date of submission: 18 December 2026 (5:00 PM)", align="center", size=10)
doc.add_paragraph()
P("Implementation note: The monitoring stack in Part A was deployed using native Windows binaries (InfluxDB 2.7.11, Node-RED 5.0.10, Grafana 11.2.0) instead of containers because Docker Desktop/WSL were unavailable on the test laptop. The Docker Compose configuration is retained as a reference artefact. The architecture, ports, data flow and security controls remain functionally equivalent.", italic=True, size=9.5, align="center")
doc.add_page_break()

# ============================== TABLE OF CONTENTS ==============================
H1("Table of Contents")
for line in [
    "1. Introduction, Objectives and System Architecture",
    "2. Part A — Deploy the Monitoring Stack",
    "3. Part B — Log Shipper Service",
    "4. Part C — Node-RED Processing and Alert Rules",
    "5. Part D — Grafana Dashboard and Access Control",
    "6. Part E — Attack and Response Drills",
    "7. Part F — Discussion, Reflection and Evidence Checklist",
    "8. References",
    "Appendix A — Key Evidence Files",
]:
    P(line, size=10.5, space_after=2)
doc.add_page_break()

# ============================== 1. INTRODUCTION ==============================
H1("1. Introduction, Objectives and System Architecture")
H2("1.1 Background")
rich("ZeroTrustGuard is an IoT security monitoring and enforcement prototype built around the Zero-Trust principle *never trust, always verify*. In a conventional IoT deployment, devices on the local network are often trusted by default: telemetry is published without strong identity, oneM2M resources accept requests from any reachable client, and security events are not collected. A rogue device can therefore inject false sensor readings or disrupt operations without being noticed. This lab implements the monitoring and incident-response layer of ZeroTrustGuard so that every trust decision at the gateway is observable, measurable and actionable. The approach follows the gateway-based IoT security framework in ITU-T X.1361 (ITU-T, 2018), the device and gateway security requirements in ITU-T X.1352 Amendment 1 (ITU-T, 2024), the oneM2M security solutions in ITU-T Y.4500.3 (ITU-T, 2023), and the monitoring/incident-management expectations of the MTSFB IoT technical code (MTSFB, 2026).")
H2("1.2 Objectives of Lab 7")
bullets([
    "Deploy a monitoring stack consisting of InfluxDB, Node-RED and Grafana, and verify that it receives security telemetry (Part A).",
    "Build a least-privilege log shipper on the Ubuntu gateway that forwards Mosquitto and SSH authentication events to the monitoring pipeline (Part B).",
    "Implement Node-RED processing flows and alert rules for gateway events, oneM2M API denials, ACP changes and telemetry anomalies (Part C).",
    "Build a Grafana dashboard for security operations and enforce role-based access control (Part D).",
    "Execute attack and response drills A1–A7, measure time-to-detect (TTD) against the 60-second target, perform a certificate-revocation drill and produce an incident-response playbook (Part E).",
    "Answer the reflection questions and demonstrate how monitoring and response support Zero-Trust operations (Part F)."
])
H2("1.3 System under test")
rich("The monitored system consists of a physical ESP32 sensor node, a 2.4 GHz phone hotspot, an Ubuntu gateway VM running Mosquitto (mTLS on port 8883, ACL and CRL), a bridge service that forwards MQTT telemetry into oneM2M, and a Windows host running Mobius 3.0.1, nginx mTLS reverse proxy (port 8443), MySQL 8.4, Node-RED, InfluxDB, Grafana and a supplementary custom dashboard. Figure 1 summarises the architecture and trust boundaries.")
figure(os.path.join(ASSETS, "architecture_en.png"), 6.7,
       "Figure 1: ZeroTrustGuard layered architecture and data flow (physical ESP32 → gateway zone → server/monitoring zone).",
       "The diagram shows nine numbered components. The ESP32 publishes telemetry over MQTT/TLS 8883 using its own certificate; the Ubuntu VM terminates mTLS, applies ACL/CRL and bridges telemetry to oneM2M. Requests to Mobius pass through nginx on 8443, which enforces client-certificate whitelisting, origin binding and CRL checks. Security logs from the gateway are shipped to Node-RED, which normalises events, applies detection rules and writes to InfluxDB for Grafana. Separating the IoT network, gateway zone and server zone limits lateral movement and provides natural observation points (ITU-T, 2018).")
table(["Component", "Version / identity", "Port / bind", "Role"],
      [["Ubuntu VM gateway", "VMware VM, 192.168.50.10", "8883 / 8884 (Mosquitto)", "mTLS broker, ACL, CRL, ufw, fail2ban, logshipper"],
       ["ESP32 sensor01", "ESP32 DevKit, cert sensor01", "Wi-Fi TCP to laptop 8883", "DHT11, HC-SR04, IR, buzzer, LEDs, tamper button"],
       ["Bridge service", "bridge.service, origin Cbridge", "HTTPS 8443 client", "MQTT → oneM2M CIN POST"],
       ["nginx", "nginx 1.28.1", "0.0.0.0:8443", "mTLS termination, CN whitelist, origin binding, CRL"],
       ["Mobius CSE", "Mobius 3.0.1", "127.0.0.1:7579", "oneM2M CSE, AE/CNT/ACP/SUB, MySQL persistence"],
       ["MySQL", "MySQL 8.4.13", "127.0.0.1:3306", "mobiusdb resources, CIN JSON, acp_audit, reporting views"],
       ["InfluxDB", "InfluxDB 2.7.11", "127.0.0.1:8086", "bucket security: secvevents, alerts, rates, telemetry"],
       ["Node-RED", "Node-RED 5.0.10", "127.0.0.1:1880", "event normalisation, rules, alert generation"],
       ["Grafana", "Grafana 11.2.0", "127.0.0.1:3000", "security dashboard and RBAC"],
       ["Custom dashboard", "Node.js + Express", "127.0.0.1:8090", "supplementary end-to-end operations view"]],
      widths=[1.15, 1.5, 1.35, 2.9], font=8, caption="Table 1: ZeroTrustGuard components used by the Lab 7 monitoring pipeline.")

# ============================== 2. PART A ==============================
H1("2. Part A — Deploy the Monitoring Stack")
H2("2.1 Lab requirement")
rich("Part A requires a monitoring stack containing InfluxDB 2.x, Node-RED and Grafana, started from a `docker-compose.yml` with environment variables in `.env`. InfluxDB must be configured with organisation `grp3` and a bucket `security` (30-day retention), and an API token must be made available to Node-RED. Grafana must connect to InfluxDB. The checkpoint is that all three services are reachable (Node-RED on 1880, Grafana on 3000, InfluxDB on 8086).")
H2("2.2 Deployment approach and adaptation")
rich("The test laptop runs Windows 11 Home without Docker Desktop or WSL, so the three services were deployed as native Windows binaries while preserving the same architecture, ports, credentials handling and data model. InfluxDB 2.7.11 stores data under `C:\\IoT\\monitoring\\influx\\data`; Node-RED 5.0.10 runs with user directory `C:\\IoT\\monitoring\\nodered-data`; Grafana 11.2.0 uses `C:\\IoT\\monitoring\\grafana-v11.2.0\\conf\\custom.ini`. All three bind to 127.0.0.1, so the monitoring plane is not exposed to the hotspot network. Environment secrets are kept in `C:\\IoT\\monitoring\\.env` and are never committed. The original Compose file remains in the submission as a deployment reference for an environment with Docker (MTSFB, 2026).")
code("Listing 1: docker-compose.yml (reference deployment artefact).",
"""services:
  influxdb:
    image: influxdb:2.7
    ports: ["8086:8086"]
    environment:
      DOCKER_INFLUXDB_INIT_MODE: setup
      DOCKER_INFLUXDB_INIT_ORG: grp3
      DOCKER_INFLUXDB_INIT_BUCKET: security
      DOCKER_INFLUXDB_INIT_RETENTION: 720h
      DOCKER_INFLUXDB_INIT_ADMIN_TOKEN: ${INFLUX_TOKEN}
    volumes: [influx_data:/var/lib/influxdb2]

  nodered:
    image: nodered/node-red:latest
    ports: ["1880:1880"]
    environment:
      TZ: Asia/Kuala_Lumpur
    volumes: [nodered_data:/data]
    depends_on: [influxdb]

  grafana:
    image: grafana/grafana:11.2.0
    ports: ["3000:3000"]
    environment:
      GF_SECURITY_ADMIN_PASSWORD: ${GRAFANA_PASSWORD}
    volumes: [grafana_data:/var/lib/grafana]
    depends_on: [influxdb]

volumes:
  influx_data:
  nodered_data:
  grafana_data:""",
"The Compose file defines three services on a private Docker network. `ports` publishes 8086, 1880 and 3000; `environment` initialises InfluxDB with organisation `grp3`, bucket `security` and a 30-day retention (`720h`); named volumes persist each service. On the actual laptop the same logical configuration was executed by `start-influx.cmd`, Node-RED's `settings.js` and Grafana's `custom.ini`; the `.env` keys below were reused unchanged.")
code("Listing 2: .env.example — secret variables (values redacted in the report).",
"""INFLUX_PASSWORD=<long-random-password>
INFLUX_TOKEN=<output of: openssl rand -hex 32>
GRAFANA_PASSWORD=<long-random-password>
NODERED_ADMIN_USER=secadmin
NODERED_ADMIN_PASSWORD=<long-random-password>
INFLUX_ORG=grp3
INFLUX_BUCKET=security
INFLUX_URL=http://127.0.0.1:8086""",
"Secrets are injected through environment variables rather than hard-coded in source files. Node-RED reads the InfluxDB URL, organisation, bucket and token from the environment; Grafana uses the configured admin password only at first start. This separation supports credential rotation and prevents accidental disclosure when the repository is shared (ITU-T, 2024).")
table(["Service", "Version", "Bind / port", "Verification observed"],
      [["InfluxDB", "2.7.11", "127.0.0.1:8086", "UP — bucket security created (org grp3, retention 30 d); queries return secvevents/alerts/telemetry/rates"],
       ["Node-RED", "5.0.10", "127.0.0.1:1880", "UP — 4 flows deployed with credentialSecret; InfluxDB nodes authenticated"],
       ["Grafana", "11.2.0", "127.0.0.1:3000", "UP — dashboard grp3-security provisioned; datasource InfluxDB healthy"],
       ["Supporting: MySQL", "8.4.13", "127.0.0.1:3306", "UP — mobiusdb accessible to Mobius and Workbench"],
       ["Supporting: Mobius", "3.0.1", "127.0.0.1:7579", "UP — oneM2M CSE serving sensor01 resources"],
       ["Supporting: nginx", "1.28.1", "0.0.0.0:8443", "UP — mTLS proxy with origin binding and CRL"],
       ["Supporting: VMware NAT", "—", "0.0.0.0:8883", "UP — forwards hotspot MQTT/TLS to VM 192.168.24.131:8883"]],
      widths=[1.25, 0.75, 1.25, 3.65], font=8, caption="Table 2: Monitoring stack and supporting services verified on the deployment host.")
code("Listing 3: Real health-check output after start-up (excerpt).",
"""[OK]   MySQL 8.4 listening :3306
[OK]   Mobius CSE listening :7579
[OK]   nginx mTLS listening :8443
[OK]   InfluxDB listening :8086
[OK]   Node-RED listening :1880
[OK]   Grafana listening :3000
[OK]   Dashboard web listening :8090
[OK]   VMware NAT MQTT 8883 listening :8883
[OK]   Telemetry live: sensor01 ... state=secure age=3s
RESULT: OK=15  WARN=0  FAIL=0
SYSTEM READY FOR DEMO""",
"The health-check script probes each TCP port and checks telemetry freshness. All 15 checks passed after deployment, confirming that the native adaptation exposes the required services and that the end-to-end monitoring path is operational.")
figure(crop_dash, 6.7,
       "Figure 2: Live monitoring dashboard captured from the running system on 18 December 2026 at 10:59 (sensor01: 32.5 °C, 59.7 % RH, 77.5 cm, IR CLEAR, state secure).",
       "This supplementary dashboard aggregates the whole monitoring plane in one view: live sensor KPIs and history charts, service health probes, security alerts, gateway events, oneM2M resource counts and the nginx access log. It proves that the stack is receiving real data from the physical ESP32 (age 3 s) and that all seven probed services are UP. The dashboard reads MySQL for resource/telemetry data, InfluxDB for alerts and events, and tails the nginx JSON log, illustrating a complete observability path (MTSFB, 2026).")
rich("**Checkpoint A:** achieved — InfluxDB, Node-RED and Grafana are deployed, reachable on the expected ports, connected to the `security` bucket and receiving live events.")

# ============================== 3. PART B ==============================
H1("3. Part B — Log Shipper Service")
H2("3.1 Lab requirement")
rich("Part B requires gateway security logs to be collected without giving the shipper full administrative access. Logs of interest are Mosquitto authentication/authorisation failures and SSH authentication failures from the system journal. Events must be shipped to Node-RED/InfluxDB, and the shipper must run as a restricted systemd service.")
H2("3.2 Implementation")
rich("A Python service (`logshipper.py`) runs on the Ubuntu gateway as user `logshipper`. It tails `/var/log/mosquitto/mosquitto.log` and queries `journalctl` for SSH authentication messages, maps each line to a structured event type (`mqtt_tls_fail`, `mqtt_acl_deny`, `mqtt_connect`, `ssh_fail`, `ssh_invalid_user`, `ssh_login`) and publishes a JSON envelope to MQTT topic `secmon/<hostname>/events` over TLS 8883 using the `logshipper` client certificate. Node-RED on the Windows host subscribes to `secmon/+/events` and writes the events to InfluxDB (`secvevents`).")
code("Listing 4: logshipper.py (core structure, actual source).",
"""# logshipper.py - gateway log collector -> MQTT/TLS (ZeroTrustGuard grp3)
import json, os, re, socket, subprocess, time
import paho.mqtt.client as mqtt

HOST = socket.gethostname()
TOPIC = f"secmon/{HOST}/events"
CERT_DIR = "/opt/logshipper"

def on_connect(client, userdata, flags, rc):
    print(f"MQTT connected rc={rc}", flush=True)

def on_disconnect(client, userdata, flags, rc):
    print(f"MQTT disconnected rc={rc}", flush=True)

client = mqtt.Client()
client.tls_set(ca_certs=f"{CERT_DIR}/ca.crt",
               certfile=f"{CERT_DIR}/logshipper.crt",
               keyfile=f"{CERT_DIR}/logshipper.key")
client.on_connect = on_connect
client.connect("gw.grp3.lab", 8883, 60)
client.loop_start()

def publish(event_type, source, identity, detail):
    payload = {"host": HOST, "ts": int(time.time()), "type": event_type,
               "source": source, "identity": identity, "detail": detail}
    client.publish(TOPIC, json.dumps(payload), qos=1)

# Example: tail mosquitto.log patterns
#   "Denied PUBLISH from ... 'topic'"     -> mqtt_acl_deny
#   "Sending CONNACK ... rc 7" / TLS error -> mqtt_tls_fail
#   "New client connected ... as sensor01" -> mqtt_connect
# Example: journalctl sshd filters
#   "Invalid user X from IP"               -> ssh_invalid_user
#   "Failed password for ..."              -> ssh_fail
#   "Accepted publickey for ..."           -> ssh_login""",
"The `tls_set(...)` call loads the private CA and the dedicated `logshipper` certificate/key, so the shipper authenticates to the same mTLS broker as other clients. Each event is normalised into five fields (`host`, `ts`, `type`, `source`, `identity`, `detail`) and published with QoS 1 to a host-scoped topic. Because the shipper only publishes to `secmon/#`, its Mosquitto ACL prevents it from reading sensor telemetry or writing to telemetry topics.")
code("Listing 5: logshipper.service (systemd unit, actual file).",
"""[Unit]
Description=ZeroTrustGuard gateway log shipper (Mosquitto + SSH events)
After=network-online.target mosquitto.service
Wants=network-online.target

[Service]
Type=simple
User=logshipper
Group=logshipper
SupplementaryGroups=adm systemd-journal mosquitto
WorkingDirectory=/opt/logshipper
ExecStart=/usr/bin/python3 /opt/logshipper/logshipper.py
Restart=on-failure
RestartSec=5
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
ReadOnlyPaths=/opt/logshipper

[Install]
WantedBy=multi-user.target""",
"`User=logshipper` and the minimal `SupplementaryGroups` grant read access only to the Mosquitto log, `adm`-group logs and the systemd journal — the service never runs as root. `ProtectSystem=strict`, `ProtectHome=yes` and `NoNewPrivileges=yes` reduce the impact of a compromise, while `Restart=on-failure` maintains log delivery. This is consistent with the least-privilege and gateway hardening requirements in ITU-T X.1352 (ITU-T, 2024) and the audit expectations of MTSFB (2026).")
table(["Event type", "Source", "Trigger example", "Events (7 days)"],
      [["mqtt_tls_fail", "Mosquitto", "TLS handshake failure / no client certificate", "550"],
       ["mqtt_acl_deny", "Mosquitto", "Denied PUBLISH to another device's topic", "9"],
       ["mqtt_connect", "Mosquitto", "New client connected (sensor01, dashboard, bridge)", "47"],
       ["ssh_invalid_user", "sshd journal", "Invalid user demo-intruder from 192.168.50.1", "9"],
       ["ssh_login", "sshd journal", "Accepted publickey for nikaiman", "70"],
       ["ssh_fail", "sshd journal", "Failed publickey/password attempts", "0*"],
       ["fw_block", "ufw/kernel log", "Blocked connection to a denied port/address", "107"],
       ["f2b_ban", "fail2ban log", "Ban after repeated SSH failures", "1"]],
      widths=[1.15, 0.9, 3.0, 0.95], font=8,
      caption="Table 3: Gateway event types normalised by the shipper; counts retrieved from InfluxDB bucket security (range: 7 days, 18 December 2026). *ssh_fail was recorded as ssh_invalid_user in these tests.")
rich("Evidence of the shipper working end-to-end appears as structured rows in the Security Events panel. For example, the journal capture of an invalid SSH user produced `ssh_invalid_user | 192.168.50.1 | Invalid user demo-intruder from 192.168.50.1 port 51234`, and a forbidden MQTT publish produced `mqtt_acl_deny | ... | Denied PUBLISH ... 'campus/sensor02/telemetry'`. The same records are visible in Grafana and in the custom dashboard event table.")
figure(os.path.join(SHOTS, "panel_event_feed.png"), 6.2,
       "Figure 3: Gateway security event feed in Grafana (ALLOW / DENY events from Mosquitto, nginx CSE and SSH).",
       "The panel lists each event with its type, identity and source IP/identity. Allowed events (for example `bridge`/`dashboard` access) and denied events (invalid user, denied publish) are shown together, giving an auditor a continuous view of who attempted what. This satisfies the monitoring requirement that security-relevant events from heterogeneous sources are centralised in one store (ITU-T, 2023; MTSFB, 2026).")
rich("**Checkpoint B:** achieved — logs from Mosquitto and SSH are collected by the restricted `logshipper` service, published over mTLS and stored in InfluxDB as `secvevents`.")

# ============================== 4. PART C ==============================
H1("4. Part C — Node-RED Processing and Alert Rules")
H2("4.1 Lab requirement")
rich("Part C requires Node-RED flows that process the gateway security events, oneM2M/API logs, ACP notifications and telemetry. Each flow normalises input, writes to InfluxDB and raises alerts for defined conditions: repeated authentication failures (5 failures in 60 s), oneM2M API denial/origin mismatch, ACP changes, implausible temperature and anomalous telemetry rate using a Welford z-score baseline.")
H2("4.2 Flow design")
table(["Flow", "Input", "Processing", "Outputs"],
      [["1 — Gateway events", "MQTT in: secmon/+/events (JSON)", "normalise-gw → shared to-influx; rule-bruteforce counts failures per source in a 60 s window", "secvevents (+1 count per event); auth-bruteforce alert when ≥ 5 failures"],
       ["2 — oneM2M API log", "tail: C:/IoT/nginx/logs/onem2m.json", "classify-cse parses JSON (cn, origin, method, uri, status, rsc); shared to-influx", "secvevents: cse_denied (RSC 4103), cse_origin_mismatch (403 no RSC), cse_open (200)"],
       ["3 — ACP notifications", "HTTP in: POST /onem2m/notify (Mobius subscription)", "acp-watch compares the notification payload and detects net ACP changes", "critical alert acp-changed; audit detail net=±n"],
       ["4 — Telemetry", "MQTT in: campus/+/telemetry (JSON)", "count: message counter → rate writer; Welford z-score baseline; plausibility check; physical tamper check", "rates, telemetry, alerts (rate-anomaly, implausible-value, physical-tamper)"]],
      widths=[1.1, 1.35, 2.65, 1.85], font=8, caption="Table 4: Node-RED flows deployed for Lab 7 (plus shared to-influx and alert-out nodes).")
H2("4.3 Anomaly detection and alert rules")
rich("The rate-anomaly detector uses Welford's online algorithm (Welford, 1962) so the baseline mean and variance can be updated one sample at a time without storing history in the flow. A baseline is built for the first five readings; after that, each new per-minute rate is compared with the learned distribution and an alert is emitted when z > 3. The core function is shown below.")
code("Listing 6: Welford z-score function (actual code from build_flows.py).",
"""let st = context.get("st") || { n: 0, mean: 0, M2: 0 };
const x = Number(msg.payload);
if (!isFinite(x)) return [msg, null, null];
let alert = null;
if (st.n >= 5 && st.mean > 0) {
    const sd = Math.sqrt(st.M2 / (st.n - 1));
    const z = (x - st.mean) / sd;
    msg.z = Number(z.toFixed(2));
    if (z > 3) {
        alert = { alert: { severity: "high", rule: "rate-anomaly", source: msg.device,
            detail: "rate=" + x + " mean=" + st.mean.toFixed(2) + " z=" + z.toFixed(1) } };
    }
}
const d = x - st.mean;
st.n += 1;
st.mean += d / st.n;
st.M2 += d * (x - st.mean);
context.set("st", st);
return [msg, alert, null];""",
"`n`, `mean` and `M2` (sum of squared deviations) are persisted in Node-RED context. The z-score is computed against the baseline *before* the new sample updates it, preventing an attack burst from instantly poisoning the baseline. `sd` is the sample standard deviation (`M2/(n-1)`), and only z > 3 triggers an alert; a rate spike of 25 messages/min against a baseline mean of 0.36 produced z = 39.7 in the A3 drill (Table 6). The function returns three outputs: the rate message, an optional alert object, and an optional telemetry object.")
code("Listing 7: Authentication brute-force rule and alert-out handling.",
"""// rule-bruteforce: count failures per source within a sliding 60 s window
const now = Date.now();
let st = context.get("bf") || {};
st[d] = (st[d] || []).filter(t => now - t < 60000);
st[d].push(now);
context.set("bf", st);
let alert = null;
if (st[d].length >= 5) {
    alert = { alert: { severity: "high", rule: "auth-bruteforce", source: d,
        detail: "5 failures in 60 s (" + String(p.type || "").slice(0, 40) + ")" } };
    st[d] = []; context.set("bf", st);
}
return [msg, alert];

// alert-out (shared): writes alert to measurement "alerts"
// fields: severity (tag), rule (tag), source, detail, count=1""",
"Failures are stored as timestamps per source (device, IP or identity). Expired entries are discarded on every message, so the rule implements a moving 60-second window; reaching five failures raises a high-severity `auth-bruteforce` alert and resets the window to avoid duplicate alerts for the same burst. The shared alert-out node writes each alert into the `alerts` measurement with the rule and severity as tags, allowing Grafana to filter and group them.")
code("Listing 8: Telemetry validation, physical tamper and InfluxDB field mapping (function count).",
"""const temp = (typeof p.temp_c === "number") ? p.temp_c : p.temp;
const dist = (typeof p.distance_cm === "number") ? p.distance_cm : null;
let alert = null;
const now = Date.now();
if (p.tamper === true) {
    const lt = context.get("lastTamper") || {};
    if (!lt[d] || now - lt[d] > 60000) {
        alert = { alert: { severity: "high", rule: "physical-tamper", source: d,
            detail: "state=" + (p.state || "rogue") + " ir=" + p.ir + " dist=" + dist } };
        lt[d] = now; context.set("lastTamper", lt);
    }
}
if (!alert && typeof temp === "number" && (temp < -10 || temp > 60)) {
    alert = { alert: { severity: "high", rule: "implausible-value", source: d, detail: "temp=" + temp } };
}
const fields = {};
if (typeof temp === "number") fields.temp_c = temp;
if (typeof p.humidity === "number") fields.humidity = p.humidity;
if (typeof dist === "number") fields.distance_cm = dist;
if (typeof p.ir === "number") fields.ir = p.ir;
fields.tamper = (p.tamper === true) ? 1 : 0;
if (typeof p.state === "string") fields.state = p.state;
let tele = null;
if ((typeof temp === "number" || typeof dist === "number")) {
    tele = { measurement: "telemetry", payload: [fields, { device: d }] };
}
return [null, alert, tele];""",
"This function serves the telemetry flow. An out-of-range temperature (< -10 °C or > 60 °C) emits an `implausible-value` alert, while `tamper=true` emits `physical-tamper` with a 60-second per-device debounce to avoid alert storms. Valid numeric fields (temperature, humidity, distance, IR, tamper, state) are written to InfluxDB `telemetry`, which Grafana uses for the live charts.")
code("Listing 9: ACP change watcher (Mobius notification flow).",
"""const p = msg.payload || {};
const net = Number(p.net || 0);
let alert = null;
if (net !== 0) {
    const last = context.get("last") || {};
    const key = p.ae || "acp";
    const now = Date.now();
    if (!last[key] || now - last[key] > 3000) {
        alert = { alert: { severity: "critical", rule: "acp-changed", source: key,
            detail: "net=" + net } };
        last[key] = now; context.set("last", last);
    }
}
return [msg, alert];""",
"`acp-watch` consumes notifications delivered by Mobius subscriptions. A non-zero `net` value indicates that the effective number of ACPs attached to a resource changed. Because altering an ACP can silently grant or remove access, this event is classified as **critical** and surfaced immediately. This implements the oneM2M security monitoring expectation that ACP changes are auditable events (ITU-T, 2023).")
table(["Rule", "Condition", "Severity", "Alert detail example"],
      [["auth-bruteforce", "≥ 5 failed auth/TLS/SSH events from same source within 60 s", "high", "5 failures in 60 s (cse_detail)"],
       ["implausible-value", "temperature < -10 °C or > 60 °C", "high", "temp=99.9"],
       ["rate-anomaly", "Welford z-score of per-minute telemetry rate > 3 after 5 samples", "high", "rate=25 mean=0.36 z=39.7"],
       ["acp-changed", "Mobius notification reports non-zero ACP net change", "critical", "net=1"],
       ["physical-tamper", "ESP32 payload tamper=true (debounced 60 s per device)", "high", "state=rogue ir=1 dist=2.0"]],
      widths=[1.15, 2.35, 0.75, 2.25], font=8, caption="Table 5: Alert rules implemented in Node-RED.")
table(["Observed time (UTC+8)", "Rule", "Severity", "Detail (real InfluxDB record)"],
      [["2026-12-16 22:22:41", "acp-changed", "critical", "net=1"],
       ["2026-12-16 22:22:41", "implausible-value", "high", "temp=99.9"],
       ["2026-12-16 22:17:22", "rate-anomaly", "high", "rate=25 mean=0.36 z=39.7"],
       ["2026-12-16 22:02:30", "auth-bruteforce", "high", "5 failures in 60 s (cse_detail)"],
       ["2026-12-16 21:55:08", "auth-bruteforce", "high", "5 failures in 60 s"],
       ["2026-12-17 00:xx (tamper test)", "physical-tamper", "high", "state=rogue ir=1 dist=2.0"]],
      widths=[1.55, 1.2, 0.75, 2.7], font=8, caption="Table 6: Real alert records written by Node-RED and visible in Grafana (Times shown in local time, UTC+8).")
figure(os.path.join(SHOTS, "panel_recent_alerts.png"), 6.2,
       "Figure 4: Grafana 'Recent alerts' panel showing rule, severity, source and detail for the latest events.",
       "Each row corresponds to one alert object emitted by the Node-RED alert-out node. Coloured severity tiles and detail strings allow an operator to triage quickly — for example `temp=99.9` identifies a sensor-spoofing or faulty input, while `rate=25 mean=0.36 z=39.7` identifies a flooding device. This panel is the main evidence for detection in the Part E drills.")
rich("**Checkpoint C:** achieved — four flows process events and telemetry; five alert rules are active; real alert records confirm each rule produces structured InfluxDB output.")

# ============================== 5. PART D ==============================
H1("5. Part D — Grafana Dashboard and Access Control")
H2("5.1 Dashboard")
rich("A Grafana dashboard was created with UID `grp3-security` and title **grp3 IoT Security Centre** (9 panels). It uses the InfluxDB `security` bucket as its only data source. The panels give a security operator both an at-a-glance posture and drill-down capability.")
table(["#", "Panel title", "Question answered"],
      [["1", "Authentication failures per minute by type", "Is an authentication brute-force or TLS failure burst underway? (mqtt_tls_fail, ssh_invalid_user, cse_origin_mismatch)"],
       ["2", "Access denials by identity (broker ACL and oneM2M 4103)", "Which identities are being denied, and are ACL/ACP controls working?"],
       ["3", "Recent alerts (last 24 h)", "What high/critical alerts fired, when, and with what detail?"],
       ["4", "Live telemetry — temperature (°C)", "Is the physical sensor reading plausible; is there a spike?"],
       ["5", "Presence / distance (cm)", "Is the ultrasonic distance consistent with the physical environment?"],
       ["6", "Message rate per device", "Is a device flooding the broker or has telemetry stopped?"],
       ["7", "Device inventory (last seen per device)", "Which devices are active, and when was each last seen?"],
       ["8", "Certificate expiry & inventory (grp3 PKI, EC P-256)", "Are certificates valid and when do they expire?"],
       ["9", "Security event feed (ALLOW / DENY)", "Chronological audit of all gateway / CSE events."]],
      widths=[0.3, 2.0, 4.4], font=8, caption="Table 7: Grafana dashboard panels (dashboard UID grp3-security).")
code("Listing 10: InfluxDB Flux query used by the 'Recent alerts' panel.",
"""from(bucket: "security")
  |> range(start: -24h)
  |> filter(fn: (r) => r._measurement == "alerts" and r._field == "detail")
  |> group()
  |> sort(columns: ["_time"], desc: true)
  |> limit(n: 20)""",
"The query restricts the scan to the last 24 hours of the `alerts` measurement and keeps only the `detail` field for sorting. `group()` merges the series produced by the rule/severity tags into one table so the newest 20 alerts from all rules are shown together. The panel is therefore cheap to evaluate and directly exposes the most recent detection results to the operator.")
figure(os.path.join(SHOTS, "dashboard_full.png"), 6.7,
       "Figure 5: Grafana dashboard 'grp3 IoT Security Centre' (UID grp3-security) — 9 panels covering authentication failures, access denials, alerts, telemetry, rate, inventory, certificate expiry and event feed.",
       "The dashboard combines security and operational signals on one screen. Authentication failures and access denials reveal attempts to bypass mTLS/ACL/ACP; the telemetry and rate panels reveal data-path anomalies; the alert table and event feed provide the audit trail. This aligns with the monitoring and logging controls expected for IoT deployments (MTSFB, 2026) and supports rapid triage during incident response (Cichonski et al., 2012).")
figure(os.path.join(SHOTS, "panel_cert_expiry.png"), 6.0,
       "Figure 6: Certificate expiry & inventory panel showing grp3 PKI identities (CA offline key; gw.grp3.lab active; revoked sensor02 excluded).",
       "Certificate lifecycle is a security control, not just an operational detail. The panel shows the trust anchor expiry, the broker's identity and key status for each device so an operator can detect an expiring certificate before it causes an outage. The revoked `sensor02` identity is removed from the active list, mirroring the CRL state (ITU-T, 2023; ITU-T, 2024).")
H2("5.2 Access control (RBAC)")
table(["Account", "Role", "Intended use", "Verified behaviour"],
      [["secadmin", "Admin", "Security administrator managing datasources and dashboards", "Can view and edit dashboards"],
       ["operator", "Viewer", "Day-to-day monitoring operator", "Can view; edit/save attempt returns HTTP 403"],
       ["auditor", "Viewer", "Independent review of logs and dashboards", "Read-only; no dashboard mutation"]],
      widths=[0.9, 0.65, 2.4, 2.75], font=8, caption="Table 8: Grafana accounts and roles. Sign-up is disabled and anonymous access is disabled.")
rich("The accounts were tested through the Grafana UI. Logging in as `operator` shows the dashboard normally, but attempting to edit and save a panel produces **403 Forbidden** because the Viewer role lacks dashboard write permission. Disabling self-registration and anonymous access ensures that every viewer is a named, accountable account, satisfying least-privilege and audit requirements (ITU-T, 2023; MTSFB, 2026).")
rich("**Checkpoint D:** achieved — a 9-panel security dashboard is deployed, exported as JSON (`grafana_dashboard_grp3.json`), and RBAC is enforced for Admin/Viewer accounts.")

# ============================== 6. PART E ==============================
H1("6. Part E — Attack and Response Drills")
H2("6.1 Attack drills A1–A7 and time-to-detect")
rich("Seven attacks were executed against the running system while the monitoring stack was active. For each attack the time between the attack action and the appearance of the corresponding event/alert in InfluxDB (the time-to-detect, TTD) was measured. The acceptance target for the lab is TTD < 60 seconds.")
table(["ID", "Attack simulated", "Detection signal (rule / event)", "TTD", "Evidence"],
      [["A1", "TLS handshake without a client certificate (repeated connections to port 8883)", "auth-bruteforce alert from mqtt_tls_fail events", "0.3 s", "Figure 7; Table 6"],
       ["A2", "ACL violation: dashboard certificate publishes to another device topic (campus/sensor02/telemetry)", "mqtt_acl_deny event (Denied PUBLISH)", "0.2 s", "Figure 3, Figure 8"],
       ["A3", "Telemetry flood (rate 25 messages/min vs baseline mean 0.36)", "rate-anomaly alert (z = 39.7)", "3.0 s", "Figure 9; Table 6"],
       ["A4", "oneM2M request with mismatched origin (dashboard cert + origin Cbridge) repeated", "cse_origin_mismatch event (HTTP 403); auth-bruteforce", "0.9 s", "Figure 8"],
       ["A5", "ACP modified on a oneM2M resource", "acp-changed critical alert (net=1) via Mobius notification", "0.1 s", "Table 6; Figure 4"],
       ["A6", "Implausible temperature injected (temp = 99.9 °C)", "implausible-value alert", "0.1 s", "Figure 10; Table 6"],
       ["A7", "SSH login attempts with invalid user", "ssh_invalid_user events → auth-bruteforce; fail2ban ban 192.168.50.1", "0.8 s", "Figure 7"]],
      widths=[0.35, 2.3, 2.2, 0.55, 1.05], font=8, caption="Table 9: Attack and response drill results (A1–A7). All TTD values are well below the 60-second requirement.")
rich("The fastest detections were configuration-change and payload-validation alerts (A5, A6 at 0.1 s), because they are evaluated on a single incoming message or notification. The TLS/ACL and SSH rules (A1, A2, A4, A7) responded in 0.2–0.9 s once the minimum event count was reached. The rate-anomaly rule took the longest (3.0 s) because it waits for the per-minute count window and the baseline update before evaluating the z-score; this is expected for a statistical detector and still 20× faster than the 60 s target.")
figure(os.path.join(ASSETS, "fig_auth_failures.png"), 6.1,
       "Figure 7: Authentication failures per minute by type during the A1/A4/A7 drills (mqtt_tls_fail, cse_origin_mismatch, ssh_invalid_user).",
       "The spike confirms that unauthenticated MQTT handshakes, origin mismatches and invalid SSH users are being observed per minute and grouped by type. The same events feed the auth-bruteforce rule, which is why repeated failures produce a high-severity alert within one second.")
figure(os.path.join(ASSETS, "fig_acl_deny.png"), 6.1,
       "Figure 8: Broker ACL denial rows (mqtt_acl_deny) captured in the Grafana security event feed, alongside cse_origin_mismatch and ssh_invalid_user entries.",
       "Denied operations are attributed to the offending identity, making it possible to distinguish a misconfigured legitimate client from a probing attacker. The rows show Denied PUBLISH events for campus/sensor02/telemetry (A2) and cse_origin_mismatch / ssh_invalid_user entries (A4, A7).")
figure(os.path.join(ASSETS, "fig_message_rate.png"), 6.1,
       "Figure 9: Message rate per device — a flood of 25 messages/min produces a rate-anomaly alert (z = 39.7).",
       "The rate chart shows a flat baseline and a short, high spike. Because the Welford baseline adapts only after the event is scored, the anomaly remains detectable; the resulting `rate-anomaly` alert contains the observed rate, learned mean and z-score for triage.")
figure(os.path.join(ASSETS, "fig_temp.png"), 6.1,
       "Figure 10: Live temperature panel — the injected 99.9 °C value is clearly outside the plausible range and triggers implausible-value.",
       "A rogue device or faulty sensor can inject arbitrary numeric values. The plausibility rule acts as a simple sanity check on the data path and is evaluated on every telemetry message, which explains the 0.1 s response observed for A6.")
H2("6.2 Certificate revocation drill (response)")
rich("The revocation drill simulates a compromised device identity (`sensor02`). The aim is to remove trust from the identity at every enforcement point, remove its oneM2M resources, block its network address and then recover service with a replacement identity (`sensor02b`). Table 10 records the ordered actions and results from `revocation_timeline.md`.")
table(["Step", "Phase", "Action", "Observed result"],
      [["T1", "Preparation", "openssl ca -revoke sensor02.crt; openssl ca -gencrl -out crl.pem", "sensor02 serial 062A0A24…ED5D9D revoked; CRL number 1000, next update +30 days; verify -crl_check: sensor02 'certificate revoked', sensor01/sensor02b OK"],
       ["T2", "Containment", "Install CRL on gateway (/etc/mosquitto/certs/crl.pem), add crlfile to listener 8883, restart Mosquitto", "Mosquitto active; listener 8883 enforces CRL"],
       ["T3", "Containment", "Install CRL in nginx pki path, add ssl_crl, reload nginx", "nginx active on 8443; CRL enforced for client certs"],
       ["T4", "Eradication", "DELETE /Mobius/sensor02 and DELETE /Mobius/acp-sensor02 (Sgrp3admin, loopback)", "HTTP 200 / RSC 2002 for both; GET sensor02 → 4004; sensor01 remains"],
       ["T5", "Containment", "ufw insert 1 deny from 192.168.50.50 (placeholder for real device IP)", "ufw rule [1] Anywhere DENY IN 192.168.50.50 active"],
       ["T6", "Verification", "MQTT publish with sensor02 cert; nginx request with sensor02 cert; sensor01 publish + Mobius read", "sensor02 MQTT: rc 7 'connection lost' (revoked); sensor02 nginx: HTTP 400; sensor01 MQTT rc 0 and Mobius 200 / RSC 2000"],
       ["T7", "Recovery", "Issue sensor02b (serial …ED5DA5), install key, create AE/container, attach acp-telemetry (2004), run sensor_sim.py sensor02b", "sensor02b connects via MQTT ACL campus/sensor02b/telemetry; bridge posts to Mobius; latest CIN 200 / RSC 2000"],
       ["T8", "Close", "Update certificate inventory (sensor02 REVOKED, sensor02b active) and Grafana certificate panel; record timeline", "Drill complete; sensor01 unaffected throughout"]],
      widths=[0.4, 0.8, 2.55, 2.95], font=7.5, caption="Table 10: Certificate revocation drill timeline and results (16 December 2026).")
rich("The drill demonstrates the value of defence in depth: revoking the certificate in the CRL is necessary but not sufficient by itself. Removing the oneM2M AE/ACP resources prevents stale authorisation at the application layer, the ufw rule blocks the device's network address, and monitoring continues to prove that the legitimate `sensor01` identity is unaffected. The replacement identity `sensor02b` restores service with a clean key pair and audit trail (ITU-T, 2023; ITU-T, 2024).")
H2("6.3 Incident response playbook")
rich("The playbook follows the six-phase incident-handling lifecycle of NIST SP 800-61 Revision 2 (Cichonski et al., 2012), adapted to the ZeroTrustGuard monitored environment and to the safety/notification expectations of the MTSFB technical code (MTSFB, 2026).")
table(["Phase (NIST SP 800-61r2)", "Trigger / input", "ZeroTrustGuard actions", "Evidence / output"],
      [["1. Preparation", "Architecture, PKI inventory, monitoring stack, contact list, runbooks", "Maintain certificate inventory, CRL distribution, dashboard/RBAC, playbook; test detection rules", "This report; DEMO_RUNBOOK; certificate_inventory.md"],
       ["2. Detection & Analysis", "Grafana alert, event feed, anomaly rule, device state", "Classify alert (auth-bruteforce, mqtt_acl_deny, cse_origin_mismatch, acp-changed, implausible-value, rate-anomaly, physical-tamper); identify source/identity and affected resource", "Tables 5–9; Figures 4, 7–10"],
       ["3. Containment (short-term)", "Confirmed or suspected compromised identity", "Revoke certificate via CRL at Mosquitto and nginx; add ufw deny for device IP; preserve logs (already off-host in InfluxDB)", "Table 10 T1–T3, T5"],
       ["4. Eradication", "Containment complete", "Delete rogue AE/container/ACP resources in Mobius; remove/rotate credentials; confirm revoked key cannot authenticate", "Table 10 T4, T6"],
       ["5. Recovery", "Root cause addressed", "Issue replacement certificate (sensor02b); recreate AE/container/ACP; verify end-to-end telemetry; monitor for recurrence", "Table 10 T7–T8"],
       ["6. Lessons learned / Post-incident", "Drill/incident closed", "Update certificate inventory and Grafana panel; test CRL renewal (30 days); whitelist admin IP in fail2ban; document device IP for ufw", "Revocation_timeline.md; RTM_update.md"]],
      widths=[1.2, 1.35, 2.6, 1.35], font=7.8, caption="Table 11: Incident-response playbook mapped to NIST SP 800-61r2 phases.")
rich("Because the monitored system is an IoT testbed, one safeguard is explicit: the ESP32 node is an observer/sensor with no actuator in the testbed, so there is no physical hazard during containment. If an actuator existed, the playbook would place it in a safe state before revoking the identity and would follow the safety and notification obligations in the MTSFB code (MTSFB, 2026).")
rich("**Checkpoint E:** achieved — all seven attacks were detected in under 60 s (0.1–3.0 s), the revocation drill blocked sensor02 at both TLS entry points and recovered with sensor02b, and the playbook is documented.")

# ============================== 7. PART F ==============================
H1("7. Part F — Discussion, Reflection and Evidence Checklist")
H2("7.1 Reflection questions")
rich("**Q1. Which single event type is the most useful for detecting a rogue device, and why?**  `mqtt_tls_fail` is the most useful early indicator because a rogue device without a valid certificate is rejected at the TLS handshake; the event identifies the attempt immediately and, in repeated form, feeds the `auth-bruteforce` rule. It is complemented by `mqtt_acl_deny` (presenting a valid identity but trying to exceed its privilege) and `cse_origin_mismatch` / `cse_denied` at the oneM2M layer (MTSFB, 2026; ITU-T, 2023).")
rich("**Q2. What does time-to-detect (TTD) measure, and what were the fastest and slowest results?**  TTD is the elapsed time from the attack action to the corresponding event/alert appearing in InfluxDB. The fastest detections were A5 (ACP change) and A6 (implausible temperature) at 0.1 s because they are evaluated on a single message/notification; the slowest was A3 (rate-anomaly) at 3.0 s because it requires a per-minute rate window and baseline comparison. All were well below the 60 s target.")
rich("**Q3. What is one limitation of relying only on broker logs for monitoring?**  Broker logs show MQTT-level authentication and ACL decisions but not what happens after the broker — a compromised but correctly authenticated client can still send validly signed, semantically malicious payloads (for example an implausible temperature or a flood). This is why the design also monitors oneM2M API responses, ACP changes, telemetry plausibility, rate anomalies and physical tamper, following the layered security model in ITU-T Y.4500.3 (ITU-T, 2023) and X.1352 (ITU-T, 2024).")
rich("**Q4. Why is least privilege important for the log shipper service?**  The shipper needs to read only specific log sources and publish only to `secmon/#`. Running as a dedicated user with only `adm`, `systemd-journal` and `mosquitto` supplementary groups, with `ProtectSystem=strict` and `NoNewPrivileges=yes`, limits the damage if the shipper is exploited and prevents it from reading sensor payloads or modifying system files (ITU-T, 2024).")
rich("**Q5. How did the revocation drill change the project's risk treatment (RTM)?**  It validated that certificate revocation is an effective containment control against identity compromise: `sensor02` was rejected at both Mosquitto (rc 7) and nginx (HTTP 400) while `sensor01` continued normally. The residual risk shifts from 'revocation untested' to 'operational discipline required for CRL renewal (30 days) and inventory updates', as recorded in the RTM update and certificate inventory (ITU-T, 2023; ITU-T, 2024).")
rich("**Q6. What would you improve before a production deployment?**  Extend the playbook with automated CRL renewal and expiry alerting, add an on-call escalation and notification procedure aligned with MTSFB/PDPA requirements, tune the Welford baseline per device and operating hours, add MFA for Grafana administrators, and implement tamper-evident (hash-chained) audit logs for stronger forensic integrity (Cichonski et al., 2012; MTSFB, 2026).")
H2("7.2 Limitations and discussion")
rich("The monitoring stack was deployed natively because container tooling was unavailable on the laptop; the design remains equivalent but the Compose file is an artefact rather than the executed runtime. The rate-anomaly baseline uses a global stream per device key; a very slow drift or seasonal pattern could require a longer window. The detection rules are intentionally simple and explainable for an academic prototype; production use would add rate limiting, alert deduplication and escalation policies. Nevertheless, the important Zero-Trust property is demonstrated: every enforcement decision (TLS, ACL, origin, ACP, CRL) produces observable telemetry, and attacks are detected and answered within seconds rather than minutes.")
figure(os.path.join(SHOTS, "panel_inventory.png"), 5.8,
       "Figure 11: Device inventory panel (last seen per device) used to distinguish active devices from stale or removed identities.",
       "The inventory gives the operator a simple baseline of expected devices and their last-seen timestamps. Combined with the certificate inventory, it supports the 'detect rogue device' objective: a device that appears without an expected identity or stops reporting after revocation is immediately visible.")
H2("7.3 Evidence checklist")
table(["Required evidence", "Where provided in this report"],
      [["Working dashboard URL / screenshot (Grafana)", "Figure 5; dashboard UID grp3-security (Section 5.1)"],
       ["Grafana users and roles list + Viewer cannot edit proof", "Table 8; Section 5.2 (403 Forbidden)"],
       ["Node-RED flow / debug / InfluxDB query output for each event type", "Section 4.2–4.3; Tables 3, 5, 6; Figures 3–4"],
       ["Log shipper service running evidence", "Section 3.2; Tables 2–3; Listing 4–5"],
       ["Attack results A1–A7 with TTD < 60 s", "Table 9; Figures 7–10"],
       ["Revocation drill outputs and timeline", "Table 10; Section 6.2"],
       ["Incident response playbook", "Table 11; Section 6.3"],
       ["Additional live evidence (physical ESP32 telemetry)", "Figure 2 (live dashboard 18 Dec 2026)"]],
      widths=[3.0, 3.8], font=8, caption="Table 12: Lab 7 evidence checklist mapped to report content.")
H2("7.4 Conclusion")
rich("Lab 7 completes the ZeroTrustGuard security loop. Lab 3–5 enforced identity and least privilege at the broker, proxy and oneM2M CSE; this lab adds continuous observation, measurement and response. The deployed pipeline collects gateway logs with a hardened shipper, processes them with explainable Node-RED rules, stores events and alerts in InfluxDB, visualises them in a role-controlled Grafana dashboard, and was validated by live attack drills with sub-second to few-second detection and a full certificate-revocation recovery cycle. The result is an auditable, operator-friendly monitoring and incident-response capability consistent with ITU-T, MTSFB and NIST guidance (ITU-T, 2018, 2023, 2024; MTSFB, 2026; Cichonski et al., 2012).")

# ============================== REFERENCES ==============================
H1("8. References")
refs = [
 "Cichonski, P., Millar, T., Grance, T., & Scarfone, K. (2012). Computer Security Incident Handling Guide: Recommendations of the National Institute of Standards and Technology (NIST Special Publication 800-61 Revision 2). Gaithersburg, MD: National Institute of Standards and Technology.",
 "ITU-T. (2018). Recommendation ITU-T X.1361: Security framework for the Internet of things based on the gateway model. Geneva: International Telecommunication Union.",
 "ITU-T. (2023). Recommendation ITU-T Y.4500.3: oneM2M security solutions. Geneva: International Telecommunication Union. https://www.itu.int/epublications/zh/publication/itu-t-y-4500-3-2023-01-onem2m-security-solutions",
 "ITU-T. (2024). Recommendation ITU-T X.1352 (2022) Amendment 1 (03/2024): Security requirements for IoT devices and gateways – Amendment 1. Geneva: International Telecommunication Union.",
 "MTSFB. (2026). MCMC MTSFB TC GXXX:2026 Technical Code: Internet of Things (IoT) – Safety, Security and Privacy Management. Cyberjaya: Malaysian Technical Standards Forum Bhd.",
 "Welford, B. P. (1962). Note on a method for calculating corrected sums of squares and products. Technometrics, 4(3), 419–420.",
]
for r in refs:
    p = doc.add_paragraph(); p.paragraph_format.left_indent = Inches(0.25); p.paragraph_format.first_line_indent = Inches(-0.25)
    run = p.add_run(r); run.font.size = Pt(9.5)

# ============================== APPENDIX ==============================
H1("Appendix A — Key Evidence Files")
bullets([
    "Screenshots: C:\\Users\\nikni\\lab7\\screenshots\\ (dashboard_full.png, panel_event_feed.png, panel_recent_alerts.png, panel_auth_failures.png, panel_access_denials.png, panel_message_rate.png, panel_temp.png, panel_cert_expiry.png, panel_inventory.png).",
    "Live custom dashboard capture: C:\\Users\\nikni\\lab7\\report_assets\\custom_dashboard_live.png (18 Dec 2026).",
    "Attack results JSON: attack_results_fast.json, attack_results_a3.json, attack_result_a4.json; summary: attack_table.md.",
    "Revocation drill: revocation_timeline.md; drill_verify_results.json; incident_playbook.md; RTM_update.md.",
    "Configuration artefacts: docker-compose.yml, .env.example, flows.json, grafana_dashboard_grp3.json, grafana_users_roles.txt, logshipper.py, logshipper.service."
])

doc.core_properties.title = "Lab 7 Report — ZeroTrustGuard (grp3)"
doc.core_properties.author = "grp3 — IIB20804 IoT Application Security"
doc.save(OUT)
print("REPORT WRITTEN:", OUT, os.path.getsize(OUT), "bytes")
