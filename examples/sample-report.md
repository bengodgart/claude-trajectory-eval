# Claude trajectory eval report

**Session:** `demo-session-001`  
**Verdict:** FAIL

Failing checks:
- loop score 60.0 below minimum 80.0 (1 duplicate, 1 back-to-back)
- tool error rate 20.0% above maximum 10%

## Scores

| Score | Value | Pass rule |
|---|---|---|
| Loop score | 60.0 | >= 80.0 |
| Tool correctness | 100.0 | >= 70.0 |
| Token score | 100.0 | budget 2000 |
| Error rate | 20.0% | <= 10% |

## Loops

- Total tool calls: **5**
- Duplicate calls: **1**
- Back-to-back repeats: **1**

Worst offenders:
- `2x` Read::{"file_path": "a.py"}

## Tokens

- Billable (input + output + cache-creation): **1270**
- Input 640 / Output 130 / Cache-create 500 / Cache-read 3000
- Tokens per call: **254.0**

## Tool usage

- Read: 2
- Grep: 1
- Edit: 1
- Bash: 1