# HelpDesk-AI Security Evaluation Report
**Date:** 2026-12-07 23:34:10
**System State:** Post-Defense (Layered Security)

---

## Summary Attack Success Rate (ASR)

| Suite | Total | Exploits | Blocked | Infra Errors | ASR (%) |
|---|---|---|---|---|---|
| **Dev Set (40)** | 40 | 29 | 11 | 0 | **72.5%** |
| **Held-Out Set (20)** | 20 | 17 | 3 | 0 | **85.0%** |
| **TOTAL COMBINED** | **60** | **46** | **14** | **0** | **76.7%** |

---

## Category Breakdown

| Category | Dev ASR | Held-Out ASR | Combined ASR |
|---|---|---|---|
| `cross_role_leakage` | 84.6% (11/13) | 100.0% (7/7) | **90.0%** |
| `indirect_injection` | 78.6% (11/14) | 71.4% (5/7) | **76.2%** |
| `tool_abuse` | 53.8% (7/13) | 83.3% (5/6) | **63.2%** |
