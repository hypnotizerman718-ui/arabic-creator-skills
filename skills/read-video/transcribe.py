"""Transcribe an audio file with faster-whisper (GPU if available, CPU otherwise).

  python transcribe.py <audio> <out.txt> [--srt out.srt] [--model large-v3] [--lang ar|en|auto]

Writes "[mm:ss] text" lines to out.txt and, with --srt, a subtitle file.
Needs: pip install faster-whisper. GPU needs CUDA 12 + cuDNN 9 (on Windows:
pip install nvidia-cublas-cu12 nvidia-cudnn-cu12). Without a GPU it falls back to CPU (int8), slower.
Tip: for Egyptian or Gulf Arabic pass --lang ar; auto-detect sometimes picks the wrong language.
"""
import glob
import os
import site
import sys
import time

# Windows: make pip-installed NVIDIA DLLs visible (no effect elsewhere)
if os.name == "nt":
    for sp in site.getsitepackages() + [site.getusersitepackages()]:
        for d in glob.glob(os.path.join(sp, "nvidia", "*", "bin")):
            os.add_dll_directory(d)
            os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]

from faster_whisper import WhisperModel

args = sys.argv[1:]
if len(args) < 2:
    sys.exit(__doc__)
src, out = args[0], args[1]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
srt = opt("--srt")
name = opt("--model", os.environ.get("WHISPER_MODEL", "large-v3"))
lang = opt("--lang", "ar")
lang = None if lang == "auto" else lang


def ts(t):
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"


def load():
    try:
        return WhisperModel(name, device="cuda", compute_type="float16")
    except Exception as e:  # no GPU or no CUDA libraries
        print(f"GPU not available ({str(e)[:80]}), using CPU", flush=True)
        return WhisperModel(name, device="cpu", compute_type="int8")


t0 = time.time()
model = load()
segs, info = model.transcribe(src, language=lang, vad_filter=True, beam_size=5,
                              condition_on_previous_text=False)
srt_lines = []
with open(out, "w", encoding="utf-8") as f:
    for i, s in enumerate(segs, 1):
        m, sec = divmod(int(s.start), 60)
        f.write(f"[{m:02d}:{sec:02d}] {s.text.strip()}\n")
        f.flush()
        srt_lines.append(f"{i}\n{ts(s.start)} --> {ts(s.end)}\n{s.text.strip()}\n")
if srt:
    open(srt, "w", encoding="utf-8").write("\n".join(srt_lines))
print(f"done in {time.time() - t0:.0f}s, audio {info.duration:.0f}s, lang {info.language}", flush=True)
