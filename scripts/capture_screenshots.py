"""Capture the Odoo 19 screenshots used in the report and README.

The script talks to the running demonstration instance at http://localhost:8070.
Demo accounts and passwords are defined in scripts/seed_demo.py.
"""
import sys
import io
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'screenshots'
OUT.mkdir(parents=True, exist_ok=True)
BASE = 'http://localhost:8070'
PASSWORD = 'Equipment2026!'
ADMIN_PASSWORD = 'EquipmentAdmin2026!'

# Request IDs in the final seeded demonstration database.
NEW_REQUEST = 34
APPROVED_REQUEST = 37
ISSUED_REQUEST = 39
OVERDUE_REQUEST = 35
RETURNED_REQUEST = 40
LATE_DAMAGED_REQUEST = 41
ISSUED_EQUIPMENT = 44
MAINTENANCE_EQUIPMENT = 50
RETIRED_EQUIPMENT = 56


def login(context, login_name, password=PASSWORD):
    page = context.new_page()
    page.goto(BASE + '/web/login', wait_until='domcontentloaded', timeout=60000)
    page.fill('input[name="login"]', login_name)
    page.fill('input[name="password"]', password)
    page.click('button[type="submit"]')
    page.wait_for_load_state('domcontentloaded', timeout=60000)
    page.wait_for_timeout(4500)
    page.wait_for_selector('.o_web_client', timeout=30000)
    return page


def goto(page, path, wait_selector=None, extra_wait=2500):
    page.goto(BASE + path, wait_until='domcontentloaded', timeout=60000)
    page.wait_for_timeout(extra_wait)
    if wait_selector:
        page.wait_for_selector(wait_selector, timeout=30000)
    page.wait_for_timeout(1000)


def shot(page, name):
    path = OUT / name
    page.screenshot(path=str(path))
    print('saved', path.name, path.stat().st_size, 'bytes', flush=True)


with sync_playwright() as p:
    browser = p.chromium.launch(channel='msedge', headless=True)

    # ------------------------------------------------------------------
    # Administrator: installed application card in Apps
    # ------------------------------------------------------------------
    ctx = browser.new_context(
        viewport={'width': 1600, 'height': 1000}, locale='en-US'
    )
    page = login(ctx, 'admin', ADMIN_PASSWORD)
    goto(page, '/odoo/apps', wait_selector='.o_kanban_view')
    search = page.locator('input.o_searchview_input')
    search.fill('Educational Equipment')
    search.press('Enter')
    page.wait_for_timeout(4000)
    shot(page, '01_apps_installed.png')
    ctx.close()

    # ------------------------------------------------------------------
    # Manager: requests, search filters, Kanban, forms, inventory
    # ------------------------------------------------------------------
    ctx = browser.new_context(
        viewport={'width': 1600, 'height': 1050}, locale='en-US'
    )
    page = login(ctx, 'manager')

    goto(page, '/odoo/action-88', wait_selector='.o_list_view')
    shot(page, '02_requests_list.png')

    goto(page, '/odoo/action-87', wait_selector='.o_list_view')
    shot(page, '03_inventory_list.png')

    goto(page, f'/odoo/action-87/{ISSUED_EQUIPMENT}', wait_selector='.o_form_view')
    shot(page, '04_equipment_form_issued.png')

    goto(page, f'/odoo/action-87/{MAINTENANCE_EQUIPMENT}', wait_selector='.o_form_view')
    shot(page, '05_equipment_form_maintenance.png')

    goto(page, f'/odoo/action-87/{RETIRED_EQUIPMENT}', wait_selector='.o_form_view')
    shot(page, '06_equipment_form_retired.png')

    goto(page, '/odoo/action-86', wait_selector='.o_list_view')
    shot(page, '07_categories_list.png')

    goto(page, f'/odoo/action-88/{NEW_REQUEST}', wait_selector='.o_form_view')
    shot(page, '08_request_form_new_manager.png')

    goto(page, f'/odoo/action-88/{OVERDUE_REQUEST}', wait_selector='.o_form_view')
    shot(page, '09_request_form_issued_overdue.png')

    goto(page, f'/odoo/action-88/{LATE_DAMAGED_REQUEST}', wait_selector='.o_form_view')
    shot(page, '10_request_form_returned_damaged.png')

    # Search menu (filters + group by).
    goto(page, '/odoo/action-88', wait_selector='.o_list_view')
    page.locator('input.o_searchview_input').click()
    page.wait_for_timeout(1200)
    shot(page, '11_search_filters_menu.png')

    # Apply Overdue filter and group by Specialist; expand the group.
    menu = page.locator('.dropdown-menu:visible')
    menu.get_by_text('Overdue', exact=True).click()
    page.wait_for_timeout(2500)
    page.locator('input.o_searchview_input').click()
    page.wait_for_timeout(1200)
    menu = page.locator('.dropdown-menu:visible')
    menu.get_by_text('Specialist', exact=True).click()
    page.wait_for_timeout(2500)
    page.keyboard.press('Escape')
    page.wait_for_timeout(800)
    header = page.locator('.o_group_header').first
    if header.count():
        header.click()
        page.wait_for_timeout(1800)
    shot(page, '12_search_overdue_grouped.png')

    # Requests Kanban grouped by state.
    ctx2 = browser.new_context(
        viewport={'width': 1800, 'height': 1050}, locale='en-US'
    )
    page2 = login(ctx2, 'manager')
    goto(page2, '/odoo/action-88?view_type=kanban', wait_selector='.o_kanban_view')
    shot(page2, '13_requests_kanban.png')
    ctx2.close()
    ctx.close()

    # ------------------------------------------------------------------
    # Requester: only own requests and the creation form
    # ------------------------------------------------------------------
    ctx = browser.new_context(
        viewport={'width': 1600, 'height': 1050}, locale='en-US'
    )
    page = login(ctx, 'employee1')
    goto(page, '/odoo/action-88', wait_selector='.o_list_view')
    shot(page, '14_employee_requests.png')
    goto(page, f'/odoo/action-88/{NEW_REQUEST}', wait_selector='.o_form_view')
    shot(page, '15_employee_request_form.png')
    ctx.close()

    # ------------------------------------------------------------------
    # Specialist: only assigned requests; issue action on an approved one
    # ------------------------------------------------------------------
    ctx = browser.new_context(
        viewport={'width': 1600, 'height': 1050}, locale='en-US'
    )
    page = login(ctx, 'specialist1')
    goto(page, '/odoo/action-88', wait_selector='.o_list_view')
    shot(page, '16_specialist_requests.png')
    goto(page, f'/odoo/action-88/{APPROVED_REQUEST}', wait_selector='.o_form_view')
    shot(page, '17_specialist_request_approved.png')
    ctx.close()

    browser.close()

print('done')
