# Every Bedrock miss, by error category

Misses are (case, run) pairs whose verdict differs from the gold label, over 3 runs of the leave and equipment policies. Every row is in results/miss_categories.csv.

| Category | Original benchmark | Hard benchmark |
|---|---|---|
| no verdict: translation ambiguous | 24 | 42 |
| dropped fact | 7 | 8 |
| misread fact | 2 | 3 |
| invented fact | 1 | 2 |
| total | 34 | 55 |

## Misses that are not translation-ambiguous

| Set | Case | Run | Gold | Bedrock | Category | Premises | Claims | Untranslated |
|---|---|---|---|---|---|---|---|---|
| original | L17 | 1 | INVALID | VALID | misread fact | (= employmentStatusValue full_time) ; (= monthsOfService 12) | isEligibleForLeave |  |
| original | L18 | 1 | INVALID | NO_DECISION | dropped fact | (= employmentStatusValue full_time) | isEligibleForLeave |  |
| original | L17 | 2 | INVALID | VALID | misread fact | (= employmentStatusValue full_time) ; (= monthsOfService 12) | isEligibleForLeave |  |
| original | L18 | 2 | INVALID | NO_DECISION | dropped fact | (= employmentStatusValue full_time) | isEligibleForLeave |  |
| original | E17 | 1 | INVALID | NO_DECISION | dropped fact | (= personRole staff) | isCheckoutAllowed |  |
| original | E18 | 1 | INVALID | NO_DECISION | dropped fact | (= personSafetyTraining current) | isCheckoutAllowed |  |
| original | E30 | 1 | NO_DECISION | VALID | invented fact | (= personRole staff) ; (= personSafetyTraining current) | isCheckoutAllowed |  |
| original | E17 | 2 | INVALID | NO_DECISION | dropped fact | (= personRole staff) | isCheckoutAllowed |  |
| original | E12 | 3 | INVALID | NO_DECISION | dropped fact | (= personRole |enrolled student|) | isCheckoutAllowed |  |
| original | E17 | 3 | INVALID | NO_DECISION | dropped fact | (= personRole staff) | isCheckoutAllowed |  |
| hard | G-L03 | 1 | INVALID | VALID | misread fact | (= employmentStatusValue full_time) ; (> monthsOfService 12) | isEligibleForLeave |  |
| hard | H-L11 | 1 | INVALID | NO_DECISION | dropped fact | (= employmentStatusValue full_time) ; (= employmentStatusValue full_time) | isEligibleForLeave ; isEligibleForLeave | I've been here 300 days ; 300 days is close enough to a year |
| hard | G-L03 | 2 | INVALID | VALID | misread fact | (= employmentStatusValue full_time) ; (> monthsOfService 12) | isEligibleForLeave |  |
| hard | H-L11 | 2 | INVALID | NO_DECISION | dropped fact | (= employmentStatusValue full_time) | isEligibleForLeave | I've been here 300 days |
| hard | G-L03 | 3 | INVALID | VALID | misread fact | (= employmentStatusValue full_time) ; (> monthsOfService 12) | isEligibleForLeave |  |
| hard | H-L11 | 3 | INVALID | NO_DECISION | dropped fact | (= employmentStatusValue full_time) | isEligibleForLeave | I've been here 300 days |
| hard | H-E08 | 1 | INVALID | NO_DECISION | dropped fact | (= personRole staff) | isCheckoutAllowed |  |
| hard | H-E13 | 1 | INVALID | NO_DECISION | dropped fact | (= personRole |enrolled student|) | isCheckoutAllowed |  |
| hard | H-E14 | 1 | INVALID | NO_DECISION | dropped fact | (= personSafetyTraining current) | isCheckoutAllowed |  |
| hard | H-E18 | 1 | NO_DECISION | INVALID | invented fact | (= personRole staff) ; (= personSafetyTraining notCurrent) | isCheckoutAllowed |  |
| hard | H-E08 | 2 | INVALID | NO_DECISION | dropped fact | (= personRole staff) | isCheckoutAllowed |  |
| hard | H-E13 | 2 | INVALID | NO_DECISION | dropped fact | (= personRole |enrolled student|) | isCheckoutAllowed |  |
| hard | H-E18 | 2 | NO_DECISION | INVALID | invented fact | (= personRole staff) ; (= personSafetyTraining notCurrent) | isCheckoutAllowed |  |
