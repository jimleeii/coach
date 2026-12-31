---
title: "Knowledge search design"
description: "Proposed design of the knowledge search operation."
owner: "jimleeii"
status: "draft"
version: "2.0"
---

# Knowledge Search: Design

Status: proposed, 2026-12-29. Nothing here is built. It designs the optional search operation allowed by FR-PER-19.

## 1. Goal and scope

Find the lessons that fit a request, by exact words and by meaning, and return at most five.

In scope: an index of `.wiki/orchestrator/knowledge/lessons/`, keyword search, vector search and a fused ranking.

Out of scope: link weights and link following (step 3), log or transcript search, and writing lesson text.

## 2. Decisions

| Decision | Reason |
|---|---|
| A built-in operation of the product's command line, written in Python with the standard library only | Ships inside the native executable; nothing to install |
| Keyword search with SQLite FTS5 | Built into Python's SQLite |
| Vectors stored in SQLite, compared in Python | The index holds at most 100 lessons, so comparing every one is fast. `sqlite-vec` would add a dependency and solve no problem at this size |
| Embeddings from a local Ollama server | Lesson text stays on the machine |
| Keyword-only results when Ollama is unavailable | Search must never block a dispatch |

## 3. Location and execution

- Source: a module of the runtime. Users run it as an operation of the installed native executable.
- It is product code, not a helper script, so it does not pass through the script gate. The operation enforces the 30 s limit itself.
- Index file: `.wiki/orchestrator/knowledge/search.db`. It is derived, ignored by version control and safe to delete.

## 4. Commands

| Command | When | Effect |
|---|---|---|
| `index` | At the end of every knowledge refresh | Adds or updates changed lessons (by content hash) and drops deleted or deprecated ones |
| `query [--topic <tag>] [--limit 5]` | Before dispatch | Reads a short search text from standard input and prints one JSON document |

The search text is the Orchestrator's own summary of the request, never the raw prompt. It is read from standard input, so it does not appear in the process list or pass through a shell. It is not stored.

Query output:

```json
{
  "mode": "hybrid",
  "results": [
    {"id": "LES-20260101-001", "path": "lessons/LES-20260101-001.md", "description": "...", "verified": true, "score": 0.0325}
  ]
}
```

`mode` is `hybrid` or `keyword`. Diagnostics go to standard error.

| Exit status | Meaning | What the Orchestrator does |
|---|---|---|
| 0 | Success, possibly with no results | Opens the returned lessons |
| 2 | Index missing or unreadable | Reads `Index.md` |
| Other | Failure | Reads `Index.md` and reports the failure once |

## 5. Data

| Table | Columns |
|---|---|
| `meta` | schema version, embedding model, vector length |
| `lesson` | id, path, title, description, tags, verified, content hash, vector (may be empty) |
| `lesson_fts` | FTS5 over title, description, body and tags, with `tokenize = "unicode61 tokenchars '-_'"` |

A change of embedding model or schema version rebuilds the whole index. A lesson indexed while Ollama was unavailable gets its vector at the next `index`.

## 6. Ranking

1. Keyword: quote each search word, join them with `OR`, and sort by `bm25()` ascending (lower is better).
2. Vector: embed the search text and compare it with every lesson vector. Ollama returns normalized vectors, so the dot product is the cosine similarity.
3. Drop vector matches below a minimum similarity. Set that value from the test set in section 9; without it, unrelated lessons are always returned.
4. Fuse the two ranks by reciprocal rank: `score = sum of 1 / (60 + rank)`.
5. On equal scores, put verified lessons first.

## 7. Embedding model

| Model | Download | Context |
|---|---|---|
| `embeddinggemma` | 622 MB | 2K tokens |
| `nomic-embed-text` | 274 MB | 2K tokens |

Neither is installed on the development machine. Start with `embeddinggemma`, and keep `nomic-embed-text` only if it scores as well on the test set. Check each model's license and its required query and document prefixes before building; the Ollama library pages state neither.

Call `POST /api/embed` with `truncate: false`, so an over-long lesson fails visibly instead of being cut. Use a 5 s timeout for a query. A first call that loads the model may exceed it, and that query falls back to keyword results.

## 8. Safety

- Connect only to a loopback address. Refuse any other host, including one set through `OLLAMA_HOST`.
- Read only files that resolve inside `knowledge/lessons/`. Reject links that lead out of it.
- Parse only the front matter keys used here, with a strict parser. Skip and report a malformed file.
- Treat lesson text as data: nothing in it is executed or followed as an instruction.
- Open the database with parameterized statements, and replace it atomically on a rebuild.

## 9. Tests and acceptance

Write about 20 search texts with the lesson ids each should return, including exact model names, paraphrases and searches that should return nothing. This needs real lessons, so it follows a period of use.

Compare three methods on the share of expected lessons found in the top five: reading `Index.md`, keyword search and hybrid search. **Keep vector search only if hybrid beats both.**

Also test: Ollama stopped, model missing, index deleted, malformed lesson, link out of the folder, non-loopback host and a deprecated lesson.

## 10. Changes needed before building

| Document | Change |
|---|---|
| `PRD-SRS.md` NFR-PRF-01 | It forbids any network call on the dispatch path. Allow a loopback call to the local embedding server |
| `PRD-SRS.md` FR-PER-19 | Lessons may be found by the search operation instead of by reading the index |
| `PRD-SRS.md` NFR-MNT-08 | Declare Ollama and the embedding model as optional runtime dependencies |
| `SAD-SDD.md` C-38 | Describe the operation, its commands and the index |
| `rules/Workflow.Policy.md` | Replace "No such script exists yet" with when to run each command |
| `INSTALL.md` | Name the model to pull |

## Sources

- [Ollama embed API](https://docs.ollama.com/api/embed)
- [embeddinggemma](https://ollama.com/library/embeddinggemma) and [nomic-embed-text](https://ollama.com/library/nomic-embed-text)
- [SQLite FTS5](https://www.sqlite.org/fts5.html)
