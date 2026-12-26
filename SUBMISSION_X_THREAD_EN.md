# X / Twitter Companion Thread (Ready to Paste — Every Tweet <= 280 Chars)

> **Target Bounty:** AI in Action: Share Your Workflows, Strategies & Setups (`@SuperteamUKR`)
> **Format:** 9 tweets, every single tweet verified `<= 280` chars (works on BOTH Free X and X Premium!).
> **Ready to post:** All live links (GitHub repo + interactive Cloudflare Pages demo) are already filled in; just attach the 4 screenshots from `screenshots/`.

---

### Tweet 1 (Hook + Meta-Proof)
Most "AI bounty workflows" chase dead boards or 1,389-entry lotteries worth $0.72 in EV.

I built a zero-dependency 4-stage AI pipeline that queries live APIs, blocks honeypots & runs an anti-slop judge.

Live run today ranked @SuperteamUKR's bounty #1. Exact system 🧵👇

> **[Visual Cue — Image 1]:** Hero KPI cards + 4-stage SVG diagram from `workflow_visualizer.html` (`32` scanned, `65.6%` blocked, `86.8×` EV spread).

---

### Tweet 2 (Why Naive AI Fails — Live Receipts)
Live scan receipts from today (2026-12-26):

• Algora's public bounty board shut down mid-2026 — LLMs still recommend it
• 84% of GitHub's `label:bounty` feed (21/25 issues) is bot mirrors, scrapers & zombie issues
• Superteam Earn EV spans 86.8× across open listings

---

### Tweet 3 (The 86.8× EV Gap on Superteam Earn)
Raw prize pools lie. Competition-adjusted EV doesn't:

🟢 AI in Action (@SuperteamUKR): $750 / 11 subs = $62.50 EV
🟡 MultiHopper: $5k / 121 subs = $40.98 EV
🔴 TokenPocket: $1k / 643 subs = $1.55 EV
🔴 Transit Trading: $1k / 1,389 subs = $0.72 EV

> **[Visual Cue — Image 2]:** "Signal vs. Noise Breakdown" horizontal bar chart tab from `workflow_visualizer.html`.

---

### Tweet 4 (Stage 0: Zero-Dependency Live Radar CLI)
Stage 0 (0–2m): Never ask an LLM what's live. Measure it in code.

`bounty_radar.py` uses Python 3 stdlib only (0 pip installs, 0 API keys):
• Queries Superteam Earn + GitHub APIs
• Retry backoff + UTF-8 safe
• Outputs ranked JSON + MD in 39s

`python bounty_radar.py`

> **[Visual Cue — Image 3]:** Terminal screenshot of `python bounty_radar.py` showing Score `96.6`, `65.6%` blocked, `EXIT_CODE=0`.

---

### Tweet 5 (Stage 1: Automated Anti-Honeypot Filter)
Stage 1 (2–6m): Kill bad listings before writing a word.

In 1 live run (32 items), heuristics auto-blocked 21 traps:
• 16 scraper mirrors (`Bx1-dev/bounty-board`, fake `$10k` bot posts)
• 3 zombie issues (one 3,693 days old!)
• 2 comment storms (`1,636` cmts for `$75`)

---

### Tweet 6 (Stage 2: Spec-First Build, Story Last)
Stage 2 (6–24m): Build working proof FIRST; write prose SECOND.

Prompt 02 enforces 3 phases:
1. Verbatim Spec Extraction Table (every rubric rule -> file + test)
2. Local Exit-0 verification (zero mocked metrics)
3. Narrative reconciled verbatim to observed JSON output

---

### Tweet 7 (Stage 3: Fresh-Context Anti-Slop Judge)
Stage 3 (24–30m): Never let the same chat grade its own draft.

Prompt 03 runs in a FRESH context as a hostile judge:
• Scans AI clichés ("delve", "game-changer", "fast-paced")
• Reconciles every CLI flag & count vs JSON
• Hard publish bar: >= 4/5 on all 6 criteria

---

### Tweet 8 (Offline Interactive Visualizer & EV Calculator)
Zero-setup bonus: I bundled everything into a single-file offline HTML dashboard (`workflow_visualizer.html`):
• Clickable 4-stage SVG diagram
• Embedded 2026-12-26 live benchmark & blocked log
• Live EV / Hourly ROI calculator w/ real presets
• 1-click prompt copy cards

> **[Visual Cue — Image 4]:** Interactive EV Calculator screenshot from `workflow_visualizer.html` (`AI in Action` = `STRONG GO`).

---

### Tweet 9 (Replicate in 2 Minutes + CTA)
The real AI edge isn't generating slop faster—it's blocking 65.6% noise so work compounds on signal.

Code & prompts: https://github.com/saafacac222-dotcom/signal-over-slop-ai-pipeline
Live demo: https://signal-over-slop-ai.pages.dev

For @SuperteamUKR #AIinAction!
