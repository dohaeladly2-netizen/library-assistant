# RFC — University Library Assistant

## Problem

Students repeatedly ask the library front desk the same questions: opening
hours, how many books they can borrow, renewal rules, late fines, and
whether a book is in the catalog. The answers exist in library documents,
but students cannot search them easily, and a plain LLM invents plausible
but wrong hours and fines (see `docs/session1-attempts.md`). Students also
want to reserve a book and get a real reservation id they can show at the
desk — something an LLM alone cannot do, because it only produces text.

## Goals

1. Answer student questions **only from uploaded library documents**, with a
   citation (document name + page/section) for every answer.
2. Say "not found in the library documents" instead of inventing an answer.
3. Let a student reserve a catalog book and receive a real, look-up-able
   reservation id.
4. Run and be testable **offline with no API key** (mock provider), and use
   OpenAI automatically when a key is provided.
5. Accept document uploads safely (type allowlist, size limit, content
   sniffing) so staff can add policies/catalog files.

## Non-goals

- No user accounts, login, or student authentication (student id is typed).
- No real library-system integration; reservations live in memory and are
  lost on restart. A database is future work.
- No payments for fines, no email/SMS notifications.
- No vector database / embeddings yet; retrieval is simple keyword scoring.
- No frontend UI; the API (with FastAPI `/docs`) is the interface.

## Requirements (each with its source)

| # | Requirement | Source |
| --- | --- | --- |
| R1 | LLM called from Python via the `openai` client; key in `.env`; `.env` in `.gitignore` before the first commit | TA Session 1 |
| R2 | Four domain attempts documented with where each fails | TA Session 1 |
| R3 | This RFC: problem, goals, non-goals, sourced requirements, constraints, who can be harmed | TA Session 2 |
| R4 | Layers `core / providers / services / prompts` (+ `api`) with one-way dependencies | TA Session 2 |
| R5 | Settings via pydantic-settings, validated at startup | TA Session 2 |
| R6 | Structured logs with structlog, no `print` in app code | TA Session 2 |
| R7 | One LLM provider interface, one timeout | TA Session 2 |
| R8 | Contract table: endpoint, method, every status code (`docs/contract.md`) | TA Session 3 |
| R9 | FastAPI `/health` + core endpoints; pydantic schemas validate input | TA Session 3 |
| R10 | Errors raised in services; one file converts them to a unified HTTP error shape | TA Session 3 |
| R11 | Services built once in the app lifespan and injected with `Depends` | TA Session 3 |
| R12 | `POST /documents`: allowlist txt/md/pdf, random disk name, size limit, magic-byte sniffing (reject wrong extension/content) | TA Session 4 |
| R13 | One loader per format, preserving page (PDF) / section (md/txt headings) | TA Session 4 |
| R14 | Clean text, then chunk at 800 characters with 120 overlap | TA Session 4 |
| R15 | `POST /ask` answers from retrieved chunks with citations | Student need (grounded answers) |
| R16 | `POST /reservations` returns a reservation id; `GET /reservations/{id}` fetches it | Student need (real action) |
| R17 | Works with no OpenAI key yet (mock provider default) | Project constraint (no key / billing yet) |
| R18 | Arabic and English questions/documents both supported | Student need (bilingual university) |

## Constraints

- Deadline: Sunday 2026-12-20. Solo project, small scope on purpose.
- No OpenAI API key yet → mock provider is the default; the real provider
  activates only when `OPENAI_API_KEY` is set in `.env`.
- Python + `uv` for dependency management; FastAPI for the API.
- Sample documents are synthetic (invented hours/fines/catalog) — they are
  demo data, not the real library's rules.
- In-memory storage only; restarting the server clears documents and
  reservations (uploaded files remain on disk under `data/uploads/`).

## Who can be harmed, and how we reduce it

- **Students** could act on a wrong answer (arrive when closed, return a
  book late, pay a fine). Mitigation: answers come only from retrieved
  document chunks, always with citations, and the assistant refuses when
  the documents don't contain the answer.
- **Students** could believe a book is reserved when it is not. Mitigation:
  reservations are created by real service code with a stored id that can
  be fetched again; unknown book titles are rejected with 404.
- **Library staff** could be flooded with fake reservations or malicious
  uploads. Mitigation: upload allowlist + magic-byte sniffing + size limit
  + random disk names; reservations require a known catalog title. (Rate
  limiting and auth are future work, listed as non-goals for now.)
- **The developer (me)** could leak an API key and be billed for abuse.
  Mitigation: key only in `.env`, `.env` git-ignored before the first
  commit, `.env.example` contains no secret, key never logged.
- **Arabic-speaking students** could get worse answers than English
  speakers. Mitigation: sample documents and retrieval handle Arabic text;
  the prompt tells the model to answer in the question's language.

## Architecture (one-way dependencies)

```
api  ──►  services  ──►  providers  ──►  core
              │                              ▲
              └────►  prompts                │
              └──────────────────────────────┘
core imports nothing from the other layers.
prompts imports nothing internal.
providers depend on core only (settings, logging).
services depend on core, providers (interface), prompts. Never on api/HTTP.
api depends on services + core; it is the only layer that knows HTTP.
```

- `core/` — settings (pydantic-settings), structlog logging, app errors.
- `providers/` — the one LLM provider interface; mock provider (default,
  offline) and OpenAI provider (when a key exists), one timeout.
- `prompts/` — system prompt + ask-prompt builder.
- `services/` — document upload/loaders/chunking/retrieval, ask, reservations.
  Business rules and error raising live here.
- `api/` — FastAPI routes, pydantic schemas, `Depends` wiring, and the one
  error-handler file that converts service errors to HTTP.

Services are built **once** in the FastAPI lifespan and injected into routes
with `Depends`, so every request shares the same document/reservation state.

## API contract

See `docs/contract.md` for the full endpoint/method/status-code table.
Unified error shape for every error response:

```json
{"error": {"code": "not_found", "message": "...", "details": {}}}
```
