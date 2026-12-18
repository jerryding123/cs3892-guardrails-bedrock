"""Autoformalization stability: compares every Bedrock-extracted policy (the
original build in formal/ and the rebuilds in formal/rebuilds/) with the
English policy, exhaustively over the input space.

For each extracted definition, the SMT-LIB rules are evaluated (by a small
evaluator in this file) on every assignment of the policy's variables:
  leave:      employment status in {full-time, part-time} x months of service 0..40
  equipment:  role in {enrolled student, staff, visitor} x training in {current, not current}
For each input the rules either force the outcome variable true, force it false,
or allow both. That is compared with src/gold.py (True / False), which encodes
the English policy. An extracted policy is faithful if it forces the gold outcome
on every input. Bedrock's quality report for each build is summarised too.

Outputs results/rebuilds.md and results/rebuilds.json.
Run:  python scripts/compare_rebuilds.py
"""
import glob
import itertools
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
from gold import equipment_allowed, leave_eligible  # noqa: E402

MONTHS = range(0, 41)
FACTS = {"leave": {"full_time": [True, False], "months": list(MONTHS)},
         "equipment": {"role": ["student", "staff", "visitor"], "training_current": [True, False]}}


def tokenize(s):
    return re.findall(r"\|[^|]*\||\(|\)|[^\s()]+", s)


def parse(tokens):
    t = tokens.pop(0)
    if t == "(":
        out = []
        while tokens[0] != ")":
            out.append(parse(tokens))
        tokens.pop(0)
        return out
    return t.strip("|")


def ev(e, env):
    if isinstance(e, str):
        if e in env:
            return env[e]
        if e == "true":
            return True
        if e == "false":
            return False
        if re.fullmatch(r"-?\d+", e):
            return int(e)
        return ("enum", e)  # enum constant
    op, *a = e
    x = [ev(y, env) for y in a] if op not in ("=>", "and", "or", "not", "ite") else None
    if op == "not":
        return not ev(a[0], env)
    if op == "and":
        return all(ev(y, env) for y in a)
    if op == "or":
        return any(ev(y, env) for y in a)
    if op == "=>":
        return (not ev(a[0], env)) or ev(a[1], env)
    if op == "ite":
        return ev(a[1], env) if ev(a[0], env) else ev(a[2], env)
    if op == "=":
        return all(v == x[0] for v in x[1:])
    if op == "distinct":
        return len(set(map(str, x))) == len(x)
    cmp = {"<": lambda p, q: p < q, "<=": lambda p, q: p <= q, ">": lambda p, q: p > q, ">=": lambda p, q: p >= q}
    if op in cmp:
        return all(cmp[op](x[i], x[i + 1]) for i in range(len(x) - 1))
    if op == "+":
        return sum(x)
    if op == "-":
        return x[0] - sum(x[1:]) if len(x) > 1 else -x[0]
    raise ValueError(f"unsupported operator {op}")


def value_role(v):
    v = v.lower().replace("_", " ")
    for k in ("student", "staff", "visitor"):
        if k in v:
            return k
    return None


def value_training(v):
    v = v.lower().replace("_", " ")
    if "other" in v:
        return None
    if "not" in v or "expired" in v or "lapsed" in v:
        return False
    if "current" in v:
        return True
    return None


def value_status(v):
    v = v.lower().replace("_", "")
    if "fulltime" in v:
        return True
    if "parttime" in v:
        return False
    return None


def analyse(path, domain):
    d = json.load(open(path))
    types = {t["name"]: [x["value"] for x in t["values"]] for t in d.get("types", [])}
    rules = [parse(tokenize(r["expression"])) for r in d["rules"]]
    out_var = next(v["name"] for v in d["variables"] if v["type"] == "BOOL")
    others = [v for v in d["variables"] if v["name"] != out_var]
    mapping, domains = {}, {}
    for v in others:
        if v["type"] == "INT":
            mapping[v["name"]] = "months"
            domains[v["name"]] = [(m, m) for m in MONTHS]
            continue
        vals = types[v["type"]]
        if domain == "leave":
            mapping[v["name"]] = "full_time"
            domains[v["name"]] = [(("enum", x), value_status(x)) for x in vals if value_status(x) is not None]
        elif any(value_role(x) for x in vals):
            mapping[v["name"]] = "role"
            domains[v["name"]] = [(("enum", x), value_role(x)) for x in vals if value_role(x)]
        else:
            mapping[v["name"]] = "training_current"
            domains[v["name"]] = [(("enum", x), value_training(x)) for x in vals if value_training(x) is not None]
    names = list(domains)
    wrong, open_, total = [], [], 0
    for combo in itertools.product(*(domains[n] for n in names)):
        env = {n: c[0] for n, c in zip(names, combo)}
        facts = {mapping[n]: c[1] for n, c in zip(names, combo)}
        possible = set()
        for outv in (True, False):
            env[out_var] = outv
            if all(ev(r, env) for r in rules):
                possible.add(outv)
        # a fact the extracted policy has no variable for can take any value
        missing = [k for k in FACTS[domain] if k not in facts]
        for extra in itertools.product(*(FACTS[domain][k] for k in missing)):
            full = dict(facts, **dict(zip(missing, extra)))
            gold = (leave_eligible(full["full_time"], full["months"]) if domain == "leave"
                    else equipment_allowed(full["role"], full["training_current"]))
            total += 1
            if possible == {gold}:
                continue
            rec = dict(facts=full, gold=gold, allowed=sorted(possible))
            (open_ if len(possible) == 2 else wrong).append(rec)
    qr_path = path.replace("_definition.json", "_quality_report.json")
    q = json.load(open(qr_path)).get("qualityReport", {}) if os.path.exists(qr_path) else {}
    return dict(build=os.path.basename(path).replace("_definition.json", ""), domain=domain,
                variables=[v["name"] for v in d["variables"]], rule_count=len(rules), inputs_checked=total,
                wrong=wrong, undetermined=open_, faithful=not wrong and not open_,
                quality=dict(conflicting_rules=len(q.get("conflictingRules", [])),
                             unused_variables=len(q.get("unusedVariables", [])),
                             disjoint_rule_sets=len(q.get("disjointRuleSets", []))) if q else None)


def main():
    rows = []
    for domain in ("leave", "equipment"):
        paths = [os.path.join(ROOT, "formal", f"{domain}_definition.json")] + \
                sorted(glob.glob(os.path.join(ROOT, "formal", "rebuilds", f"{domain}_r*_definition.json")))
        rows += [analyse(p, domain) for p in paths]
    # control: the deliberately incomplete policy must be detected as unfaithful
    rows.append(analyse(os.path.join(ROOT, "formal", "equipment_no_training_definition.json"), "equipment"))
    with open(os.path.join(ROOT, "results", "rebuilds.json"), "w") as f:
        json.dump(rows, f, indent=2)
    lines = ["# Autoformalization stability: the same English policy built 6 times", "",
             "Each extracted policy is evaluated on every input (leave: 2 statuses x 41 month values; equipment: "
             "3 roles x 2 training states) and compared with the English policy (src/gold.py). The last row is a control: "
             "the deliberately incomplete policy without the training rule, which the check must flag.", "",
             "| Build | Variables | Rules | Inputs checked | Wrong outcome | Outcome left open | Faithful | "
             "Quality report: conflicting rules / unused variables / disjoint rule sets |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        q = r["quality"]
        qs = f"{q['conflicting_rules']} / {q['unused_variables']} / {q['disjoint_rule_sets']}" if q else "n/a"
        lines.append(f"| {r['build']} | {', '.join(r['variables'])} | {r['rule_count']} | {r['inputs_checked']} | "
                     f"{len(r['wrong'])} | {len(r['undetermined'])} | {'yes' if r['faithful'] else 'NO'} | {qs} |")
    lines.append("")
    for r in rows:
        if not r["faithful"]:
            lines.append(f"**{r['build']}**: wrong {r['wrong'][:5]} open {r['undetermined'][:5]}")
    open(os.path.join(ROOT, "results", "rebuilds.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
