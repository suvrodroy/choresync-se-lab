"""Server-rendered Jinja2 web dashboard routes for ChoreSync."""

from pathlib import Path
from urllib.parse import urlencode

from fastapi import APIRouter, Form, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.patterns.observer import (
    ActivityLogObserver,
    ChoreEventPublisher,
    DependencyUnlockObserver,
)
from app.repositories.activity_repo import ActivityRepository
from app.repositories.chore_repo import ChoreRepository
from app.repositories.user_repo import UserRepository
from app.services.chore_service import (
    ChoreService,
    CircularDependencyError,
    PrerequisiteNotMetError,
)
from app.services.stats_service import StatsService
from app.services.user_service import UserService

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

router = APIRouter(include_in_schema=False)


def _build_services() -> tuple[
    UserService, ChoreService, StatsService, ChoreRepository, ActivityRepository
]:
    user_repo = UserRepository()
    chore_repo = ChoreRepository()
    activity_repo = ActivityRepository()
    publisher = ChoreEventPublisher(
        observers=[
            ActivityLogObserver(activity_repo=activity_repo),
            DependencyUnlockObserver(chore_repo=chore_repo, activity_repo=activity_repo),
        ]
    )
    return (
        UserService(user_repo=user_repo),
        ChoreService(chore_repo=chore_repo, user_repo=user_repo, publisher=publisher),
        StatsService(chore_repo=chore_repo, user_repo=user_repo),
        chore_repo,
        activity_repo,
    )


def _redirect_home(
    group_id: int | None = None,
    mode: str = "count",
    notice: str | None = None,
    error: str | None = None,
) -> RedirectResponse:
    params: dict[str, str | int] = {"mode": mode}
    if group_id is not None:
        params["group_id"] = group_id
    if notice:
        params["notice"] = notice
    if error:
        params["error"] = error
    return RedirectResponse(
        url=f"/?{urlencode(params)}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


def _enrich_chore_for_ui(
    chore: dict,
    users_by_id: dict[int, dict],
    chores_by_id: dict[int, dict],
    chore_repo: ChoreRepository,
) -> dict:
    prereqs = chore_repo.get_prerequisites(chore["id"])
    incomplete_prereqs = [p for p in prereqs if not p["completed"]]
    creator = users_by_id.get(chore["created_by"])
    completer = users_by_id.get(chore["completed_by"]) if chore["completed_by"] else None
    parent = chores_by_id.get(chore["parent_id"]) if chore["parent_id"] else None
    return {
        **chore,
        "creator_name": creator["display_name"] if creator else f"User {chore['created_by']}",
        "completer_name": completer["display_name"] if completer else None,
        "parent_title": parent["title"] if parent else None,
        "prerequisites": prereqs,
        "incomplete_prereqs": incomplete_prereqs,
        "is_locked": len(incomplete_prereqs) > 0,
    }


@router.get("/", response_class=HTMLResponse)
def dashboard(
    request: Request,
    group_id: int | None = Query(default=None),
    mode: str = Query(default="count"),
    notice: str | None = Query(default=None),
    error: str | None = Query(default=None),
) -> HTMLResponse:
    user_service, chore_service, stats_service, chore_repo, activity_repo = _build_services()
    users = user_service.list_users()
    users_by_id = {u["id"]: u for u in users}
    groups = user_service.list_groups()

    clean_mode = mode if mode in ("count", "weighted") else "count"
    selected_group = None
    members: list[dict] = []
    chores: list[dict] = []
    leaderboard: list[dict] = []
    activities: list[dict] = []

    if groups:
        if group_id is not None:
            selected_group = next((g for g in groups if g["id"] == group_id), None)
        if selected_group is None:
            selected_group = groups[0]

    if selected_group is not None:
        gid = selected_group["id"]
        group_detail = user_service.get_group(gid)
        members = group_detail["members"]
        raw_chores = chore_service.list_group_chores(gid)
        chores_by_id = {c["id"]: c for c in raw_chores}
        chores = [
            _enrich_chore_for_ui(c, users_by_id, chores_by_id, chore_repo)
            for c in raw_chores
        ]
        leaderboard = stats_service.get_leaderboard(gid, mode=clean_mode)["entries"]
        activities = activity_repo.list_group_activity(gid)

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "users": users,
            "groups": groups,
            "selected_group": selected_group,
            "members": members,
            "chores": chores,
            "leaderboard": leaderboard,
            "activities": activities,
            "mode": clean_mode,
            "notice": notice,
            "error": error,
        },
    )


@router.post("/ui/users")
def ui_create_user(
    username: str = Form(...),
    display_name: str = Form(...),
    group_id: int | None = Form(default=None),
    mode: str = Form(default="count"),
) -> RedirectResponse:
    user_service, *_ = _build_services()
    try:
        user = user_service.create_user(username=username, display_name=display_name)
        return _redirect_home(group_id, mode, notice=f"Created user '{user['display_name']}'.")
    except ValueError as exc:
        return _redirect_home(group_id, mode, error=str(exc))


@router.post("/ui/groups")
def ui_create_group(
    name: str = Form(...),
    created_by: int = Form(...),
    mode: str = Form(default="count"),
) -> RedirectResponse:
    user_service, *_ = _build_services()
    try:
        group = user_service.create_group(name=name, created_by=created_by)
        return _redirect_home(group["id"], mode, notice=f"Created group '{group['name']}'.")
    except (ValueError, LookupError) as exc:
        return _redirect_home(None, mode, error=str(exc))


@router.post("/ui/groups/members")
def ui_add_member(
    group_id: int = Form(...),
    user_id: int = Form(...),
    mode: str = Form(default="count"),
) -> RedirectResponse:
    user_service, *_ = _build_services()
    try:
        user_service.add_member_to_group(group_id=group_id, user_id=user_id)
        return _redirect_home(group_id, mode, notice="Added member to group.")
    except (ValueError, LookupError) as exc:
        return _redirect_home(group_id, mode, error=str(exc))


@router.post("/ui/chores")
def ui_create_chore(
    group_id: int = Form(...),
    title: str = Form(...),
    created_by: int = Form(...),
    description: str = Form(default=""),
    difficulty_points: int = Form(default=1),
    parent_id: str = Form(default=""),
    mode: str = Form(default="count"),
) -> RedirectResponse:
    _, chore_service, *_ = _build_services()
    parsed_parent_id = int(parent_id) if parent_id.strip() else None
    try:
        chore = chore_service.create_chore(
            group_id=group_id,
            title=title,
            created_by=created_by,
            description=description,
            difficulty_points=difficulty_points,
            parent_id=parsed_parent_id,
        )
        return _redirect_home(group_id, mode, notice=f"Created chore '{chore['title']}'.")
    except (ValueError, LookupError) as exc:
        return _redirect_home(group_id, mode, error=str(exc))


@router.post("/ui/chores/dependencies")
def ui_add_dependency(
    group_id: int = Form(...),
    chore_id: int = Form(...),
    depends_on_id: int = Form(...),
    mode: str = Form(default="count"),
) -> RedirectResponse:
    _, chore_service, *_ = _build_services()
    try:
        chore_service.add_dependency(chore_id=chore_id, depends_on_id=depends_on_id)
        return _redirect_home(group_id, mode, notice="Prerequisite dependency linked.")
    except (ValueError, LookupError, CircularDependencyError) as exc:
        return _redirect_home(group_id, mode, error=str(exc))


@router.post("/ui/chores/{chore_id}/complete")
def ui_complete_chore(
    chore_id: int,
    group_id: int = Form(...),
    completed_by: int = Form(...),
    mode: str = Form(default="count"),
) -> RedirectResponse:
    _, chore_service, *_ = _build_services()
    try:
        updated = chore_service.complete_chore(chore_id=chore_id, completed_by=completed_by)
        return _redirect_home(group_id, mode, notice=f"Completed '{updated['title']}'.")
    except (ValueError, LookupError, PrerequisiteNotMetError) as exc:
        return _redirect_home(group_id, mode, error=str(exc))
