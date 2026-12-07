# Reel style guide (from the oruim.tech reference, 26 Oct 2026)

Owner liked the reel's art style, editing, voice, script and storytelling and said it is many times better than our earlier videos. This guide keeps the PRINCIPLES (not their design, words or icons) so our own reels can be made the same way. Reference frames: `agent/video/reference/sheet_0..2.png` (reel) and `agent/video/reference/our_sheet.png` (our `pride_aura_en_v3.mp4`). Reel file: `agent/video/reference/reel_oruim.mp4` (44 s, 720x1280, 30 fps, -14 LUFS, no hard cuts).

## 1. What the reference does (observed)

- **Art:** near-black canvas with a soft warm radial glow; ONE accent colour (orange) used on one or two key words per screen; huge bold type (Hindi + English mixed), lots of empty space; small footer pill with the handle; rounded dark cards for UI/code; brand logos as proof; a tiny monospace tag at the top ("REC / reel.html / running time") that shows it is made from code. Nothing decorative except the glow.
- **One idea per screen.** Each spoken sentence = one screen = one animation. The big text on screen repeats the voice (the text IS the caption, no separate subtitle bar).
- **Story shape (44 s):** promise in the first 3 s -> "how?" (curiosity) -> the twist shown visually (an "AI video model" chip crossed out, "CODE" ticked) -> objection #1 shown as a struck-through line and a green stamp "not at all" -> proof grid of 6 samples -> objection #2 ("won't it flop?") -> one big-picture reframe -> ONE call to action acted out as a mini chat (user types a keyword, receives the guide as a PDF card) -> follow card.
- **Editing:** zero hard cuts. Elements blur/slide in and out inside one continuous page. A new visual roughly every 1 to 2 seconds, words appear on the beat of the voice, key word held about half a second. Loud and clean (-14 LUFS), voice only on the track I could measure.
- **Voice:** Hindi, first person, conversational ("dekho", "batata hoon"), fast: about 190 words per minute (139 words in 44 s). I cannot judge the timbre or emotion: the owner liked it, so match its energy by listening to the file.

## 2. Our earlier video (pride_aura_en_v3, 38 s) vs the reference

| | Ours | Reference | Fix |
|---|---|---|---|
| First 3 s | brand intro "Namaste, we are IV Infotech" with a big logo; offer is a small headline | promise or pain, big, no logo | open with the LEAD's name + their own observed fact + the cost of delay; brand last |
| Look | cream and navy, flat, corporate; dense UI (board of 4 leads, reminder rows) with tiny text | dark, one accent colour, huge type, one object per screen | dark canvas, accent per meaning (green = WhatsApp reply, amber = emphasis), phone/chat fills about 70% of the screen, max 3 bubbles |
| Text | subtitle bar at the bottom duplicates the headline | headline = caption | remove the bar; one headline that mirrors the voice |
| Story | feature walkthrough (ad -> reply -> questions -> board -> reminders -> demo) | curiosity -> twist -> objections -> proof -> one action | restructure as hook -> how -> objection -> proof -> one CTA |
| Objections | not addressed | both asked and answered on screen | add "Will it feel like a bot?" with the answer shown |
| Proof | "EXAMPLE" chips on mock data | real samples, logos | real, sourced facts about the lead (ad count, start date, project name); keep an honest "Example" chip for any mock screen |
| CTA | "tap Yes in the button below this video" (needs the WhatsApp button context) | acted out as a mini chat | show the chat: "YES" -> demo reply |
| Voice | English, studio narrator | Hindi, conversational, fast | Hindi / Hinglish / Gujarati by lead, about 160-180 words per minute |
| Signature | none | "REC reel.html" tag | small "made for {Project} / built in code" tag |

## 3. Beat template for a per-lead sales reel (about 40 s)

| Time | Beat | On screen | Notes |
|---|---|---|---|
| 0-3 s | HOOK | `{Project}, {City}` + the observed fact + cost of delay in 6-8 big words | fact must come from the researched dossier with a URL |
| 3-8 s | PROMISE | "Every enquiry gets a WhatsApp reply in about a minute" | follow the copy rules: no prices, no guarantee, no "free" or "instant" |
| 8-16 s | HOW | big phone, 3 bubbles: enquiry arrives at night, reply with brochure, one question | one bubble per beat |
| 16-22 s | OBJECTION 1 | "Will it feel like a bot?" struck through, answer: "From your own number. Your team can join any chat." | only claims we have verified |
| 22-30 s | PROOF | the lead's own public facts as clean cards + an "Example" chip on anything mocked | no use of their ad creatives; facts as text |
| 30-36 s | OBJECTION 2 / REFRAME | "Hard to set up?" -> what we do | only if true |
| 36-42 s | ONE CTA | mini chat: the lead types YES, we reply with the demo | one action only |

Slots swapped automatically per lead: project, city, observed fact, language, CTA text. We already have word-anchored timing in `master_video.html` (`tw(scene, word)`), the Playwright + ffmpeg renderer (`render_master.py`) and `toolpaths.py`, so a new voice needs no manual re-timing.

## 4. Tokens (our own, not copied)

- Canvas near-black navy `#0B1020` with a soft radial glow in the IV Infotech brand blue/violet; accent WhatsApp green `#25D366` for reply moments; amber `#FFB020` for emphasis; white text.
- Type: Inter / Space Grotesk exist in `agent/video/fonts`; Devanagari and Gujarati need a font file added (for example Noto Sans Devanagari / Noto Sans Gujarati) before any Hindi or Gujarati render.
- 1080x1920 master (720x1280 delivery for WhatsApp), 30 fps, voice at -14 LUFS, no hard cuts, transitions 0.3 to 0.4 s blur or slide.

## 5. Guardrails (our rules still win)

- Style yes, hype no: the reference makes big claims ("unlimited", "no credits"); we keep our copy rules (no prices, no guarantees, no "free", no "instant", say "about a minute").
- Never use a lead's logo or ad creative; use plain facts with sources. Mock screens carry an "Example" chip.
- Nothing is sent without the owner's review and the owner's own OK code.
- Voice: ElevenLabs (owner generates) or free neural voices through edge-tts (Hindi and Gujarati voices; to be test-listened by the owner first).

## 6. Tool note

The reference credits HyperFrames, an open-source tool from HeyGen that renders HTML compositions to video through a headless browser and FFmpeg ([github.com/heygen-com/hyperframes](https://github.com/heygen-com/hyperframes)). It is the same principle as our own pipeline, so no switch is needed; it can be tried later for ready-made beat-synced motion. It would need Node 22+ (not checked on this PC).

## 7. APPROVED (owner, 27 Oct 2026): "video ekdum sahi hai, ye approach aur style save kar lo"
The approved look is the **light Claude-style theme** (`agent/video/reel_wa/reel_wa_claude.html`; the dark premium version is `reel_wa.html`). Keep this as the house style for every sales/explainer reel.

- **Look:** cream paper `#FAF9F5` with a graph-paper squared grid (54 px minor, 270 px major, slow drift), orange accent `#D97757` (one accent), sage `#788C5D` for chat bubbles, blue `#6A9BCB` for small avatars, ink `#141413`, lines `#E8E6DC`; Poppins headings (+ Noto Sans Devanagari), Lora / Noto Serif Devanagari italics for asides, JetBrains Mono for the small REC tag; white cards with warm borders and soft shadows; orange highlighter swipe behind key words; light phone with a dark bezel; orange ring / check / strike-through. No Claude logo or spark (trademark); our own layout and icons.
- **Story:** hook (lock-screen: night enquiry, reply next morning, customer gone) -> promise (about a minute, ring timer) -> how (STEP 1/2/3 on a phone) -> objection (strike-through + drawn check) -> proof (CRM-style list with an EXAMPLE chip) -> ONE CTA acted out as a typed YES -> end card.
- **Motion:** word-by-word titles on the beat of the voice, no hard cuts, slow camera drift, subtle sound effects (notification ding, bubble pops, whooshes, chime) under the voice at -14 LUFS.
- **Voice:** real-sounding ElevenLabs take made by the owner from `elevenlabs_script_hi.txt` (16 phrases, `<break>` 0.8 s inside a scene, 1.3 s between scenes; he used the 'Bunty - Loud & Expressive' Hindi voice, speed 1.05). The free edge-tts voice was rejected as "sounds like AI".
- **How to make a new reel (about 20 minutes of work + 4 minutes of render):**
  1. Edit `script.json` (phrases; keep or change the scene/phrase count and edit the matching scenes in `reel_wa_claude.html`); run the snippet that writes `elevenlabs_script_hi.txt` (phrases joined with the break tags).
  2. Owner generates ONE MP3 in ElevenLabs and drops it as `voice_hi_eleven.mp3`.
  3. `python build_audio.py --mp3 voice_hi_eleven.mp3` (cuts at the N-1 longest silences, writes `timeline.json` + `narration.wav`), then `C:/ivtools/venv/Scripts/python.exe make_sfx.py`.
  4. `C:/ivtools/venv/Scripts/python.exe render.py --page reel_wa_claude.html --out renders/<name>.mp4 --small`.
  5. Extract about 18 frames from the final MP4 and look at them before sending anything.
- **Per-lead version:** swap the hook line (lead / project name + their own sourced fact), the language (Hindi / Gujarati voice) and the CTA; everything else stays. Nothing is sent without the owner's review and OK code. Copy rules still apply (no price, no guarantee, no "free", no "instant", "about a minute"). ElevenLabs free plan audio is not licensed for commercial use: check the plan.

## 8. Style 2 (owner reference, 29 Oct 2026): two cartoon characters talking, FeedSavy-style - used for the detailing-studio video
Reference: `Downloads/feedsavy-intro-lite.mp4` (62 s, 720x1280, 30 fps, -15 LUFS, Hindi voice, captions in Roman Hinglish; transcript in `agent/video/reel_cartoon/reference_feedsavy_transcript.txt`). The owner: "is style me video banana he, script de, me elevenlabs se mp3 deta hu".

- **Observed:** two illustrated characters at the bottom (a boy = the viewer's proxy who has the pain and asks the questions; a girl = the guide who explains), a big comic speech / thought bubble above them that IS the caption (words appear on the voice, key words in purple chips, the boy's pain is a thought bubble with a tag "Kabir soch raha hai..."), stage above the bubble with neo-brutalist sticker cards (thick navy outline + hard offset shadow), tilted colour pills, 4-point sparkles, phone mock-ups, counters, a logo reveal on a soft gradient glow; lavender background with a dot grid; characters change pose / mouth every phrase; about 20 short dialogue turns, about 160 words a minute, two voices (boy low pitch for his 4 short lines, girl for the rest); beats: pain -> "iska ilaaj" -> product reveal -> how (2 options) -> examples -> objection ("keemat?") -> CTA (site + follow).
- **Ours (own art, not copied):** `agent/video/reel_cartoon/` - page `reel_cartoon.html` + `chars.js` (two SVG characters: Rohan = studio owner in an orange cap, Guide = IV Infotech in a blue jacket with our IV mark; moods, blink, gaze, gestures; the mouth is driven by the REAL amplitude of the voice clips), `engine.js` (stage items, bubble with word-by-word reveal timed from the voice energy, SFX events), `scenes.js` (stage scenes), `main.js` (seek(t) + mood / gesture plan per phrase), `build_audio.py` (two ElevenLabs MP3s -> phrase clips -> timeline.json + narration.wav; or one MP3), `make_sfx.py`, `render.py` (Playwright frames + ffmpeg, -14 LUFS, 1080x1920 master + 720x1280 copy). Tokens: bg `#EFECFB` + dots, ink `#17163A`, purple `#6B3DF5`, pink `#FF5C7A`, green `#1FB35C`, yellow `#FFC53D`, orange `#FF8A3D`, Poppins 500-800.
- **How to make the next one:** edit `script.json` (spk A = male character, B = female guide; `hi` = Devanagari text for ElevenLabs, `cap` = Roman caption with **highlight**), edit the matching scenes in `scenes.js` and the `PLAN` array in `main.js`; `python make_voice_scripts.py` writes `OWNER_SCRIPT.txt` + the paste blocks (2 s `<break>` between lines); the owner generates `voice_a.mp3` (male) and `voice_b.mp3` (female) in ElevenLabs (Multilingual v2); then `C:/ivtools/venv/Scripts/python.exe build_audio.py --a voice_a.mp3 --b voice_b.mp3` and `render.py --out renders/<name>.mp4 --small`; look at about 18 frames before sending. Placeholder voices for layout tests: `make_test_voices.py` (edge-tts, run with the wire_soldering venv).
- **Rules still apply:** no price / guarantee / free / instant / every / gets, "Example" chips on mock screens, "AI voice" note on the end card, no real studio name or logo, nothing is sent without the owner's OK.
