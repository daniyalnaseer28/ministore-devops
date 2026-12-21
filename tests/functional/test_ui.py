"""Functional (end-to-end) tests of MiniStore user workflows through the browser."""
import os
import uuid

import pytest
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def unique(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:6]}"


def submit(driver, button_id):
    """Click a submit button and wait until the next page has fully loaded."""
    old_page = driver.find_element(By.TAG_NAME, "html")
    driver.find_element(By.ID, button_id).click()
    try:
        WebDriverWait(driver, 5).until(EC.staleness_of(old_page))
    except TimeoutException:  # click was swallowed (page still busy) - retry once
        driver.find_element(By.ID, button_id).click()
        WebDriverWait(driver, 10).until(EC.staleness_of(old_page))
    WebDriverWait(driver, 10).until(lambda d: d.execute_script("return document.readyState") == "complete")


def add_user(driver, app_url, name, email):
    driver.get(app_url)
    driver.find_element(By.ID, "user-name").send_keys(name)
    driver.find_element(By.ID, "user-email").send_keys(email)
    submit(driver, "add-user")
    message = driver.find_element(By.ID, "flash-success").text
    return int(message.rsplit("ID", 1)[1].strip())


def test_home_page_loads(driver, app_url):
    driver.get(app_url)
    assert driver.title == "MiniStore"
    assert driver.find_element(By.ID, "users-table").is_displayed()
    assert driver.find_element(By.ID, "products-table").is_displayed()
    assert "Version:" in driver.find_element(By.ID, "version").text
    assert not driver.find_elements(By.CLASS_NAME, "service-error")


def test_add_user_workflow(driver, app_url):
    name, email = unique("Student"), f"{unique('s')}@comsats.edu.pk"
    add_user(driver, app_url, name, email)
    assert email in driver.find_element(By.ID, "users-table").text


def test_duplicate_email_shows_error(driver, app_url):
    email = f"{unique('dup')}@comsats.edu.pk"
    add_user(driver, app_url, "First", email)
    driver.find_element(By.ID, "user-name").send_keys("Second")
    driver.find_element(By.ID, "user-email").send_keys(email)
    submit(driver, "add-user")
    assert "already exists" in driver.find_element(By.ID, "flash-error").text


def test_add_product_for_existing_user(driver, app_url):
    """Frontend -> Product Service -> User Service interaction."""
    user_id = add_user(driver, app_url, unique("Owner"), f"{unique('o')}@comsats.edu.pk")
    product = unique("Laptop")
    driver.find_element(By.ID, "product-name").send_keys(product)
    driver.find_element(By.ID, "product-price").send_keys("1500")
    driver.find_element(By.ID, "product-owner").send_keys(str(user_id))
    submit(driver, "add-product")
    assert "added for" in driver.find_element(By.ID, "flash-success").text
    assert product in driver.find_element(By.ID, "products-table").text


def test_product_with_unknown_owner_rejected(driver, app_url):
    driver.get(app_url)
    driver.find_element(By.ID, "product-name").send_keys("Ghost item")
    driver.find_element(By.ID, "product-price").send_keys("10")
    driver.find_element(By.ID, "product-owner").send_keys("999999")
    submit(driver, "add-product")
    assert "Owner does not exist" in driver.find_element(By.ID, "flash-error").text


def test_report_page(driver, app_url):
    driver.get(app_url)
    submit(driver, "report-link")
    assert driver.title == "MiniStore - Report"
    assert int(driver.find_element(By.ID, "product-count").text) >= 1


@pytest.mark.skipif(os.getenv("DEMO_FAILURE") != "true",
                    reason="Only runs when DEMO_SELENIUM_FAILURE is ticked in Jenkins")
def test_demo_failure_screenshot(driver, app_url):
    """Deliberately failing check used to demonstrate failure screenshots."""
    driver.get(app_url)
    assert driver.title == "Wrong Title on Purpose"
