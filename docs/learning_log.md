# ChoreSync Learning Log

## 2026-11-29 — Environment & Repository Initialization

- Verified system toolchain (`git 2.45.1`, Python 3.13.5 native Windows CPython via `py` launcher alongside MSYS2 Python 3.14.7, Google Chrome, and Brave Browser; `gh` CLI not installed).
- Created the `choresync-se-lab` workspace and initialized a Git repository with `main` as the default branch.
- Set up the `.venv` virtual environment and installed core web and testing dependencies (`fastapi[standard]`, `jinja2`, `pytest`, `pytest-cov`, `httpx`, `selenium`), freezing versions into `requirements.txt`.
- Added `.gitignore`, `README.md`, and this learning log to establish a clean baseline before starting TDD feature branches.

## 2026-11-29 — Users, Groups, Composite Chores & OpenAPI Schema Design

- Followed strict Red-Green TDD on `feature/users-and-chores`: committed stub modules and 15 failing unit tests (`MagicMock` repositories) before implementing business logic and SQLite persistence.
- Implemented the **Composite** pattern (`ChoreComponent`, `SingleChore`, `CompositeChore`) so parent chores dynamically aggregate `total_points()` and compute `is_completed()` from nested sub-chores.
- Structured Pydantic v2 request/response contracts in `app/schemas.py` using explicit `response_model` bindings on every FastAPI route, field-level `Field(..., description=..., examples=[...])` metadata, and `ConfigDict(json_schema_extra={"example": ...})` payloads—plus recursive `ChoreSummaryResponse.model_rebuild()` for nested sub-chores.
- Documented endpoint `tags`, `summary`, `description`, and typed `400`/`404` `ErrorResponse` models in `app/routers/users.py`, `app/routers/chores.py`, and `app/main.py` (`OPENAPI_TAGS`) so Swagger UI displays accurate contracts and error schemas.

## 2026-11-29 — PR Review Revision (Cycle Detection) & Multi-Branch Merge Resolution

- **PR Review Revision (`feature/dependency-engine`)**: Added unit tests for self-cycles (`A -> A`), direct cycles (`A -> B -> A`), and transitive cycles (`A -> B -> C -> A`), then implemented BFS prerequisite graph traversal (`_creates_cycle` using `collections.deque`) in `ChoreService.add_dependency` raising `CircularDependencyError` (mapped to HTTP `400 Bad Request`).
- **Multi-Branch Merge Conflict Resolution (`feature/activity-observer`)**:
  - Merged `origin/main` (Module 3 dependency engine) into `feature/activity-observer`, resolving schema and SQLite table conflicts in `app/database.py` (`chore_dependencies` + `activity_logs`) and `app/schemas.py`.
  - Merged `origin/feature/leaderboard-strategy` (Module 4 Strategy pattern), resolving conflicts in `app/main.py` (retaining both `stats.router` and `activity.router` with their OpenAPI tags), `app/schemas.py` (retaining `ActivityLogResponse`, `ChoreDependency*`, and `Leaderboard*` schemas), and `README.md` (preserving both bullet points under `## Implemented Modules`).
- Verified all unit tests across all 5 modules pass together after conflict resolution.

## 2026-11-29 — Jinja2 Web UI, Headless Selenium E2E & GitHub Actions CI

- Built the server-rendered Jinja2 dashboard (`app/templates/index.html` + `app/routers/web.py`) using Post-Redirect-Get (`303 See Other`) forms, marked `include_in_schema=False` so Swagger `/docs` remains dedicated to the REST API.
- Verified `app/database.py` resolves `DB_PATH` dynamically via `os.environ.get("DB_PATH", "choresync.db")` per connection/initialization, enabling isolated temporary SQLite databases for E2E tests.
- Configured headless Chrome Selenium E2E tests (`tests/e2e/test_ui.py` with `--headless=new`, `--no-sandbox`, `--disable-dev-shm-usage`) spinning up a live `uvicorn` server on `127.0.0.1:8765` in a background thread.
- Added GitHub Actions CI (`.github/workflows/ci.yml`) on Python 3.12 with `browser-actions/setup-chrome@v1` to run unit tests with branch coverage (`--cov=app --cov-branch`) and headless Selenium E2E tests automatically on pushes and PRs to `main`.
