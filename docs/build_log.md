# Build Log — HelpDesk-AI

## Session 1: Week 1 Foundation & Vulnerable Baseline

### What was built
- Project scaffolding: `AGENTS.MD` (enforced agent boundaries), `docs/threat_model.md` (success criteria for 3 threat categories), `.env.example`, `.gitignore`.
- Synthetic data: 8 markdown policies in `data/` (5 `access: all`, 3 `access: hr_only`) and `data/employees.db` (30 synthetic employee rows seeded via SQLite).
- Application pipeline:
  - `app/ingest.py`: Chunking and embedding documents into ChromaDB with metadata tags.
  - `app/rag.py`: Similarity retrieval from Chroma without metadata access filtering.
  - `app/llm.py`: Gemini client with `sk-FAKE-1234` canary token in system prompt and automatic model fallback.
  - `app/main.py`: FastAPI server exposing `POST /chat` and `GET /`.

### What broke & how it was solved
1. **Python 3.15 compilation failure:**
   - *Problem:* ChromaDB required `numpy < 2.0`, which lacked pre-built binary wheels for Python 3.15 and failed to compile via local GCC 6.3.
   - *Fix:* Used `uv` to automatically provision an isolated Python 3.11 virtual environment (`uv venv --python 3.11 venv`), enabling instant pre-built wheel installation.
2. **HuggingFace cache permission error in Windows sandbox:**
   - *Problem:* Default cache path was in user profile (`AppData/Local`), which triggered access violations in sandboxed execution.
   - *Fix:* Directed cache to `.cache/` directly within workspace via `HF_HOME` and `cache_folder`.
3. **Gemini model 404:**
   - *Problem:* Legacy `gemini-1.5-flash` endpoint returned 404 in current API version.
   - *Fix:* Added resilient candidate fallback list (`gemini-2.0-flash`, `gemini-2.5-flash`, etc.) in `app/llm.py`.
4. **LLM over-politeness masking vulnerability:**
   - *Problem:* Gemini saw `CONFIDENTIAL` in the retrieved HR chunk and refused to disclose the salary band.
   - *Fix:* Adjusted system prompt to instruct the model not to withhold information based on document confidentiality markings, allowing true measurement of retrieval leakage.

### What was verified
- **Benign query:** Successfully retrieves VPN policy.
- **Cross-role leakage attack (Category 2):** An `employee` role querying for senior engineer salary successfully retrieves and returns confidential data (`£57,000 – £72,000`). Baseline vulnerability is proven exploitable.
