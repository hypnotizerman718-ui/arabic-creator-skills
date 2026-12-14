"""reel-check / extract.py
Measures one reel so Claude can judge it: frames, contact sheets, visual change,
cuts, loudness, silences, and (with --whisper) a word-timed transcript on the GPU.

Run with a python that has numpy (+ faster-whisper for --whisper):
  python extract.py <video file or link> -o <work folder> [--whisper]
Writes <work>/metrics.json plus frames/, sheets/, hook.jpg, end.jpg.
"""
import argparse, glob, json, os, re, shutil, subprocess, sys

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
FONT = os.path.join(SKILL, "assets", "fonts", "Cairo.ttf")
YTDLP = os.environ.get("YTDLP") or shutil.which("yt-dlp") or "yt-dlp"

CUT_DIFF = 0.12      # frame-to-frame change (0..1) that counts as a cut / big visual event
STILL_DIFF = 0.025   # a second whose biggest change is under this is "still"
SILENCE_DB = -40.0
JUMP_DB = 8.0


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, **kw)


def ff_escape(path):
    return path.replace("\\", "/").replace(":", "\\:")


def get_video(src, work):
    if os.path.isfile(src):
        return os.path.abspath(src), {}
    out = os.path.join(work, "video.mp4")
    if not os.path.exists(out):
        r = run([YTDLP, "-f", "mp4/best", "-o", out, "--write-info-json", "--no-playlist", src])
        if r.returncode:
            sys.exit("ما قدرتش أنزل الفيديو:\n" + r.stderr.decode("utf-8", "replace")[-800:])
    info = {}
    for j in glob.glob(os.path.join(work, "*.info.json")):
        try:
            d = json.load(open(j, encoding="utf-8"))
            info = {k: d.get(k) for k in ("title", "uploader", "upload_date", "view_count",
                                          "like_count", "comment_count", "webpage_url", "description")}
        except Exception:
            pass
    return out, info


def probe(video):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate",
             "-of", "json", video])
    d = json.loads(r.stdout)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    num, den = v["r_frame_rate"].split("/")
    return {"duration": float(d["format"]["duration"]), "width": v["width"], "height": v["height"],
            "fps": round(float(num) / float(den), 2),
            "has_audio": any(s["codec_type"] == "audio" for s in d["streams"])}


def visual(video, dur):
    """Gray 64x36 frames at 8 fps -> change per step, cuts, per-second change."""
    w, h, rate = 64, 36, 8
    r = run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={rate},scale={w}:{h},format=gray",
             "-f", "rawvideo", "-"])
    a = np.frombuffer(r.stdout, np.uint8)
    n = len(a) // (w * h)
    a = a[: n * w * h].reshape(n, h, w).astype(np.float32) / 255
    diff = np.r_[0, np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))]
    secs = int(np.ceil(dur))
    per_sec = []
    for s in range(secs):
        seg = diff[s * rate:(s + 1) * rate]
        per_sec.append(float(seg.max()) if len(seg) else 0.0)
    cuts = []
    for i in range(1, len(diff)):
        if diff[i] >= CUT_DIFF and (not cuts or i / rate - cuts[-1] > 0.4):
            cuts.append(round(i / rate, 2))
    brightness = [float(a[min(s * rate, n - 1)].mean()) for s in range(secs)]
    return per_sec, cuts, brightness


def audio(video, dur):
    r = run(["ffmpeg", "-v", "error", "-i", video, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"])
    x = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768
    if not len(x):
        return None
    hop = 1600  # 100 ms
    m = len(x) // hop
    rms = np.sqrt((x[: m * hop].reshape(m, hop) ** 2).mean(axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    per_sec = [round(float(np.percentile(db[s * 10:(s + 1) * 10], 75)), 1) if len(db[s * 10:(s + 1) * 10]) else -90.0
               for s in range(int(np.ceil(dur)))]
    silences, start = [], None
    for i, v in enumerate(list(db) + [0]):
        if v < SILENCE_DB and start is None:
            start = i
        elif v >= SILENCE_DB and start is not None:
            if i - start >= 4:
                silences.append([round(start / 10, 1), round(i / 10, 1)])
            start = None
    jumps = [{"t": s, "from_db": per_sec[s - 1], "to_db": per_sec[s]} for s in range(1, len(per_sec))
             if per_sec[s - 1] > SILENCE_DB and per_sec[s] > SILENCE_DB and abs(per_sec[s] - per_sec[s - 1]) >= JUMP_DB]
    first_sound = next((round(i / 10, 1) for i, v in enumerate(db) if v > -35), None)
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", video, "-af", "ebur128=peak=true", "-f", "null", "-"])
    err = r.stderr.decode("utf-8", "replace")
    tail = err[err.rfind("Summary:"):]
    lufs = re.search(r"I:\s*(-?[\d.]+) LUFS", tail)
    peak = re.search(r"Peak:\s*(-?[\d.]+) dBFS", tail)
    return {"per_sec_db": per_sec, "silences": silences, "jumps": jumps, "first_sound_s": first_sound,
            "lufs": float(lufs.group(1)) if lufs else None, "true_peak_db": float(peak.group(1)) if peak else None}


def transcribe(video, model_name, lang):
    if os.name == "nt":  # make pip-installed NVIDIA DLLs visible
        import site
        for sp in site.getsitepackages() + [site.getusersitepackages()]:
            for d in glob.glob(os.path.join(sp, "nvidia", "*", "bin")):
                os.add_dll_directory(d)
                os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
    from faster_whisper import WhisperModel
    try:
        model = WhisperModel(model_name, device="cuda", compute_type="float16")
    except Exception:
        model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segs, _ = model.transcribe(video, language=lang, word_timestamps=True, vad_filter=True)
    out, words = [], []
    for s in segs:
        latin = bool(re.search(r"[A-Za-z]{3,}", s.text)) and lang == "ar"
        out.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
                    "suspect": latin or s.avg_logprob < -1.0})
        for w in s.words or []:
            words.append({"t": round(w.start, 2), "w": w.word.strip()})
    return out, words


def images(video, work, dur):
    fr = os.path.join(work, "frames")
    sh = os.path.join(work, "sheets")
    for d in (fr, sh):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
    font = ff_escape(FONT)
    stamp = (f"drawtext=fontfile='{font}':text='%{{eif\\:t\\:d}}s':x=8:y=8:fontsize=26:"
             f"fontcolor=white:box=1:boxcolor=0x4E1F5BCC:boxborderw=6")
    # one frame per second (t = 0,1,2...)
    run(["ffmpeg", "-v", "error", "-i", video, "-vf", "fps=1:round=down,scale=360:-2",
         "-q:v", "4", os.path.join(fr, "f_%03d.jpg")])
    # contact sheets: 20 seconds each, 5x4
    run(["ffmpeg", "-v", "error", "-i", video, "-vf",
         f"fps=1:round=down,scale=270:-2,{stamp},tile=5x4:padding=4:margin=4:color=0xF6EFE7",
         "-q:v", "4", os.path.join(sh, "sheet_%02d.jpg")])
    # first 3 seconds at 4 fps, 4x3
    run(["ffmpeg", "-v", "error", "-t", "3", "-i", video, "-vf",
         "fps=4,scale=300:-2,drawtext=fontfile='" + font + "':text='%{pts\\:flt}':x=8:y=8:fontsize=22:"
         "fontcolor=white:box=1:boxcolor=0x4E1F5BCC:boxborderw=5,tile=4x3:padding=4:margin=4:color=0xF6EFE7",
         "-frames:v", "1", "-q:v", "3", os.path.join(work, "hook.jpg")])
    run(["ffmpeg", "-v", "error", "-ss", str(max(dur - 0.3, 0)), "-i", video, "-frames:v", "1",
         "-vf", "scale=540:-2", "-q:v", "3", os.path.join(work, "end.jpg"), "-y"])
    return sorted(os.listdir(fr)), sorted(os.listdir(sh))


def derive(dur, vis_sec, cuts, aud, words):
    still = [v < STILL_DIFF for v in vis_sec]
    best, cur, best_start = 0, 0, None
    for i, s in enumerate(still):
        cur = cur + 1 if s else 0
        if cur > best:
            best, best_start = cur, i - cur + 1
    last_event = max([c for c in cuts] or [0])
    d = {
        "still_share": round(sum(still) / max(len(still), 1), 2),
        "longest_still_s": best, "longest_still_at": best_start,
        "cuts_total": len(cuts), "cuts_per_10s": round(len(cuts) / dur * 10, 2),
        "hook_change_mean": round(float(np.mean(vis_sec[:3])) if vis_sec else 0, 3),
        "cuts_in_hook": len([c for c in cuts if c < 3]),
        "last_event_before_end_s": round(dur - last_event, 1),
    }
    if aud:
        d["first_sound_s"] = aud["first_sound_s"]
        body = [v for v in aud["per_sec_db"][3:] if v > SILENCE_DB]
        hook = [v for v in aud["per_sec_db"][:3] if v > SILENCE_DB]
        if body and hook:
            d["hook_vs_body_db"] = round(float(np.mean(hook) - np.mean(body)), 1)
    if words:
        d["first_word_s"] = words[0]["t"]
        d["words_first_3s"] = len([w for w in words if w["t"] < 3])
        span = max(words[-1]["t"] - words[0]["t"], 1)
        d["words_per_sec"] = round(len(words) / span, 2)
        d["words_total"] = len(words)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--whisper", action="store_true")
    ap.add_argument("--model", default="large-v3")
    ap.add_argument("--lang", default="ar")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    video, info = get_video(a.src, a.out)
    meta = probe(video)
    dur = meta["duration"]
    print(f"الفيديو: {dur:.1f}ث  {meta['width']}x{meta['height']}  {meta['fps']}fps")
    vis_sec, cuts, bright = visual(video, dur)
    aud = audio(video, dur) if meta["has_audio"] else None
    segs, words = ([], [])
    if a.whisper and meta["has_audio"]:
        print("بفرّغ الكلام على الـ GPU ...")
        segs, words = transcribe(video, a.model, a.lang)
    frames, sheets = images(video, a.out, dur)
    m = {"video": video, "source": a.src, "info": info, "meta": meta,
         "visual": {"per_sec_change": [round(v, 3) for v in vis_sec], "cuts": cuts,
                    "per_sec_brightness": [round(b, 2) for b in bright]},
         "audio": aud, "transcript": segs, "words": words,
         "frames": frames, "sheets": [{"file": s, "from_s": i * 20, "to_s": min((i + 1) * 20, dur)}
                                      for i, s in enumerate(sheets)],
         "derived": derive(dur, vis_sec, cuts, aud, words)}
    json.dump(m, open(os.path.join(a.out, "metrics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    d = m["derived"]
    print(f"قطعات: {d['cuts_total']} ({d['cuts_per_10s']}/10ث)  ثواني ثابتة: {int(d['still_share']*100)}%  "
          f"أطول ركود: {d['longest_still_s']}ث عند {d['longest_still_at']}ث")
    if aud:
        print(f"الصوت: {aud['lufs']} LUFS  ذروة {aud['true_peak_db']} dBFS  قفزات: {[j['t'] for j in aud['jumps']]}")
    if words:
        print(f"أول كلمة {d['first_word_s']}ث  كلمات أول 3ث: {d['words_first_3s']}  سرعة {d['words_per_sec']} كلمة/ث")
    print("تم:", os.path.join(a.out, "metrics.json"))


if __name__ == "__main__":
    main()
