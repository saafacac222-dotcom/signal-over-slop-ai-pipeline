#!/usr/bin/env python3
"""
bounty_radar.py — Zero-dependency live bounty & opportunity radar with
anti-honeypot / anti-spam heuristics and competition-adjusted EV scoring.

Part of "The Signal-Over-Slop AI Bounty & Research Pipeline"
Built for Superteam Ukraine (@SuperteamUKR) — AI in Action Bounty.

Usage:
    python bounty_radar.py
    python bounty_radar.py --sources superteam,github --deadline-window 14
    python bounty_radar.py --out-md sample_radar_output.md --out-json sample_radar_output.json
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Windows PowerShell / GBK terminal safety
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

VERSION = "1.0.0"
USER_AGENT = f"SignalOverSlop-BountyRadar/{VERSION} (+https://earn.superteam.fun)"

SUPERTEAM_API_URL = "https://earn.superteam.fun/api/listings/"
GITHUB_SEARCH_API_URL = "https://api.github.com/search/issues"

STABLECOIN_TOKENS = {"USD", "USDC", "USDT", "USDG", "USDS", "PYUSD", "DAI", "BUSD"}

# Known automated scraper boards, mirror traps, and non-paying honeypot patterns
KNOWN_SCRAPER_OR_HONEYPOT_REPOS = (
    "bx1-dev/bounty-board",
    "wholetroutmedia/",
    "bounty-plaza",
    "bounty-finder-bot",
)

KNOWN_BOT_AUTHORS = {
    "github-actions[bot]",
    "dependabot[bot]",
    "renovate[bot]",
    "bounty-bot",
}

DEAD_PLATFORM_MARKERS = (
    "algora.io",
    "gitcoin.co/issue",
    "bountysource.com",
)

WISHLIST_TITLE_PATTERNS = (
    r"\bbounty\s+request\b",
    r"\bdocs\s*\+\s*bounty\s+request\b",
    r"\btemplate\s*:",
    r"\bsuggestion\s*:",
)

WISHLIST_LABELS = {
    "feature-request",
    "template",
    "question",
    "discussion",
    "wontfix",
    "duplicate",
}

CHALLENGE_HINTS = (
    "hackathon",
    "challenge",
    "hack-astron",
    "competition",
    "contest",
    "grant",
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def parse_iso_utc(raw: str | None) -> datetime | None:
    if not raw:
        return None
    text = raw.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def http_get_json(url: str, retries: int = 3, timeout: int = 18) -> Any:
    """Stdlib HTTPS GET with exponential backoff for flaky connections."""
    last_err: Exception | None = None
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    for attempt in range(retries):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                charset = resp.headers.get_content_charset() or "utf-8"
                payload = resp.read().decode(charset, errors="replace")
                return json.loads(payload)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            last_err = exc
            if attempt + 1 < retries:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"GET failed after {retries} attempts for {url}: {last_err}")


def fetch_superteam_bounties(take: int, retries: int) -> list[dict[str, Any]]:
    params = urllib.parse.urlencode({"take": take, "type": "bounty"})
    url = f"{SUPERTEAM_API_URL}?{params}"
    raw_items = http_get_json(url, retries=retries)
    if not isinstance(raw_items, list):
        raise RuntimeError(f"Unexpected Superteam API payload type: {type(raw_items).__name__}")

    normalized: list[dict[str, Any]] = []
    for item in raw_items:
        slug = item.get("slug") or ""
        token = (item.get("token") or "USD").upper()
        reward_raw = item.get("rewardAmount")
        reward_num = float(reward_raw) if isinstance(reward_raw, (int, float)) else None
        reward_usd = reward_num if (reward_num is not None and token in STABLECOIN_TOKENS) else None
        counts = item.get("_count") or {}
        sponsor = item.get("sponsor") or {}
        normalized.append(
            {
                "source": "superteam_earn",
                "id": f"superteam:{slug or item.get('id')}",
                "title": (item.get("title") or "").strip(),
                "url": f"https://earn.superteam.fun/listings/bounty/{slug}" if slug else "https://earn.superteam.fun",
                "status": (item.get("status") or "UNKNOWN").upper(),
                "is_winners_announced": bool(item.get("isWinnersAnnounced")),
                "reward_amount": reward_num,
                "token": token,
                "reward_usd_est": reward_usd,
                "submissions_count": int(counts.get("Submission") or 0),
                "comments_count": int(counts.get("Comments") or 0),
                "deadline_utc": item.get("deadline"),
                "created_utc": None,
                "updated_utc": None,
                "sponsor_name": (sponsor.get("name") or "Unknown").strip(),
                "sponsor_verified": bool(sponsor.get("isVerified")),
                "agent_access": item.get("agentAccess") or "UNKNOWN",
                "compensation_type": item.get("compensationType") or "fixed",
                "repo": None,
                "author": (sponsor.get("slug") or "sponsor").strip(),
                "labels": [item.get("type") or "bounty"],
                "body_excerpt": "",
                "escrow_verified": True,  # Superteam Earn on-chain listing workflow
            }
        )
    return normalized


def extract_usd_from_text(title: str, labels: list[str], body: str) -> float | None:
    """Conservatively parse explicit dollar/stablecoin amounts from GitHub issue text."""
    combined = f"{title} {' '.join(labels)}"
    patterns = [
        r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\b",
        r"\b([0-9][0-9,]*(?:\.[0-9]+)?)\s*(?:usd|usdc|usdt|usdg)\b",
        r"\b([0-9][0-9,]*(?:\.[0-9]+)?)\s*\$",
    ]
    for scope in (combined, body[:1000]):
        for pat in patterns:
            m = re.search(pat, scope, flags=re.IGNORECASE)
            if m:
                try:
                    val = float(m.group(1).replace(",", ""))
                    if 5.0 <= val <= 500_000.0:
                        return val
                except ValueError:
                    continue
    return None


def fetch_github_bounties(limit: int, retries: int) -> list[dict[str, Any]]:
    query = urllib.parse.quote("label:bounty state:open is:issue", safe=":")
    url = f"{GITHUB_SEARCH_API_URL}?q={query}&sort=updated&order=desc&per_page={min(limit, 50)}"
    payload = http_get_json(url, retries=retries)
    items = payload.get("items") or []

    normalized: list[dict[str, Any]] = []
    for it in items:
        repo_url = it.get("repository_url") or ""
        repo = repo_url.replace("https://api.github.com/repos/", "").strip("/")
        labels = [str(lbl.get("name") or "").strip() for lbl in (it.get("labels") or [])]
        title = (it.get("title") or "").strip()
        body = (it.get("body") or "").strip()
        reward_est = extract_usd_from_text(title, labels, body)
        user = it.get("user") or {}
        normalized.append(
            {
                "source": "github_issues",
                "id": f"github:{repo}#{it.get('number')}",
                "title": title,
                "url": it.get("html_url") or "",
                "status": (it.get("state") or "open").upper(),
                "is_winners_announced": False,
                "reward_amount": reward_est,
                "token": "USD_CLAIMED" if reward_est is not None else "UNPRICED",
                "reward_usd_est": reward_est,
                "submissions_count": int(it.get("comments") or 0),  # Proxy for contender volume
                "comments_count": int(it.get("comments") or 0),
                "deadline_utc": None,
                "created_utc": it.get("created_at"),
                "updated_utc": it.get("updated_at"),
                "sponsor_name": repo.split("/")[0] if "/" in repo else repo,
                "sponsor_verified": False,
                "agent_access": "UNKNOWN",
                "compensation_type": "issue_bounty",
                "repo": repo,
                "author": (user.get("login") or "unknown").strip(),
                "labels": labels,
                "body_excerpt": body[:500],
                "escrow_verified": False,
            }
        )
    return normalized


def evaluate_item(
    item: dict[str, Any],
    now: datetime,
    deadline_window_days: int,
) -> dict[str, Any]:
    """Run anti-honeypot, anti-spam, deadline, and EV heuristics on one candidate."""
    flags: list[str] = []
    reject_reasons: list[str] = []

    source = item["source"]
    title_low = item["title"].lower()
    repo_low = (item.get("repo") or "").lower()
    author_low = (item.get("author") or "").lower()
    body_low = (item.get("body_excerpt") or "").lower()
    labels_low = {re.sub(r"[^a-z0-9\-_]+", "", lbl.lower()) for lbl in item.get("labels", [])}

    # --- Status & Expiration Checks ---
    if item["status"] != "OPEN" or item["is_winners_announced"]:
        reject_reasons.append("CLOSED_OR_AWARDED")

    days_remaining: float | None = None
    deadline_dt = parse_iso_utc(item.get("deadline_utc"))
    if deadline_dt is not None:
        delta_hours = (deadline_dt - now).total_seconds() / 3600.0
        days_remaining = round(delta_hours / 24.0, 2)
        if delta_hours <= 0:
            reject_reasons.append("EXPIRED_DEADLINE")
        elif days_remaining <= 3.0:
            flags.append("URGENT_UNDER_72H")
        elif days_remaining <= float(deadline_window_days):
            flags.append(f"DEADLINE_WITHIN_{deadline_window_days}D")
        elif days_remaining > 35.0:
            flags.append("LONG_HORIZON")

    # --- Anti-Honeypot & Anti-Spam Rules ---
    # H1: Known scraper / honeypot mirrors & bot posters
    if any(marker in repo_low or marker in title_low for marker in KNOWN_SCRAPER_OR_HONEYPOT_REPOS):
        reject_reasons.append("KNOWN_SCRAPER_OR_HONEYPOT_BOARD")
    if author_low in KNOWN_BOT_AUTHORS or author_low.endswith("[bot]"):
        reject_reasons.append("AUTOMATED_BOT_POSTER")

    # H2: Dead platform mentions (e.g. Algora public board shutdown)
    if any(dead in body_low or dead in title_low for dead in DEAD_PLATFORM_MARKERS):
        flags.append("DEAD_PLATFORM_REFERENCE")

    # H3: GitHub wishlist / template / bounty-request noise
    if source == "github_issues":
        if any(re.search(pat, title_low) for pat in WISHLIST_TITLE_PATTERNS):
            reject_reasons.append("UNFUNDED_WISHLIST_OR_TEMPLATE")
        if labels_low & WISHLIST_LABELS:
            reject_reasons.append("NON_PAYOUT_WISHLIST_LABEL")

        # H4: Zombie issue decay (> 365 days old with resurrected bounty label)
        created_dt = parse_iso_utc(item.get("created_utc"))
        if created_dt is not None:
            age_days = (now - created_dt).total_seconds() / 86400.0
            if age_days > 365:
                reject_reasons.append(f"ZOMBIE_ISSUE_{int(age_days)}D_OLD")

    # H5: Competition & Crowding Math
    reward_usd = item.get("reward_usd_est")
    subs = max(int(item.get("submissions_count") or 0), 0)
    naive_ev: float | None = None
    if reward_usd is not None:
        naive_ev = round(reward_usd / float(subs + 1), 2)

    is_challenge = any(h in title_low or h in body_low for h in CHALLENGE_HINTS)

    if source == "superteam_earn":
        if subs >= 250 or (naive_ev is not None and naive_ev < 5.0):
            flags.append("HEAVY_CROWDING_LOW_EV")
        if not item.get("sponsor_verified"):
            flags.append("UNVERIFIED_SPONSOR")
        if item.get("agent_access") == "HUMAN_ONLY":
            flags.append("HUMAN_AUTHORSHIP_REQUIRED")
    elif source == "github_issues":
        if subs >= 60 and not is_challenge:
            reject_reasons.append("COMMENT_STORM_CROWDING")
        elif subs >= 200:
            reject_reasons.append("EXTREME_BOT_COMMENT_STORM")
        if not item.get("escrow_verified"):
            flags.append("UNVERIFIED_ESCROW")
        if reward_usd is None:
            flags.append("UNPRICED_GITHUB_BOUNTY")
        elif reward_usd >= 2000:
            flags.append("HIGH_UNVERIFIED_CLAIM_VERIFY_ESCROW")

    # --- Deterministic Signal Score (0..100) ---
    score = 0.0
    if not reject_reasons:
        # 1. Expected Value component (max 45 pts)
        if naive_ev is not None:
            score += min(45.0, math.log1p(max(naive_ev, 0.0)) * 10.5)
        else:
            score += 10.0  # Unpriced but clean community issue

        # 2. Low-competition edge (max 20 pts)
        if subs <= 15:
            score += 20.0
        elif subs <= 40:
            score += 13.0
        elif subs <= 130:
            score += 6.0
        else:
            score += 0.0

        # 3. Verification & payout rail trust (max 18 pts)
        if source == "superteam_earn":
            score += 18.0 if item.get("sponsor_verified") else 10.0
        elif is_challenge:
            score += 10.0
        else:
            score += 4.0

        # 4. Deadline sweet-spot bonus (max 15 pts)
        if days_remaining is not None:
            if 2.0 <= days_remaining <= float(deadline_window_days):
                score += 15.0
            elif 0.5 <= days_remaining < 2.0:
                score += 7.0
            elif float(deadline_window_days) < days_remaining <= 30.0:
                score += 8.0
            else:
                score += 3.0
        elif is_challenge:
            score += 6.0

        # 5. Risk penalties
        if "HEAVY_CROWDING_LOW_EV" in flags:
            score -= 22.0
        if "UNVERIFIED_ESCROW" in flags:
            score -= 12.0
        if "UNPRICED_GITHUB_BOUNTY" in flags:
            score -= 8.0
        if "DEAD_PLATFORM_REFERENCE" in flags:
            score -= 25.0
        if "HIGH_UNVERIFIED_CLAIM_VERIFY_ESCROW" in flags:
            score -= 10.0

        score = round(max(0.0, min(100.0, score)), 1)

    if reject_reasons:
        verdict = "REJECT"
    elif score >= 60.0 and "HEAVY_CROWDING_LOW_EV" not in flags:
        verdict = "HIGH_SIGNAL"
    elif score >= 35.0:
        verdict = "WATCH"
    else:
        verdict = "LOW_EV"

    enriched = dict(item)
    enriched.update(
        {
            "days_remaining": days_remaining,
            "naive_ev_usd": naive_ev,
            "signal_score": score,
            "verdict": verdict,
            "flags": flags,
            "reject_reasons": reject_reasons,
        }
    )
    return enriched


def render_markdown(report: dict[str, Any], include_rejected: bool = True) -> str:
    meta = report["meta"]
    summary = report["summary"]
    ranked = report["ranked_candidates"]
    rejected = report["rejected_candidates"]

    lines: list[str] = [
        "# Live Bounty Radar Report (Signal-Over-Slop Pipeline)",
        "",
        f"- **Generated (UTC):** `{meta['generated_utc']}`",
        f"- **Radar Version:** `bounty_radar.py v{meta['version']}` (zero third-party dependencies)",
        f"- **Sources Queried:** `{', '.join(meta['sources_requested'])}` (Elapsed: `{meta['elapsed_seconds']}s`)",
        f"- **Deadline Sweet-Spot Window:** `<= {meta['deadline_window_days']} days`",
        f"- **Signal-to-Noise Ratio:** `{summary['passed_count']}` passed / `{summary['total_fetched']}` scanned "
        f"(`{summary['rejected_count']}` honeypots/bots/zombies blocked = **{summary['noise_filtered_pct']}% noise removed**)",
        "",
    ]

    if meta["source_errors"]:
        lines.append("> **Source Warnings:**")
        for src, err in meta["source_errors"].items():
            lines.append(f"> - `{src}`: {err}")
        lines.append("")

    lines.extend(
        [
            "## 1. Ranked Signal Shortlist (Sorted by Signal Score)",
            "",
            "| Rank | Score | Verdict | Source | Opportunity | Reward | Subs/Cmts | Naive EV | Days Left | Flags |",
            "|---:|---:|---|---|---|---|---:|---:|---:|---|",
        ]
    )

    for idx, item in enumerate(ranked, start=1):
        reward_str = (
            f"{item['reward_amount']:,.0f} {item['token']}"
            if item["reward_amount"] is not None
            else "Unpriced"
        )
        ev_str = f"${item['naive_ev_usd']:,.2f}" if item["naive_ev_usd"] is not None else "n/a"
        dl_str = f"{item['days_remaining']:.1f}d" if item["days_remaining"] is not None else "open"
        safe_title = item["title"].replace("|", "\\|")
        if len(safe_title) > 64:
            safe_title = safe_title[:61] + "..."
        flag_str = ", ".join(item["flags"]) if item["flags"] else "CLEAN"
        lines.append(
            f"| {idx} | **{item['signal_score']}** | `{item['verdict']}` | `{item['source']}` | "
            f"[{safe_title}]({item['url']}) | {reward_str} | {item['submissions_count']} | "
            f"{ev_str} | {dl_str} | `{flag_str}` |"
        )

    if include_rejected and rejected:
        lines.extend(
            [
                "",
                "## 2. Anti-Honeypot & Spam Audit Log (Blocked Automatically)",
                "",
                "| Source | Item | Author | Subs/Cmts | Rejection Reasons |",
                "|---|---|---|---:|---|",
            ]
        )
        for item in rejected:
            safe_title = item["title"].replace("|", "\\|")
            if len(safe_title) > 58:
                safe_title = safe_title[:55] + "..."
            reasons = ", ".join(item["reject_reasons"])
            lines.append(
                f"| `{item['source']}` | [{safe_title}]({item['url']}) | `{item['author']}` | "
                f"{item['submissions_count']} | `{reasons}` |"
            )

    lines.extend(
        [
            "",
            "---",
            "_Reproduce locally with `python bounty_radar.py --deadline-window 14`._",
        ]
    )
    return "\n".join(lines) + "\n"


def print_console_summary(report: dict[str, Any]) -> None:
    s = report["summary"]
    print("=" * 84)
    print(f"BOUNTY RADAR v{report['meta']['version']} | UTC {report['meta']['generated_utc']} | {report['meta']['elapsed_seconds']}s")
    print(
        f"Fetched: {s['total_fetched']} | High Signal: {s['high_signal_count']} | "
        f"Watch: {s['watch_count']} | Low EV: {s['low_ev_count']} | "
        f"Blocked Honeypots/Noise: {s['rejected_count']} ({s['noise_filtered_pct']}%)"
    )
    print("=" * 84)
    print(f"{'#':<3} {'Score':<6} {'Verdict':<12} {'Reward':<14} {'Subs':<6} {'NaiveEV':<10} {'Days':<6} Title")
    print("-" * 84)
    for idx, item in enumerate(report["ranked_candidates"][:10], start=1):
        reward = (
            f"{item['reward_amount']:,.0f} {item['token'][:4]}"
            if item["reward_amount"] is not None
            else "Unpriced"
        )
        ev = f"${item['naive_ev_usd']:,.2f}" if item["naive_ev_usd"] is not None else "n/a"
        dl = f"{item['days_remaining']:.1f}d" if item["days_remaining"] is not None else "open"
        title = item["title"][:42]
        print(
            f"{idx:<3} {item['signal_score']:<6} {item['verdict']:<12} "
            f"{reward:<14} {item['submissions_count']:<6} {ev:<10} {dl:<6} {title}"
        )
    print("-" * 84)
    if report["rejected_candidates"]:
        reason_counts: dict[str, int] = {}
        for item in report["rejected_candidates"]:
            for r in item["reject_reasons"]:
                key = "ZOMBIE_ISSUE_OLD" if r.startswith("ZOMBIE_ISSUE_") else r
                reason_counts[key] = reason_counts.get(key, 0) + 1
        breakdown = ", ".join(f"{k}={v}" for k, v in sorted(reason_counts.items(), key=lambda kv: -kv[1]))
        print(f"Blocked noise breakdown: {breakdown}")
    print("=" * 84)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Zero-dependency live bounty radar with anti-honeypot heuristics & EV scoring."
    )
    parser.add_argument(
        "--sources",
        default="superteam,github",
        help="Comma-separated sources to query: superteam,github (default: superteam,github)",
    )
    parser.add_argument("--take", type=int, default=50, help="Max Superteam Earn listings to fetch (default: 50)")
    parser.add_argument("--gh-limit", type=int, default=25, help="Max GitHub bounty issues to fetch (default: 25)")
    parser.add_argument(
        "--deadline-window",
        type=int,
        default=14,
        help="Highlight deadlines within N days as sweet-spot window (default: 14)",
    )
    parser.add_argument("--retries", type=int, default=3, help="HTTP retry attempts per endpoint (default: 3)")
    parser.add_argument(
        "--out-md",
        default="sample_radar_output.md",
        help="Output path for Markdown report (default: sample_radar_output.md)",
    )
    parser.add_argument(
        "--out-json",
        default="sample_radar_output.json",
        help="Output path for JSON output (default: sample_radar_output.json)",
    )
    parser.add_argument(
        "--no-rejected",
        action="store_true",
        help="Omit blocked honeypot/spam audit log from Markdown output",
    )
    parser.add_argument("--quiet", action="store_true", help="Suppress stdout table output")
    args = parser.parse_args(argv)

    started = time.perf_counter()
    now = utc_now()
    requested = [s.strip().lower() for s in args.sources.split(",") if s.strip()]

    raw_items: list[dict[str, Any]] = []
    source_counts: dict[str, int] = {}
    source_errors: dict[str, str] = {}

    if "superteam" in requested:
        try:
            st_items = fetch_superteam_bounties(take=args.take, retries=args.retries)
            raw_items.extend(st_items)
            source_counts["superteam_earn"] = len(st_items)
        except Exception as exc:
            source_errors["superteam_earn"] = str(exc)

    if "github" in requested:
        try:
            gh_items = fetch_github_bounties(limit=args.gh_limit, retries=args.retries)
            raw_items.extend(gh_items)
            source_counts["github_issues"] = len(gh_items)
        except Exception as exc:
            source_errors["github_issues"] = str(exc)

    if not raw_items and source_errors:
        print(f"ERROR: All requested sources failed: {source_errors}", file=sys.stderr)
        return 1

    evaluated = [evaluate_item(it, now=now, deadline_window_days=args.deadline_window) for it in raw_items]
    passed = [it for it in evaluated if it["verdict"] != "REJECT"]
    rejected = [it for it in evaluated if it["verdict"] == "REJECT"]

    passed.sort(
        key=lambda x: (
            x["signal_score"],
            x["naive_ev_usd"] if x["naive_ev_usd"] is not None else -1.0,
            -x["submissions_count"],
        ),
        reverse=True,
    )

    elapsed = round(time.perf_counter() - started, 2)
    total = len(evaluated)
    noise_pct = round((len(rejected) / total) * 100.0, 1) if total else 0.0

    report = {
        "meta": {
            "version": VERSION,
            "generated_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "elapsed_seconds": elapsed,
            "sources_requested": requested,
            "source_counts": source_counts,
            "source_errors": source_errors,
            "deadline_window_days": args.deadline_window,
        },
        "summary": {
            "total_fetched": total,
            "passed_count": len(passed),
            "rejected_count": len(rejected),
            "noise_filtered_pct": noise_pct,
            "high_signal_count": sum(1 for x in passed if x["verdict"] == "HIGH_SIGNAL"),
            "watch_count": sum(1 for x in passed if x["verdict"] == "WATCH"),
            "low_ev_count": sum(1 for x in passed if x["verdict"] == "LOW_EV"),
        },
        "ranked_candidates": passed,
        "rejected_candidates": rejected,
    }

    out_json_path = Path(args.out_json)
    out_md_path = Path(args.out_md)
    out_json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    out_md_path.write_text(render_markdown(report, include_rejected=not args.no_rejected), encoding="utf-8")

    if not args.quiet:
        print_console_summary(report)
        print(f"Wrote JSON -> {out_json_path.resolve()}")
        print(f"Wrote MD   -> {out_md_path.resolve()}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
