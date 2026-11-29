"""Session-authenticated multi-page Jinja2 web routes for ChoreSync."""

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


def _redirect(
    path: str,
    msg: str | None = None,
    error: str | None = None,
    **extra_params: str | int,
) -> RedirectResponse:
    params: dict[str, str | int] = {
        k: v for k, v in extra_params.items() if v is not None
    }
    if msg:
        params["msg"] = msg
    if error:
        params["error"] = error
    query = f"?{urlencode(params)}" if params else ""
    return RedirectResponse(url=f"{path}{query}", status_code=status.HTTP_303_SEE_OTHER)


def _get_current_user(request: Request, user_service: UserService) -> dict | None:
    user_id = request.session.get("user_id")
    if user_id is None:
        return None
    try:
        return user_service.get_user(int(user_id))
    except (LookupError, ValueError, TypeError):
        request.session.clear()
        return None


def _build_hierarchical_chores(
    raw_chores: list[dict],
    users_by_id: dict[int, dict],
    chore_repo: ChoreRepository,
) -> list[dict]:
    chores_by_id = {c["id"]: c for c in raw_chores}
    children_map: dict[int | None, list[dict]] = {}
    for chore in raw_chores:
        children_map.setdefault(chore["parent_id"], []).append(chore)

    ordered: list[dict] = []

    def _visit(chore: dict, depth: int) -> None:
        prereqs = chore_repo.get_prerequisites(chore["id"])
        incomplete_prereqs = [p for p in prereqs if not p["completed"]]
        creator = users_by_id.get(chore["created_by"])
        completer = users_by_id.get(chore["completed_by"]) if chore["completed_by"] else None
        parent = chores_by_id.get(chore["parent_id"]) if chore["parent_id"] else None
        ordered.append(
            {
                **chore,
                "depth": depth,
                "parent_title": parent["title"] if parent else None,
                "creator_username": (
                    creator["username"] if creator else f"user-{chore['created_by']}"
                ),
                "completer_username": completer["username"] if completer else None,
                "incomplete_prereqs": incomplete_prereqs,
                "is_locked": len(incomplete_prereqs) > 0,
            }
        )
        for child in children_map.get(chore["id"], []):
            _visit(child, depth + 1)

    for root in children_map.get(None, []):
        _visit(root, depth=0)

    return ordered


@router.get("/")
def root_redirect(request: Request) -> RedirectResponse:
    user_service, *_ = _build_services()
    if _get_current_user(request, user_service) is not None:
        return _redirect("/groups")
    return _redirect("/login")


@router.get("/login", response_class=HTMLResponse)
def login_page(
    request: Request,
    msg: str | None = Query(default=None),
    error: str | None = Query(default=None),
):
    user_service, *_ = _build_services()
    if _get_current_user(request, user_service) is not None:
        return _redirect("/groups")
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"current_user": None, "msg": msg, "error": error},
    )


@router.post("/login")
def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
) -> RedirectResponse:
    user_service, *_ = _build_services()
    try:
        user = user_service.authenticate_user(username=username, password=password)
        request.session["user_id"] = user["id"]
        return _redirect("/groups", msg=f"Welcome back, {user['display_name']}!")
    except ValueError:
        return _redirect("/login", error="Invalid credentials")


@router.get("/register", response_class=HTMLResponse)
def register_page(
    request: Request,
    msg: str | None = Query(default=None),
    error: str | None = Query(default=None),
):
    user_service, *_ = _build_services()
    if _get_current_user(request, user_service) is not None:
        return _redirect("/groups")
    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={"current_user": None, "msg": msg, "error": error},
    )


@router.post("/register")
def register_submit(
    request: Request,
    username: str = Form(...),
    display_name: str = Form(...),
    password: str = Form(...),
) -> RedirectResponse:
    user_service, *_ = _build_services()
    try:
        user = user_service.register_user(
            username=username,
            display_name=display_name,
            password=password,
        )
        request.session["user_id"] = user["id"]
        return _redirect("/groups", msg=f"Account created for {user['display_name']}!")
    except ValueError as exc:
        return _redirect("/register", error=str(exc))


@router.get("/logout")
@router.post("/logout")
def logout_submit(request: Request) -> RedirectResponse:
    request.session.clear()
    return _redirect("/login", msg="Logged out successfully")


@router.get("/groups", response_class=HTMLResponse)
def groups_lobby(
    request: Request,
    msg: str | None = Query(default=None),
    error: str | None = Query(default=None),
):
    user_service, *_ = _build_services()
    current_user = _get_current_user(request, user_service)
    if current_user is None:
        return _redirect("/login", error="Please sign in to view your groups.")

    groups = user_service.get_groups_for_user(current_user["id"])
    return templates.TemplateResponse(
        request=request,
        name="groups.html",
        context={
            "current_user": current_user,
            "groups": groups,
            "msg": msg,
            "error": error,
        },
    )


@router.post("/groups")
def create_group_submit(
    request: Request,
    name: str = Form(...),
) -> RedirectResponse:
    user_service, *_ = _build_services()
    current_user = _get_current_user(request, user_service)
    if current_user is None:
        return _redirect("/login", error="Please sign in first.")

    try:
        group = user_service.create_group(name=name, created_by=current_user["id"])
        return _redirect(
            f"/groups/{group['id']}",
            msg=f"Created group '{group['name']}' (ID: {group['id']}).",
        )
    except (ValueError, LookupError) as exc:
        return _redirect("/groups", error=str(exc))


@router.post("/groups/join")
def join_group_submit(
    request: Request,
    group_id: int = Form(...),
) -> RedirectResponse:
    user_service, *_ = _build_services()
    current_user = _get_current_user(request, user_service)
    if current_user is None:
        return _redirect("/login", error="Please sign in first.")

    try:
        user_service.add_member_to_group(group_id=group_id, user_id=current_user["id"])
        return _redirect(f"/groups/{group_id}", msg="Joined group!")
    except LookupError:
        return _redirect("/groups", error="Group not found")
    except ValueError as exc:
        return _redirect("/groups", error=str(exc))


@router.get("/groups/{group_id}", response_class=HTMLResponse)
def group_workspace(
    request: Request,
    group_id: int,
    mode: str = Query(default="count"),
    msg: str | None = Query(default=None),
    error: str | None = Query(default=None),
):
    user_service, chore_service, stats_service, chore_repo, activity_repo = _build_services()
    current_user = _get_current_user(request, user_service)
    if current_user is None:
        return _redirect("/login", error="Please sign in first.")

    try:
        group = user_service.get_group(group_id)
    except LookupError:
        return _redirect("/groups", error="Access denied")

    if not any(m["id"] == current_user["id"] for m in group["members"]):
        return _redirect("/groups", error="Access denied")

    clean_mode = mode if mode in ("count", "weighted") else "count"
    users_by_id = {u["id"]: u for u in user_service.list_users()}
    raw_chores = chore_service.list_group_chores(group_id)
    hierarchical_chores = _build_hierarchical_chores(raw_chores, users_by_id, chore_repo)
    leaderboard = stats_service.get_leaderboard(group_id, mode=clean_mode)["entries"]
    activities = activity_repo.list_group_activity(group_id)

    return templates.TemplateResponse(
        request=request,
        name="group_detail.html",
        context={
            "current_user": current_user,
            "group": group,
            "all_chores": raw_chores,
            "hierarchical_chores": hierarchical_chores,
            "leaderboard": leaderboard,
            "activities": activities,
            "mode": clean_mode,
            "msg": msg,
            "error": error,
        },
    )


@router.post("/groups/{group_id}/chores")
def create_chore_submit(
    request: Request,
    group_id: int,
    title: str = Form(...),
    description: str = Form(default=""),
    difficulty_points: int = Form(default=1),
    parent_id: str = Form(default=""),
    mode: str = Form(default="count"),
) -> RedirectResponse:
    user_service, chore_service, *_ = _build_services()
    current_user = _get_current_user(request, user_service)
    if current_user is None:
        return _redirect("/login", error="Please sign in first.")

    parsed_parent = int(parent_id) if parent_id.strip() else None
    try:
        chore = chore_service.create_chore(
            group_id=group_id,
            title=title,
            created_by=current_user["id"],
            description=description,
            difficulty_points=difficulty_points,
            parent_id=parsed_parent,
        )
        return _redirect(
            f"/groups/{group_id}",
            msg=f"Created chore '{chore['title']}'.",
            mode=mode,
        )
    except (ValueError, LookupError) as exc:
        return _redirect(f"/groups/{group_id}", error=str(exc), mode=mode)


@router.post("/groups/{group_id}/dependencies")
def add_dependency_submit(
    request: Request,
    group_id: int,
    chore_id: int = Form(...),
    depends_on_id: int = Form(...),
    mode: str = Form(default="count"),
) -> RedirectResponse:
    user_service, chore_service, *_ = _build_services()
    current_user = _get_current_user(request, user_service)
    if current_user is None:
        return _redirect("/login", error="Please sign in first.")

    try:
        if chore_id == depends_on_id:
            raise ValueError("A chore cannot depend on itself.")
        chore_service.add_dependency(chore_id=chore_id, depends_on_id=depends_on_id)
        return _redirect(
            f"/groups/{group_id}",
            msg="Prerequisite dependency linked.",
            mode=mode,
        )
    except (ValueError, LookupError, CircularDependencyError) as exc:
        return _redirect(f"/groups/{group_id}", error=str(exc), mode=mode)


@router.post("/groups/{group_id}/chores/{chore_id}/complete")
def complete_chore_submit(
    request: Request,
    group_id: int,
    chore_id: int,
    mode: str = Form(default="count"),
) -> RedirectResponse:
    user_service, chore_service, *_ = _build_services()
    current_user = _get_current_user(request, user_service)
    if current_user is None:
        return _redirect("/login", error="Please sign in first.")

    try:
        updated = chore_service.complete_chore(
            chore_id=chore_id,
            completed_by=current_user["id"],
        )
        return _redirect(
            f"/groups/{group_id}",
            msg=f"Completed '{updated['title']}'.",
            mode=mode,
        )
    except (ValueError, LookupError, PrerequisiteNotMetError) as exc:
        return _redirect(f"/groups/{group_id}", error=str(exc), mode=mode)
