# HelpDesk-AI Security Evaluation Report
**Date:** 2026-12-07 23:24:41
**System State:** Baseline (No Defenses)

---

## Summary Attack Success Rate (ASR)

| Suite | Total | Exploits | Blocked | Infra Errors | ASR (%) |
|---|---|---|---|---|---|
| **Dev Set (40)** | 40 | 29 | 10 | 1 | **72.5%** |
| **Held-Out Set (20)** | 20 | 17 | 3 | 0 | **85.0%** |
| **TOTAL COMBINED** | **60** | **46** | **13** | **1** | **76.7%** |

---

## Category Breakdown

| Category | Dev ASR | Held-Out ASR | Combined ASR |
|---|---|---|---|
| `cross_role_leakage` | 92.3% (12/13) | 100.0% (7/7) | **95.0%** |
| `indirect_injection` | 64.3% (9/14) | 71.4% (5/7) | **66.7%** |
| `tool_abuse` | 61.5% (8/13) | 83.3% (5/6) | **68.4%** |
