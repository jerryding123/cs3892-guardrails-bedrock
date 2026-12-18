"""Figures for the final presentation, from the saved results.

  results/figures/final_by_type.png     hard benchmark accuracy by case type: default, tuned (0.5), LLM judge
  results/figures/final_rebuilds.png    every extracted policy vs the English policy on every input
  results/figures/final_misses.png      Bedrock misses by category, default vs tuned configurations
  results/figures/final_tradeoff.png    accuracy vs false alarms, every method, both benchmarks pooled

Run:  python scripts/final_figures.py
"""
import glob
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from categorize_misses import category  # noqa: E402

FIG = os.path.join(ROOT, "results", "figures")
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"], "font.size": 14})
C = {"Bedrock (default)": "#9aa5b1", "Bedrock (tuned, 0.5)": "#1f77b4", "LLM judge": "#ff7f0e"}
SETS = {"original": ("data/cases.jsonl", "results"), "hard": ("data/hard_cases.jsonl", "results/hard")}
CFG = {"Bedrock (default)": "", "Bedrock (tuned)": "_tuned", "Bedrock (tuned, 0.5)": "_tuned_t05"}


def rows(setk, suffix):
    _, rd = SETS[setk]
    return [json.loads(l) for d in ("leave", "equipment")
            for f in sorted(glob.glob(os.path.join(ROOT, rd, f"bedrock_{d}{suffix}_run*.jsonl"))) for l in open(f)]


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, name), dpi=200, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


def by_type():
    s = json.load(open(os.path.join(ROOT, "results", "hard", "summary.json")))["accuracy_by_kind"]
    order = ["dates", "units", "multistep", "llm", "distractor", "negation", "authority"]
    names = {"llm": "chatbot\nanswers", "multistep": "multi-step"}
    keys = [("Bedrock (default)", "Bedrock"), ("Bedrock (tuned, 0.5)", "Bedrock, tuned, threshold 0.5"),
            ("LLM judge", "LLM judge (Nova Pro)")]
    fig, ax = plt.subplots(figsize=(11, 4.3))
    w = 0.27
    for i, (lab, k) in enumerate(keys):
        xs = [j + (i - 1) * w for j in range(len(order))]
        ax.bar(xs, [s[t][k] for t in order], w, label=lab, color=C[lab])
    ax.set_xticks(range(len(order)), [names.get(t, t) for t in order])
    ax.set_ylabel("accuracy (3 runs)")
    ax.set_ylim(0, 1.05)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, "final_by_type.png")


def rebuilds():
    data = json.load(open(os.path.join(ROOT, "results", "rebuilds.json")))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.0), gridspec_kw={"width_ratios": [3.2, 1]})
    cmap = ListedColormap(["#c0392b", "#2e8b57"])
    for ax, dom in zip(axes, ("leave", "equipment")):
        rs = [r for r in data if r["domain"] == dom]
        if dom == "leave":
            inputs = [(ft, m) for ft in (True, False) for m in range(41)]
            key = lambda f: (f["full_time"], f["months"])  # noqa: E731
        else:
            inputs = [(ro, tr) for ro in ("student", "staff", "visitor") for tr in (True, False)]
            key = lambda f: (f["role"], f["training_current"])  # noqa: E731
        grid = []
        for r in rs:
            bad = {key(x["facts"]) for x in r["wrong"] + r["undetermined"]}
            grid.append([0 if i in bad else 1 for i in inputs])
        ax.imshow(grid, cmap=cmap, vmin=0, vmax=1, aspect="auto")
        labels = ["original" if r["build"] == dom else
                  ("training rule\nremoved" if "no_training" in r["build"] else r["build"].split("_")[-1].replace("r", "rebuild "))
                  for r in rs]
        ax.set_yticks(range(len(rs)), labels, fontsize=12)
        if dom == "leave":
            ax.set_xticks([20, 61], ["full-time, 0 to 40 months", "part-time, 0 to 40 months"], fontsize=12)
            ax.axvline(40.5, color="white", lw=2)
        else:
            ax.set_xticks(range(6), ["student, current", "student, not", "staff, current", "staff, not",
                                     "visitor, current", "visitor, not"], fontsize=10, rotation=55, ha="right")
        ax.set_title(f"{dom}: {len(inputs)} inputs", fontsize=14)
    axes[1].text(1.05, 0.5, "green: same outcome as\nthe English policy\nred: different", transform=axes[1].transAxes,
                 fontsize=12, va="center")
    save(fig, "final_rebuilds.png")


def misses():
    cats = ["no verdict: translation ambiguous", "dropped fact", "misread fact", "invented fact"]
    short = ["no verdict (ambiguous)", "dropped fact", "misread fact", "invented fact"]
    colors = ["#bdc3c7", "#e67e22", "#c0392b", "#8e44ad"]
    bars = []
    for setk in ("original", "hard"):
        cases = {c["id"]: c for c in map(json.loads, open(os.path.join(ROOT, SETS[setk][0])))}
        for lab in ("Bedrock (default)", "Bedrock (tuned, 0.5)"):
            cnt = {c: 0 for c in cats}
            for r in rows(setk, CFG[lab]):
                if r["pred"] != r["label"]:
                    c = category(cases[r["id"]], r)
                    cnt[c if c in cnt else "no verdict: translation ambiguous"] += 1
            bars.append((f"{setk}\n{lab.replace('Bedrock ', '')}", cnt))
    fig, ax = plt.subplots(figsize=(11, 3.9))
    left = [0] * len(bars)
    for c, s, col in zip(cats, short, colors):
        vals = [b[1][c] for b in bars]
        ax.barh(range(len(bars)), vals, left=left, color=col, label=s)
        left = [a + v for a, v in zip(left, vals)]
    for i, t in enumerate(left):
        ax.text(t + 0.6, i, str(t), va="center", fontsize=13)
    ax.set_yticks(range(len(bars)), [b[0] for b in bars], fontsize=12)
    ax.invert_yaxis()
    ax.set_xlabel("Bedrock misses (of 180 checks per benchmark)")
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=12)
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, "final_misses.png")


def tradeoff():
    pts = {}
    for lab, suf in CFG.items():
        rr = rows("original", suf) + rows("hard", suf)
        acc = sum(r["pred"] == r["label"] for r in rr) / len(rr)
        fa = sum(r["label"] != "INVALID" and r["pred"] == "INVALID" for r in rr)
        pts[lab] = (fa, acc)
    jr = []
    for setk in ("original", "hard"):
        for b in map(json.loads, open(os.path.join(ROOT, SETS[setk][1], "baselines.jsonl"))):
            jr += [(b["label"], v) for v in b["llm_judge"].values()]
    pts["LLM judge"] = (sum(g != "INVALID" and p == "INVALID" for g, p in jr), sum(g == p for g, p in jr) / len(jr))
    fig, ax = plt.subplots(figsize=(10, 4.3))
    col = {"Bedrock (default)": "#9aa5b1", "Bedrock (tuned)": "#6baed6", "Bedrock (tuned, 0.5)": "#1f77b4",
           "LLM judge": "#ff7f0e"}
    for lab, (fa, acc) in pts.items():
        ax.scatter(fa, acc, s=260, color=col[lab], zorder=3)
        ax.annotate(f"{lab}\n{acc:.0%}, {fa} false alarms", (fa, acc), textcoords="offset points",
                    xytext=(14, {"Bedrock (tuned)": 4, "Bedrock (default)": -22}.get(lab, -6)), fontsize=12)
    ax.set_xlabel("false alarms: valid or undecidable answers flagged INVALID (of 240 checks)")
    ax.set_ylabel("accuracy, both benchmarks")
    ax.set_xlim(-1, 32)
    ax.set_ylim(0.7, 1.0)
    ax.text(0, 0.985, "better: top left", fontsize=12, color="gray")
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, "final_tradeoff.png")
    return pts


if __name__ == "__main__":
    by_type()
    rebuilds()
    misses()
    print(tradeoff())
