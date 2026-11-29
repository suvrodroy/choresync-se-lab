"""Headless Selenium end-to-end tests for ChoreSync separate auth pages, seeding, and UI."""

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

from app.database import init_db
from app.main import app
from app.seed import seed_demo_data

BASE_URL = "http://127.0.0.1:8765"


@pytest.fixture(scope="module")
def live_server(tmp_path_factory: pytest.TempPathFactory) -> Generator[str, None, None]:
    """Start uvicorn on 127.0.0.1:8765 backed by a seeded temporary SQLite database."""
    db_file: Path = tmp_path_factory.mktemp("e2e_auth_seed_db") / "test_e2e.db"
    previous_db_path = os.environ.get("DB_PATH")
    os.environ["DB_PATH"] = str(db_file)
    init_db(str(db_file))
    seed_demo_data(str(db_file))

    config = uvicorn.Config(app, host="127.0.0.1", port=8765, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    deadline = time.time() + 15.0
    while time.time() < deadline:
        try:
            resp = httpx.get(f"{BASE_URL}/login", timeout=1.0)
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


def _register_via_register_page(
    driver: webdriver.Chrome,
    base_url: str,
    username: str,
    display_name: str,
    password: str,
) -> None:
    driver.get(f"{base_url}/register")
    WebDriverWait(driver, 5).until(
        EC.presence_of_element_located((By.ID, "register-form"))
    )
    driver.find_element(By.ID, "register-username").clear()
    driver.find_element(By.ID, "register-username").send_keys(username)
    driver.find_element(By.ID, "register-display-name").clear()
    driver.find_element(By.ID, "register-display-name").send_keys(display_name)
    driver.find_element(By.ID, "register-password").clear()
    driver.find_element(By.ID, "register-password").send_keys(password)
    driver.find_element(By.ID, "register-submit-btn").click()

    WebDriverWait(driver, 5).until(EC.url_contains("/groups"))
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element((By.ID, "nav-username"), f"@{username}")
    )


def _create_chore_in_workspace(
    driver: webdriver.Chrome, title: str, points: str = "3"
) -> None:
    driver.find_element(By.ID, "chore-title").clear()
    driver.find_element(By.ID, "chore-title").send_keys(title)
    points_input = driver.find_element(By.ID, "chore-points")
    points_input.clear()
    points_input.send_keys(points)
    driver.find_element(By.ID, "create-chore-btn").click()
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element(
            (By.ID, "flash-notice"), f"Created chore '{title}'"
        )
    )


def test_e2e_separate_auth_pages_and_group_workflow(
    driver: webdriver.Chrome, live_server: str
) -> None:
    # Unauthenticated / redirects to /login, then follow link to /register
    driver.get(live_server)
    WebDriverWait(driver, 5).until(EC.url_contains("/login"))
    driver.find_element(By.ID, "go-to-register").click()
    WebDriverWait(driver, 5).until(EC.url_contains("/register"))

    # (a) Register e2e_alice, create group "E2E Room", create Wash Rice & Cook Rice, link dependency
    _register_via_register_page(
        driver, live_server, "e2e_alice", "E2E Alice", "secret123"
    )

    driver.find_element(By.ID, "create-group-name").send_keys("E2E Room")
    driver.find_element(By.ID, "create-group-btn").click()
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element((By.ID, "workspace-group-name"), "E2E Room")
    )
    group_id = driver.find_element(By.ID, "workspace-group-id").text.strip()

    _create_chore_in_workspace(driver, "Wash Rice", points="2")
    _create_chore_in_workspace(driver, "Cook Rice", points="5")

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

    cook_card = driver.find_element(By.CSS_SELECTOR, '[data-chore-title="Cook Rice"]')
    cook_badge = cook_card.find_element(By.CSS_SELECTOR, "[data-chore-status]")
    assert cook_badge.get_attribute("data-chore-status") == "locked"
    assert "Locked" in cook_badge.text
    assert not cook_card.find_element(
        By.CSS_SELECTOR, 'button[type="submit"]'
    ).is_enabled()

    # (b) Log out via /logout, register e2e_bob, join "E2E Room" by Group ID, mark Wash Rice done
    driver.get(f"{live_server}/logout")
    WebDriverWait(driver, 5).until(EC.url_contains("/login"))
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element(
            (By.ID, "flash-notice"), "Logged out successfully"
        )
    )

    _register_via_register_page(
        driver, live_server, "e2e_bob", "E2E Bob", "secret456"
    )

    driver.find_element(By.ID, "join-group-id").send_keys(group_id)
    driver.find_element(By.ID, "join-group-btn").click()
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element((By.ID, "workspace-group-name"), "E2E Room")
    )

    # Confirm E2E Room appears on e2e_bob's group lobby, then open workspace
    driver.get(f"{live_server}/groups")
    WebDriverWait(driver, 5).until(
        EC.presence_of_element_located((By.ID, f"open-group-{group_id}"))
    )
    driver.find_element(By.ID, f"open-group-{group_id}").click()
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element((By.ID, "workspace-group-name"), "E2E Room")
    )

    wash_card = driver.find_element(By.CSS_SELECTOR, '[data-chore-title="Wash Rice"]')
    wash_card.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()
    WebDriverWait(driver, 5).until(
        EC.text_to_be_present_in_element(
            (By.ID, "flash-notice"), "Completed 'Wash Rice'"
        )
    )

    # (c) Verify Cook Rice unlocks, e2e_bob has 1 completed chore on leaderboard, feed logs both events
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

    wash_card_after = driver.find_element(
        By.CSS_SELECTOR, '[data-chore-title="Wash Rice"]'
    )
    assert "Completed by e2e_bob" in wash_card_after.text

    bob_row = driver.find_element(
        By.CSS_SELECTOR, '#leaderboard-table tr[data-username="e2e_bob"]'
    )
    bob_cells = bob_row.find_elements(By.TAG_NAME, "td")
    assert "e2e_bob" in bob_cells[1].text
    assert bob_cells[2].text == "1"

    feed_text = driver.find_element(By.ID, "activity-feed").text
    assert "CHORE_COMPLETED" in feed_text
    assert "Wash Rice" in feed_text
    assert "UNLOCKED" in feed_text
    assert "Cook Rice" in feed_text
