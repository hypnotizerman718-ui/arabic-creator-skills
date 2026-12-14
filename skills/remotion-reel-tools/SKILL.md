---
name: remotion-reel-tools
description: Helper scripts for editing talking-head reels (9:16, Arabic or any language) in a Remotion project with exact lip sync - SRT to cues, measuring audio lag between the original voice and the render, fixing Remotion's AAC priming delay (~43 ms late voice), levelling sound effects under the voice, cutting a platform-safe version at silent points, and contact sheets for frame review. Use when editing a reel or short in Remotion, when lip sync looks off after render, when the user says "مونتاج", "منتج الريل", "الصوت مش مظبوط مع الشفايف", "نسخة تيك توك", or asks to review a rendered reel's frames.
---

# Remotion reel tools

Workflow scripts for talking-head reels built with Remotion (https://www.remotion.dev). They do not
contain a video template: use your own Remotion project and compositions. Requirements: Node +
Remotion in the project, `ffmpeg` on PATH, Python 3 with `numpy` (for `measure_lag.py`).

## The rules that matter most

1. **Lip sync is exact.** Keep the original audio. No latency-adding filters unless you measure
   and trim the delay. Check every render with `measure_lag.py`; within 5 ms is right.
2. **The creator's corrected SRT is the truth for the text.** Whisper is only for word timing.
   Dialect Arabic comes out of Whisper garbled or as MSA, and numbers and names come out wrong.
3. **Text never covers the mouth.** Check frames where the face is low.
4. **SFX sit under the voice** (peak about -15 dBFS, then volume 0.3 to 0.5 in Remotion).
5. **Frame 0 is a finished picture** (cover or first shot), never a blank background that
   things pop into.

## Steps

### 1. Plate and voice
```
ffmpeg -i <source> -an -vf "scale=1080:1920" -c:v libx264 -crf 16 -r 30 public/<reel>/plate.mp4
ffmpeg -i <source> -vn -ac 1 -ar 48000 public/<reel>/voice.wav
```
Cut pauses in plate and voice at the same frame numbers. Look at a 20 ms RMS envelope before
deciding a pause is too noisy to cut (64 ms windows can hide real silences). `afftdn` denoise adds
about 25 ms: measure and `atrim` exactly that.

### 2. Cues
```
python scripts/srt_to_cues.py "<corrected.srt>" src/<reel>/cues.ts [--shift MS]
```
Indices in `cues.ts` are 0-based (CUES[0] is SRT cue 1). For word-by-word styles, take word
stamps from faster-whisper with `vad_filter=True` and `condition_on_previous_text=False`, then map
them onto the SRT cues by word count per cue; whisper word stamps can run about 250 ms early, so
trust the SRT onsets.

Arabic display text: drop shadda in big display words (renders badly), and write number ranges
as "6 أو 7" instead of "6–7" (RTL flips them).

### 3. SFX
```
python scripts/prep_sfx.py public/<reel>/sfx whoosh="sfx/whoosh.mp3@0-0.6" ding="sfx/ding.mp3"
```

### 4. Render
```
node scripts/render.mjs <CompositionId> out/<reel>/<reel>-v1.mp4 [--project <remotion dir>]
```
Renders, then remuxes the audio 2048/48000 s earlier: Remotion's AAC encoder does not mark its
priming samples as skippable, so the voice otherwise plays about 43 ms late. It also deletes
Remotion's temp bundles (each one copies all of `public/`). A first render can fail in the final
audio mix with a missing temp dir: run it again.

### 5. Check before delivering
```
python scripts/measure_lag.py public/<reel>/voice.wav out/<reel>/<reel>-v1.mp4 --at 3
python scripts/review_frames.py out/<reel>/<reel>-v1.mp4 out/<reel>/sheet.jpg --every 3
```
If the render starts with a cover or the source was reordered, pass `--offset <seconds>`.
Open the sheet: frame 0 is a full picture, no text on the mouth, words readable.

### 6. Platform-safe cut (e.g. TikTok)
Build a variant composition with risky words and B-roll swapped, render it, then remove claim
segments at measured silences:
```
python scripts/cut_tiktok.py <in.mp4> <out.mp4> 120-210 600-690
```
Ranges are render frames [start, end). Video and audio are cut at the same frames with an 8 ms
fade at each join, so lip sync is unchanged. TikTok is strict on weight-loss numbers, cure claims,
before/after, exposed skin, prices and off-platform CTAs.
