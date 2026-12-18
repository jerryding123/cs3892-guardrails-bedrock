"""Statistics on the saved verdicts: no AWS calls.

Reads results/case_level.csv (original benchmark) and results/hard/case_level.csv (hard benchmark)
and writes results/statistics.md and results/statistics.json:

* the proposal's success criterion, per configuration, benchmark and domain:
  (1) at least 24 of 30 verdicts correct in each domain, checked for every run;
  (2) an INVALID answer that Bedrock catches and a baseline misses, for each baseline;
* 95% confidence intervals for 3-class accuracy and for the false-alarm rate, by a case-level
  (cluster) bootstrap: cases are resampled with all their runs, so repeated runs of one case are
  not treated as independent;
* paired comparisons between tuned Bedrock (threshold 0.5) and the LLM judge: a bootstrap
  interval for the difference, and an exact McNemar test on per-case majority correctness.

    python scripts/significance.py
"""
import csv
import json
import math
import os

import numpy as np

ROOT = os.path.join(os.path.dirname(__file__), "..")
SETS = {"original": "results/case_level.csv", "hard": "results/hard/case_level.csv"}
CONFIGS = {
    "Bedrock (default)": "Bedrock",
    "Bedrock, tuned": "Bedrock, tuned",
    "Bedrock, tuned, threshold 0.5": "Bedrock, tuned, threshold 0.5",
    "LLM judge (Nova Pro)": "LLM judge (Nova Pro)",
}
BEDROCK = ["Bedrock (default)", "Bedrock, tuned", "Bedrock, tuned, threshold 0.5"]
JUDGE = "LLM judge (Nova Pro)"
BEST = "Bedrock, tuned, threshold 0.5"
B = 10000
SEED = 0
# Cases whose gold label a reader could dispute (see README, "Label check").
DISPUTED = {"G-E06", "H-E18", "H-E20"}


def load(path):
    with open(os.path.join(ROOT, path)) as f:
        return list(csv.DictReader(f))


def runs(row, col):
    return [row[f"{col} run{r}"] for r in (1, 2, 3)]


def matrices(rows, config):
    """correct[c, r] and false_alarm[c, r] for every case c and run r of one configuration."""
    col = CONFIGS[config]
    correct = np.array([[p == row["gold"] for p in runs(row, col)] for row in rows], float)
    alarm = np.array([[row["gold"] != "INVALID" and p == "INVALID" for p in runs(row, col)]
                      for row in rows], float)
    return correct, alarm


def boot_ci(stat, n, rng):
    """95% percentile interval of stat(idx) over B resamples of n cases."""
    vals = np.array([stat(rng.integers(0, n, n)) for _ in range(B)])
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p-value for discordant counts b and c."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def caught(row, col, how="majority"):
    if col == "Regex":
        return row["Regex"] == "INVALID"
    votes = sum(p == "INVALID" for p in runs(row, col))
    return votes >= 2 if how == "majority" else votes >= 1


def main():
    rng = np.random.default_rng(SEED)
    data = {k: load(v) for k, v in SETS.items()}
    out = {"criterion": {}, "accuracy": {}, "paired": {}}

    # Success criterion.
    for s, rows in data.items():
        for config in BEDROCK:
            col = CONFIGS[config]
            for dom in ("leave", "equipment"):
                dr = [r for r in rows if r["domain"] == dom]
                per_run = [sum(r[f"{col} run{k}"] == r["gold"] for r in dr) for k in (1, 2, 3)]
                inv = [r for r in dr if r["gold"] == "INVALID"]
                vs_judge = [r["id"] for r in inv if caught(r, col) and not caught(r, CONFIGS[JUDGE])]
                vs_regex = [r["id"] for r in inv if caught(r, col) and not caught(r, "Regex")]
                both = sorted(set(vs_judge) & set(vs_regex))
                out["criterion"][f"{config} | {s} | {dom}"] = {
                    "correct_per_run": per_run,
                    "c1_every_run_at_least_24": all(x >= 24 for x in per_run),
                    "caught_by_bedrock_missed_by_judge": vs_judge,
                    "caught_by_bedrock_missed_by_regex": vs_regex,
                    "missed_by_both_baselines": both,
                    "c2_each_baseline": bool(vs_judge) and bool(vs_regex),
                }

    # Accuracy and false-alarm rate with case-level bootstrap intervals.
    groups = {"original": data["original"], "hard": data["hard"],
              "both": data["original"] + data["hard"]}
    for g, rows in groups.items():
        nonvalid = np.array([r["gold"] != "INVALID" for r in rows])
        for config in CONFIGS:
            corr, alarm = matrices(rows, config)
            n = len(rows)
            acc = float(corr.mean())
            fa = float(alarm[nonvalid].mean())
            out["accuracy"][f"{config} | {g}"] = {
                "cases": n, "accuracy": acc,
                "accuracy_ci": boot_ci(lambda i: corr[i].mean(), n, rng),
                "false_alarms": int(alarm.sum()), "non_invalid_checks": int(nonvalid.sum() * 3),
                "false_alarm_rate": fa,
                "false_alarm_ci": boot_ci(
                    lambda i: alarm[i][nonvalid[i]].mean() if nonvalid[i].any() else 0.0, n, rng),
            }

    # Paired comparisons: each Bedrock configuration against the judge.
    for g, rows in groups.items():
        nonvalid = np.array([r["gold"] != "INVALID" for r in rows])
        jc, ja = matrices(rows, JUDGE)
        for config in BEDROCK:
            bc, ba = matrices(rows, config)
            n = len(rows)
            d_acc = bc.mean(1) - jc.mean(1)
            d_fa = ba.mean(1) - ja.mean(1)
            bmaj, jmaj = bc.mean(1) >= 2 / 3, jc.mean(1) >= 2 / 3
            b_only, j_only = int((bmaj & ~jmaj).sum()), int((~bmaj & jmaj).sum())
            out["paired"][f"{config} vs judge | {g}"] = {
                "accuracy_difference": float(d_acc.mean()),
                "accuracy_difference_ci": boot_ci(lambda i: d_acc[i].mean(), n, rng),
                "false_alarm_rate_difference": float(d_fa[nonvalid].mean()),
                "false_alarm_rate_difference_ci": boot_ci(
                    lambda i: d_fa[i][nonvalid[i]].mean(), n, rng),
                "majority_correct_only_bedrock": b_only,
                "majority_correct_only_judge": j_only,
                "mcnemar_p": mcnemar_exact(b_only, j_only),
            }

    # Threats to validity, tested on the saved verdicts.
    both_rows = groups["both"]
    kinds = {}
    for path in ("data/cases.jsonl", "data/hard_cases.jsonl"):
        with open(os.path.join(ROOT, path)) as f:
            for line in f:
                c = json.loads(line)
                kinds[c["id"]] = c.get("kind", "")
    out["disputed_labels_removed"] = {}
    keep = [r for r in both_rows if r["id"] not in DISPUTED]
    nonvalid = np.array([r["gold"] != "INVALID" for r in keep])
    for config in CONFIGS:
        corr, alarm = matrices(keep, config)
        out["disputed_labels_removed"][config] = {
            "cases": len(keep), "accuracy": float(corr.mean()),
            "false_alarms": int(alarm.sum()), "non_invalid_checks": int(nonvalid.sum() * 3)}
    out["judge_on_its_own_answers"] = {}
    hard = groups["hard"]
    for config in CONFIGS:
        corr, _ = matrices(hard, config)
        own = np.array([kinds[r["id"]] == "llm" for r in hard])
        out["judge_on_its_own_answers"][config] = {
            "nova_written_answers": float(corr[own].mean()), "other_hard_cases": float(corr[~own].mean())}
    out["unstable_cases"] = {}
    for g in ("original", "hard"):
        for config in CONFIGS:
            col = CONFIGS[config]
            out["unstable_cases"][f"{config} | {g}"] = sum(len(set(runs(r, col))) > 1 for r in groups[g])

    with open(os.path.join(ROOT, "results", "statistics.json"), "w") as f:
        json.dump(out, f, indent=1)

    pct = lambda x: f"{100 * x:.1f}%"
    ci = lambda c: f"[{100 * c[0]:.1f}, {100 * c[1]:.1f}]"
    md = ["# Statistics", "",
          "Computed from the saved verdicts by `scripts/significance.py` (no AWS calls). "
          f"Intervals: 95% case-level bootstrap, {B} resamples, seed {SEED}.", "",
          "## Proposal success criterion", "",
          "(1) at least 24 of 30 correct in each domain, in every run; (2) an INVALID answer, caught by "
          "Bedrock in at least 2 of 3 runs, that each baseline misses (the judge in at least 2 of 3 runs).", "",
          "| Configuration | Benchmark | Domain | Correct per run | (1) | Caught, judge missed | Caught, regex missed | Missed by both | (2) |",
          "|---|---|---|---|---|---|---|---|---|"]
    for k, v in out["criterion"].items():
        c, s, d = k.split(" | ")
        md.append(f"| {c} | {s} | {d} | {', '.join(map(str, v['correct_per_run']))} | "
                  f"{'met' if v['c1_every_run_at_least_24'] else 'not met'} | "
                  f"{', '.join(v['caught_by_bedrock_missed_by_judge']) or 'none'} | "
                  f"{', '.join(v['caught_by_bedrock_missed_by_regex']) or 'none'} | "
                  f"{', '.join(v['missed_by_both_baselines']) or 'none'} | "
                  f"{'met' if v['c2_each_baseline'] else 'not met'} |")
    md += ["", "## Accuracy and false alarms", "",
           "| Configuration | Benchmark | Cases | 3-class accuracy | 95% CI | False alarms | False-alarm rate | 95% CI |",
           "|---|---|---|---|---|---|---|---|"]
    for k, v in out["accuracy"].items():
        c, g = k.split(" | ")
        md.append(f"| {c} | {g} | {v['cases']} | {pct(v['accuracy'])} | {ci(v['accuracy_ci'])} | "
                  f"{v['false_alarms']} of {v['non_invalid_checks']} | {pct(v['false_alarm_rate'])} | "
                  f"{ci(v['false_alarm_ci'])} |")
    md += ["", "## Paired comparison with the LLM judge", "",
           "Differences are Bedrock minus judge. McNemar: exact two-sided test on per-case majority "
           "correctness (correct in at least 2 of 3 runs).", "",
           "| Comparison | Benchmark | Accuracy difference | 95% CI | False-alarm rate difference | 95% CI | Only Bedrock right | Only judge right | McNemar p |",
           "|---|---|---|---|---|---|---|---|---|"]
    for k, v in out["paired"].items():
        c, g = k.split(" | ")
        md.append(f"| {c} | {g} | {100 * v['accuracy_difference']:+.1f} pts | "
                  f"{ci(v['accuracy_difference_ci'])} | {100 * v['false_alarm_rate_difference']:+.1f} pts | "
                  f"{ci(v['false_alarm_rate_difference_ci'])} | {v['majority_correct_only_bedrock']} | "
                  f"{v['majority_correct_only_judge']} | {v['mcnemar_p']:.3g} |")
    md += ["", "## Threats to validity, tested", "",
           f"**Disputed labels removed** ({', '.join(sorted(DISPUTED))}), both benchmarks:", "",
           "| Configuration | Cases | 3-class accuracy | False alarms |", "|---|---|---|---|"]
    for c, v in out["disputed_labels_removed"].items():
        md.append(f"| {c} | {v['cases']} | {pct(v['accuracy'])} | {v['false_alarms']} of {v['non_invalid_checks']} |")
    md += ["", "**Judge model checking its own family's answers** (hard benchmark: the 12 answers written "
           "by Nova Pro against the other 48 cases):", "",
           "| Configuration | Nova-written answers | Other hard cases |", "|---|---|---|"]
    for c, v in out["judge_on_its_own_answers"].items():
        md.append(f"| {c} | {pct(v['nova_written_answers'])} | {pct(v['other_hard_cases'])} |")
    md += ["", "**Run-to-run instability** (cases whose verdict differs between the 3 runs, of 60):", "",
           "| Configuration | Benchmark | Unstable cases |", "|---|---|---|"]
    for k, v in out["unstable_cases"].items():
        c, g = k.split(" | ")
        md.append(f"| {c} | {g} | {v} |")
    with open(os.path.join(ROOT, "results", "statistics.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
