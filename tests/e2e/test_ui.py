"""Headless Selenium end-to-end tests for the ChoreSync Jinja2 web UI."""

import os
import threading
import time
from collections.abc import Generator
from pathlib import Path

import httpx
import pytest
import uvicorn
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from app.database import get_connection, init_db
from app.main import app

BASE_URL = "http://127.0.0.1:8765"


@pytest.fixture(scope="module")
def live_server(tmp_path_factory: pytest.TempPathFactory) -> Generator[str, None, None]:
    """Start uvicorn on 127.0.0.1:8765 backed by a temporary SQLite file."""
    db_file: Path = tmp_path_factory.mktemp("e2e_db") / "test_e2e.db"
    previous_db_path = os.environ.get("DB_PATH")
    os.environ["DB_PATH"] = str(db_file)
    init_db(str(db_file))

    config = uvicorn.Config(app, host="127.0.0.1", port=8765, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    deadline = time.time() + 15.0
    while time.time() < deadline:
        try:
            resp = httpx.get(f"{BASE_URL}/", timeout=1.0)
            if resp.status_code == 200:
                break
        except httpx.HTTPError:
            pass
        time.sleep(0.15)
    else:
        server.should_exit = True
        thread.join(timeout=5)
        raise RuntimeError("Uvicorn test server failed to start within 15s.")

    yield BASE_URL

    server.should_exit = True
    thread.join(timeout=5)
    if previous_db_path is None:
        os.environ.pop("DB_PATH", None)
    else:
        os.environ["DB_PATH"] = previous_db_path


@pytest.fixture(autouse=True)
def clean_db(live_server: str) -> None:
    """Clear database rows between E2E tests while keeping the live server running."""
    with get_connection() as conn:
        conn.executescript(
            """
            DELETE FROM activity_logs;
            DELETE FROM chore_dependencies;
            DELETE FROM chores;
            DELETE FROM group_members;
            DELETE FROM groups;
            DELETE FROM users;
            """
        )
        conn.commit()


@pytest.fixture
def driver() -> Generator[webdriver.Chrome, None, None]:
    """Create a headless Chrome WebDriver instance."""
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1400,1000")

    browser = webdriver.Chrome(options=options)
    browser.implicitly_wait(3)
    yield browser
    browser.quit()


def _create_user_via_ui(driver: webdriver.Chrome, username: str, display_name: str) -> None:
    driver.find_element(By.ID, "user-username").clear()
    driver.find_element(By.ID, "user-username").send_keys(username)
    driver.find_element(By.ID, "user-display-name").clear()
    driver.find_element(By.ID, "user-display-name").send_keys(display_name)
    driver.find_element(By.ID, "create-user-btn").click()
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element((By.ID, "flash-notice"), display_name)
    )


def _create_group_via_ui(
    driver: webdriver.Chrome, group_name: str, creator_label: str
) -> None:
    driver.find_element(By.ID, "group-name").clear()
    driver.find_element(By.ID, "group-name").send_keys(group_name)
    Select(driver.find_element(By.ID, "group-created-by")).select_by_visible_text(
        creator_label
    )
    driver.find_element(By.ID, "create-group-btn").click()
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element((By.ID, "flash-notice"), group_name)
    )


def _add_member_via_ui(driver: webdriver.Chrome, user_label: str) -> None:
    Select(driver.find_element(By.ID, "member-user-id")).select_by_visible_text(
        user_label
    )
    driver.find_element(By.ID, "add-member-btn").click()
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element((By.ID, "flash-notice"), "Added member")
    )


def _create_chore_via_ui(
    driver: webdriver.Chrome,
    title: str,
    created_by_name: str,
    points: str = "5",
) -> None:
    driver.find_element(By.ID, "chore-title").clear()
    driver.find_element(By.ID, "chore-title").send_keys(title)
    points_input = driver.find_element(By.ID, "chore-points")
    points_input.clear()
    points_input.send_keys(points)
    Select(driver.find_element(By.ID, "chore-created-by")).select_by_visible_text(
        created_by_name
    )
    driver.find_element(By.ID, "create-chore-btn").click()
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element(
            (By.ID, "flash-notice"), f"Created chore '{title}'"
        )
    )
    WebDriverWait(driver, 5).until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, f'[data-chore-title="{title}"]')
        )
    )


def test_create_and_complete_chore_updates_leaderboard(
    driver: webdriver.Chrome, live_server: str
) -> None:
    driver.get(live_server)

    # Create Alice and Bob, then a group created by Alice with Bob added
    _create_user_via_ui(driver, "alice", "Alice")
    _create_user_via_ui(driver, "bob", "Bob")
    _create_group_via_ui(driver, "Apt 4B", "Alice (alice)")
    _add_member_via_ui(driver, "Bob (bob)")

    # Alice creates a chore
    _create_chore_via_ui(driver, "Vacuum Living Room", "Alice", points="5")

    # Bob marks the chore complete
    chore_card = driver.find_element(
        By.CSS_SELECTOR, '[data-chore-title="Vacuum Living Room"]'
    )
    Select(chore_card.find_element(By.NAME, "completed_by")).select_by_visible_text(
        "Bob"
    )
    chore_card.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()

    # Wait for PRG redirect to complete, then verify Bob has 1 completed chore on the leaderboard
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element(
            (By.ID, "flash-notice"), "Completed 'Vacuum Living Room'"
        )
    )
    bob_row = driver.find_element(
        By.CSS_SELECTOR, '#leaderboard-table tr[data-username="bob"]'
    )
    cells = bob_row.find_elements(By.TAG_NAME, "td")
    assert cells[1].text == "Bob"
    assert cells[2].text == "1"

    # Verify the activity feed records the completion
    feed_text = driver.find_element(By.ID, "activity-feed").text
    assert "CHORE_COMPLETED" in feed_text
    assert "Vacuum Living Room" in feed_text


def test_prerequisite_lock_in_ui(
    driver: webdriver.Chrome, live_server: str
) -> None:
    driver.get(live_server)

    _create_user_via_ui(driver, "alice", "Alice")
    _create_group_via_ui(driver, "Kitchen Crew", "Alice (alice)")

    _create_chore_via_ui(driver, "Wash Rice", "Alice", points="2")
    _create_chore_via_ui(driver, "Cook Rice", "Alice", points="4")

    # Link Cook Rice to depend on Wash Rice
    Select(driver.find_element(By.ID, "dep-chore-id")).select_by_visible_text(
        "Cook Rice"
    )
    Select(driver.find_element(By.ID, "dep-depends-on-id")).select_by_visible_text(
        "Wash Rice"
    )
    driver.find_element(By.ID, "add-dependency-btn").click()
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element(
            (By.ID, "flash-notice"), "Prerequisite dependency linked"
        )
    )

    # Verify Cook Rice displays as locked
    cook_card = driver.find_element(By.CSS_SELECTOR, '[data-chore-title="Cook Rice"]')
    cook_badge = cook_card.find_element(By.CSS_SELECTOR, "[data-chore-status]")
    assert cook_badge.get_attribute("data-chore-status") == "locked"
    assert "Locked" in cook_badge.text
    assert not cook_card.find_element(By.CSS_SELECTOR, 'button[type="submit"]').is_enabled()

    # Complete Wash Rice
    wash_card = driver.find_element(By.CSS_SELECTOR, '[data-chore-title="Wash Rice"]')
    wash_card.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()

    # Wait for PRG redirect to complete, then verify Cook Rice is unlocked
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element(
            (By.ID, "flash-notice"), "Completed 'Wash Rice'"
        )
    )
    cook_card_after = driver.find_element(
        By.CSS_SELECTOR, '[data-chore-title="Cook Rice"]'
    )
    assert (
        cook_card_after.find_element(
            By.CSS_SELECTOR, "[data-chore-status]"
        ).get_attribute("data-chore-status")
        == "unlocked"
    )
    assert cook_card_after.find_element(
        By.CSS_SELECTOR, 'button[type="submit"]'
    ).is_enabled()
    assert "UNLOCKED" in driver.find_element(By.ID, "activity-feed").text
