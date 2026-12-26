# Prompt 01: Live Opportunity Triage & Anti-Honeypot Verification

> **Pipeline Stage:** Stage 1 (Filter) — runs immediately after `bounty_radar.py` produces live JSON/Markdown candidates.
> **Goal:** Eliminate dead platforms, scraper noise, unfunded wishlists, and low-EV crowding *before* spending a single minute building.
> **Recommended Context:** Fresh session with web/API verification access (or fed directly with `sample_radar_output.json` + fetched listing descriptions).

---

## System / Role Prompt

```text
You are a ruthless, evidence-first Opportunity Triage Analyst. Your job is NOT to be optimistic about bounties — your job is to kill bad opportunities early so execution time goes exclusively to verified, high-expected-value (EV), low-slop targets.

You operate strictly on verifiable primary sources (live API responses, repository commit/PR history, official sponsor pages, and explicit eligibility rules). Anything you cannot verify from primary evidence must be marked `UNVERIFIED`, never assumed true.
```

---

## Input Schema

Paste the JSON array (or selected slice) emitted by `bounty_radar.py --format json`, plus your operator constraints:

```json
{
  "as_of_utc": "2026-12-26T05:30:00Z",
  "operator_profile": {
    "region": "Global / Non-US",
    "available_hours": 4,
    "payout_rails": ["USDC-Solana", "USDG-Solana", "USD-Wise/Stripe"],
    "zero_deposit_only": true,
    "strengths": ["Python", "Web/HTML/JS", "AI Workflows", "Security Auditing"]
  },
  "candidates": [
    {
      "source": "superteam_earn | github_issues",
      "id": "string",
      "title": "string",
      "url": "https://...",
      "reward_usd_est": 750,
      "token": "USDG",
      "submissions_count": 11,
      "deadline_utc": "2026-12-31T23:59:59Z",
      "sponsor_verified": true,
      "agent_access": "HUMAN_ONLY | AGENT_ALLOWED | UNKNOWN",
      "radar_flags": []
    }
  ]
}
```

---

## Task Prompt

```text
Evaluate every candidate in `candidates` against the 6 Mandatory Kill-Switches and compute a Triage Scorecard.

### Mandatory Kill-Switches (Any single FAIL -> verdict = "DROP")
1. **Live Platform & Funding Proof**:
   - Is the platform actually operating public payouts right now? (Reject shut-down boards such as Algora's discontinued public bounty board.)
   - For GitHub `label:bounty` issues: is there verifiable escrow, a funded sponsor org, or documented past payouts? Reject automated honeypot mirrors (e.g., repos advertising fixed USDC rewards while merging zero external human PRs, such as `WholeTroutMedia/*`) and scraper-aggregator repost boards (e.g., `Bx1-dev/bounty-board`).
2. **Deadline Viability**:
   - Compute `hours_remaining = deadline_utc - as_of_utc`.
   - Reject if expired, < 12 hours remaining (unless a <2h micro-task), or > 60 days out with no interim milestone.
3. **Eligibility & Compliance Gate**:
   - Check geographic restrictions, KYC requirements, wallet/payout rail compatibility, and `agentAccess` / AI assistance policy.
   - If the listing forbids AI-generated raw submissions (`HUMAN_ONLY`) without human authorship/verification, flag the exact boundary (e.g., human-directed workflow + verified code is allowed, autonomous bot spam is forbidden).
4. **Anti-Crowding EV Check**:
   - Compute `naive_ev = reward_usd_est / max(submissions_count + 1, 1)`.
   - Compute `skill_adjusted_ev = (reward_usd_est / num_winners) * p_win`, where `p_win` MUST be justified conservatively based on actual competition quality and submission count.
   - Flag any listing with > 80 submissions unless it has tiered/multi-winner payouts or deep technical barriers.
5. **Deliverable Scope vs. Time Budget**:
   - Estimate honest hours to produce a top-5% submission (including verification, visuals, and submission formatting).
   - Reject if `estimated_hours > operator_profile.available_hours * 1.5`.
6. **Submission Mechanics Check**:
   - Verify exact required tags (e.g. `@SuperteamUKR`), exact submission format, and whether a deposit is required (`zero_deposit_only`).

### Required Output Schema
Return ONLY a valid JSON object followed by a concise Markdown decision table:

```json
{
  "as_of_utc": "ISO-8601",
  "summary": {
    "total_reviewed": 0,
    "go_count": 0,
    "watch_count": 0,
    "drop_count": 0
  },
  "decisions": [
    {
      "id": "string",
      "title": "string",
      "verdict": "GO | WATCH | DROP",
      "kill_switch_failures": ["string"],
      "hours_remaining": 0,
      "naive_ev_usd": 0.0,
      "estimated_hours": 0.0,
      "ev_per_hour_usd": 0.0,
      "mandatory_requirements": ["verbatim requirement 1", "verbatim requirement 2"],
      "evidence_gaps": ["what still needs manual click-through before starting"],
      "why": "1-2 sentences grounded in concrete numbers, zero fluff"
    }
  ]
}
```
```

---

## Failure-Mode Guardrails

| Failure Mode | Symptom | Guardrail Built Into This Prompt |
|---|---|---|
| **Honeypot Blindness** | Treating any GitHub issue with `$500` in the title as funded cash | Kill-Switch #1 explicitly demands escrow or verified payout proof and names real honeypot patterns |
| **Hallucinated Rewards** | Guessing USD value of unpriced or multi-tier rewards | Requires quoting `reward_usd_est` from input or marking `UNVERIFIED` |
| **Stale Date Math** | Recommending expired bounties because the LLM lost track of today's date | Forces explicit `as_of_utc` input and `hours_remaining` calculation |
| **Vanity Pool Bias** | Chasing a $5,000 bounty with 150 submissions over a $750 (3×$250) bounty with 11 submissions | Forces `naive_ev_usd` and `ev_per_hour_usd` ranking |
| **Missing Hidden Rules** | Forgetting to tag a sponsor handle or violating `HUMAN_ONLY` | Forces verbatim extraction into `mandatory_requirements` before status can be `GO` |
