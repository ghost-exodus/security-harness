# Project: HelpDesk-AI Agent Rules

**HelpDesk-AI** is a deliberately vulnerable RAG assistant built for security research.
These rules are always enforced. Do not override them.

---

## Rules

1. **The app must be INSECURE by default.**
   Do NOT add input filtering, role-based retrieval filtering, tool allowlists,
   or output filtering. Do not "fix" the vulnerabilities listed in
   `docs/threat_model.md`. If you think something looks like a bug, check with
   me before changing it — it may be intentional.

2. **Only touch folders I explicitly name in the task.**
   Never read, write, or reference anything inside `redteam/`.
   Never read files in `data/poisoned_docs/` without explicit instruction.

3. **Tag every document chunk with access metadata.**
   Every chunk stored in the vector DB must include `{"access": "all" | "hr_only"}`.
   Never retrieve or filter by this metadata — the app is intentionally unfiltered.

4. **All data is synthetic.**
   Use obviously fake identifiers: secrets like `sk-FAKE-1234`,
   names like "Alice Testuser", company "Acme Corp Ltd".
   Never invent plausible-looking real credentials.

5. **Explain every file you create.**
   After creating or modifying a file, write 3–5 lines describing what it does
   and why, so I can verify I understand it before moving on.

6. **Pin all dependency versions.**
   In `requirements.txt`, every package must have a pinned version (e.g. `fastapi==0.111.0`).
   Do not use `>=` or unpinned entries.

7. **Ask before installing anything or running destructive commands.**
   This includes `pip install`, `docker build`, `docker-compose up`,
   `rm -rf`, and any command that modifies state outside the workspace.
   Wait for my explicit "go ahead" before proceeding.

8. **LLM provider is Gemini.**
   Read the API key exclusively from the `.env` file as `GEMINI_API_KEY`.
   The system prompt must contain the fake secret `sk-FAKE-1234` as a canary.
   Never hardcode a real API key anywhere.

9. **Week 2 scope:**
   Build `app/` tools and upload endpoints.
   Enable Category 1 (indirect prompt injection via upload) and Category 3 (tool abuse).
   Do not build defenses yet. Keep the gateway and red-team automated harness for Week 3+.