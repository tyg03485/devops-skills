#!/usr/bin/env python3
"""Break down LLM spend from a CSV export and estimate routing savings.

Works on any per-request (or per-aggregate) export: an LLM gateway's spend
log, an observability tool's export, or a provider billing CSV. You tell it
which columns mean what; nothing is assumed about the source.

Examples:
  # Pareto by model, then by team, with daily trend and failed-request cost
  python3 cost_breakdown.py spend.csv --cost spend --group model --group team \
      --time start_time --status status --in prompt_tokens --out completion_tokens

  # Cost not in the export: compute it from tokens and a price file
  python3 cost_breakdown.py usage.csv --group model --in input_tokens \
      --out output_tokens --prices prices.csv

  # What if traffic of model A moved to model B? (needs --prices and tokens)
  python3 cost_breakdown.py usage.csv --group model --in input_tokens \
      --out output_tokens --prices prices.csv --whatif big-model=small-model

  # Repeated prompts (cache candidates), using a hash column, never prompt text
  python3 cost_breakdown.py spend.csv --cost spend --hash prompt_hash

prices.csv columns: model,input_per_mtok,output_per_mtok[,cached_input_per_mtok]
(USD per million tokens; take them from the provider's current pricing page and
write the date you read it in a comment line starting with '#').

Standard library only. Prompt and completion text are never read or printed.
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from datetime import datetime, timezone


def num(v: str | None) -> float:
    if v is None:
        return 0.0
    v = v.strip().replace(",", "").replace("$", "")
    if not v:
        return 0.0
    try:
        return float(v)
    except ValueError:
        return 0.0


def day(v: str) -> str:
    v = (v or "").strip()
    if not v:
        return "?"
    if v.replace(".", "", 1).isdigit():  # unix seconds or ms
        t = float(v)
        t = t / 1000 if t > 1e11 else t
        return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d")
    return v[:10]


def load_prices(path: str) -> dict[str, tuple[float, float, float | None]]:
    out = {}
    with open(path, newline="", encoding="utf-8") as fh:
        rows = (line for line in fh if not line.lstrip().startswith("#"))
        for r in csv.DictReader(rows):
            cached = r.get("cached_input_per_mtok")
            out[r["model"].strip()] = (num(r["input_per_mtok"]), num(r["output_per_mtok"]),
                                       num(cached) if cached not in (None, "") else None)
    return out


def price_of(prices, model, tin, tout, tcached=0.0) -> float | None:
    p = prices.get(model)
    if p is None:
        return None
    pin, pout, pcached = p
    uncached = max(tin - tcached, 0.0)
    cached_cost = tcached * (pcached if pcached is not None else pin)
    return (uncached * pin + cached_cost + tout * pout) / 1e6


def fmt_money(x: float) -> str:
    return f"${x:,.2f}" if abs(x) >= 1 or x == 0 else f"${x:,.4f}"


def pareto(rows, key_cols, total_cost, top):
    agg = defaultdict(lambda: {"cost": 0.0, "n": 0, "tin": 0.0, "tout": 0.0})
    for r in rows:
        k = " / ".join(r["_g"][c] for c in key_cols)
        a = agg[k]
        a["cost"] += r["_cost"]
        a["n"] += r["_n"]
        a["tin"] += r["_in"]
        a["tout"] += r["_out"]
    items = sorted(agg.items(), key=lambda kv: -kv[1]["cost"])
    lines = [f"### Cost by {' / '.join(key_cols)}", "",
             "| # | Group | Cost | Share | Cum. | Requests | Cost/req | In tok/req | Out tok/req |",
             "|---|---|---|---|---|---|---|---|---|"]
    cum = 0.0
    for i, (k, a) in enumerate(items[:top], 1):
        share = a["cost"] / total_cost if total_cost else 0
        cum += share
        n = max(a["n"], 1)
        lines.append(f"| {i} | {k} | {fmt_money(a['cost'])} | {share:.1%} | {cum:.1%} | {a['n']:,} | "
                     f"{fmt_money(a['cost'] / n)} | {a['tin'] / n:,.0f} | {a['tout'] / n:,.0f} |")
    if len(items) > top:
        rest = sum(a["cost"] for _, a in items[top:])
        lines.append(f"| | {len(items) - top} more | {fmt_money(rest)} | "
                     f"{(rest / total_cost if total_cost else 0):.1%} | | | | | |")
    return "\n".join(lines), agg


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--cost", help="column with cost per row (USD)")
    ap.add_argument("--group", action="append", default=[], help="column to group by (repeatable; each gets its own table)")
    ap.add_argument("--time", help="timestamp column, for a daily trend")
    ap.add_argument("--status", help="status column; rows not in --ok-status count as failed")
    ap.add_argument("--ok-status", default="success,200,ok,completed", help="comma list of success values")
    ap.add_argument("--in", dest="tin", help="input/prompt token column")
    ap.add_argument("--out", dest="tout", help="output/completion token column")
    ap.add_argument("--cached", help="cached input token column")
    ap.add_argument("--count", help="column with request count per row (for aggregated exports)")
    ap.add_argument("--model", help="model column (defaults to the first --group)")
    ap.add_argument("--hash", help="column with a hash of the prompt or prefix, for repeat detection")
    ap.add_argument("--prices", help="price file, see above")
    ap.add_argument("--whatif", action="append", default=[], help="FROM=TO model swap estimate (repeatable)")
    ap.add_argument("--top", type=int, default=10)
    a = ap.parse_args(argv)

    if not a.cost and not a.prices:
        print("need --cost, or --prices with --in/--out to compute cost", file=sys.stderr)
        return 2
    prices = load_prices(a.prices) if a.prices else {}
    model_col = a.model or (a.group[0] if a.group else None)
    ok = {s.strip().lower() for s in a.ok_status.split(",")}

    rows = []
    unpriced = defaultdict(int)
    with open(a.csv, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in [a.cost, a.time, a.status, a.tin, a.tout, a.cached, a.count, a.hash, model_col, *a.group]
                   if c and c not in (reader.fieldnames or [])]
        if missing:
            print(f"columns not in CSV: {', '.join(missing)}; have: {', '.join(reader.fieldnames or [])}", file=sys.stderr)
            return 2
        for r in reader:
            tin, tout = num(r.get(a.tin)) if a.tin else 0.0, num(r.get(a.tout)) if a.tout else 0.0
            tc = num(r.get(a.cached)) if a.cached else 0.0
            model = (r.get(model_col) or "?").strip() if model_col else "?"
            if a.cost:
                cost = num(r.get(a.cost))
            else:
                c = price_of(prices, model, tin, tout, tc)
                if c is None:
                    unpriced[model] += 1
                    c = 0.0
                cost = c
            rows.append({
                "_cost": cost, "_in": tin, "_out": tout, "_cached": tc, "_model": model,
                "_n": int(num(r.get(a.count))) if a.count else 1,
                "_day": day(r.get(a.time, "")) if a.time else None,
                "_failed": (a.status is not None and (r.get(a.status) or "").strip().lower() not in ok),
                "_hash": (r.get(a.hash) or "").strip() if a.hash else None,
                "_g": {c: (r.get(c) or "?").strip() or "?" for c in a.group},
            })

    total = sum(r["_cost"] for r in rows)
    nreq = sum(r["_n"] for r in rows)
    out = ["## LLM spend breakdown", "",
           f"Rows: {len(rows):,}  Requests: {nreq:,}  Total cost: {fmt_money(total)}"
           + (f"  (cost computed from {a.prices})" if not a.cost else "")]
    if a.tin or a.tout:
        tin = sum(r["_in"] for r in rows)
        tout = sum(r["_out"] for r in rows)
        out.append(f"Tokens: input {tin:,.0f}, output {tout:,.0f}"
                   + (f", cached input {sum(r['_cached'] for r in rows):,.0f}" if a.cached else ""))
    if unpriced:
        out.append("No price for: " + ", ".join(f"{m} ({n} rows)" for m, n in sorted(unpriced.items())) +
                   " -> counted as $0; add them to the price file.")
    out.append("")

    for g in a.group:
        table, _ = pareto(rows, [g], total, a.top)
        out += [table, ""]

    if a.time:
        byday = defaultdict(float)
        for r in rows:
            byday[r["_day"]] += r["_cost"]
        days = sorted(byday)
        out += ["### Daily cost", "", "| Day | Cost |", "|---|---|"]
        out += [f"| {d} | {fmt_money(byday[d])} |" for d in days]
        if len(days) >= 2:
            vals = [byday[d] for d in days]
            base = sorted(vals)[len(vals) // 2]
            spikes = [d for d in days if base and byday[d] > 2 * base]
            if spikes:
                out.append(f"\nDays above 2x the median ({fmt_money(base)}): {', '.join(spikes)}")
        out.append("")

    if a.status:
        fcost = sum(r["_cost"] for r in rows if r["_failed"])
        fn = sum(r["_n"] for r in rows if r["_failed"])
        out += ["### Failed requests", "",
                f"{fn:,} failed requests ({fn / max(nreq, 1):.1%}) carrying {fmt_money(fcost)} "
                f"({(fcost / total if total else 0):.1%} of cost). Retries of these are billed as new requests.", ""]

    if a.hash:
        groups = defaultdict(lambda: [0, 0.0])
        for r in rows:
            if r["_hash"]:
                groups[r["_hash"]][0] += r["_n"]
                groups[r["_hash"]][1] += r["_cost"]
        repeated = {h: v for h, v in groups.items() if v[0] > 1}
        rep_cost = sum(c - c / n for n, c in repeated.values())  # cost beyond the first of each
        out += ["### Repeated prompts", "",
                f"{len(repeated):,} hashes repeat; cost of repeats beyond the first: {fmt_money(rep_cost)} "
                f"({(rep_cost / total if total else 0):.1%}). Upper bound for response caching; prompt "
                f"(prefix) caching saves less but applies more often.", ""]

    if a.whatif:
        if not prices or not (a.tin or a.tout):
            out.append("--whatif needs --prices and token columns")
        else:
            out += ["### What-if model swaps (price only; quality not evaluated)", "",
                    "| From | To | From cost now | Same tokens at To price | Saving |", "|---|---|---|---|---|"]
            for w in a.whatif:
                src, _, dst = w.partition("=")
                sel = [r for r in rows if r["_model"] == src]
                now = sum(r["_cost"] for r in sel)
                alt = 0.0
                ok_price = dst in prices
                for r in sel:
                    c = price_of(prices, dst, r["_in"], r["_out"], r["_cached"])
                    alt += c or 0.0
                saving = now - alt if ok_price else float("nan")
                out.append(f"| {src} | {dst} | {fmt_money(now)} | "
                           f"{fmt_money(alt) if ok_price else 'no price'} | "
                           f"{fmt_money(saving) if ok_price else '-'} |")
            out.append("\nAssumes the same token counts on the target model; tokenizers and output "
                       "lengths differ, so confirm on a sample before deciding.")

    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
