# Lab 5A Evidence Summary (16 Dec 2026) - grp3

Environment: Mobius 3.0.1 on Windows (http://localhost:7579/Mobius), permissive config (no allowedAeIds / acpiAttachPolicy).
Note: official bulb.py and Postman collection were not present in the course folder; bulb.py was recreated from the
lab sheet specification (C:\Users\nikni\lab5\bulb.py). Requests were executed with equivalent Python scripts
(part_cd.py, part_e.py, part_f.py, cleanup.py); raw outputs in *_results.txt.

## Part A/B - device applications
bulb1: AE rn bulb1, origin Cbulb1, poa http://127.0.0.1:7001/notify; containers status/control (lbl light); cin off; sub-ctrl (nu, nct=1, enc net [3])
bulb2: AE rn bulb2, origin Cbulb2, poa http://127.0.0.1:7002/notify; same structure
Both terminals: 5 x CREATE -> HTTP 201 RSC=2001, then "ready".
Note: poa uses 127.0.0.1 because bulb.py runs on the same laptop as Mobius (lab says <LAPTOP_IP>).

## Part C - user application + discovery (origin CuserApp)
- CREATE AE userApp: 201/2001
- 2.1 discovery fu=1&ty=3&lbl=status -> ["Mobius/bulb1/status","Mobius/bulb2/status"]
- 2.2 discovery fu=1&ty=3&lbl=control -> ["Mobius/bulb1/control","Mobius/bulb2/control"]
- 2.3 lim=1 -> ["Mobius/bulb1/status"]
- 3.1 GET bulb1/status/la -> con "off"
- 3.2 GET bulb1?rcn=4 -> tree view (containers + subscription)

## Part D - groups and fan-out (origin CuserApp)
- CREATE grpStatus (mt=3, mid bulb1/status, bulb2/status) 201/2001
- CREATE grpControl (mt=3, mid bulb1/control, bulb2/control) 201/2001
- CREATE grpLatest (mt=0, mid bulb1/status/la, bulb2/status/la) 201/2001
- 5.1 GET userApp/grpStatus/fopt -> m2m:agr with both m2m:cnt, rsc 2000
- 5.2 GET userApp/grpLatest/fopt -> m2m:agr with both latest cin (con off)

## Part E - device control
- 6.1 POST bulb1/control con=on (CuserApp) -> 201/2001; bulb1 log: *** LIGHT ON ***
- 6.2 POST userApp/grpControl/fopt con=off -> m2m:agr 2001 per member; bulb1 & bulb2: *** LIGHT OFF ***
- 6.3 POST userApp/grpControl/fopt con=on -> 2001 per member; both bulbs: *** LIGHT ON ***
- 6.4 GET userApp/grpLatest/fopt -> both con "on"

## Part F - security reflection (ACP)
ACP created by bulb2 (origin Cbulb2, ty=1):
{"m2m:acp":{"rn":"acp-bulb2","pv":{"acr":[{"acor":["Cbulb2"],"acop":63},{"acor":["CuserApp"],"acop":35}]},"pvs":{"acr":[{"acor":["Cbulb2"],"acop":63}]}}}
Attached with PUT bulb2/control and bulb2/status (origin Cbulb2) acpi ["/Mobius/bulb2/acp-bulb2"] -> 200/2004

| Request | Before the ACP | After the ACP | What it shows |
|---|---|---|---|
| 7.1 / 8.1 Cintruder creates a command in bulb2/control | 201/2001, bulb2 switched OFF (anyone can operate) | HTTP 403, RSC 4103 ACCESS DENIED | Actuator protected by ACP |
| 7.2 / 8.2 Cintruder discovers containers | all: bulb1/status, bulb1/control, bulb2/status, bulb2/control (+ telemetry) | only bulb1/status, bulb1/control (+ telemetry); bulb2 hidden | DISCOVER restricted by ACP |
| 8.3 userApp group command | 2001 per member | 2001 per member; both bulbs switched OFF | Least privilege: legitimate app still works |

Q3 (protect bulb1 the same way): CREATE acp-bulb1 by Cbulb1 (Cbulb1 acop 63, CuserApp acop 35), PUT acpi on
bulb1/control & bulb1/status; Cintruder command bulb1/control -> 403/4103; Cintruder discovery -> {"m2m:uril":[]}.

Reflection answers:
1. The bulb (device AE) must create and attach the ACP because the ACP belongs to the resource owner; the creator of an
   ACP becomes its privileged administrator (pv/pvs). If the user application created it, the app could grant itself
   more rights or lock out the device; separation of duties keeps authorization under the device's own identity.
2. acop = 34 (RETRIEVE 2 + DISCOVERY 32) lets a dashboard read the status container and its contentInstances but has
   no CREATE (1), so it can never write a command. (Use 35 only for the user application that must also command.)
3. See Q3 above (acp-bulb1 and PUT acpi requests).
4. Nothing in this permissive lab stops it: X-M2M-Origin is a self-asserted header and the ACP trusts it. In Lab 5
   hardening, TLS with client certificates bound to the originator (mTLS + originator mapping to certificate CN)
   prevents spoofing the header.

## Clean-up (folder 9)
- bulb1, bulb2: PUT control & status acpi [] (200/2004); DELETE /bulb1/acp-bulb1, /bulb2/acp-bulb2 (200/2002)
- DELETE /userApp (origin CuserApp) 200/2002 -> groups removed; GET /userApp -> 404/4004
- bulb AEs remain registered (devices stay on the network); Mobius DB keeps bulb resources.

## Evidence files (C:\Users\nikni\lab5)
bulb.py, bulb1.log, bulb2.log, part_cd.py/.txt, part_e.py/.txt, part_f.py/.txt, cleanup.py/.txt
