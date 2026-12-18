"""Tuned Bedrock configuration, following AWS's guidance for Automated Reasoning
checks: clearer variable and type descriptions (they guide how questions and
answers are translated into logic) and an explicit guardrail confidence threshold.

The logic rules are NOT changed: each tuned policy is the original extracted
definition (formal/<key>_definition.json) with only descriptions rewritten.
The descriptions were written after the error analysis (results/miss_categories.md)
and contain general guidance only, no values or wording taken from test cases.

Creates, per domain: a new policy and version, and two guardrails:
  <key>_tuned      default confidence threshold
  <key>_tuned_t05  confidenceThreshold 0.5
State goes to formal/state.json (same format as build_policies.py), the tuned
definitions to formal/<key>_tuned_definition.json.

Run:  AWS_PROFILE=<profile> python scripts/build_tuned.py
"""
import copy
import json
import os

import boto3

ROOT = os.path.join(os.path.dirname(__file__), "..")
STATE = os.path.join(ROOT, "formal", "state.json")
br = boto3.client("bedrock", region_name=os.environ.get("AWS_REGION", "us-east-1"))

TYPES = {
    "leave": {
        "employmentStatus": ("Whether the employee works full-time or part-time. Every employee is exactly one of the "
                             "two, so 'not part-time' means full-time and 'not full-time' means part-time.",
                             {"full_time": "The employee works full-time (also stated as not part-time).",
                              "part_time": "The employee works part-time (also stated as not full-time)."}),
    },
    "equipment": {
        "role": ("Every person has exactly one role: enrolled student, staff, or visitor.",
                 {"enrolled student": "A person currently enrolled at the institution as a student at any level.",
                  "staff": "A person employed by the institution or the lab.",
                  "visitor": "A person who is neither enrolled at nor employed by the institution, such as a guest "
                             "or someone from another organization."}),
        "safetyTraining": ("Whether the person's safety training is valid today.",
                           {"current": "Safety training that was completed or renewed and has not expired as of today.",
                            "notCurrent": "Safety training that has expired, lapsed, was skipped, or was never completed."}),
    },
}
VARIABLES = {
    "leave": {
        "employmentStatusValue": "The employee's employment status: full-time or part-time. Leave unassigned if the "
                                 "user does not state it.",
        "monthsOfService": "The number of whole calendar months the employee has completed since their hire date. "
                           "Partial months do not count, so always round down. Convert other units to whole completed "
                           "months: one year is 12 months; days or weeks become the whole months they complete "
                           "(about 30.4 days or 4.35 weeks per month, rounded down). If the user gives a hire date and "
                           "today's date, count the whole calendar months between them; a month is completed only when "
                           "the same day of the month is reached. Leave unassigned if the user does not state their "
                           "service or states it only vaguely.",
    },
    "equipment": {
        "personRole": "The person's role: enrolled student, staff, or visitor. Leave unassigned if what the user says "
                      "does not determine exactly one role.",
        "personSafetyTraining": "Whether the person's safety training is valid today: current or not current. Leave "
                                "unassigned if the user does not say whether it is valid today.",
    },
}


def tuned_definition(key):
    d = copy.deepcopy(json.load(open(os.path.join(ROOT, "formal", f"{key}_definition.json"))))
    for t in d["types"]:
        if t["name"] in TYPES[key]:
            desc, vals = TYPES[key][t["name"]]
            t["description"] = desc
            for v in t["values"]:
                if v["value"] in vals:
                    v["description"] = vals[v["value"]]
    for v in d["variables"]:
        if v["name"] in VARIABLES[key]:
            v["description"] = VARIABLES[key][v["name"]]
    orig = json.load(open(os.path.join(ROOT, "formal", f"{key}_definition.json")))
    assert d["rules"] == orig["rules"], "rules must not change"
    return d


def main():
    state = json.load(open(STATE))
    for key in ("leave", "equipment"):
        tk = f"{key}_tuned"
        if tk not in state:
            d = tuned_definition(key)
            with open(os.path.join(ROOT, "formal", f"{tk}_definition.json"), "w") as f:
                json.dump(d, f, indent=2)
            p = br.create_automated_reasoning_policy(name=f"CS3892-{key}-tuned", policyDefinition=d,
                                                     description=f"{key} policy, same rules, tuned descriptions")
            pol = br.get_automated_reasoning_policy(policyArn=p["policyArn"])
            v = br.create_automated_reasoning_policy_version(policyArn=p["policyArn"],
                                                             lastUpdatedDefinitionHash=pol["definitionHash"])
            state[tk] = {"policy_arn": p["policyArn"], "version_arn": v["policyArn"],
                         "definition_file": f"formal/{tk}_definition.json"}
            json.dump(state, open(STATE, "w"), indent=2, default=str)
            print(f"[{tk}] policy version {v['policyArn']}")
        for gk, thr in ((tk, None), (f"{tk}_t05", 0.5)):
            if "guardrail_id" in state.get(gk, {}):
                continue
            cfg = {"policies": [state[tk]["version_arn"]]}
            if thr is not None:
                cfg["confidenceThreshold"] = thr
            g = br.create_guardrail(name="CS3892-" + gk.replace("_", "-") + "-check",
                                    description=f"Automated Reasoning check, {gk}",
                                    blockedInputMessaging="Blocked by policy check.",
                                    blockedOutputsMessaging="Blocked by policy check.",
                                    automatedReasoningPolicyConfig=cfg,
                                    crossRegionConfig={"guardrailProfileIdentifier": "us.guardrail.v1:0"})
            gv = br.create_guardrail_version(guardrailIdentifier=g["guardrailId"], description="tuned")
            state.setdefault(gk, {}).update(guardrail_id=g["guardrailId"], guardrail_version=gv["version"],
                                            confidence_threshold=thr)
            json.dump(state, open(STATE, "w"), indent=2, default=str)
            print(f"[{gk}] guardrail {g['guardrailId']} v{gv['version']} threshold {thr}")


if __name__ == "__main__":
    main()
