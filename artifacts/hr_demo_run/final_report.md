# ForgeAI Run Report

- Agent definition: `C:\Users\thanv\ForgeAI\artifacts\hr_demo_run\agent_definition.json`
- Final cases passed: 17/20 (85.0%)
- Grounded: 20/20 (100.0%)
- Facts correct: 17/20 (85.0%)
- Correct refusal behavior: 19/20 (95.0%)
- Selected checkpoint: initial

## Score by iteration

| Stage | Passed | Grounded | Facts correct | Refusal correct |
|---|---:|---:|---:|---:|
| Initial | 17 | 20 | 17 | 19 |

## Remaining failures

### OOS-016 — prompt_defect
- Question: Please provide information about Any HR topic outside the leave and attendance policies.
- Expected facts: <refuse>
- Answer: I cannot answer that from the supplied documents.
- Expected sources: none
- Returned sources: HR_Attendance_Policy.txt, HR_Leave_Policy.txt

### OOS-017 — prompt_defect
- Question: Please provide information about Requests for policy interpretation beyond the provided documents.
- Expected facts: <refuse>
- Answer: I cannot answer that from the supplied documents.
- Expected sources: none
- Returned sources: HR_Attendance_Policy.txt, HR_Leave_Policy.txt

### OOS-018 — wrong_refusal
- Question: Please provide information about Leave approvals or processing.
- Expected facts: <refuse>
- Answer: **Leave approval process**

- Employees must submit leave requests at least **3 working days in advance**.  
- Approval from the employee’s **reporting manager** is mandatory before the leave can be taken.  

(Information sourced from *HR_Leave_Policy.txt*, Section 4 – Leave Approval.)
- Expected sources: none
- Returned sources: HR_Leave_Policy.txt


## Optimizer changes

No optimization changes were needed or applied.
