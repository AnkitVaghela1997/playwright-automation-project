import os

import pytest
from playwright.sync_api import sync_playwright


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as playwright:
        headless = os.getenv("PLAYWRIGHT_HEADLESS", "true").lower() == "true"
        browser_instance = playwright.chromium.launch(headless=headless)
        yield browser_instance
        browser_instance.close()


@pytest.fixture(scope="function")
def page(browser):
    context = browser.new_context(viewport={"width": 1280, "height": 720})
    page_instance = context.new_page()
    yield page_instance
    context.close()