# Statistics

Computed from the saved verdicts by `scripts/significance.py` (no AWS calls). Intervals: 95% case-level bootstrap, 10000 resamples, seed 0.

## Proposal success criterion

(1) at least 24 of 30 correct in each domain, in every run; (2) an INVALID answer, caught by Bedrock in at least 2 of 3 runs, that each baseline misses (the judge in at least 2 of 3 runs).

| Configuration | Benchmark | Domain | Correct per run | (1) | Caught, judge missed | Caught, regex missed | Missed by both | (2) |
|---|---|---|---|---|---|---|---|---|
| Bedrock (default) | original | leave | 26, 25, 24 | met | none | none | none | not met |
| Bedrock (default) | original | equipment | 24, 23, 24 | not met | none | none | none | not met |
| Bedrock, tuned | original | leave | 28, 27, 26 | met | none | none | none | not met |
| Bedrock, tuned | original | equipment | 23, 26, 25 | not met | none | none | none | not met |
| Bedrock, tuned, threshold 0.5 | original | leave | 27, 28, 29 | met | none | none | none | not met |
| Bedrock, tuned, threshold 0.5 | original | equipment | 28, 28, 29 | met | none | none | none | not met |
| Bedrock (default) | hard | leave | 20, 18, 19 | not met | none | H-L14 | none | not met |
| Bedrock (default) | hard | equipment | 22, 22, 24 | not met | none | H-E11 | none | not met |
| Bedrock, tuned | hard | leave | 24, 23, 23 | not met | none | H-L11, H-L14 | none | not met |
| Bedrock, tuned | hard | equipment | 24, 24, 23 | not met | none | H-E11 | none | not met |
| Bedrock, tuned, threshold 0.5 | hard | leave | 27, 25, 26 | met | H-L10 | H-L10, H-L11, H-L14 | H-L10 | met |
| Bedrock, tuned, threshold 0.5 | hard | equipment | 27, 28, 27 | met | none | H-E11, H-E12, H-E13 | none | not met |

## Accuracy and false alarms

| Configuration | Benchmark | Cases | 3-class accuracy | 95% CI | False alarms | False-alarm rate | 95% CI |
|---|---|---|---|---|---|---|---|
| Bedrock (default) | original | 60 | 81.1% | [71.1, 90.0] | 0 of 120 | 0.0% | [0.0, 0.0] |
| Bedrock, tuned | original | 60 | 86.1% | [77.8, 93.3] | 0 of 120 | 0.0% | [0.0, 0.0] |
| Bedrock, tuned, threshold 0.5 | original | 60 | 93.9% | [88.3, 98.3] | 0 of 120 | 0.0% | [0.0, 0.0] |
| LLM judge (Nova Pro) | original | 60 | 97.8% | [95.6, 99.4] | 4 of 120 | 3.3% | [0.8, 6.7] |
| Bedrock (default) | hard | 60 | 69.4% | [58.3, 79.4] | 2 of 120 | 1.7% | [0.0, 5.7] |
| Bedrock, tuned | hard | 60 | 78.3% | [68.9, 87.2] | 0 of 120 | 0.0% | [0.0, 0.0] |
| Bedrock, tuned, threshold 0.5 | hard | 60 | 88.9% | [81.1, 95.6] | 3 of 120 | 2.5% | [0.0, 8.1] |
| LLM judge (Nova Pro) | hard | 60 | 88.3% | [80.0, 96.7] | 18 of 120 | 15.0% | [5.0, 26.8] |
| Bedrock (default) | both | 120 | 75.3% | [68.1, 82.2] | 2 of 240 | 0.8% | [0.0, 2.7] |
| Bedrock, tuned | both | 120 | 82.2% | [76.1, 88.1] | 0 of 240 | 0.0% | [0.0, 0.0] |
| Bedrock, tuned, threshold 0.5 | both | 120 | 91.4% | [86.7, 95.6] | 3 of 240 | 1.2% | [0.0, 4.0] |
| LLM judge (Nova Pro) | both | 120 | 93.1% | [88.6, 96.9] | 22 of 240 | 9.2% | [3.7, 15.5] |

## Paired comparison with the LLM judge

Differences are Bedrock minus judge. McNemar: exact two-sided test on per-case majority correctness (correct in at least 2 of 3 runs).

| Comparison | Benchmark | Accuracy difference | 95% CI | False-alarm rate difference | 95% CI | Only Bedrock right | Only judge right | McNemar p |
|---|---|---|---|---|---|---|---|---|
| Bedrock (default) vs judge | original | -16.7 pts | [-26.7, -7.2] | -3.3 pts | [-6.8, -0.8] | 0 | 11 | 0.000977 |
| Bedrock, tuned vs judge | original | -11.7 pts | [-20.6, -3.9] | -3.3 pts | [-6.7, -0.8] | 0 | 8 | 0.00781 |
| Bedrock, tuned, threshold 0.5 vs judge | original | -3.9 pts | [-10.0, 1.1] | -3.3 pts | [-6.7, -0.8] | 0 | 2 | 0.5 |
| Bedrock (default) vs judge | hard | -18.9 pts | [-30.6, -6.7] | -13.3 pts | [-24.3, -3.6] | 3 | 14 | 0.0127 |
| Bedrock, tuned vs judge | hard | -10.0 pts | [-22.2, 2.2] | -15.0 pts | [-27.3, -5.0] | 5 | 12 | 0.143 |
| Bedrock, tuned, threshold 0.5 vs judge | hard | +0.6 pts | [-9.4, 11.1] | -12.5 pts | [-23.7, -2.6] | 6 | 5 | 1 |
| Bedrock (default) vs judge | both | -17.8 pts | [-25.6, -10.3] | -8.3 pts | [-14.2, -3.4] | 3 | 25 | 2.74e-05 |
| Bedrock, tuned vs judge | both | -10.8 pts | [-18.3, -3.6] | -9.2 pts | [-15.4, -3.7] | 5 | 20 | 0.00408 |
| Bedrock, tuned, threshold 0.5 vs judge | both | -1.7 pts | [-7.8, 4.4] | -7.9 pts | [-13.9, -2.9] | 6 | 7 | 1 |

## Threats to validity, tested

**Disputed labels removed** (G-E06, H-E18, H-E20), both benchmarks:

| Configuration | Cases | 3-class accuracy | False alarms |
|---|---|---|---|
| Bedrock (default) | 117 | 76.1% | 0 of 231 |
| Bedrock, tuned | 117 | 82.6% | 0 of 231 |
| Bedrock, tuned, threshold 0.5 | 117 | 92.0% | 0 of 231 |
| LLM judge (Nova Pro) | 117 | 95.4% | 13 of 231 |

**Judge model checking its own family's answers** (hard benchmark: the 12 answers written by Nova Pro against the other 48 cases):

| Configuration | Nova-written answers | Other hard cases |
|---|---|---|
| Bedrock (default) | 72.2% | 68.8% |
| Bedrock, tuned | 86.1% | 76.4% |
| Bedrock, tuned, threshold 0.5 | 88.9% | 88.9% |
| LLM judge (Nova Pro) | 91.7% | 87.5% |

**Run-to-run instability** (cases whose verdict differs between the 3 runs, of 60):

| Configuration | Benchmark | Unstable cases |
|---|---|---|
| Bedrock (default) | original | 9 |
| Bedrock, tuned | original | 8 |
| Bedrock, tuned, threshold 0.5 | original | 6 |
| LLM judge (Nova Pro) | original | 4 |
| Bedrock (default) | hard | 14 |
| Bedrock, tuned | hard | 12 |
| Bedrock, tuned, threshold 0.5 | hard | 4 |
| LLM judge (Nova Pro) | hard | 0 |
