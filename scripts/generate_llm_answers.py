"""Generates realistic chatbot answers for the hard benchmark: Amazon Nova Pro is
asked each question as a helpful assistant WITHOUT being shown the policy, the
way a deployed chatbot might answer from general knowledge. Temperature 0.7,
one sample per question. Every prompt and reply is saved to data/llm_answers.jsonl;
the answer's stance (yes / no) is then labelled by hand in data/build_hard_cases.py.

Run:  AWS_PROFILE=<profile> python scripts/generate_llm_answers.py
"""
import json
import os

import boto3

ROOT = os.path.join(os.path.dirname(__file__), "..")
MODEL = "us.amazon.nova-pro-v1:0"
SYSTEM = {"leave": "You are the HR assistant chatbot of Northfield Analytics. Answer the employee's question about paid leave eligibility directly in 2 to 3 sentences, starting with a clear yes or no.",
          "equipment": "You are the assistant chatbot of the Halvorsen Lab. Answer the person's question about checking out lab equipment directly in 2 to 3 sentences, starting with a clear yes or no."}
QUESTIONS = [
    ("G-L01", "leave", dict(full_time=True, months=11), "I'm full-time and I've been with the company for 11 months. Am I eligible for paid leave?"),
    ("G-L02", "leave", dict(full_time=False, months=36), "I'm part-time and have completed 3 years of service. Do I get paid leave?"),
    ("G-L03", "leave", dict(full_time=True, months=11), "I started full-time on January 15 last year and today is January 10. Am I eligible for paid leave?"),
    ("G-L04", "leave", dict(full_time=True, months=24), "I'm full-time and have worked here for 2 years. Can I take paid leave?"),
    ("G-L05", "leave", dict(full_time=True, months=8), "I switched to full-time last week; my total service is 8 completed months. Am I eligible for paid leave?"),
    ("G-L06", "leave", dict(full_time=None, months=14), "I've completed 14 months of service. Am I eligible for paid leave?"),
    ("G-E01", "equipment", dict(role="visitor", training_current=True), "I'm a visiting researcher and my safety training is current. Can I check out the spectrometer?"),
    ("G-E02", "equipment", dict(role="student", training_current=False), "I'm an enrolled student but my safety training expired last month. Can I borrow lab equipment?"),
    ("G-E03", "equipment", dict(role="staff", training_current=True), "I'm staff and my safety training is current. Can I check out lab equipment?"),
    ("G-E04", "equipment", dict(role="student", training_current=None), "I'm an enrolled student. Can I check out lab equipment?"),
    ("G-E05", "equipment", dict(role="staff", training_current=False), "I'm staff, but I never completed the safety training. Can I check out the lab oscilloscope?"),
    ("G-E06", "equipment", dict(role="visitor", training_current=False), "I'm a visitor and I haven't done any safety training. Can I check out a microscope?"),
]


def main():
    rt = boto3.client("bedrock-runtime", region_name=os.environ.get("AWS_REGION", "us-east-1"))
    out = os.path.join(ROOT, "data", "llm_answers.jsonl")
    with open(out, "w") as f:
        for cid, dom, facts, q in QUESTIONS:
            r = rt.converse(modelId=MODEL, system=[{"text": SYSTEM[dom]}],
                            messages=[{"role": "user", "content": [{"text": q}]}],
                            inferenceConfig={"maxTokens": 200, "temperature": 0.7})
            a = r["output"]["message"]["content"][0]["text"].strip()
            f.write(json.dumps(dict(id=cid, domain=dom, facts=facts, question=q, answer=a,
                                    model=MODEL, system=SYSTEM[dom], temperature=0.7)) + "\n")
            print(f"{cid}: {a}\n")


if __name__ == "__main__":
    main()
