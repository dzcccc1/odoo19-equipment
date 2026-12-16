"""Seed the demonstration database for the Educational Equipment module.

Run inside the Odoo 19 container (shell), for example:

    Get-Content scripts/seed_demo.py |
        docker compose run --rm -T odoo odoo shell -d equipment_lab --no-http

WARNING: the script is intended for the demonstration database only. It removes
existing equipment and requests (keeping the reference categories) and creates
a reproducible set of users, inventory items and requests in different states.
"""
import base64
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

PASSWORD = 'Equipment2026!'
ADMIN_PASSWORD = 'EquipmentAdmin2026!'
RESET_DEMO_DATA = True

company = env.company
company.write({'name': 'VlSU Equipment Service'})
logo_path = '/mnt/extra-addons/edu_equipment/static/description/icon.png'
if os.path.exists(logo_path):
    with open(logo_path, 'rb') as logo_file:
        company.write({'logo': base64.b64encode(logo_file.read())})
env['ir.config_parameter'].sudo().set_param(
    'web.base.url', 'http://localhost:8070'
)
env['ir.config_parameter'].sudo().set_param(
    'report.url', 'http://127.0.0.1:8069'
)

base_user = env.ref('base.group_user')
group_requester = env.ref('edu_equipment.group_equipment_user')
group_specialist = env.ref('edu_equipment.group_equipment_specialist')
group_manager = env.ref('edu_equipment.group_equipment_manager')

admin = env.ref('base.user_admin')
admin.write(
    {
        'password': ADMIN_PASSWORD,
        'tz': 'Europe/Moscow',
        'group_ids': [(4, group_manager.id)],
    }
)


def ensure_user(login, name, groups):
    user = env['res.users'].with_context(active_test=False).search(
        [('login', '=', login)], limit=1
    )
    vals = {
        'name': name,
        'login': login,
        'email': '%s@equipment.local' % login,
        'tz': 'Europe/Moscow',
        'password': PASSWORD,
        'group_ids': [(6, 0, [base_user.id] + [g.id for g in groups])],
    }
    if user:
        user.write(vals)
    else:
        user = env['res.users'].with_context(no_reset_password=True).create(vals)
    return user


employee1 = ensure_user('employee1', 'Пётр Иванов', [group_requester])
employee2 = ensure_user('employee2', 'Анна Соколова', [group_requester])
specialist1 = ensure_user('specialist1', 'Алексей Смирнов', [group_specialist])
specialist2 = ensure_user('specialist2', 'Мария Кузнецова', [group_specialist])
manager = ensure_user('manager', 'Игорь Волков', [group_manager])

if RESET_DEMO_DATA:
    env['edu.equipment.request'].sudo().search([]).unlink()
    env['edu.equipment.item'].sudo().search([]).unlink()
    seq = env.ref('edu_equipment.seq_equipment_request')
    seq.write({'number_next': 1})

cat = {category.code: category for category in env['edu.equipment.category'].search([])}


def make_item(name, inv, category_code, serial, brand, model, location,
              purchase_date, cost, condition='good'):
    return env['edu.equipment.item'].create(
        {
            'name': name,
            'inventory_number': inv,
            'category_id': cat[category_code].id,
            'serial_number': serial,
            'brand': brand,
            'model_name': model,
            'location': location,
            'purchase_date': purchase_date,
            'purchase_cost': cost,
            'condition': condition,
        }
    )


items = {
    'laptop_deal': make_item(
        'Dell Latitude 5440', 'INV-2026-001', 'LAP', 'DL5440-001', 'Dell',
        'Latitude 5440', 'Main warehouse', '2025-03-10', 1250.0,
    ),
    'laptop_hp': make_item(
        'HP EliteBook 840 G9', 'INV-2026-002', 'LAP', 'HP840-002', 'HP',
        'EliteBook 840 G9', 'Main warehouse', '2024-09-15', 1400.0,
    ),
    'monitor_dell': make_item(
        'Dell UltraSharp U2723QE', 'INV-2026-003', 'MON', 'DU27-003', 'Dell',
        'UltraSharp U2723QE', 'Room 204', '2025-02-20', 520.0,
    ),
    'projector': make_item(
        'Epson EB-FH52 Projector', 'INV-2026-004', 'MON', 'EP-FH52-004',
        'Epson', 'EB-FH52', 'Room 204', '2024-11-05', 900.0,
    ),
    'switch': make_item(
        'Cisco Catalyst 2960-X Switch', 'INV-2026-005', 'NET', 'CS2960-005',
        'Cisco', 'WS-C2960X-24TS-L', 'IT lab', '2023-06-12', 2100.0,
    ),
    'camera_sony': make_item(
        'Sony Alpha 6400 Camera Kit', 'INV-2026-006', 'AV', 'SN6400-006',
        'Sony', 'Alpha 6400', 'Media room', '2025-04-18', 1100.0,
    ),
    'headset': make_item(
        'Jabra Evolve2 65 Headset', 'INV-2026-007', 'AV', 'JB65-007', 'Jabra',
        'Evolve2 65', 'Main warehouse', '2025-01-22', 220.0,
    ),
    'tablet': make_item(
        'Apple iPad Air 5', 'INV-2026-008', 'LAP', 'IPAD5-008', 'Apple',
        'iPad Air 5', 'Main warehouse', '2024-10-30', 750.0,
    ),
    'printer': make_item(
        'HP LaserJet Pro M404dn', 'INV-2026-009', 'OFF', 'HP404-009', 'HP',
        'LaserJet Pro M404dn', 'Room 204', '2023-03-14', 350.0,
    ),
    'webcam': make_item(
        'Logitech Brio 4K Webcam', 'INV-2026-010', 'AV', 'LB4K-010', 'Logitech',
        'Brio 4K', 'Main warehouse', '2025-05-02', 180.0,
    ),
    'dock': make_item(
        'Lenovo ThinkPad USB-C Dock', 'INV-2026-011', 'PER', 'LNDOCK-011',
        'Lenovo', 'ThinkPad USB-C Dock Gen2', 'Main warehouse', '2024-12-01', 250.0,
    ),
    'camera_canon': make_item(
        'Canon EOS R50 Camera', 'INV-2026-012', 'AV', 'CNR50-012', 'Canon',
        'EOS R50', 'Media room', '2025-09-09', 950.0, condition='new',
    ),
    'workstation': make_item(
        'Dell Precision 5680 Workstation', 'INV-2026-013', 'LAP', 'DP5680-013',
        'Dell', 'Precision 5680', 'IT lab', '2025-06-20', 2800.0,
    ),
    'monitor_old': make_item(
        'Acer V226HQL Monitor', 'INV-2026-014', 'MON', 'AC226-014', 'Acer',
        'V226HQL', 'Storage room', '2019-08-15', 120.0, condition='damaged',
    ),
}

Request = env['edu.equipment.request']
today = datetime.now(ZoneInfo('Europe/Moscow')).date()


def create_request(user, item, title, purpose, expected_days):
    return Request.with_user(user).create(
        {
            'name': title,
            'equipment_id': item.id,
            'purpose': purpose,
            'expected_return_date': today + timedelta(days=expected_days),
        }
    )


def assign_and_approve(request, specialist):
    request.with_user(manager).write({'specialist_id': specialist.id})
    request.with_user(manager).action_approve()


requests = {}

# 1. New request.
requests['r1'] = create_request(
    employee1,
    items['laptop_deal'],
    'Laptop for the conference trip',
    'Presentation and demonstration at the university conference in Moscow.',
    5,
)

# 2. Issued request that is already overdue.
requests['r2'] = create_request(
    employee2,
    items['laptop_hp'],
    'Laptop for remote work',
    'Remote development sprint; the laptop was expected back two days ago.',
    5,
)
requests['r2'].with_user(manager).write(
    {'expected_return_date': today - timedelta(days=2)}
)
assign_and_approve(requests['r2'], specialist2)
requests['r2'].with_user(specialist2).action_issue()

# 3. Another new request.
requests['r3'] = create_request(
    employee1,
    items['monitor_dell'],
    'Second monitor for the workplace',
    'Additional display for the analytics workstation in Room 204.',
    6,
)

# 4. Approved and waiting for issue.
requests['r4'] = create_request(
    employee1,
    items['projector'],
    'Projector for the workshop',
    'Two-day software engineering workshop in Room 204.',
    4,
)
assign_and_approve(requests['r4'], specialist1)

# 5. Another approved request.
requests['r5'] = create_request(
    employee2,
    items['switch'],
    'Network switch for the lab',
    'Temporary switch for the network lab exercise.',
    3,
)
assign_and_approve(requests['r5'], specialist2)

# 6. Issued request, on time.
requests['r6'] = create_request(
    employee1,
    items['camera_sony'],
    'Camera kit for video interviews',
    'Recording interviews for the student portfolio project.',
    2,
)
assign_and_approve(requests['r6'], specialist1)
requests['r6'].with_user(specialist1).action_issue()

# 7. Returned on time.
requests['r7'] = create_request(
    employee1,
    items['headset'],
    'Headset for online classes',
    'Online lectures and English classes during the week.',
    4,
)
assign_and_approve(requests['r7'], specialist1)
requests['r7'].with_user(specialist1).action_issue()
requests['r7'].with_user(specialist1).write({'condition_on_return': 'good'})
requests['r7'].with_user(specialist1).action_return()

# 8. Returned late and damaged -> equipment goes to maintenance.
requests['r8'] = create_request(
    employee2,
    items['tablet'],
    'Tablet for a field survey',
    'Field data collection for the campus infrastructure survey.',
    4,
)
requests['r8'].with_user(manager).write(
    {'expected_return_date': today - timedelta(days=1)}
)
assign_and_approve(requests['r8'], specialist2)
requests['r8'].with_user(specialist2).action_issue()
requests['r8'].with_user(specialist2).write(
    {
        'condition_on_return': 'damaged',
        'return_note': 'Cracked corner of the case; protective film is missing.',
    }
)
requests['r8'].with_user(specialist2).action_return()

# 9. Cancelled by manager.
requests['r9'] = create_request(
    employee1,
    items['printer'],
    'Printer for the department',
    'Shared printer for the department office.',
    7,
)
requests['r9'].with_user(manager).action_cancel()

# 10. Another issued request.
requests['r10'] = create_request(
    employee1,
    items['webcam'],
    'Webcam for online meetings',
    'Weekly project sync meetings with the team.',
    2,
)
assign_and_approve(requests['r10'], specialist1)
requests['r10'].with_user(specialist1).action_issue()

# 11. Another cancelled request.
requests['r11'] = create_request(
    employee2,
    items['dock'],
    'USB-C dock for home office',
    'Temporary docking station for remote work.',
    5,
)
requests['r11'].with_user(manager).action_cancel()

# 14. Retired item, no request.
items['monitor_old'].with_user(manager).action_retire()

# 12 and 13 remain available and have no requests.

env.cr.commit()

print('=' * 70)
print('Demo data created')
print('=' * 70)
print('Users:')
print('  admin       / %s  (manager group, for installation)' % ADMIN_PASSWORD)
print('  manager     / %s  (Equipment Manager)' % PASSWORD)
print('  specialist1 / %s  (Equipment Specialist)' % PASSWORD)
print('  specialist2 / %s  (Equipment Specialist)' % PASSWORD)
print('  employee1   / %s  (Equipment Requester)' % PASSWORD)
print('  employee2   / %s  (Equipment Requester)' % PASSWORD)
print('Equipment items: %s' % env['edu.equipment.item'].search_count([]))
print('Requests: %s' % env['edu.equipment.request'].search_count([]))
for state in ('new', 'approved', 'issued', 'returned', 'cancelled'):
    print('  %-9s : %s' % (state, env['edu.equipment.request'].search_count([('state', '=', state)])))
print('Request numbers:')
for req in env['edu.equipment.request'].search([], order='id asc'):
    print('  %-10s %-10s %s' % (req.number, req.state, req.name))
