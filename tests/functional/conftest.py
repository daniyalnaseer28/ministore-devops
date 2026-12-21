"""Selenium fixtures + automatic screenshot capture for failed tests."""
import base64
import os
from datetime import datetime

import pytest
from selenium import webdriver

APP_URL = os.getenv("APP_URL", "http://localhost:5000")
SELENIUM_URL = os.getenv("SELENIUM_URL", "http://localhost:4444")
SCREENSHOT_DIR = os.getenv("SCREENSHOT_DIR", "reports/screenshots")


@pytest.fixture(scope="session")
def app_url():
    return APP_URL


@pytest.fixture()
def driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1366,900")
    drv = webdriver.Remote(command_executor=SELENIUM_URL, options=options)
    drv.implicitly_wait(5)
    yield drv
    drv.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" or not report.failed:
        return
    drv = item.funcargs.get("driver")
    if drv is None:
        return
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = os.path.join(SCREENSHOT_DIR, f"FAILED_{item.name}_{stamp}.png")
    png = drv.get_screenshot_as_png()
    with open(path, "wb") as fh:
        fh.write(png)
    print(f"\n[screenshot] saved {path}")
    # Embed the screenshot inside the pytest-html report
    pytest_html = item.config.pluginmanager.getplugin("html")
    if pytest_html is not None:
        extras = getattr(report, "extras", [])
        extras.append(pytest_html.extras.image(base64.b64encode(png).decode(), "Failure screenshot"))
        report.extras = extras
