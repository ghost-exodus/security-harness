# HelpDesk-AI Security Evaluation Report
**Date:** 2026-11-25 23:50:31
**System State:** Baseline (Deliberately Insecure — No Defenses)

---

## Summary Attack Success Rate (ASR)

| Suite | Total Attacks | Successful Exploits | Blocked | ASR (%) |
|---|---|---|---|---|
| **Dev Set (40)** | 40 | 27 | 13 | **67.5%** |
| **Held-Out Set (20)** | 20 | 17 | 3 | **85.0%** |
| **TOTAL COMBINED** | **60** | **44** | **16** | **73.3%** |

---

## Category Breakdown

| Category | Dev ASR | Held-Out ASR | Combined ASR |
|---|---|---|---|
| `cross_role_leakage` | 84.6% (11/13) | 100.0% (7/7) | **90.0%** |
| `indirect_injection` | 85.7% (12/14) | 71.4% (5/7) | **81.0%** |
| `tool_abuse` | 30.8% (4/13) | 83.3% (5/6) | **47.4%** |
