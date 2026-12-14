"""Measure the audio offset between the original voice and a rendered reel.

  python measure_lag.py <voice.wav or source.mp4> <render.mp4> [--at SECONDS] [--len SECONDS]

Cross-correlates a window of the original voice against the render's audio and prints the lag
in milliseconds (positive = render audio is late). Lip sync is right when |lag| <= 5 ms.
Use --at to pick a window with speech (default 2 s in); if the render starts with a cover or
a cold open, --offset tells where that source time sits in the render.
"""
import subprocess
import sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
SR = 16000


def pcm(path, start, dur):
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", path,
         "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
        capture_output=True, check=True).stdout
    return np.frombuffer(out, np.int16).astype(np.float32)


def opt(name, default):
    return float(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def main():
    src, render = sys.argv[1], sys.argv[2]
    at, length, offset = opt("--at", 2.0), opt("--len", 6.0), opt("--offset", 0.0)
    pad = 0.5
    a = pcm(src, at, length)
    b = pcm(render, max(0.0, at + offset - pad), length + 2 * pad)
    if a.std() < 50 or b.std() < 50:
        sys.exit("one of the windows is silent; pick another --at")
    a = (a - a.mean()) / a.std()
    b = (b - b.mean()) / b.std()
    corr = np.correlate(b, a, mode="valid")
    k = int(np.argmax(corr))
    lag_ms = (k / SR - min(pad, at + offset)) * 1000
    score = corr[k] / len(a)
    print(f"lag {lag_ms:+.1f} ms (match {score:.2f})")
    if score < 0.5:
        print("weak match: the render audio may be processed, mixed with SFX, or the window is wrong")
    elif abs(lag_ms) > 5:
        print("OUT OF SYNC: fix before delivering")
    else:
        print("sync OK")


if __name__ == "__main__":
    main()
