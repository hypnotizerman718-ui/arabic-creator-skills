"""reel-check / report.py
Builds the branded "فحص الريل" report (HTML + optional PDF) from analysis.json
and the metrics.json that extract.py wrote in the same folder.

  python report.py <work>/analysis.json [--pdf] [--name my-reel]
Writes <work>/<name>.html (+ .pdf), and <name>_script.md / .srt when a rewrite exists.
"""
import argparse, base64, html, json, os, re, subprocess, sys

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "assets")
import shutil
_CHROMES = [os.environ.get("CHROME"),
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chrome")]
CHROME = next((c for c in _CHROMES if c and os.path.exists(c)), "chrome")

# Branding (optional): set these env vars to put your name / signature on the report.
BRAND_AR = os.environ.get("REEL_CHECK_BRAND_AR", "")
BRAND_EN = os.environ.get("REEL_CHECK_BRAND_EN", "")
SIGNATURE = os.environ.get("REEL_CHECK_SIGNATURE", "")  # path to a transparent PNG

CREAM, PURPLE, GOLD = "#F6EFE7", "#4E1F5B", "#E4A42D"
GOOD, WARN, BAD = "#2E7D5B", "#C98A12", "#B3261E"

SCORE_NAMES = {"hook": "الهوك", "retention": "الاحتفاظ", "attention": "الانتباه البصري",
               "shareability": "الحفظ والشير", "cta": "الـ CTA والنهاية", "emotion": "الإحساس"}
WEIGHTS = {"hook": 30, "retention": 25, "attention": 15, "shareability": 15, "cta": 10, "emotion": 5}
CONF = {"high": "ثقة عالية", "medium": "ثقة متوسطة", "low": "ثقة ضعيفة"}
LEVEL = {"high": "عالي", "medium": "متوسط", "low": "قليل"}

e = lambda s: html.escape(str(s if s is not None else ""))
INDIC = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def sig_img():
    return f'<img src="{b64(SIGNATURE)}" alt="">' if SIGNATURE and os.path.exists(SIGNATURE) else ""


def b64(path, mime=None):
    if not path or not os.path.exists(path):
        return ""
    mime = mime or ("image/png" if path.endswith(".png") else "font/ttf" if path.endswith(".ttf") else "image/jpeg")
    return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()


def color(v, invert=False):
    """score color: high = good. invert for risk (high = bad)."""
    v = 100 - v if invert else v
    return GOOD if v >= 65 else WARN if v >= 45 else BAD


def overall(scores):
    tot = wsum = 0
    for k, w in WEIGHTS.items():
        if k in scores and isinstance(scores[k], dict) and "score" in scores[k]:
            tot += scores[k]["score"] * w
            wsum += w
    return round(tot / wsum) if wsum else None


def fmt_t(t):
    t = float(t)
    return f"{int(t // 60)}:{int(t % 60):02d}"


# ---------- SVG curve ----------
def curve_svg(a, m, dur):
    W, H, L, R, T, B = 1000, 300, 46, 16, 18, 40
    pw, ph = W - L - R, H - T - B
    x = lambda t: L + pw * min(max(t, 0), dur) / dur
    y = lambda v: T + ph * (1 - v / 100)
    parts = [f'<svg viewBox="0 0 {W} {H}" class="curve" xmlns="http://www.w3.org/2000/svg">']
    for v in (0, 25, 50, 75, 100):
        parts.append(f'<line x1="{L}" x2="{W-R}" y1="{y(v)}" y2="{y(v)}" stroke="#e5dccf" stroke-width="1"/>'
                     f'<text x="{L-8}" y="{y(v)+4}" font-size="12" fill="#8a7a8f" text-anchor="end">{v}</text>')
    step = 5 if dur <= 60 else 10 if dur <= 150 else 30
    t = 0
    while t <= dur:
        parts.append(f'<text x="{x(t)}" y="{H-B+18}" font-size="12" fill="#8a7a8f" text-anchor="middle">{fmt_t(t)}</text>')
        t += step
    # visual change bars
    ch = m.get("visual", {}).get("per_sec_change", [])
    mx = max(ch or [1]) or 1
    for s, v in enumerate(ch):
        h = ph * 0.35 * min(v / mx, 1)
        parts.append(f'<rect x="{x(s)+1}" y="{T+ph-h}" width="{max(pw/dur-2,1)}" height="{h}" fill="{PURPLE}" opacity="0.10"/>')
    for c in m.get("visual", {}).get("cuts", []):
        parts.append(f'<line x1="{x(c)}" x2="{x(c)}" y1="{T+ph}" y2="{T+ph+6}" stroke="{PURPLE}" stroke-width="1.5"/>')
    segs = a.get("segments", [])
    if segs:
        # risk area
        pts = [f"{x(segs[0]['start'])},{y(0)}"]
        for s in segs:
            pts += [f"{x(s['start'])},{y(s['skip_risk'])}", f"{x(s['end'])},{y(s['skip_risk'])}"]
        pts.append(f"{x(segs[-1]['end'])},{y(0)}")
        parts.append(f'<polygon points="{" ".join(pts)}" fill="{BAD}" opacity="0.13"/>')
        parts.append('<polyline points="' + " ".join(pts[1:-1]) + f'" fill="none" stroke="{BAD}" stroke-width="2" stroke-dasharray="5 4"/>')
        ip = []
        for s in segs:
            ip.append(f"{x((s['start']+s['end'])/2)},{y(s['interest'])}")
        parts.append(f'<polyline points="{" ".join(ip)}" fill="none" stroke="{GOLD}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>')
        for s in segs:
            cx = x((s['start'] + s['end']) / 2)
            parts.append(f'<circle cx="{cx}" cy="{y(s["interest"])}" r="5" fill="{PURPLE}" stroke="#fff" stroke-width="2"/>')
    for p in a.get("peaks", []):
        parts.append(f'<g><circle cx="{x(p["t"])}" cy="{T+10}" r="9" fill="{GOOD}"/>'
                     f'<text x="{x(p["t"])}" y="{T+14}" font-size="12" fill="#fff" text-anchor="middle">+</text></g>')
    for i, d in enumerate(a.get("drops", []), 1):
        parts.append(f'<line x1="{x(d["t"])}" x2="{x(d["t"])}" y1="{T}" y2="{T+ph}" stroke="{BAD}" stroke-width="1.5" opacity="0.6"/>'
                     f'<g><circle cx="{x(d["t"])}" cy="{T+ph-12}" r="10" fill="{BAD}"/>'
                     f'<text x="{x(d["t"])}" y="{T+ph-8}" font-size="12" font-weight="700" fill="#fff" text-anchor="middle">{i}</text></g>')
    parts.append("</svg>")
    return "".join(parts)


def frame_strip(a, m, work, dur, n=12):
    frames = m.get("frames", [])
    if not frames:
        return ""
    segs = a.get("segments", [])
    out = []
    for i in range(n):
        t = int(dur * i / n)
        f = os.path.join(work, "frames", f"f_{min(t, len(frames)-1)+1:03d}.jpg")
        risk = next((s["skip_risk"] for s in segs if s["start"] <= t < s["end"]), None)
        border = color(risk, invert=True) if risk is not None else "#ccc"
        out.append(f'<figure><img src="{b64(f)}" style="border-color:{border}"><figcaption>{fmt_t(t)}</figcaption></figure>')
    return '<div class="strip">' + "".join(out) + "</div>"


# ---------- sections ----------
def li(items):
    return "<ul>" + "".join(f"<li>{e(i)}</li>" for i in items or []) + "</ul>"


def sec(title, body, cls=""):
    return f'<section class="{cls}"><h2>{e(title)}</h2>{body}</section>'


def build(a, m, work):
    meta = a.get("meta", {})
    dur = float(meta.get("duration") or m.get("meta", {}).get("duration") or 60)
    sc = a.get("scores", {})
    ov = overall(sc)
    d = m.get("derived", {})
    aud = m.get("audio") or {}
    H = []

    # header
    bars = ""
    for k in WEIGHTS:
        if k in sc:
            v = sc[k]
            bars += (f'<div class="bar"><div class="bl"><b>{SCORE_NAMES[k]}</b><span>{v["score"]}</span></div>'
                     f'<div class="track"><div class="fill" style="width:{v["score"]}%;background:{color(v["score"])}"></div></div>'
                     f'<p>{e(v.get("note",""))} <i>{CONF.get(v.get("confidence"),"")}</i></p></div>')
    ring = ""
    if ov is not None:
        c = color(ov)
        ring = (f'<div class="ring" style="background:conic-gradient({c} {ov*3.6}deg,#eadfd2 0)">'
                f'<div><b>{ov}</b><span>من 100</span></div></div>')
    H.append(f'''<header>
  <div class="brand"><div class="who"><b>{e(BRAND_AR or "فحص الريل")}</b><span>{e(BRAND_EN or "Reel Check")}</span>
  {sig_img()}</div>
  <div class="ttl"><small>فحص الريل</small><h1>{e(meta.get("title",""))}</h1>
  <p class="sub">{e(meta.get("date",""))} · {fmt_t(dur)} دقيقة · {e(meta.get("platform",""))} · الهدف: {e(meta.get("goal",""))}</p></div></div>
  <div class="verdict">{ring}<p>{e(a.get("verdict",""))}</p></div>
</header>''')
    H.append(sec("الدرجات", f'<div class="bars">{bars}</div><p class="hint">الدرجة الكلية: الهوك 30% والاحتفاظ 25% والانتباه 15% والحفظ والشير 15% والـ CTA 10% والإحساس 5%. تقدير مبني على الفريمات والقياسات، مش توقع إحصائي.</p>'))

    # curve
    legend = (f'<div class="legend"><span><i style="background:{GOLD}"></i>الاهتمام</span>'
              f'<span><i style="background:{BAD};opacity:.5"></i>خطر السكيب</span>'
              f'<span><i style="background:{PURPLE};opacity:.25"></i>الحركة على الشاشة</span>'
              f'<span><i style="background:{GOOD}"></i>نقطة شد</span><span><i style="background:{BAD}"></i>نقطة سكيب</span></div>')
    H.append(sec("منحنى الاهتمام ثانية بثانية", curve_svg(a, m, dur) + legend + frame_strip(a, m, work, dur)))

    # hook
    hk = a.get("hook", {})
    if hk:
        alts = "".join(f'<div class="alt"><span class="tag">{e(x.get("style",""))}</span><p class="q">{e(x["text"])}</p><p class="why">{e(x.get("why",""))}</p></div>'
                       for x in hk.get("alternatives", []))
        img = b64(os.path.join(work, "hook.jpg"))
        H.append(sec("أول 3 ثواني", f'''
<div class="hookgrid"><img class="hookimg" src="{img}">
<div><p class="kpi">الحمولة بتوصل عند <b>{e(hk.get("payload_s","?"))} ث</b></p><p>{e(hk.get("what_happens",""))}</p>
<div class="two"><div class="good"><h3>اللي شغال</h3>{li(hk.get("strengths"))}</div>
<div class="bad"><h3>اللي ضعيف</h3>{li(hk.get("weaknesses"))}</div></div></div></div>
<h3>3 هوكات بديلة</h3><div class="alts">{alts}</div>''', "page"))

    # skip map
    rows = ""
    for s in a.get("segments", []):
        rows += (f'<tr><td class="t">{fmt_t(s["start"])} - {fmt_t(s["end"])}</td><td><b>{e(s["label"])}</b><br><small>{e(s.get("reason",""))}</small></td>'
                 f'<td><span class="pill" style="background:{color(s["skip_risk"],True)}">{s["skip_risk"]}</span></td>'
                 f'<td><span class="pill" style="background:{color(s["interest"])}">{s["interest"]}</span></td>'
                 f'<td><small>{e(s.get("emotion",""))}<br><i>{e(s.get("psychology",""))}</i></small></td></tr>')
    drops = "".join(f'<div class="drop"><span class="num">{i}</span><div><b>{fmt_t(x["t"])}</b> {e(x["why"])}<br><span class="fix">الحل: {e(x.get("fix",""))}</span></div></div>'
                    for i, x in enumerate(a.get("drops", []), 1))
    peaks = "".join(f'<div class="peak"><b>{fmt_t(x["t"])}</b> {e(x["why"])}</div>' for x in a.get("peaks", []))
    H.append(sec("خريطة السكيب", f'''<table class="map"><tr><th>الوقت</th><th>اللي بيحصل وليه</th><th>خطر السكيب</th><th>الاهتمام</th><th>الإحساس</th></tr>{rows}</table>
<div class="two"><div><h3>نقط السكيب</h3>{drops}</div><div><h3>نقط الشد</h3>{peaks}</div></div>''', "page"))

    # fixes
    fx = "".join(f'''<div class="fixcard"><div class="pr">{x["priority"]}</div><div><h3>{e(x["title"])}</h3><p>{e(x["detail"])}</p>
<p class="meta"><span>فين: {e(x.get("where",""))}</span><span>الأثر: {LEVEL.get(x.get("impact"),x.get("impact",""))}</span><span>المجهود: {LEVEL.get(x.get("effort"),x.get("effort",""))}</span></p></div></div>'''
                 for x in sorted(a.get("fixes", []), key=lambda z: z["priority"]))
    H.append(sec("التعديلات بالترتيب", fx, "page"))

    # measurements
    tiles = []
    def tile(label, value, note="", tone="neutral"):
        tiles.append(f'<div class="tile {tone}"><span>{e(label)}</span><b dir="ltr">{e(value)}</b><small>{e(note)}</small></div>')
    tile("الطول", f"{dur:.0f} ث", "")
    if "cuts_per_10s" in d: tile("القطعات", f'{d["cuts_total"]}', f'{d["cuts_per_10s"]} كل 10 ث')
    if "still_share" in d: tile("ثواني من غير حركة", f'{int(d["still_share"]*100)}%', f'أطول ركود {d["longest_still_s"]} ث عند {fmt_t(d["longest_still_at"] or 0)}', "bad" if d["still_share"] > 0.45 else "neutral")
    if "words_per_sec" in d: tile("سرعة الكلام", f'{d["words_per_sec"]}', "كلمة في الثانية")
    if "words_first_3s" in d: tile("كلام أول 3 ث", f'{d["words_first_3s"]} كلمة', f'أول كلمة عند {d.get("first_word_s")} ث')
    if aud.get("lufs") is not None: tile("علو الصوت", f'{aud["lufs"]} LUFS', "المظبوط حوالي -14", "good" if -16 <= aud["lufs"] <= -12 else "bad")
    if aud.get("true_peak_db") is not None: tile("الذروة", f'{aud["true_peak_db"]} dBFS', "الأمان -1 أو أقل", "good" if aud["true_peak_db"] <= -1 else "bad")
    if aud.get("jumps"): tile("قفزات الصوت", " و".join(fmt_t(j["t"]) for j in aud["jumps"]), "8 ديسبل أو أكتر", "bad")
    if "last_event_before_end_s" in d: tile("آخر حركة قبل النهاية", f'{d["last_event_before_end_s"]} ث', "")
    au = a.get("audio", {})
    H.append(sec("القياسات", f'<div class="tiles">{"".join(tiles)}</div>' + (f'<h3>ملاحظات الصوت</h3>{li(au.get("notes"))}' if au.get("notes") else "")))

    # actuals
    ac = a.get("actuals")
    if ac:
        t2 = "".join(f'<div class="tile {x.get("tone","neutral")}"><span>{e(x["label"])}</span><b dir="ltr">{e(x["value"])}</b><small>{e(x.get("note",""))}</small></div>'
                     for x in ac.get("tiles", []))
        H.append(sec("الأرقام الحقيقية بعد النشر", f'<p class="hint">{e(ac.get("source",""))}</p><div class="tiles">{t2}</div><h3>الدروس</h3>{li(ac.get("lessons"))}', "page"))

    # strategy
    st = a.get("strategy")
    if st:
        nv = "".join(f'<div class="alt"><span class="tag">{e(x["idea"])}</span><p class="q">{e(x["hook"])}</p><p class="why">{e(x.get("why",""))}</p></div>'
                     for x in st.get("next_videos", []))
        H.append(sec("الاستراتيجية", f'<p class="lead">{e(st.get("summary",""))}</p>'
                     + (f'<div class="formula"><b>الصيغة اللي تتكرر:</b> {e(st["formula"])}</div>' if st.get("formula") else "")
                     + f'<h3>الريلز الجاية</h3><div class="alts">{nv}</div>', "page"))

    # tiktok
    tk = a.get("tiktok")
    if tk:
        H.append(sec("فحص تيك توك", f'<p class="lead">الخطر: <b>{e(tk.get("risk",""))}</b></p>{li(tk.get("notes"))}'))

    # rewrite
    rw = a.get("rewrite")
    if rw:
        rows = "".join(f'<tr><td class="t">{e(x["t"])}</td><td>{e(x["voice"])}</td><td><b>{e(x.get("screen",""))}</b><br><small>{e(x.get("visual",""))}</small></td><td><small>{e(x.get("why",""))}</small></td></tr>'
                       for x in rw.get("script", []))
        words = len((rw.get("full_voice_text") or "").split())
        wps = d.get("words_per_sec") or 2.8
        est = f'{words} كلمة، حوالي {words / wps:.0f} ث بسرعة كلامك ({wps} كلمة/ث)' if words else ""
        H.append(sec("السكريبت المعدّل", f'''<p class="lead">{e(rw.get("goal",""))}</p><p class="hint">الهدف {e(rw.get("target_duration_s",""))} ث · {est}</p>
<h3>اللي اتغير</h3>{li(rw.get("changes"))}
<table class="map script"><tr><th>الوقت</th><th>الكلام</th><th>على الشاشة</th><th>ليه</th></tr>{rows}</table>
<h3>النص كامل للتسجيل</h3><div class="voice">{e(rw.get("full_voice_text",""))}</div>
<div class="two"><div class="good"><h3>اتحفظ من الأصل</h3>{li(rw.get("kept"))}</div><div class="bad"><h3>راجعه بنفسك قبل التسجيل</h3>{li(rw.get("needs_check"))}</div></div>''', "page"))

    lim = meta.get("limitations")
    if lim:
        H.append(sec("حدود التحليل", li(lim)))

    who = " · ".join(x for x in [e(BRAND_AR), f'<span dir="ltr">{e(BRAND_EN)}</span>' if BRAND_EN else ""] if x)
    H.append(f'<footer>{sig_img()}<span>{who + " · " if who else ""}فحص الريل</span></footer>')
    return "\n".join(H)


CSS = """
@font-face{font-family:Cairo;src:url(%FONT%) format('truetype');font-weight:200 1000}
*{box-sizing:border-box}
body{margin:0;background:%CREAM%;color:#2b1f30;font-family:Cairo,Tahoma,sans-serif;font-size:15px;line-height:1.75}
main{max-width:1060px;margin:0 auto;padding:28px}
header{background:%PURPLE%;color:#fff;border-radius:22px;padding:26px 30px;margin-bottom:22px}
.brand{display:flex;gap:20px;align-items:center}
.who{min-width:200px;padding-left:22px;border-left:2px solid rgba(228,164,45,.5);display:flex;flex-direction:column;align-items:flex-start}
.who b{font-size:26px;line-height:1.2;color:#fff}.who span{font-size:13px;letter-spacing:2px;color:%GOLD%;font-weight:700;direction:ltr}
.who img{height:34px;margin-top:6px;filter:brightness(0) invert(1);opacity:.85}
.brand small{color:%GOLD%;font-weight:800;letter-spacing:.5px}
h1{margin:0;font-size:28px;line-height:1.35}
.sub{margin:4px 0 0;opacity:.8;font-size:13px}
.verdict{display:flex;gap:22px;align-items:center;margin-top:20px;background:rgba(255,255,255,.08);border-radius:16px;padding:16px}
.verdict p{margin:0;font-size:17px;font-weight:600}
.ring{width:118px;height:118px;min-width:118px;border-radius:50%;display:grid;place-items:center}
.ring>div{width:92px;height:92px;border-radius:50%;background:%PURPLE%;display:grid;place-items:center;text-align:center;line-height:1}
.ring b{font-size:36px;color:#fff}.ring span{font-size:11px;opacity:.7;display:block;margin-top:-18px}
section{background:#fff;border-radius:20px;padding:22px 26px;margin-bottom:18px;box-shadow:0 1px 0 #e9dfd3}
h2{margin:0 0 14px;color:%PURPLE%;font-size:22px;border-right:6px solid %GOLD%;padding-right:12px}
h3{color:%PURPLE%;font-size:16px;margin:16px 0 6px}
.bars{display:grid;grid-template-columns:1fr 1fr;gap:12px 26px}
.bar .bl{display:flex;justify-content:space-between}.bar .bl span{font-weight:800;color:%PURPLE%}
.track{height:10px;background:#efe6da;border-radius:6px;overflow:hidden}.fill{height:100%;border-radius:6px}
.bar p{margin:4px 0 0;font-size:12.5px;color:#5d4d63}.bar i{color:#9a8aa0;font-style:normal}
.hint{font-size:12.5px;color:#7d6d83}
.curve{width:100%;height:auto;direction:ltr}
.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:12.5px;margin:6px 0 10px}
.legend i{display:inline-block;width:14px;height:10px;border-radius:3px;margin-left:5px;vertical-align:middle}
.strip{display:grid;grid-template-columns:repeat(12,1fr);gap:6px;direction:ltr}
.strip figure{margin:0;text-align:center}.strip img{width:100%;border-radius:8px;border:3px solid #ccc}
.strip figcaption{font-size:11px;color:#7d6d83}
.hookgrid{display:grid;grid-template-columns:330px 1fr;gap:22px;align-items:start}
.hookimg{width:100%;border-radius:12px}
.kpi{font-size:17px}.kpi b{color:%PURPLE%;background:%GOLD%33;padding:0 6px;border-radius:6px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.good h3{color:%GOOD%}.bad h3{color:%BAD%}
ul{margin:0;padding-right:20px}li{margin:3px 0}
.alts{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.alt{background:%CREAM%;border-radius:14px;padding:14px;border-top:4px solid %GOLD%}
.tag{font-size:12px;font-weight:800;color:%PURPLE%}
.q{font-weight:700;font-size:15.5px;margin:6px 0}.why{font-size:12.5px;color:#6d5d73;margin:0}
table.map{width:100%;border-collapse:collapse;font-size:13.5px}
.map th{background:%PURPLE%;color:#fff;padding:8px;text-align:right;font-weight:700}
.map th:first-child{border-radius:0 10px 0 0}.map th:last-child{border-radius:10px 0 0 0}
.map td{padding:8px;border-bottom:1px solid #eee3d6;vertical-align:top}
.map td.t{white-space:nowrap;direction:ltr;text-align:right;font-weight:700;color:%PURPLE%}
.pill{color:#fff;border-radius:20px;padding:1px 10px;font-weight:800}
.drop,.peak{display:flex;gap:10px;margin:8px 0;align-items:flex-start}
.num{background:%BAD%;color:#fff;border-radius:50%;min-width:24px;height:24px;display:grid;place-items:center;font-size:13px;font-weight:800}
.fix{color:%GOOD%;font-weight:600}
.peak{border-right:4px solid %GOOD%;padding-right:10px;display:block}
.fixcard{display:flex;gap:16px;background:%CREAM%;border-radius:16px;padding:14px 16px;margin-bottom:12px}
.pr{background:%GOLD%;color:%PURPLE%;font-weight:900;font-size:22px;min-width:44px;height:44px;border-radius:12px;display:grid;place-items:center}
.fixcard h3{margin:0}.fixcard p{margin:4px 0}
.meta{display:flex;gap:16px;font-size:12.5px;color:#6d5d73}
.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
.tile{background:%CREAM%;border-radius:14px;padding:12px;border-bottom:4px solid #d9cbbb}
.tile span{display:block;font-size:12.5px;color:#6d5d73}.tile b{display:block;text-align:right;font-size:22px;color:%PURPLE%}
.tile small{font-size:11.5px;color:#7d6d83}
.tile.good{border-color:%GOOD%}.tile.bad{border-color:%BAD%}
.lead{font-size:16.5px;font-weight:600}
.formula{background:%PURPLE%;color:#fff;border-radius:14px;padding:12px 16px}.formula b{color:%GOLD%}
.voice{background:%CREAM%;border-radius:14px;padding:16px;font-size:16px;line-height:2}
footer{display:flex;justify-content:space-between;align-items:center;padding:10px 6px;color:%PURPLE%;font-weight:700}
footer img{height:54px}
@media print{body{-webkit-print-color-adjust:exact;print-color-adjust:exact}main{padding:0}
section,header{break-inside:avoid}.page{break-before:page}@page{size:A4;margin:12mm}}
"""


def write_script(rw, work, name):
    lines = [f"# السكريبت المعدّل", "", rw.get("goal", ""), "", "## النص كامل", "", rw.get("full_voice_text", ""), "", "## التقسيم", ""]
    srt = []
    for i, x in enumerate(rw.get("script", []), 1):
        lines += [f"**{x['t']} ث**", f"- الكلام: {x['voice']}", f"- على الشاشة: {x.get('screen','')}", f"- الصورة: {x.get('visual','')}", ""]
        mt = re.match(r"\s*([\d.]+)\s*-\s*([\d.]+)", x["t"])
        if mt:
            def ts(v):
                v = float(v)
                return f"{int(v//3600):02d}:{int(v%3600//60):02d}:{int(v%60):02d},{int(round((v%1)*1000)):03d}"
            srt.append(f"{i}\n{ts(mt.group(1))} --> {ts(mt.group(2))}\n{x['voice']}\n")
    if rw.get("needs_check"):
        lines += ["## راجعه بنفسك", ""] + [f"- {n}" for n in rw["needs_check"]]
    open(os.path.join(work, f"{name}_script.md"), "w", encoding="utf-8").write("\n".join(lines))
    if srt:
        open(os.path.join(work, f"{name}_script.srt"), "w", encoding="utf-8").write("\n".join(srt))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("analysis")
    ap.add_argument("--pdf", action="store_true")
    ap.add_argument("--name", default="reel-check")
    a_ = ap.parse_args()
    work = os.path.dirname(os.path.abspath(a_.analysis))
    raw = open(a_.analysis, encoding="utf-8").read().translate(INDIC)
    a = json.loads(raw)
    mp = os.path.join(work, "metrics.json")
    m = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {}
    css = (CSS.replace("%FONT%", b64(os.path.join(ASSETS, "fonts", "Cairo.ttf")))
           .replace("%CREAM%", CREAM).replace("%PURPLE%", PURPLE).replace("%GOLD%", GOLD)
           .replace("%GOOD%", GOOD).replace("%BAD%", BAD))
    doc = (f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
           f'<title>فحص الريل: {e(a.get("meta",{}).get("title",""))}</title><style>{css}</style></head>'
           f'<body><main>{build(a, m, work)}</main></body></html>')
    out = os.path.join(work, a_.name + ".html")
    open(out, "w", encoding="utf-8").write(doc)
    print("HTML:", out)
    if a.get("rewrite"):
        write_script(a["rewrite"], work, a_.name)
        print("السكريبت:", a_.name + "_script.md")
    if a_.pdf:
        pdf = os.path.join(work, a_.name + ".pdf")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={pdf}", "file:///" + out.replace("\\", "/")], capture_output=True)
        print("PDF:", pdf if os.path.exists(pdf) else "فشل")


if __name__ == "__main__":
    main()
