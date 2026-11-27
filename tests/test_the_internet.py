from playwright.sync_api import sync_playwright
import pytest
from pages.login_page import LoginPage
from pages.dropdown_page import DropdownPage
from pages.dynamic_controls_page import DynamicControlsPage
from pages.file_upload_page import FileUploadPage
from pages.frames_page import FramesPage
from pages.alerts_page import AlertsPage
from pages.drag_and_drop_page import DragAndDropPage

@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        yield browser
        browser.close()

@pytest.fixture(scope="module")
def page(browser):
    context = browser.new_context()
    page = context.new_page()
    yield page
    context.close()

def test_login(page):
    login_page = LoginPage(page)
    login_page.navigate()
    login_page.login("tomsmith", "SuperSecretPassword!")
    assert login_page.is_login_successful()

def test_dropdown(page):
    dropdown_page = DropdownPage(page)
    dropdown_page.navigate()
    dropdown_page.select_option("Option 1")
    assert dropdown_page.is_option_selected("Option 1")

def test_dynamic_controls(page):
    dynamic_controls_page = DynamicControlsPage(page)
    dynamic_controls_page.navigate()
    dynamic_controls_page.toggle_checkbox()
    assert dynamic_controls_page.is_checkbox_enabled()

def test_file_upload(page):
    file_upload_page = FileUploadPage(page)
    file_upload_page.navigate()
    file_upload_page.upload_file("path/to/file.txt")
    assert file_upload_page.is_upload_successful()

def test_frames(page):
    frames_page = FramesPage(page)
    frames_page.navigate()
    frames_page.switch_to_frame("frame_name")
    assert frames_page.is_text_present("Expected Text")

def test_alerts(page):
    alerts_page = AlertsPage(page)
    alerts_page.navigate()
    alerts_page.trigger_alert()
    alerts_page.accept_alert()
    assert alerts_page.is_alert_accepted()

def test_drag_and_drop(page):
    drag_and_drop_page = DragAndDropPage(page)
    drag_and_drop_page.navigate()
    drag_and_drop_page.perform_drag_and_drop("source_id", "target_id")
    assert drag_and_drop_page.is_dropped_successfully()