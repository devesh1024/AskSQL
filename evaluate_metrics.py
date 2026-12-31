"""Measure text-to-SQL accuracy on a fixed sample of Spider dev questions.

Run from the project root:
    python evaluate_metrics.py --n 200

Runs the evaluation twice (with and without schema linking), then writes:
    results/per_question_<time>.csv   one row per question
    results/summary_<time>.json       all metrics
Caches live in results/cache_*.json, so a crash or daily quota limit can be resumed.
"""
import argparse
import json
import random
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd

import core


def hardness(gold_sql: str) -> str:
    """Rough difficulty label from the gold SQL. A proxy, not Spider's official hardness."""
    s = " " + gold_sql.lower() + " "
    if s.count("select") > 1 or any(k in s for k in (" union ", " intersect ", " except ")):
        return "hard"  # nested queries or set operations
    if " join " in s and any(k in s for k in (" group by ", " having ")):
        return "hard"
    if any(k in s for k in (" join ", " group by ", " having ", " order by ")):
        return "medium"
    return "easy"


def by_hardness(rows: list[dict]) -> dict:
    out = {}
    for level in ("easy", "medium", "hard"):
        subset = [r for r in rows if r["hardness"] == level]
        out[level] = {
            "n": len(subset),
            "execution_accuracy": round(sum(r["match"] for r in subset) / len(subset), 3) if subset else None,
        }
    return out


def print_table(summaries: dict) -> None:
    print("\n| Setting | N | Execution accuracy | Exact match | Valid SQL rate | Schema recall |")
    print("|---|---|---|---|---|---|")
    for name, s in summaries.items():
        print(f"| {name} | {s['n']} | {s['execution_accuracy']:.1%} | {s['exact_match']:.1%} "
              f"| {s['valid_sql_rate']:.1%} | {s['schema_recall']:.1%} |")
    if {"with_linking", "no_linking"} <= summaries.keys():
        diff = summaries["with_linking"]["execution_accuracy"] - summaries["no_linking"]["execution_accuracy"]
        print(f"\nSchema linking changed execution accuracy by {diff:+.1%} points.")


def main(argv=None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--n", type=int, default=200, help="number of dev questions to sample")
    parser.add_argument("--seed", type=int, default=42, help="sampling seed (keep fixed for comparable runs)")
    parser.add_argument("--sleep", type=float, default=6.5, help="seconds between Gemini calls (rate limit)")
    args = parser.parse_args(argv)

    dev = core.load_dev()
    sample = random.Random(args.seed).sample(dev, args.n)
        # Preflight: stop with the real error instead of writing 0% results.
    try:
        reply = core.call_gemini("Reply with the single word OK.", retries=1)
    except Exception as e:
        raise SystemExit(f"Gemini call failed, no results written: {e}")
    if not reply.strip():
        raise SystemExit("Gemini returned an empty reply, no results written.")
    out_dir = Path("results")
    out_dir.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M")

    summaries, all_rows = {}, []
    for linking in (True, False):
        name = "with_linking" if linking else "no_linking"
        rows = core.evaluate(sample, use_linking=linking,
                             cache_file=str(out_dir / f"cache_{name}.json"), sleep_s=args.sleep)
        for r in rows:
            r["setting"] = name
            r["hardness"] = hardness(r["gold_sql"])
        all_rows += rows
        summary = core.summarize(rows)
        summary["by_hardness"] = by_hardness(rows)
        summary["error_categories"] = dict(Counter(r["category"] for r in rows))
        summaries[name] = summary

    pd.DataFrame(all_rows).to_csv(out_dir / f"per_question_{stamp}.csv", index=False)
    (out_dir / f"summary_{stamp}.json").write_text(json.dumps(summaries, indent=2), encoding="utf-8")
    print_table(summaries)
    print(f"\nSaved: results/per_question_{stamp}.csv and results/summary_{stamp}.json")
    return summaries


if __name__ == "__main__":
    main()