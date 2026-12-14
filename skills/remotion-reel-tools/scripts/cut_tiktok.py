"""Make the TikTok cut by removing frame ranges from a finished render.

  python cut_tiktok.py <in.mp4> <out.mp4> <start-end> [<start-end> ...] [--fps 30]

Ranges are [start, end) in render frames. Put every cut point inside a measured silence:
video and audio are cut at the same frames, so lip sync is unchanged, and an 8 ms fade at each
join stops clicks. Calls ffmpeg directly (going through npx/shell has broken this before).
"""
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")


def main():
    args = sys.argv[1:]
    fps = 30
    if "--fps" in args:
        i = args.index("--fps")
        fps = int(args[i + 1])
        del args[i:i + 2]
    src, dst, ranges = args[0], args[1], [tuple(map(int, r.split("-"))) for r in args[2:]]
    total = int(subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries",
         "stream=nb_read_packets", "-of", "csv=p=0", src], capture_output=True, text=True, check=True).stdout.strip().strip(",").split(",")[0])
    keep, frm = [], 0
    for a, b in sorted(ranges):
        if a > frm:
            keep.append((frm, a))
        frm = b
    if frm < total:
        keep.append((frm, total))
    parts, labels = [], []
    for i, (a, b) in enumerate(keep):
        s, e, d = a / fps, b / fps, (b - a) / fps
        parts.append(f"[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v{i}]")
        parts.append(f"[0:a]atrim={s:.6f}:{e:.6f},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:d=0.008,afade=t=out:st={d - 0.008:.6f}:d=0.008[a{i}]")
        labels.append(f"[v{i}][a{i}]")
    parts.append(f"{''.join(labels)}concat=n={len(keep)}:v=1:a=1[v][a]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-filter_complex", ";".join(parts),
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", dst], check=True)
    kept = sum(b - a for a, b in keep)
    print(f"{dst}: {kept / fps:.1f} s (removed {(total - kept) / fps:.1f} s in {len(ranges)} cut(s))")


if __name__ == "__main__":
    main()
