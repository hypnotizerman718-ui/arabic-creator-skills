"""Trim and level sound effects so they sit under the voice.

  python prep_sfx.py <out_dir> <name>=<source file>[@start-end] ... [--peak -15]

Each effect is trimmed (optional @start-end in seconds), converted to 48 kHz stereo WAV and
peak-normalised to --peak dBFS (default -15; SFX should sit clearly under the speaker,
so stay between -14 and -21).

Example:
  python prep_sfx.py public/foo/sfx whoosh="sfx/whoosh.mp3@0-0.6" ding="sfx/ding.mp3"
"""
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")


def peak_db(path):
    err = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = re.search(r"max_volume: (-?[\d.]+) dB", err)
    return float(m.group(1)) if m else None


def main():
    args = sys.argv[1:]
    peak = -15.0
    if "--peak" in args:
        i = args.index("--peak")
        peak = float(args[i + 1])
        del args[i:i + 2]
    out_dir, items = args[0], args[1:]
    os.makedirs(out_dir, exist_ok=True)
    for item in items:
        name, src = item.split("=", 1)
        trim = []
        m = re.match(r"(.*)@([\d.]+)-([\d.]+)$", src)
        if m:
            src, a, b = m.group(1), float(m.group(2)), float(m.group(3))
            trim = ["-ss", f"{a}", "-t", f"{b - a}"]
        tmp = os.path.join(out_dir, f".{name}.tmp.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", *trim, "-i", src, "-ac", "2", "-ar", "48000", tmp], check=True)
        p = peak_db(tmp)
        gain = peak - p if p is not None else 0
        dst = os.path.join(out_dir, f"{name}.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-af", f"volume={gain:.2f}dB", dst], check=True)
        os.remove(tmp)
        print(f"{name}.wav  peak {p:.1f} -> {peak:.1f} dBFS")


if __name__ == "__main__":
    main()
