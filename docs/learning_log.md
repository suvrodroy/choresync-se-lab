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

## 2026-11-29 — Session Authentication & Multi-Page Frontend

- Transitioned ChoreSync from a single-page test UI into a session-authenticated 3-page web application (`login.html`, `groups.html`, `group_detail.html`) styled with `app/static/style.css`.
- Added Starlette `SessionMiddleware` (backed by `itsdangerous`) in `app/main.py`, a default-valued `password` column on `users` in `app/database.py` (preserving existing unit test signatures), and `register_user` / `authenticate_user` / `get_groups_for_user` methods in `UserRepository` and `UserService`.
- Mounted REST API routers under `/api` so Swagger `/docs` stays clean and never collides with HTML browser routes (`/groups`, `/groups/{group_id}`), keeping all HTML routes `include_in_schema=False`.
- Updated `tests/e2e/test_ui.py` to exercise the full multi-user session flow (Alice registers, creates `"Room 302"`, creates dependent chores; Bob registers, joins by Group ID, completes `"Wash Rice"`, unlocking `"Cook Rice"` and updating Bob's leaderboard & activity feed).

## 2026-11-29 — Separate Auth Pages, Flash Error Handling & Demo Seeder

- Split authentication into dedicated `/login` (`app/templates/login.html`) and `/register` (`app/templates/register.html`) routes with `GET /logout` clearing the session cookie and redirecting to `/login?msg=Logged+out+successfully`.
- Added safe SQLite schema migration in `app/database.py` (`PRAGMA table_info(users)` + `ALTER TABLE users ADD COLUMN password TEXT DEFAULT 'pass123'`) and flash-redirect error handling (`msg` / `error` query params) across group lobby, join-group, dependency linking, and chore completion handlers.
- Built an idempotent demo data seeder (`app/seed.py`) executed on FastAPI startup only when `users` is empty, populating 3 demo accounts (`alice`, `bob`, `charlie`), 2 groups (`Hall Room 302`, `CSE 3206 Project Team`), composite sub-chores, and locked prerequisite dependencies.
- Updated `tests/e2e/test_ui.py` to test the separate `/register`, `/login`, and `/logout` flow with `e2e_alice` and `e2e_bob` without colliding with seeded demo users.
