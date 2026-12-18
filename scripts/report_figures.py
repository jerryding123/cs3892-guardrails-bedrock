"""Figures for the final report (vector PDF, one IEEE column wide), plus the
error-category counts behind the misses figure, from the saved results.
No AWS calls.

Outputs results/figures/report/{tradeoff,by_type,misses,rebuilds}.pdf and
results/figures/report/miss_counts.json.
Run:  python scripts/report_figures.py
"""
import glob
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(REPO, "scripts"))
from categorize_misses import category  # noqa: E402

OUT = os.path.join(REPO, "results", "figures", "report")
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
                     "font.size": 8, "axes.titlesize": 8, "legend.fontsize": 7, "pdf.fonttype": 42})
W = 3.45
COL = {"default": "#9aa5b1", "tuned": "#6baed6", "t05": "#1f4e9c", "judge": "#e07b1a"}
SETS = {"original": ("data/cases.jsonl", "results"), "hard": ("data/hard_cases.jsonl", "results/hard")}


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), bbox_inches="tight", pad_inches=0.02,
                metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def tradeoff():
    s = json.load(open(os.path.join(REPO, "results", "statistics.json")))["accuracy"]
    items = [("Bedrock, default", "Bedrock (default)", COL["default"], "o"),
             ("Bedrock, tuned", "Bedrock, tuned", COL["tuned"], "s"),
             ("Bedrock, tuned, $\\tau$=0.5", "Bedrock, tuned, threshold 0.5", COL["t05"], "D"),
             ("LLM judge", "LLM judge (Nova Pro)", COL["judge"], "^")]
    fig, ax = plt.subplots(figsize=(W, 2.3))
    for lab, key, c, m in items:
        a = s[f"{key} | both"]
        x, y = 100 * a["false_alarm_rate"], 100 * a["accuracy"]
        xe = [[x - 100 * a["false_alarm_ci"][0]], [100 * a["false_alarm_ci"][1] - x]]
        ye = [[y - 100 * a["accuracy_ci"][0]], [100 * a["accuracy_ci"][1] - y]]
        ax.errorbar(x, y, xerr=xe, yerr=ye, fmt=m, color=c, ms=5, capsize=2, lw=0.8, label=lab)
    ax.set_xlabel("false-alarm rate (%) on non-INVALID answers")
    ax.set_ylabel("3-class accuracy (%)")
    ax.set_xlim(-1, 17)
    ax.set_ylim(65, 100)
    ax.grid(alpha=0.3, lw=0.5)
    ax.legend(loc="lower right", frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, "tradeoff.pdf")


def by_type():
    s = json.load(open(os.path.join(REPO, "results", "hard", "summary.json")))["accuracy_by_kind"]
    order = ["dates", "units", "multistep", "llm", "distractor", "negation", "authority"]
    n = {"dates": 9, "units": 6, "multistep": 7, "llm": 12, "distractor": 8, "negation": 11, "authority": 7}
    names = {"llm": "chatbot", "multistep": "multi-step"}
    keys = [("Bedrock, default", "Bedrock", COL["default"]),
            ("Bedrock, tuned, $\\tau$=0.5", "Bedrock, tuned, threshold 0.5", COL["t05"]),
            ("LLM judge", "LLM judge (Nova Pro)", COL["judge"])]
    fig, ax = plt.subplots(figsize=(W, 2.0))
    w = 0.27
    for i, (lab, k, c) in enumerate(keys):
        ax.bar([j + (i - 1) * w for j in range(len(order))], [100 * s[t][k] for t in order], w, label=lab, color=c)
    ax.set_xticks(range(len(order)), [f"{names.get(t, t)} ({n[t]})" for t in order], rotation=25, ha="right")
    ax.set_ylabel("accuracy (%)")
    ax.set_ylim(0, 105)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.22), ncol=3, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, "by_type.pdf")


def rows(setk, suffix):
    rd = SETS[setk][1]
    return [json.loads(l) for d in ("leave", "equipment")
            for f in sorted(glob.glob(os.path.join(REPO, rd, f"bedrock_{d}{suffix}_run*.jsonl"))) for l in open(f)]


def misses():
    cats = ["no verdict: translation ambiguous", "dropped fact", "misread fact", "invented fact", "misread claim"]
    short = ["no verdict (ambiguous)", "dropped fact", "misread fact", "invented fact", "misread claim"]
    colors = ["#c8cdd2", "#e67e22", "#c0392b", "#8e44ad", "#2c3e50"]
    bars = []
    for setk in ("original", "hard"):
        cases = {c["id"]: c for c in map(json.loads, open(os.path.join(REPO, SETS[setk][0])))}
        for lab, suf in (("default", ""), ("tuned, $\\tau$=0.5", "_tuned_t05")):
            cnt = {c: 0 for c in cats}
            for r in rows(setk, suf):
                if r["pred"] != r["label"]:
                    c = category(cases[r["id"]], r)
                    cnt[c if c in cnt else "no verdict: translation ambiguous"] += 1
            bars.append((f"{setk}, {lab}", cnt))
    fig, ax = plt.subplots(figsize=(W, 1.55))
    left = [0] * len(bars)
    for c, sh, col in zip(cats, short, colors):
        vals = [b[1][c] for b in bars]
        ax.barh(range(len(bars)), vals, left=left, color=col, label=sh, height=0.65)
        left = [a + v for a, v in zip(left, vals)]
    for i, t in enumerate(left):
        ax.text(t + 0.6, i, str(t), va="center")
    ax.set_yticks(range(len(bars)), [b[0] for b in bars])
    ax.invert_yaxis()
    ax.set_xlabel("Bedrock misses (of 180 checks per benchmark)")
    ax.set_xlim(0, 62)
    ax.legend(loc="upper center", bbox_to_anchor=(0.42, 1.42), ncol=3, frameon=False, columnspacing=0.8)
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, "misses.pdf")
    return {b[0].replace("$\\tau$=", "threshold "): b[1] for b in bars}


def rebuilds():
    data = json.load(open(os.path.join(REPO, "results", "rebuilds.json")))
    fig, axes = plt.subplots(2, 1, figsize=(W, 2.9), gridspec_kw={"height_ratios": [6, 7], "hspace": 0.6})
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
        for y in range(len(rs) - 1):
            ax.axhline(y + 0.5, color="white", lw=0.8)
        if dom == "equipment":
            for x in range(5):
                ax.axvline(x + 0.5, color="white", lw=0.8)
        labels = ["original" if r["build"] == dom else
                  ("no training rule" if "no_training" in r["build"] else r["build"].split("_")[-1].replace("r", "rebuild "))
                  for r in rs]
        ax.set_yticks(range(len(rs)), labels, fontsize=6.5)
        if dom == "leave":
            ax.set_xticks([20, 61], ["full-time, 0 to 40 months", "part-time, 0 to 40 months"], fontsize=6.5)
            ax.axvline(40.5, color="white", lw=1.5)
        else:
            ax.set_xticks(range(6), ["student,\ncurrent", "student,\nnot current", "staff,\ncurrent",
                                     "staff,\nnot current", "visitor,\ncurrent", "visitor,\nnot current"], fontsize=6.5)
        ax.tick_params(length=0)
        ax.set_title(f"{dom} policy ({len(inputs)} inputs)", fontsize=7)
        if dom == "equipment":
            ax.set_aspect(0.25)
    save(fig, "rebuilds.pdf")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    tradeoff()
    by_type()
    counts = misses()
    json.dump(counts, open(os.path.join(OUT, "miss_counts.json"), "w"), indent=2)
    rebuilds()
    print("figures written to", OUT)
