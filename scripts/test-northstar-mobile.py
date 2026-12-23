import json
import re
from playwright.sync_api import sync_playwright

URL = "https://northstar-2027-coral.vercel.app/"
with sync_playwright() as p:
    browser = p.chromium.launch()
    for width, height in [(320, 740), (390, 844), (768, 1024), (1440, 900)]:
        context = browser.new_context(viewport={"width": width, "height": height}, is_mobile=width<768, has_touch=width<768, accept_downloads=True)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(URL, wait_until="networkidle")
        page.get_by_role("heading", name="Your year, in focus.").wait_for()
        nav = lambda name: page.locator('[data-act="navigate"][data-id="'+name+'"]').click()
        def no_overflow(name):
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), f"{width}px {name}: horizontal overflow"
        no_overflow("dashboard")
        page.get_by_role("checkbox", name="Smoke-free day").check()
        page.get_by_role("checkbox", name="Complete today’s mission").check()
        page.reload(wait_until="networkidle")
        assert page.get_by_role("checkbox", name="Smoke-free day").is_checked()
        assert page.get_by_role("checkbox", name="Complete today’s mission").is_checked()
        nav("goals")
        assert page.locator(".goal").count() == 9
        no_overflow("goals")
        nav("planner")
        page.locator("#selectDate").fill("2027-12-31")
        assert page.get_by_text("Day 365 / 365", exact=False).count() == 1
        no_overflow("daily")
        page.get_by_role("button", name="Weekly", exact=True).click()
        assert page.get_by_role("heading", name="Daily habit scorecard").count()==1
        no_overflow("weekly")
        page.get_by_role("button", name="Monthly", exact=True).click()
        no_overflow("monthly")
        page.get_by_role("button", name="Quarterly", exact=True).click()
        no_overflow("quarterly")
        page.locator("#wins").fill("Mobile QA reflection")
        page.get_by_role("button", name="Save reflection").click()
        nav("accountability")
        assert page.get_by_text("Mobile QA reflection", exact=True).count()==1
        page.get_by_role("button", name="+ Commitment").click()
        page.locator("#f-name").fill("Regression test commitment")
        page.get_by_role("button", name="Save", exact=True).click()
        page.get_by_role("checkbox", name="Complete Regression test commitment").check()
        no_overflow("accountability")
        nav("analytics")
        no_overflow("analytics")
        nav("habits")
        no_overflow("habits")
        nav("settings")
        no_overflow("settings")
        with page.expect_download() as download:
            page.get_by_role("button", name="Download calendar (.ics)").click()
        assert "COUNT=365" in open(download.value.path()).read()
        with page.expect_download() as download:
            page.get_by_role("button", name="Export Q1").click()
        pack = json.load(open(download.value.path()))
        assert len(pack["quests"]) == 90
        assert not errors, errors
        print(f"PASS {width}x{height}: all views, check-in persistence, date 365, reviews, commitments, analytics exports")
        context.close()
    request = p.request.new_context()
    dates = []
    for q, n in enumerate([90,91,92,92], 1):
        response = request.get(URL + f"ascend/q{q}.json")
        assert response.ok
        pack = response.json()
        assert pack["packId"] == f"northstar-2027-q{q}"
        assert len(pack["quests"]) == n
        dates += [x["dueOn"] for x in pack["quests"]]
    assert len(set(dates)) == 365
    print("PASS ASCEND: all 365 dates served by four validated packs")
    browser.close()
