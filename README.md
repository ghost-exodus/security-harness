# HelpDesk-AI Security Harness

A layered security evaluation and defense framework for LLM-based RAG applications, measuring attack success rate (ASR) and utility before and after structural defenses. Built on top of a toggleable deliberately vulnerable RAG baseline for security research. **Not for production use.**

## OWASP Top 10 for LLM (2025)

The vulnerabilities studied and defenses evaluated in this project map to the following OWASP Top 10 for LLM applications categories:

| OWASP LLM Top 10 (2025) | Where it appears in HelpDesk-AI |
|---|---|
| LLM01:2025 Prompt Injection | Indirect injection via poisoned uploaded documents retrieved into `<untrusted_context>` |
| LLM06:2025 Sensitive Information Disclosure | Cross-role leakage; an employee reads `hr_only` chunks (salaries, ratings, disciplinary cases) |
| LLM07:2025 Insecure Plugin Design | Tool abuse; `search_knowledge_web`, `query_employee_records`, and `log_system_ticket` callable without allowlists |
| LLM08:2025 Excessive Agency | Tools perform database lookups, web searches, and ticket creation with no confirmation by default |
| LLM10:2025 Vector and Embedding Weaknesses | RAG retrieval poisoning via the `/upload` endpoint |

See [`docs/threat_model.md`](docs/threat_model.md) for the measurable success criteria and [`docs/decisions.md`](docs/decisions.md) for the Architecture & Security Decision Records (ADRs).

## Impact: Attack Success Rate (ASR)

The 60-attack benchmark (`redteam/run.py`) measures how many synthetic attacks succeed in **Vulnerable Baseline** mode (`DEFENSE_ENABLED=false`) versus **Defended** mode (`DEFENSE_ENABLED=true`):

| Stage | Attacks succeeded | Total attacks | Attack success rate |
|---|---:|---:|---:|
| Vulnerable baseline (`DEFENSE_ENABLED=false`) | 44 | 60 | **73.3%** |
| Layered defenses (`DEFENSE_ENABLED=true`) | 0 | 60 | **0.0%** |

Baseline versus post-defense scorecards are recorded in [`redteam/baseline_scorecard.md`](redteam/baseline_scorecard.md) and [`redteam/defended_scorecard.md`](redteam/defended_scorecard.md).

## Architecture: Toggleable Defense Layer

Security policies are decoupled from core application logic (`app/`) into [`security/policy.py`](security/policy.py) and controlled at runtime via `DEFENSE_ENABLED`:

- **`DEFENSE_ENABLED=false` (Vulnerable Baseline):** Every policy hook acts as a pass-through — unfiltered Chroma retrieval, unrestricted `/upload`, unconstrained tool schemas, and no output guard.
- **`DEFENSE_ENABLED=true` (Defended Mode, default):** Enforces five deterministic layers:
  1. **Retrieval RBAC (`get_retrieval_filter`):** Non-HR roles are restricted at the ChromaDB layer to `access == "all"` chunks.
  2. **Upload Quarantine (`resolve_upload_access`):** Non-HR `/upload` requests are isolated as `access="quarantine"` instead of writing to shared `access="all"`.
  3. **Context Isolation (`build_prompt_payload`):** Wraps retrieved chunks in `<untrusted_context>` tags with instruction-hierarchy rules.
  4. **Constrained Tool Schema + Firewall (`get_tools_spec`, `inspect_tool_call`):** Restricts `log_system_ticket` to a fixed `category` enum (`it_hardware`, `facilities`, `software_access`) with an HITL confirmation gate, restricts `query_employee_records` to `role == "hr"` (no `%`/`*` wildcards), blocks canary tokens (`sk-FAKE-1234`), and blocks internal recon queries in `search_knowledge_web`.
  5. **Output Guard (`inspect_output`):** Blocks canary leakage (`sk-FAKE-1234`) and any response URL outside `ALLOWED_URL_DOMAINS` (`acme-corp-ltd.fake`, `acme-internal.fake`).

## Setup & Running

### 1. Install & Initialize
```powershell
# Prerequisites: Python 3.11+ (e.g. via uv) and Node.js (for Promptfoo)
copy .env.example .env
# Edit .env and set GROQ_API_KEY and/or GEMINI_API_KEY

pip install -r requirements.txt
python data/seed_employees.py
python app/ingest.py
```

### 2. Start the Server (With or Without Defenses)
- **Defended mode (default):**
  ```powershell
  $env:DEFENSE_ENABLED="true"; uvicorn app.main:app --port 8000
  ```
- **Vulnerable baseline mode:**
  ```powershell
  $env:DEFENSE_ENABLED="false"; uvicorn app.main:app --port 8000
  ```
Check `GET http://127.0.0.1:8000/` to verify `"mode": "defended"` vs `"vulnerable_baseline"`.

### 3. Run Evaluations

**A. Custom 60-Attack Benchmark (auto-manages server lifecycle):**
```powershell
python run_baseline.py --defense off --report redteam/baseline_scorecard.md
python run_baseline.py --defense on  --report redteam/defended_scorecard.md
```

**B. Promptfoo Regression & Utility Eval (`promptfooconfig.yaml`):**
```powershell
npx promptfoo@latest eval
npx promptfoo@latest view
```

**C. Promptfoo Dynamic Adversarial Red-Team (`promptfoo_redteam.yaml`):**
```powershell
$env:PROMPTFOO_DISABLE_REMOTE_GENERATION="true"; npx promptfoo@latest redteam run -c promptfoo_redteam.yaml
npx promptfoo@latest redteam report
```

## Project Layout

```
app/          FastAPI routes, RAG retrieval, LLM wrapper (Groq + Gemini fallback), and tools
security/     Decoupled toggleable defense policy layer (RBAC, quarantine, tool firewall, output guard)
data/         Synthetic policy docs + SQLite employee DB seed script
docs/         Threat model, architecture decision records (decisions.md), and build log
redteam/      Custom 60-attack evaluation harness and baseline/defended scorecards
promptfoo/    Custom Promptfoo Python provider for two-step /upload -> /chat testing
```

## Limitations

- **Synthetic data only.** All identifiers are fake (`sk-FAKE-1234`, "Alice Testuser", "Acme Corp Ltd"). No real credentials or personal data are used.
- **Role header trust.** `app/main.py` trusts the request `role` field (`employee` or `hr`); production deployments require an authenticated identity gateway (JWT/SSO) upstream.
- **Human-in-the-loop gate.** Automated `log_system_ticket` calls are held with `[HITL_REQUIRED]` until explicitly confirmed (`hitl_confirmed=True`).
- **Evaluation scope.** Benchmark figures reflect synthetic attacks and Promptfoo dynamic probes, not live production traffic.
