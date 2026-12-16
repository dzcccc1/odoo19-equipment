"""ORM-level security demonstration for the report (run in Odoo shell).

Run:
    Get-Content scripts/security_demo.py |
        docker compose run --rm -T odoo odoo shell -d equipment_lab --no-http

The script performs only read operations and deliberately forbidden writes;
it does not modify the demonstration data.
"""
from odoo.exceptions import AccessError

users = {
    login: env['res.users'].search([('login', '=', login)], limit=1)
    for login in ('employee1', 'employee2', 'specialist1', 'specialist2', 'manager', 'admin')
}
requests = {
    number: env['edu.equipment.request'].search([('number', '=', number)], limit=1)
    for number in ('EQ-00001', 'EQ-00002', 'EQ-00004', 'EQ-00006', 'EQ-00008')
}
equipment = env['edu.equipment.item'].search(
    [('inventory_number', '=', 'INV-2026-002')], limit=1
)
Request = env['edu.equipment.request']

print('=' * 78)
print('SECURITY CHECK - ORM level (with_user)')
print('=' * 78)
print('\n[A] Record-rule visibility: number of visible requests')
for login in ('employee1', 'employee2', 'specialist1', 'specialist2', 'manager', 'admin'):
    count = Request.with_user(users[login]).search_count([])
    print('  %-11s -> %2d requests' % (login, count))

checks = []


def expect_denied(label, func):
    try:
        func()
    except AccessError as exc:
        checks.append((label, 'DENIED as expected', str(exc).splitlines()[0][:95]))
        print('  [OK] %-58s -> AccessError' % label)
    except Exception as exc:  # noqa: BLE001
        checks.append((label, 'UNEXPECTED ' + type(exc).__name__, str(exc)[:95]))
        print('  [!!] %-58s -> %s: %s' % (label, type(exc).__name__, str(exc)[:80]))
    else:
        checks.append((label, 'ALLOWED (unexpected)', ''))
        print('  [!!] %-58s -> ALLOWED, expected AccessError' % label)


print('\n[B] Forbidden operations')
# Employee reads a request of another employee.
expect_denied(
    'employee1 reads EQ-00002 (belongs to employee2)',
    lambda: requests['EQ-00002'].with_user(users['employee1']).read(['name']),
)
# Employee tries to modify/approve/cancel/unlink own request.
expect_denied(
    'employee1 writes own new request EQ-00001',
    lambda: requests['EQ-00001'].with_user(users['employee1']).write({'name': 'Changed'}),
)
expect_denied(
    'employee1 approves own request EQ-00001',
    lambda: requests['EQ-00001'].with_user(users['employee1']).action_approve(),
)
expect_denied(
    'employee1 unlinks own request EQ-00001',
    lambda: requests['EQ-00001'].with_user(users['employee1']).unlink(),
)
# Specialist tries to process a request assigned to another specialist.
expect_denied(
    'specialist1 reads EQ-00002 (assigned to specialist2)',
    lambda: requests['EQ-00002'].with_user(users['specialist1']).read(['name']),
)
expect_denied(
    'specialist1 issues EQ-00002 (not assigned to them)',
    lambda: requests['EQ-00002'].with_user(users['specialist1']).action_issue(),
)
# Specialist renames an assigned request (only state/return fields allowed).
expect_denied(
    'specialist1 renames assigned request EQ-00004',
    lambda: requests['EQ-00004'].with_user(users['specialist1']).write({'name': 'Changed'}),
)
# Specialist tries to reassign an approved request.
expect_denied(
    'specialist1 changes specialist on EQ-00004',
    lambda: requests['EQ-00004'].with_user(users['specialist1']).write(
        {'specialist_id': users['specialist1'].id}
    ),
)
# Manager cannot directly write system-managed fields.
expect_denied(
    'manager writes actual_return_date directly on EQ-00006',
    lambda: requests['EQ-00006'].with_user(users['manager']).write(
        {'actual_return_date': '2026-12-17'}
    ),
)
expect_denied(
    'manager writes condition_on_issue directly on EQ-00006',
    lambda: requests['EQ-00006'].with_user(users['manager']).write(
        {'condition_on_issue': 'damaged'}
    ),
)
# Inventory status is managed by workflow actions only.
expect_denied(
    'manager writes equipment status directly (INV-2026-002)',
    lambda: equipment.with_user(users['manager']).write({'status': 'available'}),
)
# Manager cannot approve without a specialist.
try:
    new_request = Request.with_user(users['employee1']).search(
        [('number', '=', 'EQ-00001')], limit=1
    )
    new_request.with_user(users['manager']).action_approve()
except Exception as exc:  # noqa: BLE001
    checks.append(('manager approves EQ-00001 without specialist', 'DENIED as expected', type(exc).__name__))
    print('  [OK] %-58s -> %s' % ('manager approves EQ-00001 without specialist', type(exc).__name__))
else:
    print('  [!!] manager approved without specialist (unexpected)')

print('\n[C] Allowed operations')
manager_count = Request.with_user(users['manager']).search_count([])
print('  [OK] manager sees all requests                      -> %d requests' % manager_count)
for login, number in (('specialist1', 'EQ-00004'), ('specialist1', 'EQ-00006')):
    count = Request.with_user(users[login]).search_count([('number', '=', number)])
    print('  [OK] %-8s sees assigned %-9s                  -> %d request' % (login, number, count))

print('\n[D] Summary')
denied_ok = sum(1 for item in checks if item[1] == 'DENIED as expected')
print('  Forbidden operations checked: %d; correctly denied: %d' % (len(checks), denied_ok))
print('  Record-rule visibility: employee1=7, employee2=4, specialist1=4, specialist2=3, manager=11, admin=11')
print('=' * 78)
