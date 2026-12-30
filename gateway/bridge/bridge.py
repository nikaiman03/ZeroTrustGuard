#!/usr/bin/env python3
"""ZeroTrustGuard bridge: campus/+/telemetry over mTLS (8883) -> Mobius oneM2M via nginx mTLS (8443).

Runs as systemd service bridge.service, user bridge.
Certificates in /opt/bridge: ca.crt, bridge.crt, bridge.key.
Origin Cbridge (least privilege; ACP acp-telemetry grants CREATE only on telemetry containers).
"""
import json
import os

import paho.mqtt.client as mqtt
import requests
from paho.mqtt.enums import CallbackAPIVersion

BROKER = os.environ.get("BROKER", "gw.grp3.lab")
PORT = int(os.environ.get("MQTT_PORT", "8883"))
CSE = os.environ.get("CSE", "https://mobius.grp3.lab:8443/Mobius").rstrip("/")
ORIGIN = os.environ.get("M2M_ORIGIN", "Cbridge")
PKI = os.environ.get("PKI", os.path.dirname(os.path.abspath(__file__)))
CA, CRT, KEY = (os.path.join(PKI, "ca.crt"), os.path.join(PKI, "bridge.crt"), os.path.join(PKI, "bridge.key"))


def post_cin(device, payload, ri):
    headers = {
        "X-M2M-Origin": ORIGIN,
        "X-M2M-RI": ri,
        "X-M2M-RVI": "3",
        "Accept": "application/json",
        "Content-Type": "application/json;ty=4",
    }
    body = {"m2m:cin": {"con": payload}}
    try:
        return requests.post(f"{CSE}/{device}/telemetry", json=body, headers=headers, timeout=10,
                             verify=CA, cert=(CRT, KEY))
    except requests.RequestException as e:
        print(f"[bridge] error posting {device}: {e}", flush=True)
        return None


def on_connect(client, userdata, flags, reason_code, properties=None):
    print(f"[bridge] connected to {BROKER}:{PORT} rc={reason_code}", flush=True)
    client.subscribe("campus/+/telemetry", qos=0)
    print("[bridge] subscribed campus/+/telemetry", flush=True)


def on_message(client, userdata, msg):
    parts = msg.topic.split("/")
    if len(parts) != 3:
        return
    device = parts[1]
    payload = msg.payload.decode("utf-8", errors="replace")
    try:
        json.loads(payload)
    except ValueError:
        print(f"[bridge] skip non-JSON from {device}", flush=True)
        return
    r = post_cin(device, payload, f"cin-{msg.mid}")
    if r is not None:
        print(f"[bridge] {msg.topic} -> POST {CSE}/{device}/telemetry {r.status_code} rsc={r.headers.get('X-M2M-RSC')}", flush=True)


def main():
    c = mqtt.Client(CallbackAPIVersion.VERSION2, client_id="bridge")
    c.tls_set(ca_certs=CA, certfile=CRT, keyfile=KEY)
    c.tls_insecure_set(False)
    c.on_connect = on_connect
    c.on_message = on_message
    c.connect(BROKER, PORT, 60)
    c.loop_forever()


if __name__ == "__main__":
    main()
