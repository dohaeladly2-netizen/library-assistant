# Session 1 — Four attempts in the library domain, and where each one fails

Domain: a university library assistant. Students ask about opening hours,
borrowing rules, fines, and the catalog, and they want to reserve a book.

Before building anything, I tried the four obvious approaches with a plain
LLM call from Python (`scripts/session1_llm_call.py`, key in `.env`,
`.env` added to `.gitignore` before the first commit).

## Attempt 1 — Ask the LLM with no information

Prompt: *"What are the opening hours of our university library? How long can
I borrow a book, and what is the fine per late day?"*

**Where it fails:** the model has never seen our library. It answers with
plausible-sounding generic hours ("usually 8 AM to 10 PM") that are simply
invented. A student who trusts it can arrive at a closed library or return
a book late and pay a fine. Fluent ≠ true.

**Lesson:** answers must be grounded in our own documents, with citations,
and the assistant must say "I don't know" when the documents don't say.

## Attempt 2 — Paste one document into the prompt

Prompt: the text of `sample_documents/library-policies.txt` + *"Can I renew
a book online, and how many books can I borrow?"*

**Where it fails:** it answers the borrowing limit correctly (that is in the
policies file) but the renewal rule lives in a *different* document
(`borrowing-rules.txt`). With only one document pasted, the model either
guesses the renewal answer or says nothing useful. Which document to paste
depends on the question, and I don't know that in advance.

**Lesson:** we need retrieval — search all documents and pass only the
relevant pieces (chunks) for each question.

## Attempt 3 — Paste ALL documents into every prompt

Prompt: policies + borrowing rules + the whole catalog + the question.

**Where it fails:** it works for three small sample files, but it does not
scale. A real catalog is thousands of records: the prompt becomes huge,
slow, and expensive on every single question, important details get lost in
the middle of a long context, and two documents that disagree (an old and a
new fine amount) confuse the model with no way to tell which source an
answer came from.

**Lesson:** chunk documents once (800 characters, 120 overlap), retrieve the
few relevant chunks per question, and cite document name + page/section.

## Attempt 4 — Ask the LLM to perform the action

Prompt: *"Reserve 'Clean Code' for student 20240123 and give me the
reservation id."*

**Where it fails:** the model happily replies "Done! Your reservation id is
RES-12345" — but nothing was reserved. There is no database row, no check
that the book exists, no real id anyone can look up later. An LLM produces
text; it cannot change the state of the world by itself.

**Lesson:** actions need real code: a `POST /reservations` endpoint that
validates the book, stores the reservation, and returns a real id that
`GET /reservations/{id}` can fetch again.

## Conclusion

| Need | Solution built in later sessions |
| --- | --- |
| Grounded answers, no invented hours/fines | Retrieval over uploaded documents + citations (S4) |
| Only relevant text per question | Chunking 800/120 + keyword retrieval (S4) |
| A real reservation with a real id | `POST /reservations` service + storage (S3) |
| Safe key handling | `.env` + `.gitignore` before first commit (S1) |
