# Untold History Shorts

Daily YouTube Short for Tahir's channel **Untold History 2026** (@UntoldHistoryHQ-r4u,
channel id `UCYRe2iRciZU4lWRBSP8vuRA`). English. "True stories history tried to forget."
YouTube only (no TikTok/IG/FB yet).

## Daily routine
1. Pick a NEW forgotten true story. Check `posted.md` and the channel's Shorts tab; never repeat a topic.
   Already on the channel before this pipeline: Dancing Plague of 1518, Stanislav Petrov,
   Vesna Vulović, Tsutomu Yamaguchi. Rotate eras and regions; prefer a shocking, specific fact.
2. Verify every fact (dates, numbers, names) with web search against at least two reliable sources
   (encyclopedias, museums, government/archive sites, major news). If sources disagree, use the
   cautious wording or leave the number out. No rumors, no gore, no politics of today.
3. Write `specs/<YYYY-MM-DD>.json` (date in America/New_York), 6–7 scenes, ~40–45 s total
   (see `specs/2026-11-28.json`). Each scene: `dur`, `kicker` (short, uppercase), `head`
   (1–2 lines, max ~12 characters each, last line is red), `art`, `caption` (1–2 lines, max ~32 chars),
   optional `counter` {"to", "label"}.
   `art`: city, tank, crack, wave, train, crowd, court, ship, plane, clock, fire, mountains, sea, document, bomb, none.
   Scene 1 = the hook (the most shocking fact in 2–4 huge words). Last scene ends with a question.
4. Preview: `python3 untold/untold_make.py specs/<date>.json x.mp4 --preview prev` and look at the
   frames (text must not overlap the art or run off screen). Then render:
   `python3 untold/untold_make.py untold/specs/<date>.json /tmp/u.mp4` and compress:
   `ffmpeg -i /tmp/u.mp4 -c:v libx264 -crf 28 -c:a copy -movflags +faststart untold/videos/<date>.mp4`.
5. Commit spec + video, push to `main`.
6. Upload with the built-in browser on Tahir's computer (mcp__remote-devices__Claude_Browser__browser_repl):
   - In a github.com tab, `fetch("/tahiryasti/tarotmom-media/raw/main/untold/videos/<date>.mp4")`, base64
     it into `window.__b64`, read it back in 500,000-char slices.
   - Open `https://studio.youtube.com/channel/UCYRe2iRciZU4lWRBSP8vuRA/videos/upload?d=ud` (check the
     page says "Untold History 2026"; if Studio shows Mega Built or asks to log in, stop and tell Tahir).
     Push the base64 into the page in ≤140,000-char slices, build a File, set it on `input[type="file"]`
     with a DataTransfer and dispatch `change`.
   - Title box = first `ytcp-social-suggestions-textbox [contenteditable="true"]`, description = second.
     To clear a box, select its contents with a Range (`selectNodeContents`) and press Backspace
     (Ctrl/Cmd+A does NOT clear it fully); repeat until empty, then `keyboard.insertText`.
     The description is prefilled with a channel template that says "AI-generated illustrations" —
     always replace it completely.
   - Title: curiosity sentence with the key fact, under 70 chars, ending " #shorts".
     Description: 3–5 sentences of verified facts, a comment question, "Follow Untold History for a
     forgotten true story every day.", "Sources: …", then ~8 hashtags incl. #history #untoldhistory #shorts.
   - Click `tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_NOT_MFK"]`, `#next-button` 3×,
     `tp-yt-paper-radio-button[name="PUBLIC"]`, `#done-button`. Read the youtube.com/shorts/ link.
7. Append `- <date> | <topic> | <shorts link or error>` to `posted.md`, commit and push.
8. Tell Tahir in Turkish what was posted (topic + link).
