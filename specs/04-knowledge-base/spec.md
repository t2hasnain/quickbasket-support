# Spec: Help center knowledge base (RAG)

- Feature: 04 Help center knowledge base
- Status: Checked

> A spec says WHAT and WHY. Do not write code, file names or libraries here.

## 1. Goal
QuickBasket's customer assistant must answer policy and help questions using only the 20 official help center pages rather than guessing, by chunking those pages, encoding them into vectors with Voyage AI, storing and indexing them in Weaviate, and returning the top matching sections with sources.

## 2. User stories
- As a customer, I want accurate answers about delivery fees, refund windows, and payment methods with the exact help page source cited, so that I can trust the reply.
- As a support lead, I want weak or unrelated search results (like "Do you have a shop in Lahore?") to return `"not found"` instead of low-quality guesses, so that the assistant never invents store policies.
- As a developer, I want a rebuild command that cleanly refreshes the vector collection without creating duplicate chunks, and safe error handling if the vector database cannot be reached.

## 3. Rules
- K1: The Markdown files in `data/help/` are the sole source for help answers. Each file has a page title (`#` heading) and sections (`##` headings).
- K2: Help pages are split into chunks at `##` section headings. Any section longer than 800 characters is split further into chunks of at most 800 characters with a small overlap. Every chunk keeps its `file`, `title`, `heading`, and `source` (`"Title › Heading"`).
- K3: Every chunk is encoded into a vector using the configured Voyage AI embedding model (`EMBEDDING_MODEL`), and every search query uses the exact same embedding model.
- K4: Chunks and their embeddings are stored in the configured Weaviate collection (`WEAVIATE_COLLECTION`), using Weaviate Cloud when `WEAVIATE_URL` is set or local Weaviate when empty.
- K5: Rebuilding the index deletes the existing collection if present, recreates it with the configured vector setup, stores every chunk, and prints the counts of pages and chunks. Running rebuild twice yields the exact same counts (no duplicates).
- K6: Searching the help center returns up to 3 best-matching chunks (highest score first), each containing `text`, `source` (e.g. `"Delivery times and fees › Delivery fee"`), `file`, and `score`.
- K7: When even the top result scores below `MIN_SCORE` (default `0.6`), search returns `found=False` (`"not found"`) with an empty results list instead of weak matches.
- K8: If Weaviate or the embedding service cannot be reached, search returns `found=False` with a clear `error` message and never crashes.

## 4. Acceptance criteria
- K1-a: Given `data/help/` has 20 Markdown files including `03-delivery-times-and-fees.md` (`# Delivery times and fees`), when pages are loaded, then 20 pages are returned with `file` and `title` metadata.
- K2-a: Given `08-refund-time-limits.md` (`# Refund time limits` with `## Fresh items`, `## Grocery and household items`, `## Electronics`, `## How we count days`) and a synthetic 1,500-character section, when split with `max_chars=800`, then every chunk is at most 800 characters and keeps `source` like `"Refund time limits › Fresh items"`.
- K3-a: Given the configured Voyage AI embedding model (or fake embeddings in tests), when indexing and searching, then both use the exact same embedding instance.
- K4-a / K5-a: Given `build_index` runs twice on the 20 help pages, when inspected, then both runs return `pages=20` and the identical `chunks` count with no duplicate objects in the collection.
- K6-a: Given the indexed help center, when searching `"How much is delivery?"`, then `found=True`, at most 3 results are returned best-first, and the top source is from `03-delivery-times-and-fees.md` (`"Delivery times and fees › Delivery fee"`).
- K7-a: Given a query whose best similarity score is below `0.6` (e.g. `"Do you have a shop in Lahore?"`), when searched, then `found=False` and `results=[]`.
- K8-a: Given Weaviate raises a connection error during search, when `HelpSearch.search` runs, then it does not crash and returns `found=False`, `results=[]`, and a clear non-empty `error` string.

## 5. Edge cases
- Empty or whitespace-only query (`""` or `"   "`): returns `found=False`, `results=[]`, without crashing.
- A help file with no `##` headings: keeps the page title as its fallback heading (`"Title › Title"` or `"Title"`).
- Score exactly equal to `MIN_SCORE` (`0.6`): accepted (`score >= min_score`); `0.599` is rejected (`found=False`).

## 6. Not included
- Keyword/BM25 hybrid search (Phase 2 Bonus)
- Uploading new help pages from the web UI

## 7. Questions and client answers
| Question | Client's answer |
|---|---|
| Which embedding encoder and vector database are used? | Voyage AI (`VOYAGE_API_KEY`) as the encoder and Weaviate (`WEAVIATE_URL`, `WEAVIATE_API_KEY`) as the vector store & similarity search engine. |
| Do unit tests call Voyage AI or Weaviate Cloud? | Never — tests use `fake_embeddings()` and an in-memory/mock vector store. |

## 8. Change log
- v1 (2026-12-22): first version for Phase 2 Feature 4 using Voyage AI + Weaviate
