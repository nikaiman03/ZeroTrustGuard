# -*- coding: utf-8 -*-
"""Build the IIB20804 Mini Project Report - Sections 3, 5, 6, 7 (v2: Arial 11, justified, short sentences, heading styles)."""
import os
from docx import Document
from docx.shared import Pt, Cm, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

FIG = r"C:\Users\nikni\lab_esp32\final_report\figures"
OUT_DOCX = r"C:\Users\nikni\lab_esp32\final_report\IIB20804_MiniProjectReport_Group3_Parts3-5-6-7.docx"

DARK = RGBColor(0x1F, 0x3A, 0x5F)
ACCENT = RGBColor(0x1F, 0x4E, 0x79)
GREY = RGBColor(0x59, 0x59, 0x59)

doc = Document()

# ---------- page setup ----------
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.top_margin = Cm(2.2)
sec.bottom_margin = Cm(2.2)
sec.left_margin = Cm(2.4)
sec.right_margin = Cm(2.4)
sec.different_first_page_header_footer = True

# ---------- base style: Arial 11, justified ----------
st = doc.styles['Normal']
st.font.name = 'Arial'
st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Arial')
st.element.rPr.rFonts.set(qn('w:cs'), 'Arial')
pf = st.paragraph_format
pf.space_after = Pt(4)
pf.line_spacing = 1.1
pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

for name, size, color, before, after in [
    ('Heading 1', 16, DARK, 14, 6),
    ('Heading 2', 13, ACCENT, 10, 4),
    ('Heading 3', 11.5, ACCENT, 8, 3),
]:
    s = doc.styles[name]
    s.font.name = 'Arial'
    s.font.size = Pt(size)
    s.font.bold = True
    s.font.color.rgb = color
    # ensure eastAsia/cs fonts are Arial too
    rPr = s.element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts'); rPr.append(rFonts)
    for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
        rFonts.set(qn(a), 'Arial')
    s.paragraph_format.space_before = Pt(before)
    s.paragraph_format.space_after = Pt(after)
    s.paragraph_format.keep_with_next = True
    s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

# code style (keep Arial per instruction; slightly smaller to fit config excerpts)
code_style = doc.styles.add_style('CodeBlock', WD_STYLE_TYPE.PARAGRAPH)
code_style.font.name = 'Arial'
code_style.font.size = Pt(9)
code_style.paragraph_format.space_after = Pt(2)
code_style.paragraph_format.line_spacing = 1.0
code_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
code_style.paragraph_format.left_indent = Cm(0.25)

# caption style
cap_style = doc.styles.add_style('CaptionSmall', WD_STYLE_TYPE.PARAGRAPH)
cap_style.font.name = 'Arial'
cap_style.font.size = Pt(9.5)
cap_style.font.italic = True
cap_style.font.color.rgb = GREY
cap_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
cap_style.paragraph_format.space_before = Pt(2)
cap_style.paragraph_format.space_after = Pt(8)

# ---------- helpers ----------
def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hexcolor)
    tcPr.append(shd)

def set_repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement('w:tblHeader'); el.set(qn('w:val'), 'true'); trPr.append(el)

def no_split(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement('w:cantSplit'); el.set(qn('w:val'), 'true'); trPr.append(el)

def cell_text(cell, text, size=8.5, bold=False, color=None, mono=False, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ''
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.alignment = align
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.name = 'Arial'
    if color is not None:
        r.font.color.rgb = color

def add_table(headers, rows, widths, font_size=8.5, header_bg='1F4E79', mono_cols=(), align_cols=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    hdr = table.rows[0]
    set_repeat_header(hdr)
    for i, h in enumerate(headers):
        c = hdr.cells[i]
        shade(c, header_bg)
        cell_text(c, h, size=font_size, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF),
                  align=WD_ALIGN_PARAGRAPH.CENTER)
        c.width = widths[i]
    for row in rows:
        new_row = table.add_row()
        no_split(new_row)
        cells = new_row.cells
        for i, val in enumerate(row):
            p_align = WD_ALIGN_PARAGRAPH.LEFT
            if align_cols and i in align_cols:
                p_align = align_cols[i]
            cell_text(cells[i], str(val), size=font_size, align=p_align)
            cells[i].width = widths[i]
    for row in table.rows:
        for i, c in enumerate(row.cells):
            c.width = widths[i]
    return table

def add_para(text='', bold=False, italic=False, size=None, align=None, space_after=None, style=None):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    if text:
        r = p.add_run(text)
        r.bold = bold
        r.italic = italic
        r.font.name = 'Arial'
        if size:
            r.font.size = Pt(size)
    if align is not None:
        p.alignment = align
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    return p

def add_bullet(text, bold_lead=None):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.05
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if bold_lead:
        r = p.add_run(bold_lead); r.bold = True
    p.add_run(text)
    for r in p.runs:
        r.font.name = 'Arial'
    return p

def add_figure(path, caption, width_in=6.2):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(0)
    p.add_run().add_picture(path, width=Inches(width_in))
    cp = doc.add_paragraph(caption, style='CaptionSmall')
    return cp

def add_table_title(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True; r.font.name = 'Arial'; r.font.size = Pt(9.5)
    return p

def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('IIB20804 Mini Project Report · Group 3 (ZeroTrustGuard) · Page ')
    r.font.size = Pt(8); r.font.color.rgb = GREY; r.font.name = 'Arial'
    fld1 = OxmlElement('w:fldChar'); fld1.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText'); instr.set(qn('xml:space'), 'preserve'); instr.text = 'PAGE'
    fld2 = OxmlElement('w:fldChar'); fld2.set(qn('w:fldCharType'), 'end')
    r2 = p.add_run(); r2.font.size = Pt(8); r2.font.color.rgb = GREY; r2.font.name = 'Arial'
    r2._r.append(fld1); r2._r.append(instr); r2._r.append(fld2)

def add_header(section):
    hdr = section.header
    p = hdr.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run('IIB20804 IoT Application Security · Mini Project Report')
    r.font.size = Pt(8); r.font.color.rgb = GREY; r.font.name = 'Arial'

add_header(sec)
add_page_number_footer(sec)

# =====================================================================
# COVER SHEET (from the group's Assessment Coversheet)
# =====================================================================
t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run('ASSESSMENT COVERSHEET'); r.bold = True; r.font.size = Pt(15); r.font.color.rgb = DARK; r.font.name = 'Arial'
p = doc.add_paragraph('Attach this coversheet as the cover of your submission. All sections must be completed.')
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
for rr in p.runs:
    rr.italic = True; rr.font.size = Pt(8.5); rr.font.color.rgb = GREY; rr.font.name = 'Arial'

def section_bar(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(2)
    r = p.add_run(text); r.bold = True; r.font.size = Pt(10.5); r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF); r.font.name = 'Arial'
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement('w:shd'); shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), '1F4E79')
    pPr.append(shd)

section_bar('Section A: Submission Details')
ta = doc.add_table(rows=0, cols=2); ta.style = 'Table Grid'; ta.alignment = WD_TABLE_ALIGNMENT.CENTER
for k, v in [
    ('Programme:', 'Bachelor of Cybersecurity Technology'),
    ('Course Code & Name:', 'IIB20804 – IoT Application Security'),
    ('Course Lecturer(s):', 'Prof. Dr. Shahrulniza Musa / Ts. Noor Hazlina Abd Mutalib'),
    ('Submission Title:', 'Mini Project Report'),
    ('Deadline:', 'Day 30   Month 12   Year 2026     Time 11.59 pm'),
]:
    cells = ta.add_row().cells
    shade(cells[0], 'DCE6F1')
    cell_text(cells[0], k, size=9, bold=True)
    cell_text(cells[1], v, size=9)
    cells[0].width = Cm(4.3); cells[1].width = Cm(12.0)

p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(4)
for txt, b in [('Penalties: ', True), ('5% will be deducted per day to a maximum of four (4) working days, after which the submission will not be accepted. Plagiarised work is an Academic Offence in University Rules & Regulations and will be penalised accordingly.', False)]:
    rr = p.add_run(txt); rr.bold = b; rr.font.size = Pt(8.5); rr.font.name = 'Arial'

section_bar('Section B: Academic Integrity')
for line in [
    'I have read and understood UniKL’s policy on Plagiarism in University Rules & Regulations.',
    'This submission is my own, unless indicated with proper referencing.',
    'This submission has not been previously submitted or published.',
    'This submission follows the requirements stated in the course.',
]:
    pp = doc.add_paragraph(); pp.paragraph_format.space_after = Pt(1); pp.paragraph_format.left_indent = Cm(0.4)
    rr = pp.add_run('✓  ' + line); rr.font.size = Pt(9.5); rr.font.name = 'Arial'

section_bar('Section C: Submission Receipt (must be filled in manually)')
tc = doc.add_table(rows=2, cols=3); tc.style = 'Table Grid'; tc.alignment = WD_TABLE_ALIGNMENT.CENTER
for i, h in enumerate(['Student Receipt of Submission', 'Date & Time of Submission (stamp)', 'Student Name(s) / Student ID(s)']):
    shade(tc.rows[0].cells[i], 'DCE6F1')
    cell_text(tc.rows[0].cells[i], h, size=8.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
cell_text(tc.rows[1].cells[0], 'Student Receipt', size=8.5)
cell_text(tc.rows[1].cells[1], '30/12/2026', size=8.5)
cell_text(tc.rows[1].cells[2],
          'Muhammad Danish Mikhail Bin Mohamed Akmal — 52215225192\n'
          'Nik Muhammad Aiman Hakimi bin Marzuki — 52215124056\n'
          'Muhammad Haziq Afifi Bin Muhamad Zahiri — 52215124638\n'
          'Muhammad Hadi Hanafi Bin Muhammad Hassan — 52215124080', size=8)
for c in tc.rows[1].cells:
    c.width = Cm(5.5)

page_break()

# =====================================================================
# TITLE PAGE
# =====================================================================
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(30)
r = p.add_run('IIB20804 IOT APPLICATION SECURITY'); r.bold = True; r.font.size = Pt(12); r.font.color.rgb = ACCENT; r.font.name = 'Arial'
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run('MINI PROJECT REPORT (30%, CLO1)'); r.bold = True; r.font.size = Pt(11); r.font.color.rgb = GREY; r.font.name = 'Arial'
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(18)
r = p.add_run('ZeroTrustGuard: Rogue Device Detection Using a Zero-Trust Security Approach for IoT Networks')
r.bold = True; r.font.size = Pt(21); r.font.color.rgb = DARK; r.font.name = 'Arial'
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run('Group 3  ·  Semester October 2026  ·  Submitted 30 December 2026')
r.font.size = Pt(10.5); r.font.color.rgb = GREY; r.font.name = 'Arial'

doc.add_paragraph()
tm = doc.add_table(rows=0, cols=2); tm.style = 'Table Grid'; tm.alignment = WD_TABLE_ALIGNMENT.CENTER
for k, v in [
    ('Course', 'IIB20804 IoT Application Security'),
    ('Lecturer', 'Prof. Dr. Shahrulniza Musa / Ts. Noor Hazlina Abd Mutalib'),
    ('Programme', 'Bachelor of Cybersecurity Technology, UniKL MIIT'),
    ('Group members', '1. Nik Muhammad Aiman Hakimi bin Marzuki (52215124056) — Group Lead, PKI & integration\n'
                      '2. Muhammad Danish Mikhail Bin Mohamed Akmal (52215225192) — Device / ESP32 firmware\n'
                      '3. Muhammad Haziq Afifi Bin Muhamad Zahiri (52215124638) — Broker / network security\n'
                      '4. Muhammad Hadi Hanafi Bin Muhammad Hassan (52215124080) — oneM2M platform / monitoring'),
    ('Repository', '[private Git URL shared with the lecturer]'),
    ('Sections prepared by', 'Nik Muhammad Aiman Hakimi bin Marzuki: Sections 3, 5, 6 and 7'),
]:
    cells = tm.add_row().cells
    shade(cells[0], 'F2F2F2')
    cell_text(cells[0], k, size=9.5, bold=True)
    cell_text(cells[1], v, size=9.5)
    cells[0].width = Cm(3.6); cells[1].width = Cm(12.7)

doc.add_paragraph()
p = doc.add_paragraph('Contents of this document: 3. Baseline Security Assessment · 5. Recommended Mitigations and Design Decisions · 6. Implementation and Verification · 7. Residual Risk and Recommendations')
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
for rr in p.runs:
    rr.italic = True; rr.font.size = Pt(8.5); rr.font.color.rgb = GREY; rr.font.name = 'Arial'

page_break()

# =====================================================================
# SECTION 3 — BASELINE SECURITY ASSESSMENT
# =====================================================================
doc.add_heading('3. Baseline Security Assessment', level=1)

doc.add_heading('3.1 Baseline test method', level=2)
add_para('Lab 1 built an insecure baseline: an ESP32 node publishing to Mosquitto on default port 1883 with anonymous '
         'access, Mobius without access control, and plain-text credentials in configuration files. Six tests were run: '
         'wildcard subscription, Wireshark capture, topic injection, X-M2M-Origin spoofing, Nmap scan, and review of '
         'the sketch and configuration files.')

doc.add_heading('3.2 Findings', level=2)
add_para('Table 3.1 lists the seven findings (F1–F7) with their evidence, MTSFB category and the lab that fixed each.')
add_table_title('Table 3.1 — Lab 1 baseline findings, evidence, MTSFB mapping and remediation lab')
add_table(
    ['ID', 'Finding', 'Evidence file', 'MTSFB threat / weakness', 'Fixed in'],
    [
        ['F1', 'Broker allows anonymous clients; anyone can subscribe and read all topics.', 'A_sub_all.png', 'T-Sec-3 / R-Sec-5', 'Lab 3'],
        ['F2', 'Telemetry is plaintext; JSON payload is readable in Wireshark.', 'lab1_plain_mqtt.pcapng', 'T-Sec-4 / R-Sec-3', 'Lab 3'],
        ['F3', 'Anyone can inject fake readings into sensor01’s topic.', 'injection.png', 'T-Sec-3 / R-Sec-6', 'Lab 3, Lab 5'],
        ['F4', 'CSE accepts any X-M2M-Origin header.', 'spoof_origin.png', 'T-Sec-4 / R-Sec-7', 'Lab 5'],
        ['F5', 'Open ports and services on gateway and server.', 'nmap_gateway.txt, nmap_server.txt', 'T-Sec-1 / R-Sec-6', 'Lab 4'],
        ['F6', 'Wi-Fi and device credentials hardcoded in sketch.', 'sketch_review.png', 'T-Sec-3 / R-Sec-1', 'Lab 3'],
        ['F7', 'MySQL password stored in plain text in conf.json.', 'conf_json.png', 'T-Sec-3 / R-Sec-1', 'Lab 5'],
    ],
    widths=[Cm(0.9), Cm(5.7), Cm(3.4), Cm(2.7), Cm(1.9)],
    font_size=8.3,
)
doc.add_paragraph()

doc.add_heading('3.3 Analysis and remediation', level=2)
add_para('The findings cover three MTSFB themes: weak defaults and misconfiguration (T-Sec-3; R-Sec-1, R-Sec-5, '
         'R-Sec-6) in F1, F3, F6 and F7; adversary-in-the-middle exposure (T-Sec-4; R-Sec-3, R-Sec-7) in F2 and F4; '
         'and exposed attack surface (T-Sec-1; R-Sec-6) in F5. F1–F4 were rated High because they allow reading or '
         'injection without identity; F5–F7 were Medium.')
add_para('The baseline failed all three Zero-Trust principles: no explicit verification, no least privilege and no audit '
         'trail. Remediation was layered. Lab 3 added per-device certificates, mTLS on 8883, ACLs and credential '
         'removal. Lab 4 hardened the gateway with ufw, key-only SSH, fail2ban and loopback-only services. Lab 5 added '
         'ACPs, nginx origin binding and TLS 8443. Section 6 re-tests each control. No baseline finding remains open; '
         'residual risks are in Section 7.')
add_para('The original Lab 1 screenshot files were not recoverable after the testbed was hardened, so F1-F3 were '
         're-captured on an isolated insecure Mosquitto listener (port 1883, anonymous, plaintext) as shown in Figures '
         '3.1 and 3.2. Figures 3.3-3.6 present the remaining findings F4-F7.')
add_figure(os.path.join(FIG, 'fig3_F1F3_anonymous_injection.png'),
           'Figure 3.1 - Lab 1 baseline behaviour re-captured (F1 and F3): an anonymous subscriber receives telemetry '
           '(top) and anyone can publish a fake reading to campus/sensor01/telemetry (bottom).', width_in=6.2)
add_figure(os.path.join(FIG, 'fig3_F2_plaintext_wireshark.png'),
           'Figure 3.2 - Lab 1 baseline behaviour re-captured (F2): plaintext MQTT PUBLISH captured in Wireshark '
           '(filter tcp.port == 1883) showing the readable JSON payload.', width_in=6.3)
add_figure(os.path.join(FIG, 'fig3_F4_spoof_origin.png'),
           'Figure 3.3 - Lab 1 evidence F4 (re-captured): dashboard certificate with X-M2M-Origin Cbridge is rejected '
           'with HTTP 403 five times; nginx logs cse_origin_mismatch and the alert fires.', width_in=6.2)
add_figure(os.path.join(FIG, 'fig3_F5_nmap.png'),
           'Figure 3.4 - Lab 1 evidence F5: Nmap service scan of the gateway after hardening. Only 22, 8883 and 8884 '
           'are open; 1883, 7579, 3306 and 8443 are filtered.', width_in=6.2)
add_figure(os.path.join(FIG, 'fig3_F6_hardcoded.png'),
           'Figure 3.5 - Lab 1 evidence F6: Wi-Fi credential and MQTT settings hardcoded in the firmware secrets.h '
           '(credential values redacted).', width_in=5.4)
add_figure(os.path.join(FIG, 'fig3_F7_conf_json.png'),
           'Figure 3.6 - Lab 1 evidence F7: MySQL password stored in plain text in Mobius conf.json '
           '(password value redacted).', width_in=6.0)

# =====================================================================
# SECTION 5 — RECOMMENDED MITIGATIONS AND DESIGN DECISIONS
# =====================================================================
doc.add_heading('5. Recommended Mitigations and Design Decisions', level=1)
add_para('Mitigations are grouped into six security domains. For each risk, the report states the chosen control, the '
         'standard it implements, alternatives considered and the justification. TH-xx refers to the risk register in '
         'Section 4.')
add_table_title('Table 5.1 — Summary of mitigation domains, threats and implemented controls')
add_table(
    ['Domain', 'Key threats', 'Mitigation implemented', 'Primary standard / SSP control'],
    [
        ['5.1 Device security', 'TH-02, TH-12, TH-13',
         'Per-device X.509 identity; tamper button and IR/distance rule; local LED/buzzer; OLED live sensor grid; non-blocking firmware',
         'SSP 1, 2, 6, 8, 10; ETSI EN 303 645'],
        ['5.2 Communication security', 'TH-01, TH-02, TH-03',
         'mTLS on 8883 (TLS 1.2+); least-privilege ACL; CRL; plaintext 1883 closed',
         'SSP 4, 6, 12, 14'],
        ['5.3 Gateway & network security', 'TH-05–TH-09',
         'VMnet1/NAT micro-segmentation; nginx 8443 mTLS, CN whitelist, origin binding and CRL; ufw; fail2ban; key-only SSH; systemd sandboxing',
         'SSP 12, 13, 14, 17'],
        ['5.4 oneM2M platform security', 'TH-04, TH-16',
         'Mobius bound to loopback; allowedAeIds; ACP acp-telemetry (acop 1 / 34 / 63); local subscriptions',
         'SSP 5, 6, 12'],
        ['5.5 Monitoring, detection & response', 'TH-10, TH-14, TH-16',
         'logshipper; Node-RED rules including Welford z-score; InfluxDB 30 days; Grafana RBAC; custom dashboard; incident playbook',
         'SSP 15, 17, 20; NIST SP 800-61'],
        ['5.6 Privacy & safety', 'PDPA, safety impact',
         'Data minimisation; no personal data; retention limits; read-only roles; fail-safe alarm and fail-closed TLS',
         'PDPA 2010; SSP safety controls'],
    ],
    widths=[Cm(3.0), Cm(2.6), Cm(6.4), Cm(2.7)],
    font_size=8.2,
)
doc.add_paragraph()

doc.add_heading('5.1 Device security', level=2)
add_para('Mitigation. Each device has its own ECDSA P-256 certificate from the offline grp3-IoT-CA, with the device ID '
         'in the CN (sensor01, sensor02b). The ESP32 presents it during mTLS, so identity is verified before telemetry '
         'is accepted. The CA key stays offline; only certificates, the CA certificate and the CRL are deployed. The '
         'GPIO13 button (interrupt-latched, active-low) and the IR/distance rule (IR blocked and distance below 3 cm; '
         'warning below 6 cm) detect tampering. A tamper event lights the red LED and buzzer, sets state=rogue and '
         'raises a physical-tamper alert. An SSD1306 OLED (SDA=GPIO26, SCL=GPIO27) shows the live physical readings in '
         'a 2×2 grid so they can be compared with the dashboard without a network round trip. The loop is non-blocking, '
         'so a Wi-Fi or broker outage cannot freeze the local indicators.')
add_para('Standard and justification. This implements SSP controls 1, 2, 6, 8 and 10 and ETSI EN 303 645 (no default '
         'passwords, secure credentials and updates). A shared PSK or username/password was rejected because it has no '
         'per-device identity or revocation; a secure element was deferred on cost. The design is free, uses existing '
         'hardware and keeps the local alarm working offline. Residual risk: the private key is stored in firmware '
         'flash (TH-02).')

doc.add_heading('5.2 Communication security', level=2)
add_para('Mitigation. Telemetry uses mTLS on TCP 8883 with TLS 1.2+, require_certificate true, '
         'use_identity_as_username true, allow_anonymous false, a CRL and an ACL. Plaintext 1883 is closed on the '
         'gateway. The certificate CN is the MQTT username, and the ACL allows a device to write only '
         'campus/%u/telemetry and read only campus/%u/cmd. Service accounts are equally narrow: bridge reads '
         'campus/+/telemetry, dashboard reads telemetry and secmon/#, and logshipper writes secmon/#. The server SAN '
         'covers gw.grp3.lab and the active gateway IPs, and NTP is synced before TLS. The CRL is valid for 30 days and '
         'installed in Mosquitto and nginx.')
add_para('Standard and justification. This implements SSP controls 4, 6, 12 and 14. A VPN would add a second component '
         'and key distribution on the ESP32; PSK-only cannot revoke one device; plaintext with a checksum gives no '
         'confidentiality. mTLS provides authentication, confidentiality and integrity in one handshake with the '
         'built-in stack. Residual risk: certificate and CRL renewal are manual (Section 7).')

doc.add_heading('5.3 Gateway and network security', level=2)
add_para('Mitigation. VMnet1 (host-only, 192.168.50.0/24) carries internal bridge→nginx and Node-RED→Mosquitto '
         'traffic. VMware NAT (192.168.24.0/24) provides device ingress with one port forward (TCP 8883 → '
         '192.168.24.131:8883). Mobius, MySQL, InfluxDB, Node-RED and Grafana bind to 127.0.0.1; only nginx listens on '
         '8443. nginx requires a client certificate, checks the CRL, whitelists bridge, dashboard and admin CNs, binds '
         'each CN to an allowed X-M2M-Origin and writes a JSON log. The Ubuntu gateway uses ufw default-deny incoming '
         '(allow 22 from 192.168.50.0/24, 8883 and 8884; deny the drill IP 192.168.50.50), key-only SSH, fail2ban sshd '
         '(5 retries in 10 minutes → 30-minute ban), disabled unused services and systemd sandboxing for bridge and '
         'logshipper.')
add_para('Standard and justification. This implements SSP controls 12, 13, 14 and 17. A flat network was rejected '
         'because a compromised device could reach MySQL and Mobius; Docker was unavailable; a WAF would duplicate '
         'nginx controls. The design uses free native components and three enforcement layers. Residual risk: Windows '
         'Firewall does not filter VMnet traffic, and IP changes require manual SAN, firewall and firmware updates '
         '(Section 7).')

doc.add_heading('5.4 oneM2M platform security', level=2)
add_para('Mitigation. Mobius binds to 127.0.0.1:7579 and is reachable only through nginx on 8443. The CSE restricts '
         'administration to known AE IDs and attaches acp-telemetry to the telemetry container. Cbridge has acop 1 '
         '(CREATE), Cdashboard has acop 34 (RETRIEVE + DISCOVERY) and CAdmin has acop 63. Any other origin receives '
         'HTTP 403 / RSC 4103. Subscriptions notify only the local Node-RED endpoint. MySQL listens on 127.0.0.1:3306, '
         'and the Mobius configuration is readable only by its service account.')
add_para('Standard and justification. This implements SSP controls 5, 6 and 12 and oneM2M ACP/ACOP semantics. An open '
         'CSE (Lab 1) allows any origin to write; network-only control fails if bridge or dashboard credentials are '
         'compromised; the CSE has no external identity provider. ACP enforces least privilege at the application '
         'layer and is directly testable. Residual risk: legacy bulb1/bulb2 AEs and a self-asserted origin header; '
         'nginx binds origin to the TLS certificate (Section 7).')

doc.add_heading('5.5 Monitoring, detection and response', level=2)
add_para('Mitigation. logshipper.service runs as the unprivileged user logshipper (groups adm, systemd-journal and '
         'mosquitto; ProtectSystem=strict) and forwards Mosquitto, SSH, ufw and fail2ban events to secmon/<host>/events '
         'over mTLS. Node-RED consumes these events, tails the nginx JSON log, receives Mobius ACP notifications and '
         'analyses telemetry. Rules cover auth-bruteforce (5 failures in 60 s), mqtt_acl_deny, implausible-value, '
         'rate-anomaly (Welford z > 3), acp-changed, cse_origin_mismatch and physical-tamper (60 s debounce). Events '
         'go to InfluxDB bucket security (30 days), Grafana grp3 IoT Security Centre (9 panels) and the custom '
         'dashboard (1 s refresh). Grafana has secadmin (Admin) and operator/auditor (Viewer). The playbook follows '
         'NIST SP 800-61.')
add_para('Standard and justification. This implements SSP controls 15, 17 and 20 and NIST SP 800-61. A commercial SIEM '
         'is too costly; manual review cannot meet SR-05 (60 s); email alerts lack correlation. The open-source stack '
         'covers gateway, server and telemetry layers and measured TTD of 0.1–3.0 s. Residual risk: no log '
         'hash-chaining and one alert-rule edge case (Section 7).')

doc.add_heading('5.6 Privacy and safety measures', level=2)
add_para('Mitigation. Context classification shows no personal data, no safety-critical actuator, not NCII, not '
         'exported and physical access limited to the group. Telemetry is minimised to device ID, temperature, '
         'humidity, distance, binary IR, tamper, state and timestamp; no images, audio or identity are collected. '
         'Distance is used only for the ~6 cm tamper threshold. Retention is defined (raw 30 days, security events '
         '12 months, broker logs 90 days, backup 7 days, NVS 200 events), and access is role-based. PDPA 2010 is '
         'documented as not directly applicable, with a review trigger. Safety uses fail-safe behaviour: no TLS means '
         'no publish; tamper raises the local red LED and buzzer; the bridge restarts on failure; ufw defaults to deny.')
add_para('Standard and justification. This applies PDPA 2010 review, MTSFB safety controls (N/A) and ETSI EN 303 645 '
         'data minimisation. Storing raw distance or images was rejected as invasive; software-only alarms were '
         'rejected because a network outage would silence them. Minimising data removes most privacy obligations, and '
         'local indicators stay safe offline. Residual risk: retention is not yet automated (Section 7).')
add_para('Running-system screenshots for these controls are provided in Appendix C (Figure C.1).')

# =====================================================================
# SECTION 6 — IMPLEMENTATION AND VERIFICATION
# =====================================================================
doc.add_heading('6. Implementation and Verification', level=1)
add_para('Table 6.1 maps each mandatory control M1–M12 to its requirement, configuration excerpt (secrets removed; '
         'full files in Appendix B), positive test, negative test and evidence. Table 6.2 reports the seven attack '
         'rehearsals with time-to-detect (TTD). Sections 6.3 and 6.4 summarise the revocation drill and live '
         'verification.')

doc.add_heading('6.1 Mandatory controls M1–M12', level=2)
add_table_title('Table 6.1 — Mandatory controls M1–M12: implementation, positive test, negative test and evidence')
rows_m = [
    ['M1\nSR-01', 'Unique X.509 CN per device (sensor01, sensor02b); oneM2M AE per device. Excerpt: openssl x509 -in sensor01.crt -noout -subject → CN=sensor01',
     'Registered sensor01 completes mTLS and publishes; AE exists.', 'Unknown CN or uncertified device rejected; unregistered AE not accepted.', 'Lab 3 T3/T6; Fig 5.1'],
    ['M2\nSR-02', 'mTLS 8883: listener 8883; require_certificate true; allow_anonymous false; use_identity_as_username true; tls_version tlsv1.2',
     'sensor01 handshake OK; broker logs PUBLISH from esp32-sensor01.', 'A1: 10× publish without cert → mqtt_tls_fail alert (0.3 s).', 'Table 6.2 A1; Fig 6.3'],
    ['M3\nSR-08', 'TLS 1.2+; server SAN covers gw.grp3.lab and gateway IP; NTP before handshake; port 1883 closed.',
     'TLS session OK; pcap shows 0 MQTT frames; nmap shows 1883 closed.', 'Plaintext 1883 fails; wrong SAN fails.', 'lab3_tls.pcapng; nmap'],
    ['M4\nSR-04', 'ACL: pattern write campus/%u/telemetry; pattern read campus/%u/cmd; bridge reads campus/+/telemetry.',
     'sensor01 publishes own topic; bridge receives.', 'A2: sensor01 → campus/sensor02/telemetry ×5 denied (mqtt_acl_deny, 0.2 s).', 'Table 6.2 A2; Fig 5.1'],
    ['M5\nSR-01/02', 'CRL at both entry points: crlfile ... (8883); ssl_crl ... (8443); openssl ca -revoke sensor02.crt && -gencrl.',
     'sensor02b connects; sensor01 unaffected.', 'Revoked sensor02: MQTT rc 7; nginx HTTP 400.', 'Drill T1–T6; Fig 5.1'],
    ['M6\nSR-05/09', 'ACP acp-telemetry: Cbridge acop 1, Cdashboard acop 34, CAdmin acop 63; acpi on container.',
     'Cdashboard GET 200/RSC 2000; bridge POST 201/RSC 2001.', 'Cdashboard POST 403/RSC 4103.', 'ACP JSON (App. B); Lab 5A'],
    ['M7\nSR-05/08', 'nginx 8443: ssl_verify_client on; ssl_crl ...; CN whitelist bridge|dashboard|admin; origin_ok map; if origin_ok = 0 return 403; JSON log.',
     'bridge POST 201/rsc 2001; dashboard GET 200; log has CN and origin.', 'A4: dashboard cert + origin Cbridge ×5 → 403, cse_origin_mismatch (0.9 s).', 'Table 6.2 A4; nginx log'],
    ['M8\nSR-03', 'VMnet1/NAT; ufw default deny; allow 22 from 192.168.50.0/24, 8883, 8884; key-only SSH; fail2ban 5/10m/30m; loopback binds.',
     'Key SSH OK; only 22/8883/8884 exposed on gateway; internal services local.', 'Password SSH denied; A7 6 invalid users → ban + alert (0.8 s); 7579 unreachable.', 'Lab 4 logs; Table 6.2 A7'],
    ['M9\nSR-04/05', 'GPIO13 interrupt button; IR+distance tamper; state secure/warning/rogue; red LED + buzzer; OLED 2×2 live physical readings.',
     'Button → red LED/buzzer, state=rogue, tamper=true, physical-tamper alert; OLED matches published values.', 'Normal → green only; TLS fail → no publish.', 'Firmware; OLED photo; Fig 6.1'],
    ['M10\nSR-06', 'logshipper (adm, systemd-journal, mosquitto; ProtectSystem=strict) → secmon/events; nginx JSON log; Influx 30 d; Grafana viewer roles.',
     'Event feed shows mqtt_connect, mqtt_acl_deny, ssh_invalid_user, cse_origin_mismatch; auditor read-only.', 'Viewer save API → 403; bad origin logged and denied.', 'Fig 5.1; Fig 6.1/6.2'],
    ['M11\nSR-05', 'Node-RED rules: auth-bruteforce 5/60 s; mqtt_acl_deny; implausible-value; rate-anomaly Welford z>3; acp-changed; cse_origin_mismatch; physical-tamper 60 s.',
     'A1–A7 detected at TTD 0.1–3.0 s (< 60 s).', 'Normal 1 msg/s gives no alert; 1–2 failures give no alert.', 'Table 6.2; Fig 6.3'],
    ['M12\nSR-06/10', 'NIST SP 800-61 playbook; drill T1–T8; T-01 signed update tracked.',
     'sensor02 revoked; AE/ACP deleted (RSC 2002); sensor02b restored (200/2000).', 'Revoked sensor02 rejected (MQTT rc 7, nginx 400); GET sensor02 4004; sensor01 OK.', 'revocation_timeline; playbook'],
]
add_table(['Req', 'Control and configuration excerpt', 'Positive test', 'Negative test', 'Evidence'],
          rows_m, widths=[Cm(1.3), Cm(5.5), Cm(3.2), Cm(3.2), Cm(1.9)], font_size=7.6)
doc.add_paragraph()

doc.add_heading('6.2 Attack-and-detect results', level=2)
add_table_title('Table 6.2 — Attack-and-detect rehearsal (Lab 7, 16 December 2026; TTD = alert time − attack start)')
add_table(
    ['#', 'Attack simulated (own testbed only)', 'Expected detection rule', 'TTD (s)', 'Alert / event evidence'],
    [
        ['A1', 'MQTT clients without a certificate (10× publish on 8883)', 'auth-bruteforce (mqtt_tls_fail)', '0.3', '“5 failures in 60 s (mqtt_tls_fail)”'],
        ['A2', 'sensor01 cert publishes to campus/sensor02/telemetry (×5)', 'mqtt_acl_deny panel', '0.2', 'Denied PUBLISH from auto-… “campus/sensor02/telemetry”'],
        ['A3', 'Telemetry flood from a compromised node (~20 msg/s for 2 min)', 'rate-anomaly (Welford z-score)', '3.0', 'rate=25 mean=0.36 z=39.7'],
        ['A4', 'Dashboard cert with X-M2M-Origin: Cbridge (×5) to nginx 8443', 'cse_origin_mismatch + auth-bruteforce', '0.9', 'HTTP 403 ×5; event cse_origin_mismatch'],
        ['A5', 'Unauthorised ACP change (superuser PUT; admin PUT via nginx)', 'acp-changed (critical)', '0.1', 'source Mobius/acp-telemetry/sub-acp, net=1'],
        ['A6', 'Implausible sensor value temp_c=99.9 sent with sensor01 cert', 'implausible-value', '0.1', 'detail temp=99.9'],
        ['A7', 'SSH password guessing (6× invalid user)', 'ssh events + fail2ban ban + auth-bruteforce', '0.8', 'ssh_invalid_user; fail2ban banned 192.168.50.1 (unbanned after drill)'],
    ],
    widths=[Cm(0.9), Cm(5.0), Cm(3.3), Cm(1.2), Cm(4.7)],
    font_size=7.9,
    align_cols={3: WD_ALIGN_PARAGRAPH.CENTER},
)
add_para('All 7/7 attacks were detected. TTD ranged from 0.1 s to 3.0 s, below the 60 s target of SR-05. A4 needed a '
         'quiet window because the auth-bruteforce rule fires only at exactly five failures. A7 caused fail2ban to ban '
         'the administrator IP 192.168.50.1, which was unbanned after the drill. Both points are improvement items in '
         'Section 7.')

doc.add_heading('6.3 Revocation drill', level=2)
add_para('sensor02 was assumed compromised. T1–T3 revoked its certificate, generated a new CRL and deployed it to '
         'Mosquitto and nginx. T4 deleted AE sensor02 and its ACP (HTTP 200 / RSC 2002; GET returned 4004). T5 added '
         'a ufw deny for the device IP. T6 confirmed rejection at both TLS entry points (MQTT rc 7; nginx HTTP 400) '
         'while sensor01 stayed healthy. T7 issued replacement sensor02b, recreated its AE and containers, attached '
         'acp-telemetry and restored telemetry (HTTP 200 / RSC 2000). T8 updated the certificate inventory.')

doc.add_heading('6.4 Live verification', level=2)
add_para('On 30 December 2026, check-system.ps1 returned OK=15 WARN=0 FAIL=0 / SYSTEM READY FOR DEMO with live '
         'telemetry sensor01 31.40 °C, 58.00 %, 52.30 cm, ir=0, state=secure, tamper=false (age 7 s). MySQL '
         'v_sensor_latest returned the same row (31.60 °C, 58.00 %, 52.30 cm, IR CLEAR, secure, tamper=false at '
         '10:55:28). Grafana and the custom dashboard show the same values. The OLED shows the live physical readings '
         'from the same local variables for comparison.')
add_para('Verification summary. M1–M12 pass their positive tests and reject the matching negative tests. All seven '
         'attacks were detected, the revocation drill succeeded, and the live check passed. Configuration excerpts are '
         'short here; full files are in Appendix B and test logs in Appendix C.')
add_figure(os.path.join(FIG, 'fig_grafana_dashboard.png'),
           'Figure 6.1 — Grafana dashboard “grp3 IoT Security Centre” captured live on 30 December 2026.', width_in=6.3)
add_figure(os.path.join(FIG, 'fig_custom_dashboard.png'),
           'Figure 6.2 — Custom dashboard (http://127.0.0.1:8090) captured live: sensor01 31.4 °C / 58.0 % / 52.8 cm '
           '/ IR CLEAR / SECURE, service health, alerts, gateway events and recent readings.', width_in=5.9)
add_figure(os.path.join(FIG, 'fig6_attack_panels.png'),
           'Figure 6.3 — Attack-and-detect evidence from Lab 7 (16 December 2026): recent alerts, authentication '
           'failures, access denials and message rate per device.', width_in=6.3)

# =====================================================================
# SECTION 7 — RESIDUAL RISK AND RECOMMENDATIONS
# =====================================================================
doc.add_heading('7. Residual Risk and Recommendations', level=1)
add_para('Residual risks remain after the controls in Section 5. They are retained where the remaining risk is '
         'acceptable for the prototype, or deferred where mitigation needs hardware, budget or infrastructure. Each '
         'has an owner and a planned action. The group accepts the retained risks for the demonstration.')

doc.add_heading('7.1 Residual risk register', level=2)
add_table_title('Table 7.1 — Residual risk register, rationale, owner and planned action')
add_table(
    ['ID', 'Residual risk', 'Rating', 'Why retained / deferred', 'Owner', 'Planned action / roadmap'],
    [
        ['TH-02', 'Stolen device or extracted key impersonates sensor01.', 'Medium (8)',
         'Per-device cert, CRL and inventory exist, but the key is in firmware flash; no flash encryption, secure boot or secure element.',
         'Danish / Nik', 'Enable flash encryption and secure boot; add ATECC608; rotate keys after theft.'],
        ['TH-04', 'Origin header is self-asserted; legacy bulb1/bulb2 AEs remain.', 'Medium (8)',
         'nginx binds origin to client-cert CN and ACP blocks wrong origins; the header is still self-asserted and legacy AEs were kept for earlier labs.',
         'Hadi / Nik', 'Delete legacy AEs/ACPs; rotate Sgrp3admin; periodic ACP review.'],
        ['TH-10', 'Security log modification or deletion.', 'Medium (6)',
         'logshipper forwards events off-host and roles are read-only; no hash-chained audit log; retention is manual.',
         'Hadi', 'Hash-chain/WORM audit log; automate retention; forward to SIEM.'],
        ['TH-12', 'Unsigned or rolled-back firmware applied.', 'Medium (6)',
         'ECDSA verification was proven in Lab 3 software but is not integrated into the ESP32 firmware (T-01).',
         'Danish', 'Integrate verifier and anti-rollback; secure OTA and key custody.'],
        ['TH-13', 'Tamper false alarm; stolen device replay.', 'Low (4)',
         'Local tamper alarm and CRL are in place; the enclosure is a breadboard; replay is limited by TLS and CRL.',
         'Danish / Nik', 'Tamper-evident enclosure; tamper switch; inspection procedure.'],
        ['TH-14', 'DoS or availability loss at broker, gateway or dashboard.', 'Medium (6)',
         'z-score detects floods, but no rate limiting or HA is implemented; single VM and laptop.',
         'Haziq / Hadi', 'Mosquitto/ufw rate limits; HA for broker and DB; load test.'],
        ['TH-16', 'Dashboard credential theft or session hijack.', 'Medium (6)',
         'Dashboard has its own cert, read-only ACL and ACP 34; Viewer accounts exist; no MFA.',
         'Hadi', 'SSO/MFA or proxy auth; rotate passwords; session policy.'],
        ['OPS-1', 'Credential leakage and configuration drift.', 'Medium',
         'Secrets were shared during development and remain in config files; local-only but must be rotated.',
         'All', 'Rotate before demo; secret vault; least-privilege accounts; git-ignore secrets.'],
        ['OPS-2', 'IP/Wi-Fi change needs manual SAN, firewall and firmware updates.', 'Medium',
         'Hotspot IP changes between venues; Windows Firewall does not filter VMnet; Avast must stay off for NAT ingress.',
         'Nik', 'Static lab network/DNS; certificate automation; dedicated router/firewall.'],
        ['MON-1', 'Alert-rule edge cases and operational traps.', 'Low–Medium',
         'Seen in Lab 7 (A4/A7); CRL is valid 30 days and manual; the rule checks length == 5.',
         'Hadi / Haziq', 'Rule >= 5 once per burst; fail2ban ignoreip; schedule CRL renewal.'],
    ],
    widths=[Cm(0.9), Cm(3.2), Cm(1.1), Cm(5.0), Cm(1.4), Cm(4.4)],
    font_size=7.3,
)
doc.add_paragraph()

doc.add_heading('7.2 Prioritised roadmap', level=2)
add_table_title('Table 7.2 — Prioritised roadmap towards a production deployment')
add_table(
    ['Phase', 'Actions', 'Owner'],
    [
        ['Immediate (0–2 weeks)',
         'Rotate all exposed credentials; delete legacy bulb1/bulb2 AEs; add the admin IP to fail2ban ignoreip; change auth-bruteforce to >= 5 once per burst; renew or automate the CRL; verify DB backup and restore.',
         'All'],
        ['Short term (1–2 months)',
         'Integrate signed firmware verification and anti-rollback into the ESP32 (T-01); enable flash encryption and secure boot; automate retention; clean legacy ACPs; script certificate and CRL lifecycle.',
         'Danish, Hadi, Nik'],
        ['Medium term (3–6 months)',
         'Add a hardware root of trust (ATECC608); HA for Mosquitto, Mobius and MySQL; rate limiting/QoS; log hash-chaining or WORM; SIEM; MFA for dashboards; static DNS and certificate automation.',
         'Haziq, Hadi, Nik'],
        ['Long term (6–12 months)',
         'Independent pen-test; readiness for MTSFB IoT SSP and ETSI EN 303 645 certification; formal SOC and incident response; production OTA and SBOM management.',
         'All / external assessor'],
    ],
    widths=[Cm(2.7), Cm(11.2), Cm(2.2)],
    font_size=8.2,
)
doc.add_paragraph()

doc.add_heading('7.3 Risk acceptance', level=2)
add_para('The group accepts the residual risks for the prototype demonstration. The main exposure is physical-key '
         'protection, availability and credential hygiene. The primary threats (unauthorised device, plaintext '
         'interception, topic injection, origin spoofing, unauthorised ACP change and SSH brute force) are prevented or '
         'detected within seconds. Controls are layered, so a stolen certificate is still visible through monitoring '
         'and revocable through the CRL, and the local tamper alarm works without the network. Completing the roadmap '
         '(secure element and secure boot, integrated signed OTA, HA and SIEM, automated credential and certificate '
         'lifecycle) is recommended before production or campus-wide deployment.')

doc.add_heading('References', level=1)
for ref in [
    '[1] Malaysian Technical Standards Forum Bhd. (MTSFB), IoT Security and Safety Standards (IoT SSP) — Management Code and companion codes G031, G045 and G056.',
    '[2] ETSI, ETSI EN 303 645 V2.1.1: Cyber Security for Consumer Internet of Things: Baseline Requirements, 2020.',
    '[3] Personal Data Protection Act 2010 (Act 709), Laws of Malaysia.',
    '[4] NIST, Special Publication 800-61 Revision 2: Computer Security Incident Handling Guide, 2012.',
    '[5] oneM2M, TS-0001 Functional Architecture (Access Control Policy / ACOP semantics).',
    '[6] OWASP, OWASP Internet of Things Top Ten, 2018.',
    '[7] IETF, RFC 8446: The Transport Layer Security (TLS) Protocol Version 1.3, 2018.',
]:
    p = doc.add_paragraph(ref)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.left_indent = Cm(0.6)
    p.paragraph_format.first_line_indent = Cm(-0.6)
    for r in p.runs:
        r.font.size = Pt(9.5); r.font.name = 'Arial'

# =====================================================================
# APPENDIX C — TEST LOGS AND SCREENSHOTS
# =====================================================================
page_break()
doc.add_heading('Appendix C: Test Logs and Screenshots', level=1)
add_para('This appendix holds the running-system screenshots referenced from Sections 5 and 6. Figures 3.1-3.6 '
         '(Lab 1 baseline evidence and re-captures) remain in Section 3 because the baseline findings table requires '
         'the capture evidence alongside it. Test logs and configuration files are referenced in Appendix B and in '
         'docs/labs/.')
add_figure(os.path.join(FIG, 'fig5_security_events.png'),
           'Figure C.1 — Security events and inventory (Lab 7 Grafana): mqtt_acl_deny, security event feed, '
           'certificate inventory (sensor02 REVOKED, sensor02b active) and device inventory.', width_in=6.3)
add_figure(os.path.join(FIG, 'fig6_attack_panels.png'),
           'Figure C.2 — Attack-and-detect evidence (Lab 7, 16 December 2026): recent alerts, authentication '
           'failures, access denials and message rate per device.', width_in=6.3)
add_figure(os.path.join(FIG, 'fig_grafana_dashboard.png'),
           'Figure C.3 — Grafana dashboard “grp3 IoT Security Centre” captured live on 30 December 2026.', width_in=6.3)
add_figure(os.path.join(FIG, 'fig_custom_dashboard.png'),
           'Figure C.4 — Custom dashboard (http://127.0.0.1:8090) captured live: sensor01 31.4 °C / 58.0 % / 52.8 cm '
           '/ IR CLEAR / SECURE, service health, alerts, gateway events and recent readings.', width_in=5.9)
add_figure(os.path.join(FIG, 'figC5_recapture_setup_cleanup.png'),
           'Figure C.5 — Lab 1 re-capture method and cleanup: temporary anonymous Mosquitto listener on port 1883 on '
           'the gateway VM (left) and verification that the production broker remains active on 8883/8884 after '
           'cleanup (right).', width_in=6.3)

doc.core_properties.title = 'ZeroTrustGuard — IIB20804 Mini Project Report (Sections 3, 5, 6, 7)'
doc.core_properties.author = 'Nik Muhammad Aiman Hakimi bin Marzuki (Group 3)'
doc.save(OUT_DOCX)
print('saved', OUT_DOCX)
