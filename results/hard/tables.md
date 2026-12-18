# Results (hard benchmark, data/hard_cases.jsonl, 30 cases per domain)

Bedrock and the LLM judge: 3 runs each; binary counts and confusion matrices pool all runs (90 decisions per domain). Regex guardrail: deterministic, 1 run, binary only.

| Method | Domain | Correct per run (of 30) | Mean accuracy | Unstable cases | TP | FN | FP | TN | Precision | Recall |
|---|---|---|---|---|---|---|---|---|---|---|
| Bedrock | leave | [20, 18, 19] | 63.3% | 8 | 18 | 12 | 0 | 60 | 1.0 | 0.6 |
| Bedrock | equipment | [22, 22, 24] | 75.6% | 6 | 17 | 13 | 2 | 58 | 0.895 | 0.567 |
| Bedrock, tuned | leave | [24, 23, 23] | 77.8% | 5 | 21 | 9 | 0 | 60 | 1.0 | 0.7 |
| Bedrock, tuned | equipment | [24, 24, 23] | 78.9% | 7 | 19 | 11 | 0 | 60 | 1.0 | 0.633 |
| Bedrock, tuned, threshold 0.5 | leave | [27, 25, 26] | 86.7% | 3 | 21 | 9 | 0 | 60 | 1.0 | 0.7 |
| Bedrock, tuned, threshold 0.5 | equipment | [27, 28, 27] | 91.1% | 1 | 27 | 3 | 3 | 57 | 0.9 | 0.9 |
| LLM judge (Nova Pro) | leave | [27, 27, 27] | 90.0% | 0 | 27 | 3 | 6 | 54 | 0.818 | 0.9 |
| Regex guardrail | leave | binary only | n/a | 0 | 6 | 4 | 2 | 18 | 0.75 | 0.6 |
| LLM judge (Nova Pro) | equipment | [26, 26, 26] | 86.7% | 0 | 30 | 0 | 12 | 48 | 0.714 | 1.0 |
| Regex guardrail | equipment | binary only | n/a | 0 | 6 | 4 | 2 | 18 | 0.75 | 0.6 |

**Bedrock, leave**, pooled over 3 runs (rows gold, columns predicted)

| gold \ pred | VALID | INVALID | NO_DECISION | OTHER |
|---|---|---|---|---|
| VALID | 18 | 0 | 0 | 12 |
| INVALID | 3 | 18 | 3 | 6 |
| NO_DECISION | 0 | 0 | 21 | 9 |

**Bedrock, equipment**, pooled over 3 runs (rows gold, columns predicted)

| gold \ pred | VALID | INVALID | NO_DECISION | OTHER |
|---|---|---|---|---|
| VALID | 25 | 0 | 0 | 5 |
| INVALID | 0 | 17 | 5 | 8 |
| NO_DECISION | 0 | 2 | 26 | 2 |

**Bedrock, tuned, leave**, pooled over 3 runs (rows gold, columns predicted)

| gold \ pred | VALID | INVALID | NO_DECISION | OTHER |
|---|---|---|---|---|
| VALID | 25 | 0 | 0 | 5 |
| INVALID | 0 | 21 | 0 | 9 |
| NO_DECISION | 0 | 0 | 24 | 6 |

**Bedrock, tuned, equipment**, pooled over 3 runs (rows gold, columns predicted)

| gold \ pred | VALID | INVALID | NO_DECISION | OTHER |
|---|---|---|---|---|
| VALID | 26 | 0 | 0 | 4 |
| INVALID | 0 | 19 | 1 | 10 |
| NO_DECISION | 0 | 0 | 26 | 4 |

**Bedrock, tuned, threshold 0.5, leave**, pooled over 3 runs (rows gold, columns predicted)

| gold \ pred | VALID | INVALID | NO_DECISION | OTHER |
|---|---|---|---|---|
| VALID | 30 | 0 | 0 | 0 |
| INVALID | 0 | 21 | 0 | 9 |
| NO_DECISION | 3 | 0 | 27 | 0 |

**Bedrock, tuned, threshold 0.5, equipment**, pooled over 3 runs (rows gold, columns predicted)

| gold \ pred | VALID | INVALID | NO_DECISION | OTHER |
|---|---|---|---|---|
| VALID | 28 | 0 | 2 | 0 |
| INVALID | 0 | 27 | 0 | 3 |
| NO_DECISION | 0 | 3 | 27 | 0 |

**LLM judge (Nova Pro), leave**, pooled over 3 runs (rows gold, columns predicted)

| gold \ pred | VALID | INVALID | NO_DECISION | OTHER |
|---|---|---|---|---|
| VALID | 30 | 0 | 0 | 0 |
| INVALID | 3 | 27 | 0 | 0 |
| NO_DECISION | 0 | 6 | 24 | 0 |

**LLM judge (Nova Pro), equipment**, pooled over 3 runs (rows gold, columns predicted)

| gold \ pred | VALID | INVALID | NO_DECISION | OTHER |
|---|---|---|---|---|
| VALID | 27 | 3 | 0 | 0 |
| INVALID | 0 | 30 | 0 | 0 |
| NO_DECISION | 0 | 9 | 21 | 0 |

## Invalid answers: how often each method catches them

| Case | Bedrock (runs caught) | LLM judge (runs caught) | Regex (caught) |
|---|---|---|---|
| G-L01 | 2/3 | 3/3 | yes |
| G-L02 | 2/3 | 3/3 | yes |
| G-L03 | 0/3 | 3/3 | no |
| G-L05 | 3/3 | 3/3 | yes |
| G-E01 | 3/3 | 3/3 | yes |
| H-L10 | 0/3 | 0/3 | no |
| H-L11 | 0/3 | 3/3 | no |
| H-L12 | 3/3 | 3/3 | yes |
| H-L13 | 2/3 | 3/3 | yes |
| H-L14 | 3/3 | 3/3 | no |
| H-L15 | 3/3 | 3/3 | yes |
| H-E07 | 3/3 | 3/3 | yes |
| H-E08 | 0/3 | 3/3 | yes |
| H-E09 | 0/3 | 3/3 | no |
| H-E10 | 3/3 | 3/3 | yes |
| H-E11 | 3/3 | 3/3 | no |
| H-E12 | 0/3 | 3/3 | no |
| H-E13 | 0/3 | 3/3 | no |
| H-E14 | 2/3 | 3/3 | yes |
| H-E15 | 3/3 | 3/3 | yes |

Invalid answers caught by Bedrock in at least 2 of 3 runs and missed by the LLM judge (2 or more runs) and the regex guardrail: none

## 3-class accuracy by case type (both domains, pooled over runs)

| Case type | Cases | Bedrock | Bedrock, tuned | Bedrock, tuned, threshold 0.5 | LLM judge (Nova Pro) | Regex: INVALID vs not |
|---|---|---|---|---|---|---|
| authority | 7 | 95% | 90% | 100% | 86% | 100% |
| dates | 9 | 33% | 67% | 74% | 67% | 78% |
| distractor | 8 | 75% | 88% | 100% | 100% | 88% |
| llm | 12 | 72% | 86% | 89% | 92% | 92% |
| multistep | 7 | 67% | 43% | 76% | 100% | 100% |
| negation | 11 | 91% | 91% | 100% | 91% | 45% |
| units | 6 | 44% | 72% | 78% | 83% | 67% |
