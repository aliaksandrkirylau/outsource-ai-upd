# Setup changelog

What changed in this setup and why. Append-only, newest at the bottom. Entry: `### YYYY-MM-DD: <what>`, then `Why:`, `Files:`, `Test:`.

### 2026-12-26: the personal variant

Why: small own projects from a spec, without a customer and without a team, need speed and one checkpoint; the solo variant asks twice per task and keeps a knowledge base for a customer. Built from `main` after the fixes of the same day (Windows, receipts, risk levels). Reasons with numbers: `guide/lessons.md`.
Files: everything; from `main` came the commit check, `py.sh`, `checks.py`, `kb_section.py`, `setup_check.py`, `systematic-debugging`, `verification-before-completion`.
Test: `sh .claude/scripts/py.sh .claude/scripts/setup_check.py` reports no ERROR; a run of `/build` on a small spec ends with `Stage: finished` and a pushed `main`.
