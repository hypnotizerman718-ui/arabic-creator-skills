"""Turn a corrected SRT into a cues.ts (Remotion) for a reel folder.

  python srt_to_cues.py <file.srt> <src/<reel>/cues.ts> [--shift MS]

Indices in the output are 0-based (CUES[0] is SRT cue 1): mixing the two up has cost a
re-render before. --shift moves every cue (for example after trimming the start of the plate).
"""
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")


def ms(t):
    h, m, s = t.replace(",", ".").split(":")
    return round((int(h) * 3600 + int(m) * 60 + float(s)) * 1000)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    shift = int(sys.argv[sys.argv.index("--shift") + 1]) if "--shift" in sys.argv else 0
    text = open(src, encoding="utf-8-sig").read().replace("\r", "")
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.split("\n")
        tl = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if tl is None:
            continue
        a, b = [x.strip() for x in lines[tl].split("-->")]
        words = " ".join(l.strip() for l in lines[tl + 1:] if l.strip()).replace('"', '\\"')
        cues.append((ms(a) + shift, ms(b) + shift, words))
    out = [
        f"// Cues from {src}",
        "// Indices are 0-based: CUES[0] is SRT cue 1.",
        "export type Cue = { startMs: number; endMs: number; text: string };",
        "",
        "const c = (startMs: number, endMs: number, text: string): Cue => ({ startMs, endMs, text });",
        "",
        "export const CUES: Cue[] = [",
    ]
    out += [f'  c({a}, {b}, "{t}"), // {i}' for i, (a, b, t) in enumerate(cues)]
    out += ["];", ""]
    open(dst, "w", encoding="utf-8").write("\n".join(out))
    print(f"{len(cues)} cues -> {dst}; last ends at {cues[-1][1]} ms")


if __name__ == "__main__":
    main()
