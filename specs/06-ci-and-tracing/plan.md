# Plan: Tracing (LangSmith) and GitHub test check (S8)

- Spec: specs/06-ci-and-tracing/spec.md

> A plan says HOW. Do not add new rules here. If a rule is missing, add it to the spec first.

## 1. Approach
Add `.github/workflows/tests.yml` using `actions/checkout@v4` and `actions/setup-python@v5` (Python 3.12 with pip cache) to install `requirements.txt` and run `python -m pytest -v` with `LANGSMITH_TRACING=false` and no API keys. For LangSmith tracing, ensure `load_dotenv()` in `copilot/config.py` loads `LANGSMITH_TRACING` and `LANGSMITH_API_KEY` from `.env` before `get_model()` / `build_agent()` runs.

## 2. Files
| File | New or changed | What it does |
|---|---|---|
| `.github/workflows/tests.yml` | new | Runs `pip install -r requirements.txt` and `python -m pytest -v` on every push and PR without API keys |
| `.env.example` | existing | Already documents `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY=` |

## 3. Data
No persistent data files added.

## 4. Functions
None (declarative GitHub Actions workflow + environment-driven LangChain/LangSmith tracing).

## 5. Screens
- GitHub Actions green check badge on commits and pull requests.
- LangSmith web trace view for 1 blocked attack and 1 refund chat (captured as screenshots for Answer Sheet).

## 6. Test plan
| Test name | Checks criterion | Test file |
|---|---|---|
| `test_ci_workflow_yaml_exists_and_has_no_secrets` | S8-a | `tests/test_setup.py` |

## 7. Risks
- `requirements.txt` missing any bonus package (like `fastapi` or `httpx` once Bonus 3 is added): keep `requirements.txt` updated whenever a new dependency is installed so CI stays green.
