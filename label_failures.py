"""Add manual labels to the wrong-result review sheet.

Run from the project root, on the file made by review_failures.py:
    python label_failures.py results/failure_review.csv
Writes results/failure_review_labeled.csv
"""
import sys
from pathlib import Path

import pandas as pd

IN_PATH = Path(sys.argv[1] if len(sys.argv) > 1 else "results/failure_review.csv")
OUT_PATH = IN_PATH.with_name("failure_review_labeled.csv")

d = pd.read_csv(IN_PATH)
L = {}


def s(idx, label, note=""):
    L[idx] = (label, note)


s(0, "gold_label_error", "gold query returns 0 rows; pred returns a plausible airport")
s(1, "gold_label_error", "gold lists the same student twice; pred returns the student once")
s(2, "gold_label_error", "gold sorts horsepower as text; pred casts to number (correct)")
s(3, "gold_label_error", "gold query returns 0 rows")
s(4, "ambiguous_question", "pred sums tours per player; gold takes one ranking row")
s(5, "model_error", "returns singer Name, question asks for the song name")
s(6, "ambiguous_question", "'larger than any' read as min (gold) or max (pred)")
s(7, "model_error", "missing DISTINCT: 924 rows instead of 223 unique codes")
s(8, "gold_label_error", "gold groups by first name, not by player; pred groups per player")
s(9, "model_error", "used 'North Carolina'; DB stores 'NorthCarolina'")
s(10, "column_order_only", "same rows, columns in other order")
s(11, "gold_label_error", "gold joins with no ON clause (cross join); pred joins correctly")
s(12, "gold_label_error", "gold lowercases a literal the DB stores capitalized")
s(13, "column_order_only", "same rows, columns in other order")
s(14, "ambiguous_question", "'has the most likes': gold counts likes given, pred counts likes received")
s(15, "gold_label_error", "inner join drops documents with zero paragraphs")
s(16, "ambiguous_question", "'all possible combinations': observed pairs vs full cross product")
s(17, "gold_label_error", "gold sorts horsepower as text; pred casts to number (correct)")
s(18, "model_error", "compared a name to the ID column in flights; gold joins airlines")
s(19, "ambiguous_question", "question is odd; pred's extra clause doesn't match gold's intersect")
s(20, "column_order_only", "same rows, columns in other order")
s(21, "gold_label_error", "same as row 12")
s(22, "ambiguous_question", "gold exact 'Republic'; pred LIKE '%Republic%' also counts 'Federal Republic'")
s(23, "gold_label_error", "gold lowercases literals ('asia', 'chinese'); 0 rows")
s(24, "column_order_only", "same rows, columns in other order")
s(25, "ambiguous_question", "gold checks only one direction of friendship; pred checks both")
s(26, "gold_label_error", "gold groups by first name, not by player")
s(27, "ambiguous_question", "which table counts 'versions' differs")
s(28, "model_error", "JOIN duplicates dogs per treatment; gold uses IN")
s(29, "ambiguous_question", "'greater than any' read as min (gold) or max (pred)")
s(30, "model_error", "filtered on Model; the full car name is in Make")
s(31, "model_error", "grouped by id; intent is grouping by country")
s(32, "gold_label_error", "gold uses lowercase 'north america'; returns NULL")
s(33, "model_error", "minor: missing DISTINCT on name/description pairs")
s(34, "model_error", "title without '!'; DB stores it with '!'")
s(35, "column_order_only", "same rows, columns in other order")
s(36, "model_error", "missing DISTINCT; question asks for different names")
s(37, "model_error", "used 'France'; DB stores 'france'")
s(38, "gold_label_error", "gold returns one count per country; question asks how many countries")
s(39, "model_error", "used 'Jetblue Airways'; DB stores 'JetBlue Airways'")
s(40, "gold_label_error", "same as row 1")
s(41, "gold_label_error", "same as row 2")
s(42, "ambiguous_question", "same as row 4")
s(43, "model_error", "same as row 5")
s(44, "ambiguous_question", "same as row 6")
s(45, "gold_label_error", "gold sorts horsepower as text; pred casts to number (correct)")
s(46, "model_error", "missing DISTINCT: 61 rows instead of 21 unique models")
s(47, "gold_label_error", "same as row 8")
s(48, "model_error", "same as row 9")
s(49, "column_order_only", "same as row 10")
s(50, "gold_label_error", "same as row 11")
s(51, "gold_label_error", "same as row 12")
s(52, "column_order_only", "same as row 13")
s(53, "ambiguous_question", "same as row 14")
s(54, "gold_label_error", "same as row 15")
s(55, "ambiguous_question", "same as row 16")
s(56, "gold_label_error", "same as row 17")
s(57, "model_error", "same as row 18")
s(58, "column_order_only", "same rows, columns in other order")
s(59, "ambiguous_question", "same as row 19")
s(60, "gold_label_error", "gold compares horsepower as text; pred casts to number (correct)")
s(61, "column_order_only", "same as row 20")
s(62, "gold_label_error", "same as row 12")
s(63, "ambiguous_question", "same as row 22")
s(64, "gold_label_error", "same as row 23")
s(65, "column_order_only", "same as row 24")
s(66, "gold_label_error", "same as row 26")
s(67, "model_error", "same as row 28")
s(68, "ambiguous_question", "same as row 29")
s(69, "model_error", "same as row 31")
s(70, "gold_label_error", "same as row 32")
s(71, "model_error", "same as row 33")
s(72, "model_error", "same as row 34")
s(73, "column_order_only", "same as row 35")
s(74, "model_error", "same as row 36")
s(75, "model_error", "returns country names, question asks how many")
s(76, "model_error", "same as row 39")

assert len(d) == 77 and len(L) == 77, f"expected 77 rows, found {len(d)}"
d["manual_label"] = [L[i][0] for i in d.index]
d["note"] = [L[i][1] for i in d.index]
d.to_csv(OUT_PATH, index=False)
print(d.manual_label.value_counts().to_dict())
print(f"Saved {OUT_PATH}")