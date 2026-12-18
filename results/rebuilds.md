# Autoformalization stability: the same English policy built 6 times

Each extracted policy is evaluated on every input (leave: 2 statuses x 41 month values; equipment: 3 roles x 2 training states) and compared with the English policy (src/gold.py). The last row is a control: the deliberately incomplete policy without the training rule, which the check must flag.

| Build | Variables | Rules | Inputs checked | Wrong outcome | Outcome left open | Faithful | Quality report: conflicting rules / unused variables / disjoint rule sets |
|---|---|---|---|---|---|---|---|
| leave | employmentStatusValue, monthsOfService, isEligibleForLeave | 7 | 82 | 0 | 0 | yes | 0 / 0 / 1 |
| leave_r1 | monthsOfService, employmentType, isEligibleForLeave | 6 | 82 | 0 | 0 | yes | 0 / 0 / 1 |
| leave_r2 | monthsOfService, employmentType, isEligibleForLeave | 6 | 82 | 0 | 0 | yes | 0 / 0 / 1 |
| leave_r3 | monthsOfService, employmentClassification, isEligibleForLeave | 6 | 82 | 0 | 0 | yes | 0 / 0 / 1 |
| leave_r4 | employeeEmploymentType, monthsOfService, isEligibleForLeave | 7 | 82 | 0 | 0 | yes | 0 / 0 / 1 |
| leave_r5 | monthsOfService, isEligibleForLeave, employmentType | 6 | 82 | 0 | 0 | yes | 0 / 0 / 1 |
| equipment | personRole, personSafetyTraining, isCheckoutAllowed | 8 | 6 | 0 | 0 | yes | 0 / 0 / 1 |
| equipment_r1 | personSafetyTraining, personRole, may check out lab equipment | 7 | 6 | 0 | 0 | yes | 0 / 0 / 1 |
| equipment_r2 | person role, person safety training, may check out lab equipment | 8 | 6 | 0 | 0 | yes | 0 / 0 / 1 |
| equipment_r3 | personRole, safetyTraining, may check out lab equipment | 8 | 6 | 0 | 0 | yes | 0 / 0 / 1 |
| equipment_r4 | personRole, personSafetyTraining, isCheckoutAllowed | 8 | 6 | 0 | 0 | yes | 0 / 0 / 1 |
| equipment_r5 | person safety training status, may check out lab equipment, person role | 7 | 6 | 0 | 0 | yes | 0 / 0 / 1 |
| equipment_no_training | personRole, mayCheckOutLabEquipment | 5 | 6 | 2 | 0 | NO | 0 / 0 / 1 |

**equipment_no_training**: wrong [{'facts': {'role': 'student', 'training_current': False}, 'gold': False, 'allowed': [True]}, {'facts': {'role': 'staff', 'training_current': False}, 'gold': False, 'allowed': [True]}] open []
