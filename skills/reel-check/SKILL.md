---
name: reel-check
description: «فحص الريل» - محلل ريلز عربي. بياخد ريل (ملف أو لينك إنستجرام/تيك توك/فيسبوك/يوتيوب)، يقيس الحركة والقطعات والصوت ويفرغ الكلام بـ whisper على الجهاز، وClaude يشوف الفريمات ويحدد فين المشاهدة بتمشي وفين بتشد، ويطلع تقرير PDF بالعربي: الدرجات، منحنى الاهتمام، الهوك و3 بدائل، خريطة السكيب، التعديلات بالترتيب، القياسات، الأرقام الحقيقية بعد النشر، الاستراتيجية، فحص تيك توك، والسكريبت المعدّل. Use whenever the user says "حلل الريل"، "افحص الريل"، "فحص الريل"، "ليه الريل ده ما جابش"، "فين الناس بتمشي"، "قيّم الهوك"، "الريل ده هيمشي؟"، "analyze my reel", or sends Reel Insights screenshots for a reel.
---

# فحص الريل (reel-check)

## المتطلبات (مرة واحدة)
- Python فيه `numpy` و`faster-whisper` (`pip install numpy faster-whisper`). الـ GPU بيتستخدم لو موجود، غير كده CPU.
- `ffmpeg` و`ffprobe` على الـ PATH، و`yt-dlp` للينكات (أو متغير `YTDLP`).
- Chrome أو Edge لطباعة الـ PDF (أو متغير `CHROME`).
- اختياري للهوية: `REEL_CHECK_BRAND_AR` (اسمك بالعربي)، `REEL_CHECK_BRAND_EN`، `REEL_CHECK_SIGNATURE` (مسار PNG شفاف).
- املا `references/profile.md` مرة واحدة: الجمهور واللهجة وصيغة الكلام.

```
S=<فولدر السكيل>/scripts
W=<مجلد شغل برا فولدر السكيل>/<اسم-قصير>
```

## الخطوات
1. **السياق:** اقرا `references/profile.md`. المنصة والهدف (ليدز بكلمة؟ وصول؟). لو مش مقال، افترض ريلز وهدف ليدز ووصول، واكتب الافتراض في `meta.limitations`. ما توقفش الشغل علشان سؤال.
2. **القياس:**
   `python $S/extract.py "<ملف أو لينك>" -o $W --whisper`
   (حوالي 40 ث لريل 90 ث على GPU). بيطلع metrics.json وframes/ وsheets/ وhook.jpg وend.jpg.
3. **شوف بنفسك، ما تحكمش من الأرقام لوحدها.** اقرا بأداة الصور:
   - hook.jpg: أول 3 ث، 4 فريم في الثانية.
   - كل sheets/sheet_NN.jpg: كل شيت 20 ث، والثانية مكتوبة على كل فريم.
   - end.jpg.

   وبعدها metrics.json: `derived`، و`visual.cuts`، و`audio.jumps`، و`audio.silences`، و`transcript`. المقاطع اللي فيها `suspect: true` ما تبنيش عليها حكم.
4. **التحليل:** طبّق `references/framework.md`. واكتب درجة الهوك **قبل** ما تشوف أي أرقام بعد النشر.
5. **analysis.json** في مجلد الشغل (الشكل تحت)، وبعدها:
   `python $S/report.py $W/analysis.json --pdf --name <اسم>-reel-check`
6. **الرد:** الإجابة الأول. فيه: الحكم، وأخطر 2 أو 3 نقط سكيب بالثانية، وأهم 3 تعديلات، وأحسن هوك بديل.
7. **بعد النشر:** لما يبعت سكرين شوت الـ Insights، ضيف `actuals`، وابني التقرير تاني، وسجّل:
   `python $S/log.py add --reel <اسم> --predicted-hook <الدرجة القديمة> --duration .. --avg-watch .. --views .. --typical-views .. --non-followers .. [--skip-rate ..] [--men ..]`
   و`log.py report` بيوري إذا كانت درجة الهوك بتتنبأ فعلا. ما تدّعيش دقة قبل 5 ريلز.

## شكل analysis.json
```json
{
 "meta": {"title": "", "date": "", "platform": "ريلز", "niche": "", "goal": "", "duration": 0, "limitations": []},
 "verdict": "جملتين: أقوى حاجة وأخطر حاجة",
 "scores": {"hook|retention|attention|shareability|cta|emotion": {"score": 0, "confidence": "high|medium|low", "note": "دليل بالثانية"}},
 "hook": {"payload_s": 0, "what_happens": "", "strengths": [], "weaknesses": [],
          "alternatives": [{"style": "", "text": "بصيغة الكلام اللي في profile.md", "why": ""}]},
 "segments": [{"start": 0, "end": 3, "label": "", "skip_risk": 0, "interest": 0, "emotion": "", "reason": "", "psychology": ""}],
 "peaks": [{"t": 0, "why": ""}],
 "drops": [{"t": 0, "why": "", "fix": ""}],
 "fixes": [{"priority": 1, "title": "", "detail": "", "where": "", "impact": "high|medium|low", "effort": "high|medium|low"}],
 "audio": {"notes": []},
 "actuals": {"source": "", "tiles": [{"label": "", "value": "", "note": "", "tone": "good|bad|neutral"}], "lessons": []},
 "strategy": {"summary": "", "formula": "", "next_videos": [{"idea": "", "hook": "", "why": ""}]},
 "tiktok": {"risk": "قليل|متوسط|عالي", "notes": []},
 "rewrite": {"goal": "", "target_duration_s": 60, "changes": [], "script": [{"t": "0.0-3.0", "voice": "", "screen": "", "visual": "", "why": ""}],
             "full_voice_text": "", "kept": [], "needs_check": []}
}
```
- كل الأرقام بالأرقام الإنجليزية (1 2 3).
- `segments` لازم تغطي الريل كله من غير فراغات.
- `actuals` و`rewrite` و`tiktok` اختياريين. بس `tiktok` اعمله دايما لو الريل هيتنشر هناك.

## السكريبت المعدّل
- المصدر هو التفريغ أو نص يبعته صاحب الريل. ما تخمّنش الكلام.
- حافظ على جمله القوية ولهجته، وصيغة الكلام اللي في `profile.md`.
- ما تزودش أرقام أو معلومات علمية جديدة. أي رقم أو اسم تحليل يدخل في `needs_check`.
- اختبر الطول بسرعة كلامه (`derived.words_per_sec`)، والتقرير بيحسب المدة التقريبية.

## حدود
- قياسات الصوت أرقام مش سماع. ما تحكمش على النبرة أو الموسيقى غير من التفريغ والقياسات.
- الدرجات تقدير مبني على دليل، مش توقع إحصائي.
- الفيديو بيتحلل على الجهاز وما بيترفعش لأي خدمة.
