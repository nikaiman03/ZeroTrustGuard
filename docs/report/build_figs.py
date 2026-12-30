from PIL import Image, ImageDraw, ImageFont
import os

LAB7 = r"C:\Users\nikni\lab7\screenshots"
ASSETS = r"C:\Users\nikni\lab7\report_assets"
OUT = r"C:\Users\nikni\lab_esp32\final_report\figures"
os.makedirs(OUT, exist_ok=True)

def font(size, bold=False):
    try:
        return ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf", size)
    except Exception:
        return ImageFont.load_default()

def composite(paths, out_path, cols=2, pad=14, bg=(17, 17, 17)):
    imgs = [Image.open(p).convert("RGB") for p in paths if os.path.exists(p)]
    if not imgs:
        return
    cell_w = max(i.width for i in imgs)
    cell_h = max(i.height for i in imgs)
    rows = (len(imgs) + cols - 1) // cols
    W = cols * cell_w + (cols + 1) * pad
    H = rows * cell_h + (rows + 1) * pad
    canvas = Image.new("RGB", (W, H), bg)
    for idx, im in enumerate(imgs):
        r, c = divmod(idx, cols)
        x = pad + c * (cell_w + pad) + (cell_w - im.width) // 2
        y = pad + r * (cell_h + pad) + (cell_h - im.height) // 2
        canvas.paste(im, (x, y))
    canvas.save(out_path, quality=95)
    print("saved", out_path, canvas.size)

# Section 6 attack detection panels (from Lab 7, 16 Dec 2026)
composite([
    os.path.join(LAB7, "panel_recent_alerts.png"),
    os.path.join(ASSETS, "fig_auth_failures.png"),
    os.path.join(ASSETS, "fig_access_denials.png"),
    os.path.join(ASSETS, "fig_message_rate.png"),
], os.path.join(OUT, "fig6_attack_panels.png"))

# Section 5/6 security event panels
composite([
    os.path.join(ASSETS, "fig_acl_deny.png"),
    os.path.join(LAB7, "panel_event_feed.png"),
    os.path.join(LAB7, "panel_cert_expiry.png"),
    os.path.join(LAB7, "panel_inventory.png"),
], os.path.join(OUT, "fig5_security_events.png"))

# Lab 1 evidence placeholder grid (files are not on disk; user to insert original screenshots)
items = [
    ("F1 - Anonymous subscribe", "A_sub_all.png"),
    ("F2 - Plaintext MQTT in Wireshark", "lab1_plain_mqtt.pcapng"),
    ("F3 - Telemetry injection", "injection.png"),
    ("F4 - Spoofed X-M2M-Origin", "spoof_origin.png"),
    ("F5 - Nmap open ports", "nmap_gateway.txt / nmap_server.txt"),
    ("F6 - Hardcoded Wi-Fi / cert in sketch", "sketch_review.png"),
    ("F7 - MySQL password in conf.json", "conf_json.png"),
]
W, H = 1400, 1090
canvas = Image.new("RGB", (W, H), (255, 255, 255))
d = ImageDraw.Draw(canvas)
cols = 2
cw, ch = 660, 240
pad = 25
f_title = font(22, True)
f_sub = font(18)
for idx, (title, fname) in enumerate(items):
    r, c = divmod(idx, cols)
    x = pad + c * (cw + pad)
    y = pad + r * (ch + pad)
    # dashed-ish border
    for xx in range(x, x + cw, 16):
        d.line([(xx, y), (min(xx + 8, x + cw), y)], fill=(120, 120, 120), width=2)
        d.line([(xx, y + ch), (min(xx + 8, x + cw), y + ch)], fill=(120, 120, 120), width=2)
    for yy in range(y, y + ch, 16):
        d.line([(x, yy), (x, min(yy + 8, y + ch))], fill=(120, 120, 120), width=2)
        d.line([(x + cw, yy), (x + cw, min(yy + 8, y + ch))], fill=(120, 120, 120), width=2)
    d.text((x + 30, y + 55), title, fill=(40, 40, 40), font=f_title)
    d.text((x + 30, y + 95), f"Insert Lab 1 screenshot: {fname}", fill=(110, 60, 60), font=f_sub)
    d.text((x + 30, y + 130), "(replace this box with the original capture)", fill=(120, 120, 120), font=f_sub)
canvas.save(os.path.join(OUT, "fig3_lab1_placeholder.png"))
print("saved placeholder grid")
