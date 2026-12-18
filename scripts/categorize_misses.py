"""Gives every Bedrock miss an error category, on both benchmarks (all runs,
leave and equipment policies; the deliberately incomplete policy is excluded).

A miss is a (case, run) whose Bedrock verdict differs from the gold label.
Categories, decided from Bedrock's own translation of the question and answer:
  no verdict: translation ambiguous   Bedrock found several readings and gave no verdict
  no verdict: nothing translated      Bedrock produced no premises or claims
  no verdict: too complex / impossible
  dropped fact       a fact the user stated has no premise (or was left untranslated)
  misread fact       a premise contradicts a fact the user stated (e.g. months 12 for "eleven and a half")
  invented fact      a premise asserts a fact the user did not state
  misread claim      the claim's polarity differs from the answer's stance
  other              none of the above
Outputs results/miss_categories.md and results/miss_categories.csv.
Run:  python scripts/categorize_misses.py
"""
import csv
import glob
import json
import os
import re

ROOT = os.path.join(os.path.dirname(__file__), "..")
SETS = {"original": (os.path.join(ROOT, "data", "cases.jsonl"), os.path.join(ROOT, "results")),
        "hard": (os.path.join(ROOT, "data", "hard_cases.jsonl"), os.path.join(ROOT, "results", "hard"))}


def read_premises(premises):
    """Facts asserted by Bedrock's premises: {fact: value or (op, number)}."""
    got = {}
    for p in premises:
        p = " ".join(p.split())
        m = re.search(r"\((=|>|>=|<|<=) monthsOfService (\d+)\)", p)
        if m:
            got["months"] = (m.group(1), int(m.group(2)))
        if "employmentStatusValue" in p:
            got["full_time"] = ("full_time" in p) if ("full_time" in p or "part_time" in p) else None
        if "personRole" in p:
            got["role"] = "student" if "student" in p else "staff" if "staff" in p else "visitor" if "visitor" in p else None
        if "personSafetyTraining" in p:
            got["training_current"] = "notCurrent" not in p
    return got


def holds(op_n, months):
    op, n = op_n
    return {"=": months == n, ">": months > n, ">=": months >= n, "<": months < n, "<=": months <= n}[op]


def category(case, row):
    types = row["finding_types"]
    if row["pred"] not in ("VALID", "INVALID", "NO_DECISION"):
        if "translationAmbiguous" in types:
            return "no verdict: translation ambiguous"
        if all(t == "noTranslations" for t in types) or not types:
            return "no verdict: nothing translated"
        return "no verdict: too complex / impossible"
    facts = case["facts"]
    got = read_premises(row["premises"])
    for k, v in facts.items():
        if v is None:
            continue
        if k not in got or got[k] is None:
            return "dropped fact"
        if k == "months":
            if not holds(got[k], v):
                return "misread fact"
        elif got[k] != v:
            return "misread fact"
    for k, v in got.items():
        if facts.get(k) is None and v is not None:
            return "invented fact"
    neg = all(c.strip().startswith("(not") for c in row["claims"]) if row["claims"] else None
    if neg is not None and (case["stance"] == "no") != neg:
        return "misread claim"
    return "other"


def main():
    out_rows, counts = [], {}
    for name, (cpath, rdir) in SETS.items():
        cases = {c["id"]: c for c in map(json.loads, open(cpath))}
        for pol in ("leave", "equipment"):
            for path in sorted(glob.glob(os.path.join(rdir, f"bedrock_{pol}_run*.jsonl"))):
                for row in map(json.loads, open(path)):
                    if row["pred"] == row["label"]:
                        continue
                    c = cases[row["id"]]
                    cat = category(c, row)
                    counts.setdefault(name, {}).setdefault(cat, 0)
                    counts[name][cat] += 1
                    out_rows.append(dict(set=name, id=row["id"], run=row["run"], kind=c.get("kind"), gold=row["label"],
                                         pred=row["pred"], category=cat, question=c["question"],
                                         premises=" ; ".join(" ".join(p.split()) for p in row["premises"]),
                                         claims=" ; ".join(" ".join(p.split()) for p in row["claims"]),
                                         untranslated=" ; ".join(map(str, row["untranslated"]))))
    with open(os.path.join(ROOT, "results", "miss_categories.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0]))
        w.writeheader()
        w.writerows(out_rows)
    cats = sorted({c for d in counts.values() for c in d}, key=lambda c: -sum(d.get(c, 0) for d in counts.values()))
    lines = ["# Every Bedrock miss, by error category", "",
             "Misses are (case, run) pairs whose verdict differs from the gold label, over 3 runs of the leave and "
             "equipment policies. Every row is in results/miss_categories.csv.", "",
             "| Category | Original benchmark | Hard benchmark |", "|---|---|---|"]
    for c in cats:
        lines.append(f"| {c} | {counts.get('original', {}).get(c, 0)} | {counts.get('hard', {}).get(c, 0)} |")
    lines.append(f"| total | {sum(counts.get('original', {}).values())} | {sum(counts.get('hard', {}).values())} |")
    lines += ["", "## Misses that are not translation-ambiguous", "", "| Set | Case | Run | Gold | Bedrock | Category | Premises | Claims | Untranslated |",
              "|---|---|---|---|---|---|---|---|---|"]
    for r in out_rows:
        if not r["category"].startswith("no verdict"):
            lines.append(f"| {r['set']} | {r['id']} | {r['run']} | {r['gold']} | {r['pred']} | {r['category']} | "
                         f"{r['premises']} | {r['claims']} | {r['untranslated']} |")
    open(os.path.join(ROOT, "results", "miss_categories.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
