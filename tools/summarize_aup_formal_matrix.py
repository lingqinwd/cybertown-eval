"""Summarize a dated AUP matrix without changing the raw CSV.

The remote runner emits one row per NPC turn.  Repeats 1--2 are treated as
warm-up and repeats 3--12 as formal samples.  The script writes a verbatim
row copy in a dated JSON file plus auditable summary statistics.  Metrics that
the non-streaming endpoint cannot observe (first-token latency and token
throughput) remain ``null`` rather than being inferred.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from pathlib import Path
from typing import Any


def num(value: Any) -> float | None:
    try:
        if value in (None, "", "None"):
            return None
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * q
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def stats(values: list[float]) -> dict[str, float | int | None]:
    return {
        "n": len(values),
        "mean": round(statistics.mean(values), 3) if values else None,
        "median": round(statistics.median(values), 3) if values else None,
        "p95": round(percentile(values, 0.95), 3) if values else None,
    }


def summary_for(rows: list[dict[str, Any]], mode: str) -> dict[str, Any]:
    selected = [r for r in rows if r.get("memory_mode") == mode and r.get("phase") == "formal"]
    ok = [r for r in selected if int(r.get("request_ok") or 0) == 1]
    client = [x for r in ok if (x := num(r.get("client_latency_ms"))) is not None]
    server = [x for r in ok if (x := num(r.get("server_latency_ms"))) is not None]
    recalls = [int(r.get("memory_recall_count") or 0) for r in ok]
    turn2 = [r for r in selected if str(r.get("turn")) == "2" and r.get("fact_recall_hit") not in ("", None)]
    turn2_hits = [int(r["fact_recall_hit"]) for r in turn2]
    prompt = [x for r in ok if (x := num(r.get("prompt_chars"))) is not None]
    reply = [x for r in ok if (x := num(r.get("reply_chars"))) is not None]
    return {
        "memory_mode": mode,
        "formal_repeats": sorted({int(r["repeat"]) for r in selected}),
        "formal_turn_rows": len(selected),
        "successful_turn_rows": len(ok),
        "error_count": len(selected) - len(ok),
        "error_rate": round((len(selected) - len(ok)) / len(selected), 4) if selected else None,
        "total_latency_ms": stats(client),
        "server_latency_ms": stats(server),
        "memory_recall_count_sum": sum(recalls),
        "memory_recall_nonzero_rate": round(sum(x > 0 for x in recalls) / len(recalls), 4) if recalls else None,
        "turn2_fact_recall": {
            "hits": sum(turn2_hits),
            "n": len(turn2_hits),
            "rate": round(sum(turn2_hits) / len(turn2_hits), 4) if turn2_hits else None,
        },
        "prompt_chars": stats(prompt),
        "reply_chars": stats(reply),
        "first_token_latency_ms": None,
        "throughput_tokens_per_s": None,
        "unavailable_reason": "The non-streaming /chat runner records total latency but no first-token timestamp or token count.",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, type=Path)
    parser.add_argument("--raw-json", required=True, type=Path)
    parser.add_argument("--summary-json", required=True, type=Path)
    args = parser.parse_args()

    with args.csv.open("r", encoding="utf-8-sig", newline="") as handle:
        source_rows = list(csv.DictReader(handle))
    rows: list[dict[str, Any]] = []
    for row in source_rows:
        repeat = int(row.get("repeat") or 0)
        row = dict(row)
        row["repeat"] = repeat
        row["phase"] = "warmup" if repeat in (1, 2) else "formal"
        rows.append(row)

    modes = sorted({str(r.get("memory_mode")) for r in rows if r.get("memory_mode")})
    raw = {
        "schema": "cybertown-aup-formal-matrix/v1",
        "source_csv": str(args.csv),
        "warmup_repeats": [1, 2],
        "formal_repeat_count_requested": 10,
        "formal_repeats_observed": sorted({int(r["repeat"]) for r in rows if r["phase"] == "formal"}),
        "rows": rows,
    }
    summary = {
        "schema": "cybertown-aup-formal-summary/v1",
        "source_csv": str(args.csv),
        "warmup_repeats": [1, 2],
        "formal_repeat_count_requested": 10,
        "formal_repeats_observed": sorted({int(r["repeat"]) for r in rows if r["phase"] == "formal"}),
        "total_rows": len(rows),
        "modes": {mode: summary_for(rows, mode) for mode in modes},
    }
    for path, payload in ((args.raw_json, raw), (args.summary_json, summary)):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"rows": len(rows), "modes": modes, "formal_repeats": summary["formal_repeats_observed"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
