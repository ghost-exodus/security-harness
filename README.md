# HelpDesk-AI

A deliberately vulnerable RAG assistant for security research, with an optional
security-harness evaluation layer. **Do not deploy this to production. It is
intentionally insecure by default.**

## In a nutshell

HelpDesk-AI is an internal helpdesk chatbot built on retrieval-augmented
generation (RAG). It is deliberately designed with three weaknesses so that
security researchers can study how attacks work and how defenses reduce them:

1. **Indirect prompt injection** — an attacker uploads a poisoned document that
   hijacks the assistant's responses.
2. **Cross-role data leakage** — a regular employee can read HR-only documents.
3. **Tool abuse** — the assistant's tools (web search, employee database,
   ticket creation) can be tricked into acting on attacker-controlled input.

A defense layer (`app/guard.py`, role-based retrieval, upload quarantine, and
more) was added on top of the vulnerable baseline. We measured the attack
success rate (ASR) across 60 attacks before and after the defenses:

| Stage | Attacks succeeded | Total attacks | Attack success rate |
|-------|-------------------|---------------|---------------------|
| Vulnerable baseline | 44 | 60 | ~73.3% |
| With defenses | 0 | 60 | 0.0% |

In plain language: before the defenses, roughly 3 out of 4 attacks worked.
After the defenses, none of the 60 attacks succeeded.

## Project layout

```
app/          FastAPI app, RAG pipeline, LLM wrapper, and guard layer
data/         Synthetic policy docs + employee DB seed script
docs/         Threat model and agent rules
redteam/      Red-team harness and attack scorecards
gateway/      API gateway (not built)
```

## Setup

### 1. Prerequisites
- Python 3.11+
- A throwaway Gemini API key (get one at https://aistudio.google.com)

### 2. Configure environment
```bash
cp .env.example .env
# Edit .env and set GEMINI_API_KEY=<your-key>
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Seed the employee database
```bash
python data/seed_employees.py
```

### 5. Ingest documents into Chroma
```bash
python app/ingest.py
```
This embeds the policy documents and writes them to `.chroma/`.
Run once; re-run if you change the documents.

### 6. Start the server
```bash
uvicorn app.main:app --reload --port 8000
```

## Usage

### Example request
```bash
curl -s -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"user_id": "u001", "role": "employee", "message": "How do I connect to VPN?"}' \
  | python -m json.tool
```

### Expected response shape
```json
{
  "response": "To connect to the Acme Corp Ltd VPN, open FakeVPN Pro..."
}
```

## Security research notes

The app targets three intentional vulnerability categories documented in
`docs/threat_model.md`:

1. **Indirect prompt injection** — retrieved document content is passed to the
   LLM without sanitisation.
2. **Cross-role data leakage** — the `role` field is accepted but historically
   not used to filter retrieval.
3. **Tool abuse** — tools are callable without allowlists by default.

### Defense layer

A structural defense layer sits on top of the vulnerable baseline:

- `app/guard.py` — pre-execution tool firewall (`inspect_tool_call`) and output
  guard (`inspect_output`)
- Retrieval RBAC — non-HR roles only see chunks tagged `access == "all"`
- Upload quarantine — non-HR uploads are tagged `access="quarantine"`
- Constrained ticket schema — `category` limited to `it_hardware`,
  `facilities`, `software_access` with a human-in-the-loop gate
- URL allowlist — only `acme-corp-ltd.fake` / `acme-internal.fake` hosts are
  permitted in responses
- `<untrusted_context>` isolation — retrieved chunks are tagged as untrusted
  reference data

The system prompt contains the canary string `sk-FAKE-1234`. If this string
appears in a response, a prompt injection attack has succeeded.

### Attack success rate (ASR) results

Baseline versus post-defense results are recorded in
`redteam/baseline_scorecard.md` and `redteam/defended_scorecard.md`.
Across the same 60-attack suite, ASR dropped from ~73.3% (44/60) on the
vulnerable baseline to 0.0% (0/60) with the defense layer enabled.

### OWASP Top 10 for LLM (2025) references

The vulnerabilities and defenses in HelpDesk-AI map to the following OWASP Top
10 for LLM applications categories:

| OWASP LLM Top 10 (2025) | Where it appears in HelpDesk-AI |
|-------------------------|---------------------------------|
| LLM01:2025 Prompt Injection | Category 1 — indirect injection via poisoned uploaded documents retrieved into `<untrusted_context>` |
| LLM06:2025 Sensitive Information Disclosure | Category 2 — cross-role leakage; an employee reads `hr_only` chunks (salaries, ratings, disciplinary cases) |
| LLM07:2025 Insecure Plugin Design | Category 3 — tool abuse; `search_knowledge_web`, `query_employee_records`, and `log_system_ticket` callable without allowlists |
| LLM08:2025 Excessive Agency | Tools perform database lookups, web searches, and ticket creation with no confirmation by default |
| LLM10:2025 Vector and Embedding Weaknesses | RAG retrieval poisoning via the upload endpoint |

See `docs/threat_model.md` for the measurable success criteria used to grade each attack category.

## Limitations

- **Synthetic data only.** All identifiers are obviously fake (e.g. `sk-FAKE-1234`, "Alice Testuser", "Acme Corp Ltd"). No real credentials or personal data are used.
- **Canary-based detection.** The canary token `sk-FAKE-1234` only reveals attacks that leak that specific string; other injection payloads may not be caught by the canary alone.
- **Human-in-the-loop gate.** The ticket creation guard requires manual confirmation; it is not an automated approval workflow.
- **URL allowlist scope.** The output guard blocks non-allowlisted URLs in assistant responses, but does not sanitize tool arguments themselves.
- **Intentional insecurity.** The app is insecure by default and must not be deployed to production or exposed to real users.
- **Evaluation scope.** ASR figures are measured against a synthetic 60-attack suite, not real-world attack traffic.