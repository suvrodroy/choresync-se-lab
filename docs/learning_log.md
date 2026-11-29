# ChoreSync Learning Log

## 2026-11-29 — Environment & Repository Initialization

- Verified system toolchain (`git 2.45.1`, Python 3.13.5 native Windows CPython via `py` launcher alongside MSYS2 Python 3.14.7, Google Chrome, and Brave Browser; `gh` CLI not installed).
- Created the `choresync-se-lab` workspace and initialized a Git repository with `main` as the default branch.
- Set up the `.venv` virtual environment and installed core web and testing dependencies (`fastapi[standard]`, `jinja2`, `pytest`, `pytest-cov`, `httpx`, `selenium`), freezing versions into `requirements.txt`.
- Added `.gitignore`, `README.md`, and this learning log to establish a clean baseline before starting TDD feature branches.
