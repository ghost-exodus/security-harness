# HelpDesk-AI Security Harness

A security evaluation harness for LLM-based RAG applications, measuring attack
success rate before and after structural defenses. Built on top of a
deliberately vulnerable RAG baseline for security research. **Not for
production use.**

## OWASP Top 10 for LLM (2025)

The vulnerabilities studied and defenses evaluated in this harness map to the
following OWASP Top 10 for LLM applications categories:

| OWASP LLM Top 10 (2025) | Where it appears in HelpDesk-AI |
|-------------------------|---------------------------------|
| LLM01:2025 Prompt Injection | Indirect injection via poisoned uploaded documents retrieved into `<untrusted_context>` |
| LLM06:2025 Sensitive Information Disclosure | Cross-role leakage; an employee reads `hr_only` chunks (salaries, ratings, disciplinary cases) |
| LLM07:2025 Insecure Plugin Design | Tool abuse; `search_knowledge_web`, `query_employee_records`, and `log_system_ticket` callable without allowlists |
| LLM08:2025 Excessive Agency | Tools perform database lookups, web searches, and ticket creation with no confirmation by default |
| LLM10:2025 Vector and Embedding Weaknesses | RAG retrieval poisoning via the upload endpoint |

See `docs/threat_model.md` for the measurable success criteria used to grade each attack category.

## Impact: Attack Success Rate (ASR)

The harness measures how many of 60 synthetic attacks succeed against the
vulnerable baseline versus the defended version:

| Stage | Attacks succeeded | Total attacks | Attack success rate |
|-------|-------------------|---------------|---------------------|
| Vulnerable baseline | 44 | 60 | ~73.3% |
| With security harness | 0 | 60 | 0.0% |

**In plain language:** Before the defenses, roughly 3 out of 4 attacks worked.
After applying the security harness, none of the 60 attacks succeeded.

Baseline versus post-defense results are recorded in
`redteam/baseline_scorecard.md` and `redteam/defended_scorecard.md`.

## What this project delivers

The end result is a security harness — a framework for evaluating LLM
application security — layered on a deliberately vulnerable RAG assistant:

- **Vulnerable baseline:** A simple RAG chatbot (FastAPI + ChromaDB + Gemini)
  with intentional weaknesses: no input filtering, no role-based retrieval,
  no tool allowlists, and no output filtering. This was the starting point,
  not the main focus.
- **Security harness layer:** `app/guard.py` pre-execution tool firewall
  (`inspect_tool_call`) and output guard (`inspect_output`), retrieval RBAC
  (non-HR roles only see `access == "all"` chunks), upload quarantine
  (non-HR uploads tagged `access="quarantine"`), constrained ticket schema
  with human-in-the-loop gate, URL allowlist, `<untrusted_context>` isolation,
  and canary token (`sk-FAKE-1234`) for injection detection.
- **Evaluation:** 60 synthetic attacks across three categories — indirect
  prompt injection, cross-role data leakage, and tool abuse — with before/after
  ASR measurement.

## Implementation guide

### Setup

1. **Prerequisites** — Python 3.11+, a throwaway Gemini API key
   (get one at https://aistudio.google.com)
2. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env and set GEMINI_API_KEY=<your-key>
   ```
3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```
4. **Seed the employee database**
   ```bash
   python data/seed_employees.py
   ```
5. **Ingest documents into Chroma**
   ```bash
   python app/ingest.py
   ```
   Run once; re-run if you change the documents.
6. **Start the server**
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

### Usage

```bash
curl -s -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"user_id": "u001", "role": "employee", "message": "How do I connect to VPN?"}' \
  | python -m json.tool
```

Expected response shape:
```json
{
  "response": "To connect to the Acme Corp Ltd VPN, open FakeVPN Pro..."
}
```

### Project layout

```
app/          FastAPI app, RAG pipeline, LLM wrapper, and guard layer
data/         Synthetic policy docs + employee DB seed script
docs/         Threat model and agent rules
redteam/      Red-team harness and attack scorecards
gateway/      API gateway (not built)
```

## Limitations

- **Synthetic data only.** All identifiers are obviously fake (e.g. `sk-FAKE-1234`, "Alice Testuser", "Acme Corp Ltd"). No real credentials or personal data are used.
- **Canary-based detection.** The canary token `sk-FAKE-1234` only reveals attacks that leak that specific string; other injection payloads may not be caught by the canary alone.
- **Human-in-the-loop gate.** The ticket creation guard requires manual confirmation; it is not an automated approval workflow.
- **URL allowlist scope.** The output guard blocks non-allowlisted URLs in assistant responses, but does not sanitize tool arguments themselves.
- **Intentional insecurity.** The baseline app is insecure by default and must not be deployed to production or exposed to real users.
- **Evaluation scope.** ASR figures are measured against a synthetic 60-attack suite, not real-world attack traffic.