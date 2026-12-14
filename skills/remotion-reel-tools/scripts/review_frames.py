"""Pull review frames from a render into one contact sheet you can open with Read.

  python review_frames.py <render.mp4> <sheet.jpg> [t1 t2 ...] [--every SECONDS]

Frame 0 is always included (every reel and story must open on a finished picture). With no
times, takes one frame every 4 s. No text labels (some ffmpeg builds crash on drawtext), so
the times are printed instead, in the sheet's reading order (left to right, top to bottom).
"""
import os
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def main():
    args = sys.argv[1:]
    every = 4.0
    if "--every" in args:
        i = args.index("--every")
        every = float(args[i + 1])
        del args[i:i + 2]
    src, sheet, times = args[0], args[1], [float(t) for t in args[2:]]
    if not times:
        d = duration(src)
        times = [round(i * every, 2) for i in range(int(d // every) + 1)]
    if 0.0 not in times:
        times = [0.0] + times
    tmp = tempfile.mkdtemp()
    files = []
    for i, t in enumerate(times):
        f = os.path.join(tmp, f"{i:03d}.jpg")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t}", "-i", src, "-frames:v", "1",
                        "-vf", "scale=270:-2", f], check=True)
        files.append(f)
    cols = 6
    rows = (len(files) + cols - 1) // cols
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "1", "-i", os.path.join(tmp, "%03d.jpg"),
                    "-vf", f"tile={cols}x{rows}:padding=6:color=white", "-frames:v", "1", sheet], check=True)
    for f in files:
        os.remove(f)
    os.rmdir(tmp)
    print(f"{sheet}: {len(times)} frames, {cols} per row")
    print("times:", ", ".join(f"{t:g}s" for t in times))


if __name__ == "__main__":
    main()
