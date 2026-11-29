"""Idempotent demo data seeder for ChoreSync."""

from app.database import get_connection
from app.patterns.observer import (
    ActivityLogObserver,
    ChoreEventPublisher,
    DependencyUnlockObserver,
)
from app.repositories.activity_repo import ActivityRepository
from app.repositories.chore_repo import ChoreRepository
from app.repositories.user_repo import UserRepository
from app.services.chore_service import ChoreService
from app.services.user_service import UserService


def seed_demo_data(db_path: str | None = None) -> bool:
    """Populate initial demo users, groups, chores, and dependencies if DB is empty."""
    with get_connection(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if count > 0:
            return False

    user_repo = UserRepository(db_path=db_path)
    chore_repo = ChoreRepository(db_path=db_path)
    activity_repo = ActivityRepository(db_path=db_path)
    publisher = ChoreEventPublisher(
        observers=[
            ActivityLogObserver(activity_repo=activity_repo),
            DependencyUnlockObserver(chore_repo=chore_repo, activity_repo=activity_repo),
        ]
    )
    user_service = UserService(user_repo=user_repo)
    chore_service = ChoreService(
        chore_repo=chore_repo,
        user_repo=user_repo,
        publisher=publisher,
    )

    alice = user_service.register_user("alice", "Alice", "pass123")
    bob = user_service.register_user("bob", "Bob", "pass123")
    charlie = user_service.register_user("charlie", "Charlie", "pass123")

    hall_group = user_service.create_group("Hall Room 302", created_by=alice["id"])
    user_service.add_member_to_group(hall_group["id"], bob["id"])
    user_service.add_member_to_group(hall_group["id"], charlie["id"])

    project_group = user_service.create_group(
        "CSE 3206 Project Team", created_by=alice["id"]
    )
    user_service.add_member_to_group(project_group["id"], bob["id"])

    # Standalone completed chores
    trash = chore_service.create_chore(
        group_id=hall_group["id"],
        title="Take Out Trash",
        created_by=alice["id"],
        description="Empty kitchen and hallway bins before 9 PM.",
        difficulty_points=2,
    )
    chore_service.complete_chore(trash["id"], completed_by=bob["id"])

    sprint_notes = chore_service.create_chore(
        group_id=project_group["id"],
        title="Write Sprint Notes",
        created_by=alice["id"],
        description="Summarize weekly sprint milestones.",
        difficulty_points=3,
    )
    chore_service.complete_chore(sprint_notes["id"], completed_by=alice["id"])

    chore_service.create_chore(
        group_id=project_group["id"],
        title="Prepare UML Diagram",
        created_by=bob["id"],
        description="Document Composite, Strategy, and Observer classes.",
        difficulty_points=5,
    )

    # Composite chore with 1 completed sub-chore and 1 pending sub-chore
    deep_clean = chore_service.create_chore(
        group_id=hall_group["id"],
        title="Deep Clean Kitchen",
        created_by=alice["id"],
        description="Full kitchen reset split across sub-tasks.",
        difficulty_points=1,
    )
    wash_dishes = chore_service.create_chore(
        group_id=hall_group["id"],
        title="Wash Dishes",
        created_by=alice["id"],
        description="Wash and dry all plates and pans.",
        difficulty_points=4,
        parent_id=deep_clean["id"],
    )
    chore_service.complete_chore(wash_dishes["id"], completed_by=charlie["id"])

    chore_service.create_chore(
        group_id=hall_group["id"],
        title="Wipe Stove & Counters",
        created_by=bob["id"],
        description="Degrease stove top and sanitize countertops.",
        difficulty_points=4,
        parent_id=deep_clean["id"],
    )

    # Prerequisite dependency: Cook Dinner locked behind Wash Rice
    wash_rice = chore_service.create_chore(
        group_id=hall_group["id"],
        title="Wash Rice",
        created_by=alice["id"],
        description="Rinse 3 cups of rice before cooking.",
        difficulty_points=2,
    )
    cook_dinner = chore_service.create_chore(
        group_id=hall_group["id"],
        title="Cook Dinner",
        created_by=alice["id"],
        description="Start rice cooker and prepare curry.",
        difficulty_points=5,
    )
    chore_service.add_dependency(
        chore_id=cook_dinner["id"],
        depends_on_id=wash_rice["id"],
    )

    return True
