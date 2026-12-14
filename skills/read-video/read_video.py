"""Read a video from a link: download, transcribe (GPU whisper), extract frames + contact sheets.

Usage:
  python read_video.py <url or local video file> [--lang ar|en|auto] [--frames 24]
                                                              [--cookies chrome|edge|firefox] [--no-transcribe]
Output folder: $VIDEO_READS_DIR (default ~/video-reads)/<extractor>-<id>/
  video.mp4, info.json, subs (*.srt if the platform has them), audio.wav,
  transcript.txt / transcript.srt, frames\\t0000s.jpg ..., sheet_01.jpg ... (3x3 grids), summary.txt
"""
import json, os, subprocess, sys, glob, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
YTDLP = os.environ.get("YTDLP") or shutil.which("yt-dlp") or "yt-dlp"
PY = os.environ.get("WHISPER_PYTHON") or sys.executable  # python that has faster-whisper
TRANSCRIBE = os.path.join(HERE, "transcribe.py")
ROOT = os.environ.get("VIDEO_READS_DIR") or os.path.join(os.path.expanduser("~"), "video-reads")
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"

args = sys.argv[1:]
if not args:
    sys.exit(__doc__)
url = args[0]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
lang = opt("--lang", "auto")
n_frames = int(opt("--frames", "24"))
cookies = opt("--cookies")


def run(cmd, **kw):
    print(">", " ".join(cmd[:3]), "...", flush=True)
    return subprocess.run(cmd, **kw)


def ytdlp(extra, capture=False):
    base = [YTDLP, "--no-playlist", "--no-warnings"]
    tries = [cookies] if cookies else [None, "chrome", "edge", "firefox"]
    last = None
    for c in tries:
        cmd = base + (["--cookies-from-browser", c] if c else []) + extra + [url]
        last = run(cmd, capture_output=capture, text=True, encoding="utf-8", errors="replace")
        if last.returncode == 0:
            if c:
                print(f"(used {c} cookies)", flush=True)
            return last
    sys.exit(f"yt-dlp failed:\n{(last.stderr or '')[-1500:] if capture else ''}")


# 1. metadata -> folder
local = os.path.isfile(url)
if local:
    base = os.path.splitext(os.path.basename(url))[0]
    meta = {"title": base, "id": "".join(c if c.isalnum() else "_" for c in base)[:60], "extractor_key": "local"}
else:
    meta = json.loads(ytdlp(["-J"], capture=True).stdout)
vid = f"{meta.get('extractor_key', 'web')}-{meta.get('id', 'video')}".replace(":", "_")
out = os.path.join(ROOT, vid)
os.makedirs(os.path.join(out, "frames"), exist_ok=True)
json.dump(meta, open(os.path.join(out, "info.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# 2. download video (+ platform subtitles when they exist)
if local:
    ext = os.path.splitext(url)[1] or ".mp4"
    if not os.path.exists(os.path.join(out, "video" + ext)):
        shutil.copyfile(url, os.path.join(out, "video" + ext))
elif not glob.glob(os.path.join(out, "video.*")):
    ytdlp(["-f", "bv*[height<=1080]+ba/b[height<=1080]/b", "--merge-output-format", "mp4",
           "--write-subs", "--write-auto-subs", "--sub-langs", "ar.*,en.*,-live_chat", "--convert-subs", "srt",
           "--ignore-errors", "-o", os.path.join(out, "video.%(ext)s")])
video = next(p for p in glob.glob(os.path.join(out, "video.*")) if not p.endswith((".srt", ".vtt")))

dur = float(subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                           capture_output=True, text=True).stdout.strip() or 0)

# 3. frames: evenly spaced, timestamp in the filename
for f in glob.glob(os.path.join(out, "frames", "*.jpg")):
    os.remove(f)
n = max(1, min(n_frames, int(dur) or 1))
for i in range(n):
    t = dur * (i + 0.5) / n
    run([FFMPEG, "-v", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", "scale=480:-2",
         "-q:v", "4", "-y", os.path.join(out, "frames", f"t{int(t):04d}s.jpg")])
# first frame (the hook) always included
run([FFMPEG, "-v", "error", "-i", video, "-frames:v", "1", "-vf", "scale=480:-2", "-q:v", "4", "-y",
     os.path.join(out, "frames", "t0000s.jpg")])

# contact sheets: 3x3 grids, in time order
frames = sorted(glob.glob(os.path.join(out, "frames", "*.jpg")))
for f in glob.glob(os.path.join(out, "sheet_*.jpg")):
    os.remove(f)
lst = os.path.join(out, "frames", "_list.txt")
for k in range(0, len(frames), 9):
    chunk = frames[k:k + 9]
    with open(lst, "w", encoding="utf-8") as fh:
        for p in chunk:
            fh.write(f"file '{p.replace(os.sep, '/')}'\n")
    run([FFMPEG, "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
         "-vf", "scale=320:-2,tile=3x3:padding=4",
         "-frames:v", "1", "-y", os.path.join(out, f"sheet_{k // 9 + 1:02d}.jpg")])
os.remove(lst)

# 4. transcript
if "--no-transcribe" not in args:
    wav = os.path.join(out, "audio.wav")
    run([FFMPEG, "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000", "-y", wav])
    has_audio = os.path.exists(wav) and os.path.getsize(wav) > 1000
    if has_audio:
        run([PY, TRANSCRIBE, wav, os.path.join(out, "transcript.txt"),
             "--srt", os.path.join(out, "transcript.srt"), "--lang", lang])

# 5. summary
keys = ["title", "uploader", "channel", "upload_date", "duration", "view_count", "like_count",
        "comment_count", "webpage_url"]
with open(os.path.join(out, "summary.txt"), "w", encoding="utf-8") as fh:
    for k in keys:
        if meta.get(k) is not None:
            fh.write(f"{k}: {meta[k]}\n")
    fh.write(f"\ndescription:\n{meta.get('description') or ''}\n")
print("OUT:", out, flush=True)
print(open(os.path.join(out, "summary.txt"), encoding="utf-8").read()[:1500])
