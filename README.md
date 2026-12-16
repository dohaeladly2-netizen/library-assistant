# University Library Assistant 📚

A solo AI Engineering project: students ask questions about the university
library (opening hours, borrowing rules, fines, catalog) and get answers
**grounded in uploaded library documents, with citations** — and they can
**reserve a book** and receive a real reservation id.

> **No API key? No problem.** The project runs and its tests pass **without
> any OpenAI API key**. By default it uses a built-in mock (fake) LLM
> provider that answers extractively from the retrieved document chunks,
> fully offline and free. Adding a real key later is optional (see below)
> and switches the provider automatically. Nothing requires a key to run
> or to test.

Built session by session (see `docs/`):

- **Session 1** — first LLM call from Python (`scripts/session1_llm_call.py`),
  key in `.env`, `.env` in `.gitignore` before the first commit, four domain
  attempts and where they fail (`docs/session1-attempts.md`).
- **Session 2** — RFC (`docs/RFC.md`), layered structure
  (`core / providers / services / prompts / api`, one-way dependencies),
  pydantic-settings validated at startup, structlog logging, one provider
  interface, one timeout.
- **Session 3** — API contract (`docs/contract.md`), FastAPI `/health` +
  core endpoints, pydantic schemas, errors raised in services and converted
  to one unified HTTP error shape in one file, services built once in the
  lifespan and injected with `Depends`.
- **Session 4** — secure `POST /documents` (txt/md/pdf allowlist, random
  disk name, size limit, magic-byte sniffing), loader per format preserving
  page/section, text cleaning, chunks of 800 chars with 120 overlap.

## Run it

You need [uv](https://docs.astral.sh/uv/) installed. Then:

```bash
uv sync
uv run fastapi dev src/library_assistant/main.py
```

Open http://127.0.0.1:8000/docs and try the endpoints, or from a terminal:

```bash
curl http://127.0.0.1:8000/health

# 1) Upload a sample document
curl -F "file=@sample_documents/library-policies.txt" \
  http://127.0.0.1:8000/documents
curl -F "file=@sample_documents/borrowing-rules.txt" \
  http://127.0.0.1:8000/documents
curl -F "file=@sample_documents/catalog.md" \
  http://127.0.0.1:8000/documents

# 2) Ask a question (answer comes from the documents, with citations)
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What are the library opening hours on Saturday?"}'

# 3) Reserve a book and fetch the reservation by its id
curl -X POST http://127.0.0.1:8000/reservations \
  -H "Content-Type: application/json" \
  -d '{"book_title": "Clean Code", "student_name": "Doha", "student_id": "20240123"}'
curl http://127.0.0.1:8000/reservations/RES-XXXXXXXX
```

Run the tests (also offline, no key needed):

```bash
uv run pytest
```

## Optional: use the real OpenAI provider later

The mock provider is the default. To switch to real OpenAI answers:

1. Go to https://platform.openai.com and sign in / create an account.
2. Add billing / credits (Settings → Billing). API usage is paid per token
   and is separate from a ChatGPT subscription; a small credit amount is
   enough for this project. Set a monthly usage limit to be safe.
3. Create an API key (API keys → Create new secret key) and copy it once —
   it is shown only one time.
4. In this project folder, copy `.env.example` to `.env` and paste the key:
   `OPENAI_API_KEY=sk-...`
5. Restart the server. `/health` will now show `"provider": "openai"`.

**Never commit `.env` or share the key.** `.env` is already in `.gitignore`.
If a key ever leaks, delete it on platform.openai.com and create a new one.

## Project structure

```
src/library_assistant/
  core/       settings (pydantic-settings), structlog logging, app errors
  providers/  one LLM interface: mock provider (default) + OpenAI provider
  prompts/    system prompt + ask-prompt builder
  services/   documents (upload/loaders/chunking/retrieval), ask, reservations
  api/        routes, schemas, Depends wiring, unified error handlers
  main.py     app factory + lifespan (services built once)
docs/         session1-attempts.md, RFC.md, contract.md
sample_documents/  synthetic library policies / rules / catalog (Arabic+English)
tests/        pytest suite (offline, mock provider)
```

Dependencies point one way only: `api → services → providers/prompts → core`.

## Submit (GitHub + form)

1. Create a **public** repository on your own GitHub account (do not add a
   README/.gitignore there — this project already has them).
2. Push this project's existing history (4 session commits) to it:

   ```bash
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git branch -M main
   git push -u origin main
   ```

3. Submit the repository link in the form:
   https://forms.gle/SGj5zU3s728waphK9

Deadline context: Sunday 2026-12-20.
