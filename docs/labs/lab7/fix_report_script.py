import re

p = r"C:\Users\nikni\lab7\build_report_docx.py"
s = open(p, encoding="utf-8").read()

repl = {
    "\u00e2\u20ac\u201d": "\u2014",
    "\u00e2\u20ac\u201c": "\u2013",
    "\u00e2\u20ac\u00a6": "\u2026",
    "\u00c2\u00b0": "\u00b0",
    "\u00e2\u2020\u2019": "\u2192",
    "\u00c3\u2014": "\u00d7",
    "\u00e2\u20ac\u2122": "\u2019",
    "\u00e2\u20ac\u0153": "\u201c",
    "\u00e2\u20ac\u009d": "\u201d",
}
for a, b in repl.items():
    s = s.replace(a, b)

pattern = re.compile(
    r'figure\(os\.path\.join\(SHOTS, "panel_access_denials\.png"\), 5\.7,\s*\n\s*"Figure 8:[^\n]*\n\s*"Denied operations[^\n]*"\)'
)
newblock = (
    'figure(os.path.join(ASSETS, "fig_acl_deny.png"), 6.1,\n'
    '       "Figure 8: Broker ACL denial rows (mqtt_acl_deny) captured in the Grafana security event feed, alongside cse_origin_mismatch and ssh_invalid_user entries.",\n'
    '       "Denied operations are attributed to the offending identity, making it possible to distinguish a misconfigured legitimate client from a probing attacker. The rows show Denied PUBLISH events for campus/sensor02/telemetry (A2) and cse_origin_mismatch / ssh_invalid_user entries (A4, A7).")'
)
s2, n = pattern.subn(lambda m: newblock, s)
print("figure8 replaced:", n)
open(p, "w", encoding="utf-8").write(s2)

# report remaining mojibake chars
bad = [c for c in set(s2) if ord(c) > 127 and c not in "—–…°→×’“”"]
print("remaining non-ascii sample:", bad[:20])
