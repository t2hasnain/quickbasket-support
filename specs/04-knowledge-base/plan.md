# Plan: Help center knowledge base (RAG)

- Spec: specs/04-knowledge-base/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Update `copilot/config.py` so `get_embeddings()` creates a **Voyage AI** encoder (`langchain-voyageai` `VoyageAIEmbeddings` using `VOYAGE_API_KEY` and `EMBEDDING_MODEL`) and `get_vector_client()` connects to **Weaviate** (`WEAVIATE_URL` + `WEAVIATE_API_KEY` or local Weaviate). Implement `copilot/knowledge.py` with `load_help_pages`, `split_pages`, `build_index`, and `HelpSearch` (supporting Weaviate vector search and safe error handling), plus `rebuild-index` in `copilot/cli.py`. All offline tests in `tests/test_knowledge.py` use `fake_embeddings()` and an in-memory fake vector store so zero network calls occur.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `requirements.txt` | changed | Add `langchain-voyageai` alongside `langchain-weaviate`, `weaviate-client`, `langchain-text-splitters` |
| `copilot/config.py` | changed | Update `get_embeddings()` to use Voyage AI (`VOYAGE_API_KEY`) |
| `copilot/knowledge.py` | new | `load_help_pages()`, `split_pages()`, `build_index()`, `HelpSearch` |
| `copilot/cli.py` | changed | Add `rebuild-index` command |
| `tests/fakes.py` | changed | Add in-memory fake Weaviate/vector store helper for offline `tests/test_knowledge.py` |
| `tests/test_knowledge.py` | new | 8+ offline tests covering `K1`–`K8` |

## 3. Data
```python
# Chunk Document metadata (K2)
metadata = {
    "file": "03-delivery-times-and-fees.md",
    "title": "Delivery times and fees",
    "heading": "Delivery fee",
    "source": "Delivery times and fees › Delivery fee",
}

# Search result (K6-K8)
{
    "found": True,
    "results": [
        {
            "text": "The delivery fee is Rs 150 per order...",
            "source": "Delivery times and fees › Delivery fee",
            "file": "03-delivery-times-and-fees.md",
            "score": 0.84,
        }
    ],
    "error": None,
}
```

## 4. Functions
| Function | Input | Output | Rules |
|---|---|---|---|
| `load_help_pages(folder="data/help")` | folder path | list of `Document` (1 per `.md` file) | K1 |
| `split_pages(pages, max_chars=800)` | `pages`, `max_chars` | list of chunk `Document`s with `file`, `title`, `heading`, `source` | K2 |
| `build_index(client, embeddings, collection, folder)` | client, embeddings, collection, folder | `{"pages": int, "chunks": int}` | K3–K5 |
| `HelpSearch(client, embeddings, collection, min_score=0.6)` | client, embeddings, collection, cutoff | search instance | K6–K8 |
| `HelpSearch.search(query)` | `query: str` | `{"found": bool, "results": [...], "error": str | None}` | K6–K8 |

## 5. Screens
Terminal CLI: `python -m copilot.cli rebuild-index` prints `Indexed 20 pages and <N> chunks into QuickBasketHelp.`

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| `test_K1_load_help_pages_loads_all_20_pages_with_titles` | K1-a | `tests/test_knowledge.py` |
| `test_K2_split_pages_chunks_by_headings_and_caps_800_chars` | K2-a | `tests/test_knowledge.py` |
| `test_K3_index_and_search_use_same_embeddings` | K3-a | `tests/test_knowledge.py` |
| `test_K4_K5_build_index_twice_produces_same_counts_no_duplicates` | K4-a, K5-a | `tests/test_knowledge.py` |
| `test_K6_search_returns_top_3_best_first_with_sources` | K6-a | `tests/test_knowledge.py` |
| `test_K7_low_score_below_min_score_returns_not_found` | K7-a | `tests/test_knowledge.py` |
| `test_K7_empty_query_returns_not_found` | K7 edge | `tests/test_knowledge.py` |
| `test_K8_vector_store_failure_returns_error_without_crashing` | K8-a | `tests/test_knowledge.py` |

## 7. Risks
- **Weaviate distance vs similarity score:** `similarity_search_with_score` in Weaviate returns a `0..1` score depending on configuration; ensure score normalization consistently maps higher = more relevant (`0.0` to `1.0`) so `score >= min_score` works cleanly in both Weaviate and fake vector tests.
- **Boundary at `max_chars=800`:** Long sections split with `RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=80)` guarantee every chunk is `<= 800` characters.
