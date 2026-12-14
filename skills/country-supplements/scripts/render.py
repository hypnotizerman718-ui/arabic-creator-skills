"""Render a supplements sheet for a client with
English dosage/timing and Arabic under each, to PDF in A4 and 9:16.

Usage:
  python render.py <data.json> <out_dir>

data.json:
{
  "client_en": "Sara Ahmed",
  "file_name": "سارة أحمد- المكملات الكويت",   # output name, without size/extension
  "practitioner": "Your Name",                  # optional, top line (or env SUPP_PRACTITIONER)
  "title": "Nutritionist",                      # optional, second line (or env SUPP_TITLE)
  "rows": [
    {"name": "Now Foods L-Carnitine 1000 mg",
     "dose_en": "1 Tab", "dose_ar": "قرص واحد",
     "time_en": "After breakfast & lunch", "time_ar": "بعد الفطار والغدا",
     "note_en": "", "note_ar": ""}
  ]
}
Fonts load from Google Fonts, so the machine needs internet while rendering.
"""
import html as H
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")

CHROME = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]
SIZES = {"A4": 1123, "9x16": 1411}
MIN_ROWS = 12


def cell(en, ar):
    out = f'<div class="en">{H.escape(en)}</div>' if en else ""
    if ar:
        out += f'<div class="ar" dir="rtl">{H.escape(ar)}</div>'
    return out


def build_html(D, Hpx):
    rows = D["rows"]
    n = max(MIN_ROWS, len(rows))
    head = 205
    row_h = (Hpx - head - 60 - 46) / n
    trs = ""
    for i in range(n):
        r = rows[i] if i < len(rows) else {}
        num = str(i + 1) if r else ""
        trs += (
            f'<tr style="height:{row_h:.1f}px"><td class="no">{num}</td>'
            f'<td class="s">{H.escape(r.get("name", ""))}</td>'
            f'<td class="d">{cell(r.get("dose_en", ""), r.get("dose_ar", ""))}</td>'
            f'<td class="t">{cell(r.get("time_en", ""), r.get("time_ar", ""))}</td>'
            f'<td class="n">{cell(r.get("note_en", ""), r.get("note_ar", ""))}</td></tr>'
        )
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;700;800&family=Krona+One&family=Cairo:wght@500;700&display=block" rel="stylesheet">
<style>
@page {{ size: 794px {Hpx}px; margin: 0 }}
* {{ box-sizing: border-box; margin: 0; padding: 0 }}
html, body {{ width: 794px; height: {Hpx}px; background: #fff; font-family: Montserrat, sans-serif; color: #111 }}
.page {{ position: relative; width: 794px; height: {Hpx}px; overflow: hidden }}
.dr {{ position: absolute; left: 96px; top: 46px; font-weight: 800; font-size: 28px }}
.ph {{ position: absolute; left: 131px; top: 94px; font-weight: 700; font-size: 18px }}
.nm {{ position: absolute; right: 70px; top: 104px; font-weight: 700; font-size: 19px }}
.nm b {{ color: #ff2b2b }}
.bar {{ position: absolute; left: 80px; width: 637px; top: 134px; height: 54px; background: #1558d6;
  color: #fff; font-family: 'Krona One', sans-serif; font-size: 25px; letter-spacing: 3px; text-align: center; line-height: 54px }}
.plus {{ position: absolute; right: 12px; top: 13px; width: 28px; height: 28px; border-radius: 50%; background: #fff; color: #1558d6;
  font-size: 22px; line-height: 27px; letter-spacing: 0; font-family: Montserrat; font-weight: 800 }}
table {{ position: absolute; left: 80px; top: {head}px; width: 637px; border-collapse: collapse; table-layout: fixed }}
th {{ background: #fdb300; height: 44px; font-size: 15px; font-weight: 700; border: none }}
th:first-child {{ font-weight: 500 }}
td {{ border: 1.6px solid #1558d6; text-align: center; vertical-align: middle; font-size: 13px; line-height: 1.2; padding: 3px 4px }}
tr:nth-child(odd) td {{ background: #fdf3ea }}
td.no {{ font-size: 15px; font-weight: 500 }}
td.s {{ font-size: 17px; font-weight: 500 }}
td.d .en {{ font-size: 16px }}
.ar {{ font-family: Cairo, sans-serif; font-weight: 700; font-size: 13px; color: #1558d6; line-height: 1.35; margin-top: 2px }}
td.n .en {{ font-size: 11.5px }}
td.n .ar {{ font-size: 11.5px }}
</style></head><body><div class="page">
<div class="dr">{H.escape(D.get("practitioner") or os.environ.get("SUPP_PRACTITIONER", ""))}</div>
<div class="ph">{H.escape(D.get("title") or os.environ.get("SUPP_TITLE", ""))}</div>
<div class="nm"><b>Name</b>: {H.escape(D["client_en"])}</div>
<div class="bar">SUPPLEMENTS<div class="plus">+</div></div>
<table><colgroup><col style="width:46px"><col style="width:205px"><col style="width:112px"><col style="width:152px"><col style="width:122px"></colgroup>
<tr><th>No</th><th>Supplements</th><th>Dosage</th><th>Time taken</th><th>Notes</th></tr>
{trs}</table>
</div></body></html>"""


def main():
    data_file, out_dir = sys.argv[1], sys.argv[2]
    D = json.load(open(data_file, encoding="utf-8"))
    chrome = next((p for p in CHROME if os.path.exists(p)), None)
    if not chrome:
        sys.exit("مش لاقى Chrome ولا Edge")
    os.makedirs(out_dir, exist_ok=True)
    tmp = tempfile.mkdtemp()
    for tag, Hpx in SIZES.items():
        page = os.path.join(tmp, f"supp_{tag}.html")
        open(page, "w", encoding="utf-8").write(build_html(D, Hpx))
        pdf = os.path.join(tmp, f"supp_{tag}.pdf")
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        "--virtual-time-budget=8000", f"--print-to-pdf={pdf}",
                        "file:///" + page.replace("\\", "/")],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        if not os.path.exists(pdf) or os.path.getsize(pdf) < 5000:
            sys.exit(f"فشل تحويل {tag}")
        final = os.path.join(out_dir, f"{D['file_name']} {tag}.pdf")
        shutil.copyfile(pdf, final)
        shutil.copyfile(page, os.path.join(tmp, f"keep_{tag}.html"))
        print(final)
    print("html:", tmp)


if __name__ == "__main__":
    main()
