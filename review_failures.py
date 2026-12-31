"""Sort wrong-result cases into likely causes, for manual review.

Run from the project root:
    python review_failures.py results/per_question_<time>.csv

Writes results/failure_review.csv with one row per wrong result, a heuristic tag,
and an empty manual_label column for you to fill in:
    model_error, gold_label_error, ambiguous_question

The tags are rules of thumb, not verdicts. Check every row by hand.
"""
import argparse
import re
from pathlib import Path

import pandas as pd


def select_column_count(sql: str):
    m = re.search(r"select\s+(.*?)\s+from\s", str(sql), re.IGNORECASE | re.DOTALL)
    if not m:
        return None
    depth, count = 0, 1
    for ch in m.group(1):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "," and depth == 0:
            count += 1
    return count


def tag_row(gold: str, pred: str) -> str:
    g, p = str(gold).lower(), str(pred).lower()
    tags = []
    # Gold sorts a column as text (no CAST), while the prediction casts it to a number.
    if "cast(" in p and "cast(" not in g and "order by" in g:
        tags.append("gold_text_sort_vs_numeric_cast")
    # Prediction uses EXCEPT/INTERSECT on values where gold uses NOT IN (compares names, not IDs).
    if ("except" in p or "intersect" in p) and "not in" in g:
        tags.append("set_operator_vs_not_in")
    if select_column_count(gold) != select_column_count(pred):
        tags.append("different_column_count")
    return "; ".join(tags) if tags else "needs_review"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", help="per_question CSV from evaluate_metrics.py")
    args = parser.parse_args()

    df = pd.read_csv(args.csv)
    wrong = df[(df["match"] == False) & (df["category"] == "wrong_result")].copy()  # noqa: E712
    wrong["heuristic_tag"] = [tag_row(g, p) for g, p in zip(wrong["gold_sql"], wrong["pred_sql"])]
    wrong["manual_label"] = ""

    out = Path("results") / "failure_review.csv"
    out.parent.mkdir(exist_ok=True)
    cols = ["setting", "db_id", "hardness", "question", "gold_sql", "pred_sql",
            "heuristic_tag", "manual_label"]
    wrong[cols].to_csv(out, index=False)

    print(f"Wrong results: {len(wrong)}")
    print("\nHeuristic tags (a row can have more than one):")
    for tag, n in wrong["heuristic_tag"].value_counts().items():
        print(f"  {tag}: {n}")
    print(f"\nReview sheet saved to {out}. Fill in manual_label for each row.")


if __name__ == "__main__":
    main()