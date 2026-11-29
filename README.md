# ChoreSync

ChoreSync is a collaborative household chore management web application built with **FastAPI**, **SQLite**, and **Jinja2**.
It helps roommates and families organize recurring household chores, enforce prerequisite order, track contributions fairly, and stay notified of unlocked tasks through both a REST API and an interactive web dashboard.

## Functional Modules

1. **Users & Household Groups** — Register users, create shared household groups, and manage group memberships.
2. **Composite Chores & Sub-Chores** — Create standalone chores or break large tasks into nested sub-chores with aggregated point totals and completion tracking.
3. **Chore Dependency Engine** — Link prerequisite chores (`A` must finish before `B`), block premature completions (`409 Conflict`), and prevent circular dependencies via BFS cycle detection.
4. **Contribution Leaderboard** — Rank group members by completed chore count or cumulative difficulty points.
5. **Activity Feed & Unlock Notifications** — Record chronological chore completions and automatically emit `UNLOCKED` alerts when a prerequisite finishes.

## Design Patterns Used

- **Composite Pattern** ([app/patterns/composite.py](app/patterns/composite.py)): `ChoreComponent`, `SingleChore`, and `CompositeChore` uniformly compute `total_points()` and `is_completed()` across standalone and nested sub-chores.
- **Strategy Pattern** ([app/patterns/strategy.py](app/patterns/strategy.py)): `RankingStrategy`, `CountRankingStrategy`, and `WeightedEffortStrategy` swap leaderboard scoring algorithms at runtime.
- **Observer Pattern** ([app/patterns/observer.py](app/patterns/observer.py)): `ChoreEventPublisher`, `ChoreObserver`, `ActivityLogObserver`, and `DependencyUnlockObserver` decouple chore completion from activity logging and unlock alerts.

## Local Setup & Running

```powershell
# 1. Create and activate the virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
.\.venv\Scripts\pip.exe install -r requirements.txt

# 3. Start the FastAPI server
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```

- **Web Dashboard**: `http://127.0.0.1:8000/`
- **Interactive Swagger API Docs**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

## Running Tests & Coverage

```powershell
# Run unit tests with branch coverage
.\.venv\Scripts\pytest.exe tests/unit --cov=app --cov-branch --cov-report=term-missing

# Run headless Selenium E2E tests
.\.venv\Scripts\pytest.exe tests/e2e -v

# Run full suite (unit + E2E) with branch coverage
.\.venv\Scripts\pytest.exe --cov=app --cov-branch --cov-report=term-missing
```
