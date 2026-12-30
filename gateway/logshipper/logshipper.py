#!/usr/bin/env python3
"""Ship security-relevant gateway log lines as JSON events over MQTT/TLS (Lab 7 Part B)."""
import json
import re
import socket
import subprocess
import threading
import time

import paho.mqtt.client as mqtt

HOST = socket.gethostname()
RULES = [(t, re.compile(p)) for t, p in [
    ("mqtt_tls_fail", r"OpenSSL Error"),
    ("mqtt_acl_deny", r"Denied (PUBLISH|SUBSCRIBE) from (?P<id>\S+)"),
    ("mqtt_connect", r"New client connected from (?P<src>[\d.]+):(?P<port>\d+) as (?P<id>\S+)"),
    ("ssh_fail", r"Failed \S+ for (?:invalid user )?(?P<id>\S+) from (?P<src>[\d.]+)"),
    ("ssh_invalid_user", r"Invalid user (?P<id>\S+) from (?P<src>[\d.]+)"),
    ("ssh_login", r"Accepted \S+ for (?P<id>\S+) from (?P<src>[\d.]+)"),
    ("fw_block", r"\[UFW BLOCK\].*SRC=(?P<src>[\d.]+).*DPT=(?P<port>\d+)"),
    ("f2b_ban", r"Ban (?P<src>[\d.]+)"),
]]

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="logshipper")
c.tls_set(ca_certs="/opt/logshipper/ca.crt",
          certfile="/opt/logshipper/logshipper.crt",
          keyfile="/opt/logshipper/logshipper.key")
c.connect("gw.grp3.lab", 8883, 60)
c.loop_start()


def follow(cmd):
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    except Exception as e:
        print("follow failed", cmd[0], e, flush=True)
        return
    for line in proc.stdout:
        for etype, rx in RULES:
            m = rx.search(line)
            if m:
                ev = {"ts": time.time(), "host": HOST, "type": etype,
                      **m.groupdict(), "raw": line.strip()[:300]}
                c.publish(f"secmon/{HOST}/events", json.dumps(ev), qos=1)
                print("event", etype, m.groupdict(), flush=True)
                break


for cmd in (["tail", "-n0", "-F", "/var/log/mosquitto/mosquitto.log", "/var/log/fail2ban.log"],
            ["journalctl", "-f", "-n0", "-o", "cat"]):
    threading.Thread(target=follow, args=(cmd,), daemon=True).start()

print("logshipper started on", HOST, flush=True)
while True:
    time.sleep(60)
