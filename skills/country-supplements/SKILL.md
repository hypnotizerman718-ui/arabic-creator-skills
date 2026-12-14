---
name: country-supplements
description: >
  «مكملات لدولة»: turns a list of supplements or medicines (brand names, generic names, or just
  a need like "مكمل لتحسين مقاومة الانسولين" / "لتحسين الدورة الدموية") into brand names that are
  actually sold in pharmacies of the country the user names (Kuwait, Saudi, UAE, Qatar, Egypt...),
  and renders them in a clean client supplements sheet (blue bar, amber header, cream rows) as PDF
  in A4 and 9:16, with the dosage and timing in English and Arabic under each. For nutritionists
  and coaches with clients in several countries. Use whenever the user says
  "عايز اسماء المكملات لدولة كذا", "المكملات دي في الكويت/السعودية/...", "هات البديل في دولة كذا",
  "اسماء تجارية موجودة في الصيدليات", or attaches a supplements PDF and names a country.
---

# مكملات لدولة

For a nutritionist or coach with clients across the Gulf and Egypt. A client can only follow the
sheet if every product on it is on the shelf where they live. Talk to the user in their language,
short. This is a lookup and formatting tool: doses come from the practitioner or the product
label, never invented, and prescription medicines are flagged, not dosed.

## Input

- A country.
- Items, in any mix: a brand (Tebonin Forte), a generic (L-Carnitine 1000 mg), or a need
  (لتحسين مقاومة الانسولين). Often the user attaches an existing supplements PDF: read its rows.
- Client name in English (from the PDF, the folder name, or ask). Optionally the practitioner's
  name and title for the sheet header (`practitioner`, `title` in the data file, or the env vars
  `SUPP_PRACTITIONER`, `SUPP_TITLE`). If the PDF has the dose and
  timing, keep them exactly; otherwise use the product's standard label dose.

## Steps

1. **Check each item in that country.** WebSearch (standard) for the product + country + pharmacy
   (Kuwait: tilga.com.kw, talabat pharmacy, alsultanpharmacy, boots kw, drnutrition en-kw; Saudi:
   nahdi, al-dawaa; UAE: life pharmacy, aster, boots ae; Egypt: chefaa, vezeeta). Send all
   searches in one turn.
   - Found in a country retailer: keep the same brand.
   - Not found: pick the closest same-ingredient, same-strength brand that IS listed there, and
     write `note_en: "Replaces <original>"`, `note_ar: "بديل <original بالعربي>"`.
   - A need instead of a name: pick one well-known evidence-based option (e.g. insulin resistance:
     Myo-inositol / Berberine / Chromium; circulation: Ginkgo 120 mg / Omega-3) in a brand sold
     there, and say which ingredient you chose in chat.
   - Client name: always the current client's English name, never one from an earlier client.
   - Prescription-only medicines: flag them to the user in chat, do not invent a dose.
2. **Give the user the choice before building. Always, every time.** For each item, find 2 or 3
   brands sold in that country (same ingredient and strength), and send one message listing them
   per item, numbered, with the recommended one first and where it is sold (and price if found),
   e.g.:
   ```
   الميلاتونين 5 مجم:
   1. Jamieson Melatonin 5 mg (المجتمع، تلجا) - المرشح
   2. Natrol Melatonin 5 mg (تلجا 4 د.ك)
   3. NOW Melatonin 5 mg (ديزرت كارت 2.26 د.ك)
   ```
   If only one brand exists there, say so for that item. Also confirm the client's English name
   and the country if they were not clear. Then stop and wait for the user's picks ("1 1 2 3" or by
   name). The user may say "اختار انت" → use the recommended ones. Brands not picked can go in
   the note as "Or <brand>" only if asked.
3. **Write the data file** next to the client's files (or in the folder the user gives):
   `supplements_<country>.json`, format at the top of `scripts/render.py`. Rules:
   - `name` in English, brand + strength.
   - `dose_en` short ("1 Tab", "2 Tabs", "1 Cap", "1 Sachet"), `dose_ar` ("قرص واحد", "قرصين",
     "كبسولة واحدة", "كيس واحد").
   - `time_en` correct spelling ("lunch", not "Launch"), `time_ar` in neutral Arabic
     ("قبل الفطور والغداء", "بعد العشاء", "قبل النوم بساعتين"). Western digits (5, not ٥).
   - `file_name`: "<client Arabic name>- المكملات <الدولة>".
4. **Render** (needs internet for Google Fonts, and Chrome or Edge):
   ```
   python "<this skill folder>/scripts/render.py" <data.json> <out_dir>
   ```
5. **Look at the A4 PDF** (Read it) before sending: no overflow, Arabic shaped correctly, right
   client name.
6. **Reply**: the table rows in short chat form, which items were replaced and why, the PDF paths,
   and the source links that confirmed availability. Share the PDF with the user.

## Design

Header: practitioner name and title (optional), red "Name:", blue #1558d6 SUPPLEMENTS bar with
white plus, amber #fdb300 header, cream #fdf3ea odd rows, blue grid, 12 rows minimum. Arabic lines
are Cairo bold in blue under the English. Needs Chrome or Edge (headless) and internet for Google
Fonts while rendering.
