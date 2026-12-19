# Tasks: Client change card (refund rule update)

- Plan: specs/05-change-card/plan.md

> Each task takes 30 minutes or less. Write tests before code. Tick [x] only when the check passes.

- [ ] 1 (CC-1): Fill exact change-card rule in `specs/05-change-card/spec.md` and add `Change log` line | Files: `specs/05-change-card/spec.md` | Done when: spec status is `Checked` and committed before code
- [ ] 2 (CC-1): Write/update failing boundary tests in `tests/test_store.py` | Files: `tests/test_store.py` | Done when: new tests fail against old rule
- [ ] 3 (CC-1): Update `Store.check_refund` in `copilot/store.py` | Files: `copilot/store.py` | Done when: all `test_store.py` and `test_guardrails.py` tests pass
- [ ] Last: run `python -m pytest`, set `specs/05-change-card/spec.md` status to `Done` | Done when: all tests are green
