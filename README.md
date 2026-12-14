# Arabic Creator Skills for Claude Code

Skills for [Claude Code](https://claude.com/claude-code) built for Arabic-speaking content creators,
coaches and small online businesses: read any video from a link, score a reel before you post it,
analyze a competitor, test a business idea before you build it, and more. Free local tools only
(yt-dlp, ffmpeg, faster-whisper); no paid APIs.

مهارات لـ Claude Code معمولة لصناع المحتوى العرب والكوتشز والبيزنس الأونلاين الصغير: اقرا أي فيديو من لينك،
افحص الريل قبل ما تنشره، حلل منافسك، واختبر فكرتك قبل ما تبنيها. كلها بأدوات مجانية على جهازك.

| Skill | What it does | ببساطة |
|---|---|---|
| [read-video](skills/read-video) | Downloads a video from a link (YouTube, Instagram, TikTok, Facebook, X) or a file, transcribes it with whisper large-v3 (GPU or CPU), and builds frame contact sheets so Claude can watch it | «اقرا الفيديو ده»: تفريغ + فريمات + تحليل الهوك |
| [reel-check](skills/reel-check) | Measures cuts, motion, loudness and silences, transcribes, then Claude scores the hook, retention and CTA and writes an Arabic PDF report with a rewrite | «افحص الريل»: تقرير PDF فين الناس بتمشي وإزاي تصلحه |
| [account-analysis](skills/account-analysis) | Competitor teardown from public data: Meta Ad Library, content numbers and outliers, top videos dissected, funnel and prices | «حلل الأكونت ده»: إعلاناته، أعلى فيديوهاته، الفانل بتاعه |
| [idea-test](skills/idea-test) | Marc Randolph style: find the riskiest assumption, design the cheapest real test, set go / change / stop numbers before it runs | «اختبر الفكرة»: أرخص تجربة حقيقية قبل ما تبني |
| [country-supplements](skills/country-supplements) | Finds supplement brands actually sold in a given Gulf or Egyptian pharmacy and renders a bilingual client sheet (PDF) | «مكملات لدولة»: أسماء تجارية موجودة فعلا في البلد |
| [human-writing](skills/human-writing) | Removes the tells of AI writing from captions, posts, scripts and emails, built from Wikipedia's "Signs of AI writing" and adapted for Egyptian Arabic (no tashkeel, no "مش X ده Y", no em dashes) | «شيل شكل الـ AI»: كلام يبان إن إنسان كاتبه |
| [remotion-reel-tools](skills/remotion-reel-tools) | Lip-sync-exact reel editing helpers for Remotion: SRT to cues, lag measurement, AAC priming fix, SFX levelling, platform-safe cuts | أدوات مونتاج الريلز في Remotion |

## Install

Copy the skill folders you want into your Claude Code skills folder:

```
git clone https://github.com/hypnotizerman718-ui/arabic-creator-skills
# Windows
xcopy /E /I arabic-creator-skills\skills\read-video %USERPROFILE%\.claude\skills\read-video
# macOS / Linux
cp -r arabic-creator-skills/skills/read-video ~/.claude/skills/
```

Then just talk to Claude Code: «اقرا الفيديو ده <لينك>» or "analyze this reel".

## Requirements

- `ffmpeg` / `ffprobe` and [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) on PATH
- Python 3.10+ with `pip install numpy faster-whisper` (an NVIDIA GPU makes transcription much faster; CPU works)
- Chrome or Edge for PDF reports
- Optional environment variables: `YTDLP`, `WHISPER_PYTHON`, `WHISPER_MODEL`, `VIDEO_READS_DIR`, `CHROME`,
  `REEL_CHECK_BRAND_AR`, `REEL_CHECK_BRAND_EN`, `REEL_CHECK_SIGNATURE`, `REEL_CHECK_LOG`, `SUPP_PRACTITIONER`, `SUPP_TITLE`

## Notes

- Everything runs on your machine; videos are not uploaded anywhere.
- Only download videos you have the right to analyze, and respect each platform's terms.
- country-supplements is a lookup and formatting aid for practitioners, not medical advice.
- idea-test is inspired by Marc Randolph's *That Will Never Work* and Rob Fitzpatrick's *The Mom Test*; the wording is original.

Made by Amr Mosaad. MIT licensed (the bundled Cairo font is OFL).
