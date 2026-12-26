# The Signal-Over-Slop AI Bounty & Research Pipeline: Turning Live Market APIs into Verified Deliverables in 30 Minutes

*Submission for **AI in Action: Share Your Workflows, Strategies & Setups** by **Superteam Ukraine** (`@SuperteamUKR`)*

---

Most people use AI for bounty hunting, freelance research, or technical content completely backward.

They open a chat window, ask an LLM *"What are the best paying crypto or open-source bounties right now?"*, get handed a hallucinated list featuring platforms that shut down months ago, pick a flashy `$1,000` contest with **1,389 submissions**, and ask the model to write a generic thread about it. Two hours later, they have shipped an entry with **$0.72 in naive expected value** that reads identically to 400 other entries.

I learned this the hard way across real bounty scans in late 2026:

- **Dead platforms linger in LLM training data.** Algora shut down its public bounty board in mid-2026 and pivoted to recruiting, yet ungrounded LLMs still recommend it every day.
- **GitHub's `label:bounty` search is 80%+ noise.** Querying `label:bounty state:open` today floods your screen with automated scraper mirrors (such as `Bx1-dev/bounty-board` reposting `[BOUNTY $10000]` via `github-actions[bot]`), non-paying AI honeypot repos (like `WholeTroutMedia/*`, advertising fixed USDC payouts while merging zero human PRs), 10-year-old zombie issues resurrected by a single comment, and `$75` template threads with **1,636 comments**.
- **Raw prize pools lie about expected value.** On [Superteam Earn](https://earn.superteam.fun) today (`2026-12-26`), two open bounties sit side-by-side: a `$1,000 USDC` trading-experience campaign with **1,389 submissions** (`$0.72` naive EV) and this exact `$750 USDG` workflow bounty from `@SuperteamUKR` with **11 submissions** (`$62.50` naive EV). That is an **86.8× expected-value gap** hiding in plain sight.

To stop bleeding hours into dead boards and crowded lotteries, I built a deterministic, zero-dependency, 4-stage AI workflow I call the **Signal-Over-Slop Pipeline**. It separates what code should do (live market querying, honeypot blocking, competition math, exit-code verification) from what LLMs should do (spec extraction, rapid synthesis, and hostile rubric auditing).

The punchline: when I ran the script live on `2026-12-26T05:37:22Z`, it scanned **32 live listings** across Superteam Earn and GitHub, automatically blocked **21 traps and noise entries (65.6% overall; 84% of the raw GitHub feed)**, and ranked **this exact `@SuperteamUKR` bounty #1 at `96.6 / 100`**. Everything you are reading right now—including the CLI tool, the benchmark dataset, the offline interactive visualizer, and the pre-publish audit—was produced by running that exact pipeline end to end.

---

## Architecture Overview: 4 Stages in 30 Minutes

Instead of one sprawling "do everything" prompt, the system enforces hard handoff gates between four narrow stages:

```text
[Stage 0: 0-2 min]  Live API Ingest (bounty_radar.py — Python 3 stdlib, 0 deps)
        │  Queries Superteam Earn /api/listings + GitHub /search/issues
        ▼
[Stage 1: 2-6 min]  Anti-Honeypot & EV Triage (prompts/01_triage_and_verify.md)
        ├───► AUTO-BLOCKED (65.6%): scrapers, bots, zombies, wishlists, comment storms
        ▼  Only HIGH_SIGNAL targets survive
[Stage 2: 6-24 min] Spec-Grounded Build & Exit-0 Gate (prompts/02_spec_grounded_build.md)
        │  1) Verbatim Spec Table  2) Runnable Proof First  3) Grounded Narrative Last
        ▼
[Stage 3: 24-30 min] Adversarial Anti-Slop Audit (prompts/03_anti_slop_review.md)
        ├───► Score < 26/30 or Cliché/Drift Hit ──► Loop back to Stage 2
        ▼
   PASS >= 26/30  ──► Publish + Tag @SuperteamUKR
```

Notice the core design principle: **never ask an LLM to guess something a 20-line Python function can measure directly, and never let the same context that wrote a draft grade its own work.**

---

## Stage 0: Zero-Dependency Live API Ingest (`bounty_radar.py`)

Any workflow that requires Docker, three paid SaaS webhooks, and five API keys dies on the shelf. I built `bounty_radar.py` using **only the Python 3 standard library** (`urllib.request`, `json`, `argparse`, `datetime`, `re`, `math`). Zero `pip install`. Zero tokens required.

### What It Queries Live
1. **Superteam Earn Public Listings API** (`https://earn.superteam.fun/api/listings/?take=50&type=bounty`) — fetches live reward pools, stablecoin tokens (`USDC`, `USDG`, etc.), submission counts (`_count.Submission`), deadlines, sponsor verification status (`sponsor.isVerified`), and `agentAccess` policy (`HUMAN_ONLY` vs. agent-permitted).
2. **GitHub Public Search Issues API** (`https://api.github.com/search/issues?q=label:bounty+state:open+is:issue&sort=updated&per_page=25`) — pulls the newest active bounty-labeled issues along with repo, author, labels, age, and comment volume.

### Real Production Fixes Baked In
During live testing on Windows, two unglamorous bugs hit immediately—both are permanently handled in the script:
- **Intermittent TLS handshake timeouts:** External APIs occasionally drop SSL handshakes. `http_get_json()` implements exponential backoff (`--retries 3`, 18s timeout) plus per-source fault isolation so one slow endpoint never aborts the whole scan.
- **Windows terminal encoding crashes:** Live bounty titles contain emojis (like `🎁` or `🛡️`). On Windows PowerShell / GBK consoles, printing them throws `UnicodeEncodeError`. Calling `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` at startup prevents crashes across every OS.

### Reproduce in One Command

```bash
python bounty_radar.py --sources superteam,github --deadline-window 14
```

This prints a ranked terminal table and generates two audit artifacts:
- `sample_radar_output.json` (structured payload piped straight into Stage 1)
- `sample_radar_output.md` (clean shortlist + rejected honeypot audit log)

---

## Stage 1: Anti-Honeypot Heuristics & Competition-Adjusted EV Triage

Before an LLM even sees a listing, `bounty_radar.py` runs deterministic anti-spam filters and computes a transparent **0–100 Signal Score**:

- **H1 — Known Scraper / Honeypot & Bot Poster Block:** Auto-rejects automated mirror boards (`Bx1-dev/bounty-board`, `WholeTroutMedia/*`, `bounty-plaza`, `bounty-finder-bot`) and bot authors (`github-actions[bot]`).
- **H2 — Dead Platform Marker:** Flags references to discontinued boards (e.g., `algora.io`).
- **H3 — Unfunded Wishlist & Template Filter:** Drops GitHub issues titled `bounty request`, `TEMPLATE:`, or `Suggestion:` and labels like `feature-request` or `template`.
- **H4 — Zombie Issue Decay:** Drops GitHub issues older than 365 days that resurface on `sort=updated`.
- **H5 — Crowding & Comment-Storm Detection:** Flags Superteam listings with `>= 250` submissions or `< $5` naive EV as `HEAVY_CROWDING_LOW_EV`, and blocks unescrowed GitHub issues drowning in `>= 60` comments.
- **H6 — Signal Score Formula:** Combines logarithmic Naive EV (`min(45, log1p(reward / (subs + 1)) * 10.5)`), low-competition edge (up to `+20`), verified sponsor trust (`+18`), and a 2–14 day deadline sweet spot (`+15`), minus explicit risk penalties (`-22` for heavy crowding, `-12` for unverified escrow, `-25` for dead platform references).

### Real Live Benchmark Receipts (`2026-12-26T05:37:22Z`)

Running `python bounty_radar.py` live took **39.23 seconds**, fetched **32 listings** (7 Superteam Earn + 25 GitHub Issues), and blocked **21 noise/honeypot listings (65.6%)** automatically:

| Metric / Observed Listing | Source | Reward | Subs / Cmts | Naive EV | Signal Score | Verdict |
|---|---|---:|---:|---:|---:|---|
| **AI in Action (`@SuperteamUKR`)** | Superteam Earn | **750 USDG** | **11** | **$62.50** | **96.6** | `HIGH_SIGNAL` |
| Superteam UK Internships | Superteam Earn | 1,000 USDG | 0 | $1,000.00 | 86.0 | `HIGH_SIGNAL` (49.8d) |
| MeteoraMY LP Strategy Thread | Superteam Earn | 300 USDC | 4 | $60.00 | 80.2 | `HIGH_SIGNAL` (1.4d urgent) |
| MultiHopper Build & Route | Superteam Earn | 5,000 USDC | 121 | $40.98 | 63.2 | `HIGH_SIGNAL` (heavy build) |
| TokenPocket Holiday Creator | Superteam Earn | 1,000 USDC | 643 | $1.55 | 12.8 | `LOW_EV` (40.3× worse) |
| Create & Earn with Transit | Superteam Earn | 1,000 USDC | 1,389 | $0.72 | 8.7 | `LOW_EV` (86.8× worse) |

And look at what got caught in the **Blocked Honeypot & Spam Audit Log** on GitHub (**21 of 25 raw issues = 84% noise!**):
- **16 hits** (`KNOWN_SCRAPER_OR_HONEYPOT_BOARD`): `Bx1-dev/bounty-board` reposting third-party threads—including a `[BOUNTY $10000] turfin-logic/bounty-finder-bot#10` issue authored by `github-actions[bot]` and four `[BOUNTY $3000]` `bounty-plaza` mirrors.
- **3 hits** (`ZOMBIE_ISSUE_OLD`): `shanalikhan/code-settings-sync#143` was literally **3,693 days old** (over 10 years!) yet floated to the top of GitHub's `sort=updated` feed.
- **2 hits** (`COMMENT_STORM_CROWDING`): `claude-builders-bounty#2` had **1,636 comments** fighting over a `$75` template issue (`$0.045` per comment), and `iii123iii/Crystal-PDF#3` had **87 comments** on a `$100` CSS fix.

Once `bounty_radar.py` finishes, the surviving JSON shortlist goes into **`prompts/01_triage_and_verify.md`**, which applies **6 Mandatory Kill-Switches** (live funding proof, UTC deadline math, `HUMAN_ONLY` / eligibility boundaries, skill-adjusted EV/hour, scope vs. time budget, and verbatim submission rules) and outputs a strict `GO / WATCH / DROP` JSON decision.

A critical detail our triage catches: Superteam Earn marks listings with `agentAccess: "HUMAN_ONLY"`. That does **not** ban humans from using AI tools as engineering copilots—it bans autonomous bot spam farms. Our workflow respects that line explicitly: a human operator directs strategy, verifies every line of code locally, inspects live outputs, and owns the published deliverable.

---

## Stage 2: Spec-Grounded Execution & Automated Verification Gate

Most AI-assisted entries fail because the author opens with *"Write a blog post about my AI setup."* The model invents abstractions, skips concrete proof, and forgets mandatory judging details.

**`prompts/02_spec_grounded_build.md`** flips the sequence with three strict rules:

1. **Phase 1 — Verbatim Spec Extraction Table (Before Building):** Fetch the actual listing spec (e.g., `/api/listings/details/<slug>`) and map every explicit requirement and judging criterion to a concrete file and a verification command. For this bounty, that immediately locked in all six criteria (*Practical Value, Originality, Actionability, Depth, Presentation, Creativity*), English language, replicable tools/prompts/diagrams, and the mandatory `@SuperteamUKR` tag.
2. **Phase 2 — Build & Execute the Proof First:** Write the zero-dependency script, run it against real live endpoints, verify **exit code 0**, and capture real output files (`sample_radar_output.json` and `.md`). Build the interactive showcase (`workflow_visualizer.html` — pure offline HTML/CSS/JS, zero external CDN dependencies, interactive SVG architecture diagram, embedded real benchmark data, and a live EV/ROI calculator with real bounty presets) and syntax-check its JavaScript with `node --check`.
3. **Phase 3 — Write the Story Last:** Draft the article and companion X thread *only after* Phase 2 passes. Every single number—`32` scanned, `21` blocked, `65.6%` noise removed, `96.6` score, `$62.50` vs. `$0.72` EV, `3,693` days old—is pulled straight from the verified Phase 2 outputs. Zero fabricated benchmarks.

---

## Stage 3: Adversarial Anti-Slop Audit (Fresh-Context Judge)

Even strong technical builders accidentally ship "AI voice" or small spec drift (like renaming a CLI flag in code while leaving the old flag in the README). Asking the same chat thread *"Is this good?"* produces sycophantic praise every time.

Instead, Stage 3 feeds every draft file plus the actual CLI execution log into a **fresh context** running **`prompts/03_anti_slop_review.md`** with a hostile-judge persona. It enforces four mechanical gates:

1. **AI-Slop Pattern Scan:** Hunts down cliché words and phrases (*"delve"*, *"in today's fast-paced AI landscape"*, *"game-changer"*, *"unlock the power of"*, *"seamlessly"*) and unbacked generalizations lacking timestamps, counts, or URLs.
2. **Code-to-Prose Truth Reconciliation:** Verifies every CLI flag, URL, and statistic cited in the article matches `bounty_radar.py` and `sample_radar_output.json` verbatim.
3. **6-Dimension Judging Rubric Simulation (0–5 each):** Scores *Practical Value, Originality, Actionability, Depth, Presentation,* and *Creativity*. **Hard publish bar:** every dimension `>= 4/5` AND total `>= 26/30`. Anything below loops straight back to Stage 2 with line-level surgical fixes.
4. **Compliance Gate:** Verifies mandatory tags (`@SuperteamUKR`), clean copy-paste formatting, and zero leaked local tokens or secrets.

---

## What Broke & Lessons Worth Stealing

Three real lessons from running this pipeline in production that you won't find in generic AI guides:

1. **Use deterministic math for selection, LLMs for synthesis.** Asking an LLM to "rank bounties" produces plausible-sounding guesses. Giving it pre-computed `naive_ev_usd`, `days_remaining`, and `reject_reasons` from a 300-line stdlib script turns it into a sharp analyst.
2. **Design for zero-friction replication.** Every time you add a `.env` file, a paid API key, or a Vite build step to a shared workflow, 90% of readers drop off. Stdlib Python + single-file offline HTML means anyone—including a busy bounty judge—can verify your work in 60 seconds.
3. **Hostile separation beats prompt engineering tricks.** Splitting *Builder* (Stage 2) and *Adversarial Judge* (Stage 3) across separate contexts eliminated more fluff and factual drift than any single "write better" system prompt I have ever tested.

---

## Replicate the Entire Setup in 2 Minutes

All files in this workflow package are self-contained and require **only Python 3.10+ and any web browser**:

- **Live Radar CLI:** `bounty_radar.py` (queries [Superteam Earn API](https://earn.superteam.fun/api/listings/?take=50&type=bounty) and [GitHub Search Issues API](https://api.github.com/search/issues))
- **Verified Live Outputs:** `sample_radar_output.md` & `sample_radar_output.json` (`2026-12-26T05:37:22Z`)
- **3 Structured Prompts (with JSON schemas & guardrails):**
  - `prompts/01_triage_and_verify.md`
  - `prompts/02_spec_grounded_build.md`
  - `prompts/03_anti_slop_review.md`
- **Offline Interactive Visualizer & EV Calculator:** `workflow_visualizer.html` (double-click to open locally—interactive 4-stage SVG diagram, embedded live benchmark explorer, real-bounty EV calculator, and 1-click prompt copy cards)
- **Source Repository:** [github.com/saafacac222-dotcom/signal-over-slop-ai-pipeline](https://github.com/saafacac222-dotcom/signal-over-slop-ai-pipeline)
- **Live Interactive Visualizer & EV Calculator:** [signal-over-slop-ai.pages.dev](https://signal-over-slop-ai.pages.dev/)

```bash
# 1. Clone or download the folder, then run live:
python bounty_radar.py --sources superteam,github --deadline-window 14

# 2. Open the interactive visualizer & EV calculator in your browser:
#    workflow_visualizer.html (no server or internet CDN required)
```

Built and verified for **Superteam Ukraine** (`@SuperteamUKR`) — proving that the real edge with AI isn't generating *more* content faster, it's filtering out the 65.6% noise so your effort compounds on verified signal.
