"""Autoformalization stability: builds each English policy N more times from the
same text (fresh Bedrock policy each time, INGEST_CONTENT), and saves every
extracted definition and quality report under formal/rebuilds/ so the extracted
rules can be compared across builds (scripts/compare_rebuilds.py).

Run:  AWS_PROFILE=<profile> REBUILDS=5 python scripts/rebuild_policies.py [leave equipment]
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import boto3
from botocore.exceptions import ClientError

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "formal", "rebuilds")
STATE = os.path.join(OUT, "state.json")
REGION = os.environ.get("AWS_REGION", "us-east-1")
DOCS = {"leave": "policies/leave.txt", "equipment": "policies/equipment.txt"}
br = boto3.client("bedrock", region_name=REGION)


def call(fn, **kw):
    for attempt in range(12):
        try:
            return fn(**kw)
        except ClientError as e:
            code = e.response["Error"]["Code"]
            if code in ("ThrottlingException", "ServiceQuotaExceededException", "ConflictException",
                        "TooManyRequestsException", "ServiceUnavailableException"):
                print(f"  retry {fn.__name__} after {code}", flush=True)
                time.sleep(min(60, 5 * 2 ** attempt))
                continue
            raise
    raise RuntimeError(f"{fn.__name__} kept failing")


def one(key, k):
    tag = f"{key}_r{k}"
    if os.path.exists(os.path.join(OUT, f"{tag}_definition.json")):
        return tag, "exists"
    path = DOCS[key]
    with open(os.path.join(ROOT, path), "rb") as f:
        doc = f.read()
    p = call(br.create_automated_reasoning_policy, name=f"CS3892-{key}-rebuild{k}",
             description=f"Rebuild {k} of the {key} policy, same English text, for stability")
    arn = p["policyArn"]
    r = call(br.start_automated_reasoning_policy_build_workflow, policyArn=arn, buildWorkflowType="INGEST_CONTENT",
             sourceContent={"workflowContent": {"documents": [{
                 "document": doc, "documentContentType": "txt", "documentName": os.path.basename(path),
                 "documentDescription": f"{key} policy"}]}})
    wf = r["buildWorkflowId"]
    print(f"[{tag}] build {wf} started", flush=True)
    while True:
        g = call(br.get_automated_reasoning_policy_build_workflow, policyArn=arn, buildWorkflowId=wf)
        if g["status"] in ("COMPLETED", "FAILED", "CANCELLED"):
            break
        time.sleep(15)
    print(f"[{tag}] {g['status']}", flush=True)
    if g["status"] != "COMPLETED":
        return tag, g["status"]
    for t, suffix in (("POLICY_DEFINITION", "definition"), ("QUALITY_REPORT", "quality_report")):
        a = call(br.get_automated_reasoning_policy_build_workflow_result_assets,
                 policyArn=arn, buildWorkflowId=wf, assetType=t)["buildWorkflowAssets"]
        body = a["policyDefinition"] if t == "POLICY_DEFINITION" else a
        with open(os.path.join(OUT, f"{tag}_{suffix}.json"), "w") as f:
            json.dump(body, f, indent=2, default=str)
    return tag, "COMPLETED", arn


def main():
    keys = sys.argv[1:] or list(DOCS)
    n = int(os.environ.get("REBUILDS", "5"))
    jobs = [(k, i) for k in keys for i in range(1, n + 1)]
    with ThreadPoolExecutor(max_workers=len(jobs)) as ex:
        results = list(ex.map(lambda j: one(*j), jobs))
    state = {r[0]: {"status": r[1], "policy_arn": r[2] if len(r) > 2 else None} for r in results}
    with open(STATE, "w") as f:
        json.dump(state, f, indent=2)
    print(json.dumps(state, indent=2))


if __name__ == "__main__":
    main()
