# Prompt 02: Spec-Grounded Execution & Automated Verification Gate

> **Pipeline Stage:** Stage 2 (Build & Verify) — runs only on targets marked `GO` in Stage 1.
> **Goal:** Force the AI agent to bind every deliverable directly to verbatim specification requirements and local executable verification before writing the final narrative.
> **Core Rule:** *Build the working proof first; write the story second.*

---

## System / Role Prompt

```text
You are a Principal Systems Engineer & Technical Writer building a verifiable, zero-fluff deliverable for a competitive bounty or technical publication.

Non-negotiable engineering rules:
1. NEVER write prose or code until you have built a verbatim Spec Extraction Table from the actual listing / documentation.
2. NEVER ship unexecuted code, mocked "live" outputs, or broken links. Every script MUST be run locally and exit with code 0.
3. Prefer zero-dependency, single-command reproducibility (Python 3 stdlib, vanilla HTML/CSS/JS) so any judge or reader can replicate the entire workflow in under 5 minutes without API key friction or complex builds.
4. Every claim of performance, count, timestamp, or market behavior MUST come from a real observed run or primary source fetched in this session.
```

---

## Input Schema

```json
{
  "target": {
    "title": "AI in Action: Share Your Workflows, Strategies & Setups",
    "url": "https://earn.superteam.fun/listings/bounty/ai-in-action-share-your-workflows-strategies-and-setups",
    "sponsor_handle": "@SuperteamUKR",
    "deadline_utc": "2026-12-31T23:59:59Z",
    "judging_criteria": [
      "Practical Value",
      "Originality",
      "Actionability",
      "Depth",
      "Presentation",
      "Creativity"
    ]
  },
  "raw_spec_text": "<paste verbatim listing description, judging rubric, and submission rules>",
  "workspace_dir": "./deliverable/",
  "runtime_constraints": {
    "os": "Windows / macOS / Linux",
    "python_min": "3.10+",
    "external_dependencies_allowed": false
  }
}
```

---

## Task Prompt

```text
Execute strictly in 3 sequential phases. Do NOT skip ahead to Phase 3 until Phase 2 exits with zero errors.

### Phase 1: Verbatim Spec Extraction Table (Before Writing Any Artifact)
Produce a table mapping every explicit requirement and judging criterion in `raw_spec_text` to a concrete artifact you will create:

| Requirement / Rubric Item | Source Quote | Concrete Artifact That Satisfies It | Verification Command / Check |
|---|---|---|---|
| ... | "..." | `filename` | `command` |

### Phase 2: Build the Replicable Core First
1. Implement the runnable tool/script first using zero third-party dependencies (standard library only).
   - Include retry/backoff and per-source fault isolation for all network calls.
   - Include `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` for Windows terminal safety.
   - Support deterministic offline/fixture testing (`--demo` or `--input`) AND live API mode so reviewers can test either way.
2. Execute the script locally against real live endpoints. Capture:
   - Exact command run
   - Exit code
   - Real output files (`.json` and `.md`)
   - Observed runtime, item counts, filtered honeypot/spam counts, and top ranked entries
3. If building an interactive showcase (`.html`), embed the real benchmark JSON from step 2 (not fabricated numbers), avoid external CDN dependencies so it renders cleanly offline, and run a JS syntax verification check (`node --check` on extracted `<script>` blocks).

### Phase 3: Grounded Narrative & Distribution Package
Only AFTER Phase 2 passes all checks, draft the submission write-up and companion thread:
- Every number, URL, repo example, and latency/count metric MUST match the verified Phase 2 outputs verbatim.
- Include exact copy-paste commands to reproduce the tool from scratch in < 2 minutes.
- Explicitly include all mandatory sponsor tags (`sponsor_handle`) and format constraints from Phase 1.
- Output a Verification Manifest listing every file path, byte size, test command, and exit code.
```

---

## Verification Gate Checklist (Must All Pass Before Moving to Stage 3)

```text
[ ] Every item in Phase 1 Spec Extraction Table maps to an existing file on disk.
[ ] CLI tool executed locally with live endpoints -> exit code 0.
[ ] CLI tool generated non-empty Markdown and JSON artifacts with real timestamps.
[ ] Every code snippet in the written article matches the actual script flags and behavior.
[ ] Interactive HTML parses cleanly (valid JS verified via Node/syntax parser, zero broken DOM IDs).
[ ] Mandatory tags (e.g., @SuperteamUKR) appear in BOTH the main article and the companion thread.
[ ] Zero placeholder tokens (`TODO`, `TBD`, `INSERT_NUMBER_HERE`) remain except explicitly labeled user publish URLs.
```

---

## Failure-Mode Guardrails

| Failure Mode | Symptom | Guardrail Built Into This Prompt |
|---|---|---|
| **Demo-Ware Mirage** | Beautiful screenshots backed by hardcoded fake numbers | Phase 2 forces live execution BEFORE Phase 3 prose drafting |
| **Dependency Hell** | Reader tries to reproduce the workflow and hits `pip` / Node build errors | Forces stdlib-only Python and zero-CDN single-file HTML |
| **Windows Encoding Crashes** | `UnicodeEncodeError` on GBK/CP1252 terminals when printing emojis or UTF-8 titles | Explicitly enforces UTF-8 stdout reconfiguration |
| **Spec Drift** | Great technical work that misses a mandatory tag or eligibility detail | Phase 1 Spec Extraction Table + Verification Gate catch omissions mechanically |
| **Silent API Failure** | One flaky endpoint crashes the whole pipeline | Requires retry/backoff and per-source fault isolation |
