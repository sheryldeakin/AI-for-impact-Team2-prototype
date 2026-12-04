"""
Automated browser usability testing.
Uses synthetic information only.
"""

from playwright.sync_api import sync_playwright, expect
from pathlib import Path
import os
import re
import sys
import time

# Chrome: the first argument, else CHROME_PATH, else the default Windows install. Anywhere else with
# neither, Playwright's own browser.
CHROME = (sys.argv[1] if len(sys.argv) > 1 else os.environ.get("CHROME_PATH")) or (
    "C:/Program Files/Google/Chrome/Application/chrome.exe" if os.name == "nt" else None)

PAGE = (
    Path(__file__).resolve().parent.parent
    / "indiana-filing.html"
).as_uri()

DESCRIPTION = (
    "The fictional person called me repeatedly "
    "after I requested no contact."
)

WORDS = len(DESCRIPTION.split())
CHARS = len(DESCRIPTION)


def dashboard(page):
    page.locator("#tab-dash").click()
    page.locator("[data-dz='session']").click()


def metric(page, label):
    return page.locator(".dz-tile").filter(
        has=page.locator(
            ".dz-l",
            has_text=re.compile(
                "^" + re.escape(label) + "$",
                re.IGNORECASE
            )
        )
    ).locator(".dz-v")


with sync_playwright() as p:

    browser = p.chromium.launch(headless=True, executable_path=CHROME)

    # TEST 1: Complete a fictional petition
    page = browser.new_page()
    page.set_default_timeout(10000)

    page.goto(PAGE + "?controls=1&source=automated")

    descriptions = 0
    start = time.monotonic()

    for step in range(120):

        fields = page.locator(
            "#prep-root input[type=text], "
            "#prep-root textarea"
        )

        for field in fields.all():

            if field.get_attribute("data-f") == "inc.what":
                field.fill(DESCRIPTION)
                descriptions += 1
            else:
                field.fill("Example")

        for field in page.locator(
            "#prep-root input[type=checkbox]"
        ).all():

            if not field.is_checked():
                field.check()

        radios = page.locator(
            "#prep-root input[type=radio]"
        )

        if radios.count():
            radios.first.check()

        for field in page.locator(
            "#prep-root input[type=text]"
        ).all():

            if not field.input_value():
                field.fill("Example")

        next_button = page.locator(
            "#prep-root [data-nav='next']"
        )

        if not next_button.count():
            break

        next_button.click()

    with page.expect_response(
        lambda response:
            "/rpc/record_usability_run" in response.url
            and response.request.method == "POST",
        timeout=30000
    ) as database_response:

        page.locator(
            "#prep-root [data-nav='submit']"
        ).click()

    response = database_response.value

    assert response.ok, (
        "Supabase rejected completed run: "
        + response.text()
    )

    payload = response.request.post_data_json

    assert payload["completed"] is True
    assert payload["last_step_id"] == "submitted"
    assert payload["source"] == "automated"

    assert payload["incident_count"] == 1
    assert payload["incident_words"] == WORDS
    assert payload["incident_chars"] == CHARS

    assert isinstance(payload["first_step_id"], str)
    assert not payload["first_step_id"].isdigit()
    assert payload["seconds_spent"] >= 0

    print("PASS: Completed run saved to Supabase")
    print("Completed run statistics:", payload)

    elapsed = round(time.monotonic() - start)

    dashboard(page)

    assert descriptions > 0, (
        "Incident description field was not reached"
    )

    expect(metric(page, "petition sent")).to_have_text("1")

    expect(metric(page, "forms completed")).to_have_text("1")

    expect(metric(
        page, "average incident description length"
    )).to_have_text(str(WORDS) + " words")

    expect(metric(
        page, "average incident character count"
    )).to_have_text(str(CHARS) + " chars")

    completion = metric(
        page, "average form completion time"
    ).inner_text()

    assert completion != "None yet"

    print("PASS: Fictional petition submitted")
    print("PASS: Incident word count =", WORDS)
    print("PASS: Incident character count =", CHARS)
    print("PASS: Completion time =", completion)
    print("Browser test elapsed time =", elapsed, "sec")

    page.close()

    # TEST 2: Incomplete petition attempt
    page = browser.new_page()
    page.set_default_timeout(10000)
    page.goto(PAGE + "?source=automated")

    page.locator("[data-signin='filer']").first.click()
    page.locator("#si-go").click()

    page.locator(
        "#prep-root [data-nav='next']"
    ).click()

    with page.expect_response(
        lambda response:
            "/rpc/record_usability_run" in response.url
            and response.request.method == "POST",
        timeout=30000
    ) as database_response:

        page.locator("#logout").click()

    response = database_response.value

    assert response.ok, (
        "Supabase rejected incomplete run: "
        + response.text()
    )

    payload = response.request.post_data_json

    assert payload["completed"] is False
    assert payload["source"] == "automated"

    assert isinstance(payload["first_step_id"], str)
    assert isinstance(payload["last_step_id"], str)

    assert not payload["first_step_id"].isdigit()
    assert not payload["last_step_id"].isdigit()
    assert payload["last_step_id"] != "submitted"
    assert payload["seconds_spent"] >= 0

    print("PASS: Incomplete run saved to Supabase")
    print("Incomplete run statistics:", payload)

    page.locator("[data-enter='clerk']:visible").first.click()
    page.locator("#si-go").click()

    dashboard(page)

    expect(metric(
        page, "forms started"
    )).to_have_text("1")

    expect(metric(
        page, "incomplete forms"
    )).to_have_text("1")

    expect(metric(
        page, "forms completed"
    )).to_have_text("0")

    print("PASS: Starting attempt recorded")
    print("PASS: Incomplete attempt recorded")

    browser.close()

    print("\nBROWSER USABILITY TESTS PASSED")