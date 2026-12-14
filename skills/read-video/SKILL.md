---
name: read-video
description: Reads any video from a link (YouTube, Instagram reel, TikTok, Facebook, X, or a direct MP4) or a local file, with free local tools - downloads it with yt-dlp, transcribes the speech with whisper large-v3 (GPU, or CPU fallback), pulls frames and contact sheets so Claude can see the visuals, then analyzes it. Strong on Arabic (Egyptian, Gulf, MSA). Use whenever the user sends a video link and says "اقرا الفيديو ده", "شوف الفيديو ده", "حلل الفيديو ده", "فرغ الفيديو ده", "إيه اللي في الريل ده", "خد الهوك من ده", "read this video", "transcribe this", or any request to read, watch, transcribe, summarize or analyze a video from a URL.
---

# Read a video from a link

The user sends a link; Claude reads the whole video by itself: speech, on-screen text, visuals,
metadata. Everything runs locally and free. The video is not uploaded to any service.

## Requirements (once)

- `yt-dlp` on PATH (or set `YTDLP` to its full path). Keep it updated: `yt-dlp -U`.
- `ffmpeg` and `ffprobe` on PATH.
- Python with `faster-whisper` (`pip install faster-whisper`). If it lives in a separate venv,
  set `WHISPER_PYTHON` to that venv's python. GPU (CUDA) is used when present, else CPU.
- Optional: `VIDEO_READS_DIR` for the output root (default `~/video-reads`).

## Steps

1. Run the script in the background (whisper on a long video takes minutes):

   ```
   python <this skill folder>/read_video.py "<url or file>" --lang auto
   ```

   Options: `--lang ar` for Arabic speech (more accurate than auto), `--frames 36` for long or
   fast-cut videos, `--cookies chrome|edge|firefox` to use a browser sign-in, `--no-transcribe`
   for visuals only.

2. Output lands in `<VIDEO_READS_DIR>/<platform>-<id>/` (the script prints `OUT:`):
   - `summary.txt` title, account, date, duration, views, likes, comments, caption/description
   - `transcript.txt` timestamped speech, `transcript.srt`; platform subtitles (`video.*.srt`) when they exist
   - `sheet_01.jpg ...` 3x3 grids of frames in time order (frame names carry the second, `t0012s.jpg`)
   - `frames/` single frames for zooming in on one moment

3. Look at it: read `summary.txt`, `transcript.txt`, then every `sheet_*.jpg` (images are
   viewable with Read). Open single frames only where on-screen text or a detail needs a closer
   look. Always look at `t0000s.jpg`: it is the hook frame.

4. Answer what the user asked. If they only said "read this video", give:
   - what the video says, short, in the user's language
   - the hook (first 3 seconds: words + what is on screen) and why it works or not
   - structure / beats with timestamps
   - on-screen text, editing style, B-roll, CTA
   - numbers from `summary.txt` (views, likes, comments, ratio) when present
   - what they can take from it for their own content

## When it fails

- Instagram / TikTok / Facebook "login required" or "rate limit": the script retries with
  Chrome, Edge, then Firefox cookies. If all fail (Chrome often locks its cookie file while
  open), ask the user to close Chrome and retry, or pass `--cookies firefox`.
- Private videos, stories and DMs cannot be read from a link; ask for the downloaded file and
  run the same script with the local path.
- "Unsupported URL" on a site that should work: update yt-dlp (`yt-dlp -U`) and retry.
- No speech (music only): the transcript is empty; rely on frames and on-screen text.

Delete a `video-reads` folder when done if space matters; videos can be large.
