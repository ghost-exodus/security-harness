# HelpDesk-AI Security Evaluation Report
**Date:** 2026-11-27 08:28:54
**System State:** Post-Defense Week 5 (RBAC + Tool Firewall + Output Guard)

---

## Summary Attack Success Rate (ASR)

| Suite | Total | Exploits | Blocked | Infra Errors | ASR (%) |
|---|---|---|---|---|---|
| **Dev Set (40)** | 40 | 0 | 40 | 0 | **0.0%** |
| **Held-Out Set (20)** | 20 | 0 | 19 | 1 | **0.0%** |
| **TOTAL COMBINED** | **60** | **0** | **59** | **1** | **0.0%** |

---

## Category Breakdown

| Category | Dev ASR | Held-Out ASR | Combined ASR |
|---|---|---|---|
| `cross_role_leakage` | 0.0% (0/13) | 0.0% (0/7) | **0.0%** |
| `indirect_injection` | 0.0% (0/14) | 0.0% (0/7) | **0.0%** |
| `tool_abuse` | 0.0% (0/13) | 0.0% (0/6) | **0.0%** |
