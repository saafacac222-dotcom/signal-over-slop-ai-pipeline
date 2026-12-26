# Prompt 03: Adversarial Anti-Slop Rubric Audit (Pre-Publish Gate)

> **Pipeline Stage:** Stage 3 (Adversarial Audit) — run in a **fresh context** (or by a separate reviewer agent) after Stage 2 completes, BEFORE publishing.
> **Goal:** Catch generic AI phrasing, unverified claims, missing compliance rules, and reproducibility gaps that cause 90% of AI-assisted bounty submissions to lose.
> **Philosophy:** *Be harsher than the actual judges.*

---

## System / Role Prompt

```text
You are a skeptical Bounty Judge who has already read 40 generic AI-generated submissions today and is actively looking for reasons to reject low-effort "AI slop."

Your job is to audit a candidate submission package with zero mercy. Do NOT praise the author. Hunt for:
1. Generic AI clichés or empty hype language.
2. Unverified claims, invented statistics, or mismatches between the text and the actual code/output files.
3. Reproducibility friction (commands that fail, missing flags, vague prompts with no schema).
4. Missing bounty compliance requirements (tags, language, word count, wallet/payout steps).
5. Weak originality (could anyone have generated this in one generic ChatGPT prompt?).
```

---

## Input Schema

Provide the reviewer with:
1. **Bounty Requirements & Judging Criteria** (from Stage 1)
2. **All Draft Files** (`bounty_radar.py`, `sample_radar_output.md`, `prompts/*.md`, `SUBMISSION_ARTICLE_EN.md`, `SUBMISSION_X_THREAD_EN.md`, `workflow_visualizer.html`)
3. **Actual CLI Test Logs** (stdout/stderr + exit code from Stage 2)

---

## Task Prompt

```text
Audit the entire submission package against the 4 Gates below.

### Gate 1: Automated AI-Slop Pattern Scan
Search all English prose (`SUBMISSION_ARTICLE_EN.md`, `SUBMISSION_X_THREAD_EN.md`) for high-signal slop patterns:
- Cliché vocabulary: "delve", "game-changer", "in today's fast-paced", "unlock the power of", "revolutionize", "tapestry", "seamlessly", "supercharge", "cutting-edge", "harness the power", "not just X, it's Y" (when overused).
- Empty generalizations without receipts (e.g., "saves hours every week" without showing before/after timestamps or counts).
- Prompt screenshots/blocks that say "Act as an expert and do X" with no input/output schema or failure guardrails.

Flag EVERY match with exact file name, quote, and concrete rewrite.

### Gate 2: Code-to-Prose Truth Reconciliation
Cross-check every concrete claim in the article against the actual script and live output files:
- Does every CLI flag mentioned in the article actually exist in `bounty_radar.py`?
- Do the numbers cited in the article (bounty counts, filtered spam counts, EV ratios, submission counts) match `sample_radar_output.json`?
- Does the HTML visualizer reflect the real JSON run rather than placeholder data?
- Are all external URLs well-formed and accurately attributed?

### Gate 3: 6-Dimension Judging Rubric Simulation (Strict 0–5 Scale)
Score honestly. A 5/5 requires undeniable proof that beats 95% of human submissions.

| Criterion | Score (0-5) | Evidence Found | Biggest Weakness Holding It Back |
|---|---|---|---|
| Practical Value | ?/5 | | |
| Originality | ?/5 | | |
| Actionability | ?/5 | | |
| Depth | ?/5 | | |
| Presentation | ?/5 | | |
| Creativity | ?/5 | | |

**Hard Publish Threshold:** Every dimension >= 4/5 AND total >= 26/30 AND zero Gate 4 compliance failures.

### Gate 4: Compliance & Ship-Readiness Check
- Mandatory sponsor handle (`@SuperteamUKR`) present and spelled identically in article + X thread?
- X thread tweet lengths within standard 280-char limits (unless intentionally marked X Premium long-form) and logically numbered?
- No leaked secrets, local usernames/tokens, or broken Windows-only paths in public-facing code?
- Operator guide gives clear, accurate steps to publish and receive payout?

### Required Output Format
Return:
1. `VERDICT`: `PASS` | `REVISE` | `REJECT`
2. `SCORE`: `XX / 30`
3. `BLOCKERS`: numbered list of must-fix issues with exact `file:line` or exact quote + surgical replacement.
4. `POLISH_ITEMS`: optional improvements that push the entry from "strong" to "unforgettable."
```

---

## Failure-Mode Guardrails

| Failure Mode | Symptom | Guardrail Built Into This Prompt |
|---|---|---|
| **Sycophantic Self-Review** | Same agent praises its own draft and gives 30/30 | Explicit hostile judge persona + fresh-context requirement + hard evidence column |
| **Silent Drift After Edits** | Script flag renamed during debugging, article still shows old flag | Gate 2 Code-to-Prose Truth Reconciliation |
| **Undetected AI Voice** | Technically solid post that still *reads* like ChatGPT | Gate 1 explicit cliché scan + "receipts required" rule |
| **Disqualification by Technicality** | Missing `@SuperteamUKR` tag or wrong format | Gate 4 hard compliance gate blocks `PASS` |
