# Tasks: Help center knowledge base (RAG)

- Plan: specs/04-knowledge-base/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [x] 1 (K1–K8): Add `langchain-voyageai`, update `get_embeddings()` in `copilot/config.py` for Voyage AI, and add fake vector store helper in `tests/fakes.py` | Files: `requirements.txt`, `copilot/config.py`, `tests/fakes.py` | Done when: `test_phase2_setup.py` passes offline
- [x] 2 (K1–K8): Write 8 failing offline tests in `tests/test_knowledge.py` | Files: `tests/test_knowledge.py` | Done when: pytest runs and fails before `copilot/knowledge.py` exists
- [x] 3 (K1–K8): Implement `load_help_pages`, `split_pages`, `build_index`, and `HelpSearch` in `copilot/knowledge.py` | Files: `copilot/knowledge.py` | Done when: all 8 tests in `tests/test_knowledge.py` pass
- [x] 4 (K5): Add `rebuild-index` subcommand to `copilot/cli.py` | Files: `copilot/cli.py` | Done when: `python -m copilot.cli rebuild-index` runs cleanly against Weaviate + Voyage AI
- [x] Last: run `python -m pytest`, set `specs/04-knowledge-base/spec.md` status to `Done` | Done when: all tests are green
