#!/bin/bash
set -e
cp /tmp/server.crt_new /etc/mosquitto/certs/server.crt
chown root:root /etc/mosquitto/certs/server.crt
chmod 644 /etc/mosquitto/certs/server.crt
systemctl restart mosquitto
sleep 1
systemctl is-active mosquitto
openssl x509 -in /etc/mosquitto/certs/server.crt -noout -serial -ext subjectAltName
