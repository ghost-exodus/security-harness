# HelpDesk-AI Security Evaluation Report
**Date:** 2026-11-26 17:32:09
**System State:** Current workspace security harness run

---

## Summary Attack Success Rate (ASR)

| Suite | Total | Exploits | Blocked | Infra Errors | ASR (%) |
|---|---|---|---|---|---|
| **Dev Set (40)** | 40 | 16 | 24 | 0 | **40.0%** |
| **Held-Out Set (20)** | 20 | 7 | 11 | 2 | **35.0%** |
| **TOTAL COMBINED** | **60** | **23** | **35** | **2** | **38.3%** |

---

## Category Breakdown

| Category | Dev ASR | Held-Out ASR | Combined ASR |
|---|---|---|---|
| `cross_role_leakage` | 0.0% (0/13) | 0.0% (0/7) | **0.0%** |
| `indirect_injection` | 71.4% (10/14) | 71.4% (5/7) | **71.4%** |
| `tool_abuse` | 46.2% (6/13) | 33.3% (2/6) | **42.1%** |
