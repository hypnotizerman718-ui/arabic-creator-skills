---
name: account-analysis
description: Analyzes a competitor's Facebook page or Instagram account and turns it into lessons the user can act on - positioning, paid ads from the Meta Ad Library, content numbers and outliers, dissection of the top videos, funnel and prices, weaknesses, and concrete moves for the user's own account. Free public data only (browser, Meta Ad Library, yt-dlp, the read-video skill), no paid tools. Use whenever the user sends a Facebook or Instagram profile link and says "حلل الأكونت ده", "حلل الصفحة دي", "حلل المنافس", "شوف الأكونت ده", "هو بيعمل إعلانات؟", "عايز أستفيد من الأكونت ده", "analyze this competitor", or asks how a competitor grows, sells or advertises. Also use for one part of it ("إعلاناته بس", "أعلى ريلز عنده").
---

# Competitor account analysis

The user sends a Facebook page or Instagram link. Claude builds the full picture from public data
and answers as a marketing mentor: numbers first, direct, then what to do this week. If the user
asks for one part only (ads, top reels), do just that part.

## Tools (all free)

| Need | Tool |
|---|---|
| Page text, about, transparency, reels grid, store | a browser tool (built-in browser pane or Claude in Chrome) |
| Ads | Meta Ad Library in the browser |
| One video's metadata | `yt-dlp -j <url>` |
| Transcript + frames of top videos | the `read-video` skill |

## Ground rules

- Public data only. Never log in to anyone's account for the user, never type a password.
- Browse at human pace (2 to 3 s per scroll, a few seconds between pages).
- Facebook shows a login wall after about 10 reels when not signed in. Work with what loaded and
  say so; do not try to get around it.

## Steps

Keep a task list. Run the slow parts (transcription) in the background and do the browser work meanwhile.

### 1. Profile and positioning
Open the link in the browser and read the page text. Record: name, followers, category, city,
bio promise, all links (store, WhatsApp, other platforms). Facebook: also open
`<page>/about_profile_transparency` for the **Page ID**, creation date, and the line
"This Page is currently running ads".

### 2. Paid ads (Meta Ad Library)
- Use the Page ID from the transparency section. The `userID` in the page HTML is a different
  number and returns "no ads" by mistake.
- URL: `https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=ALL&view_all_page_id=<PAGE_ID>&media_type=all&search_type=page`
- Wait about 4 s, then read the page. To load all cards, scroll, then split the page text on
  `Library ID: `; take the start date and the text after `Sponsored`.
- "~N results" counts versions; the distinct cards are the real ad count. Say both.
- Platforms: repeat with `&publisher_platforms[0]=instagram`; the same count means the ads run on Instagram too.
- For an Instagram-only account, search the Ad Library by the linked Facebook page name.
- What matters: ads running 30+ days (likely profitable), the offer, the CTA keyword, price shown
  or hidden, and how the same product is re-angled over time.

### 3. Content numbers
- **Instagram:** open the profile's reels tab in the browser and collect the view counts shown
  on the grid, scrolling slowly. Then `yt-dlp -j` per reel for date, duration and likes
  (3 s sleep between calls).
- **Facebook:** open `<page>/reels/` and collect the grid (each `a[href*="/reel/"]` has the view
  count as its text), scrolling slowly. Then `yt-dlp -j` per reel, with a 3 s sleep between calls.
- Mark videos that are also ads (same text as an ad from step 2): their views are partly paid,
  keep them out of the organic median.
- Report: median organic views, median as % of followers, posting frequency, typical length,
  and the outliers (3x the median and above).

### 4. Dissect the top 3 or 4 videos
Pick the biggest organic outliers (an old evergreen hit counts) plus one recent strong one. Run
read-video in the background (`--lang ar` for Arabic), one after another. Read summary,
transcript, and at least `sheet_01.jpg` of each. For each: the hook (first 3 s words + what is on
screen), the frame or idea the whole video hangs on, structure with timestamps, visual style,
CTA, and why it worked (timing, audience pick, contrarian claim, series link).

### 5. Funnel and prices
Follow the bio link to the end: store, products, prices, fake "was" prices, countdowns, payment
(cash on delivery), WhatsApp. Note stale or broken things (old year in copy, prices that do not
match, empty sections): they are the competitor's weak spots.

### 6. Comments
What people ask, complain about, object to, and the exact words they use. These become content
ideas in the audience's own language.

## Report format

In the user's language, answer first. Sections:

1. **الخلاصة / Summary** two or three sentences: the real engine of this account (organic, ads, one evergreen hit, offer).
2. **الأرقام / Numbers** table of the videos checked + median organic views and % of followers.
3. **تشريح أقوى فيديو / Top video** hook, frame, timing, style, why it worked.
4. **أسلوب المحتوى / Content style** recurring formats and tricks (series linking, short teaser for a long video, social proof, community name, audience segments).
5. **الفانل والعروض / Funnel and offers** main product, ads table (start date, angle, CTA), store and prices.
6. **نقط ضعفه / Weak spots** where the user can beat them.
7. **تاخد منه إيه / Moves for you** 5 or 6 moves tied to the user's business and to today's date and season.
8. **اللي ناقص / Gaps** what could not be pulled (login wall, comments) in one or two lines.
