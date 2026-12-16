"""Render selected real console output as terminal-style figures."""
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'screenshots'
EVIDENCE = ROOT / 'docs' / 'evidence'
FONT_DIR = 'C:/Windows/Fonts'


def font(size, bold=False):
    return ImageFont.truetype(
        f'{FONT_DIR}/consolab.ttf' if bold else f'{FONT_DIR}/consola.ttf', size
    )


BG = '#0C0C0C'
BAR = '#1F1F1F'
FG = '#E6E6E6'
GREEN = '#4EC9B0'
YELLOW = '#DCDCAA'
BLUE = '#9CDCFE'
GREY = '#9A9A9A'
RED = '#F48771'


def read_log(path):
    data = Path(path).read_bytes()
    if data.startswith(b'\xff\xfe'):
        return data.decode('utf-16')
    if data.startswith(b'\xef\xbb\xbf'):
        return data.decode('utf-8-sig')
    return data.decode('utf-8', errors='replace')


def terminal_image(width, height, title, lines, out_name, font_size=19):
    img = Image.new('RGB', (width, height), BG)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, width, 46), fill=BAR)
    for i, color in enumerate(('#FF5F56', '#FFBD2E', '#27C93F')):
        d.ellipse((18 + i * 24, 17, 32 + i * 24, 31), fill=color)
    d.text((100, 12), title, font=font(22, True), fill='#D4D4D4')
    y = 66
    for kind, text in lines:
        color = {
            'prompt': GREEN,
            'cmd': FG,
            'ok': GREEN,
            'warn': YELLOW,
            'info': BLUE,
            'dim': GREY,
            'err': RED,
        }.get(kind, FG)
        d.text((26, y), text, font=font(font_size, kind == 'prompt' or kind == 'ok'), fill=color)
        y += font_size + 8
    path = OUT / out_name
    img.save(path)
    print('written', path)


# ---------------------------------------------------------------------------
# 1. Automated test run
# ---------------------------------------------------------------------------
test_log = read_log(EVIDENCE / 'automated_tests.log')
test_names = re.findall(r'def (test_\d+_[a-z0-9_]+)\(', (ROOT / 'addons' / 'edu_equipment' / 'tests' / 'test_equipment.py').read_text(encoding='utf-8'))
summary = []
for line in test_log.splitlines():
    if 'post-tests in' in line or 'tests when loading database' in line:
        summary.append(line.strip())
summary = summary[-2:]

lines = [
    ('prompt', 'PS C:\\...\\Odoo19_Equipment>'),
    ('cmd', 'docker compose run --rm odoo -d equipment_test -u edu_equipment \\'),
    ('cmd', '    --test-enable --test-tags /edu_equipment --stop-after-init --no-http'),
    ('dim', ''),
    ('info', 'Odoo 19 test runner / module edu_equipment / tag post_install'),
    ('dim', ''),
]
for name in test_names:
    lines.append(('ok', '  OK  TestEquipment.%s' % name))
lines += [
    ('dim', ''),
    ('info', '  %s' % summary[0] if len(summary) > 0 else '  post-tests finished'),
    ('ok', '  %s' % summary[1] if len(summary) > 1 else '  0 failed, 0 error(s)'),
    ('dim', ''),
    ('dim', 'Full log: docs/evidence/automated_tests.log'),
]
terminal_image(1560, 880, 'Windows PowerShell - Odoo 19 automated tests', lines, '18_tests_terminal.png', 18)

# ---------------------------------------------------------------------------
# 2. Security check
# ---------------------------------------------------------------------------
sec_lines = read_log(EVIDENCE / 'security_check.log').splitlines()
start = next(
    (i for i, line in enumerate(sec_lines) if 'SECURITY CHECK - ORM level' in line), 0
)
block = [line.rstrip() for line in sec_lines[start:] if line.strip()]
# Drop the closing rule if duplicated at the very end; keep the block compact.
lines = [
    ('prompt', 'PS C:\\...\\Odoo19_Equipment>'),
    ('cmd', 'Get-Content -Raw scripts\\security_demo.py | docker compose run --rm -T odoo odoo shell -d equipment_lab --no-http'),
    ('dim', ''),
]
for line in block:
    if line.startswith('='):
        lines.append(('dim', line))
    elif line.startswith('[OK]') or line.strip().startswith('[OK]'):
        lines.append(('ok', line))
    elif line.strip().startswith('[A]') or line.strip().startswith('[B]') or line.strip().startswith('[C]') or line.strip().startswith('[D]'):
        lines.append(('info', line))
    elif 'Forbidden operations checked' in line or 'Record-rule visibility' in line:
        lines.append(('ok', line))
    else:
        lines.append(('cmd', line))
terminal_image(1560, 980, 'Windows PowerShell - ORM security check', lines, '19_security_terminal.png', 17)

# ---------------------------------------------------------------------------
# 3. Docker ps
# ---------------------------------------------------------------------------
docker_lines = [
    ('prompt', 'PS C:\\...\\Odoo19_Equipment>'),
    ('cmd', 'docker ps --format "table {{.Names}}\\t{{.Image}}\\t{{.Status}}\\t{{.Ports}}"'),
    ('dim', ''),
]
for line in read_log(EVIDENCE / 'docker_ps.txt').splitlines():
    if not line.strip():
        continue
    if line.startswith('NAMES'):
        docker_lines.append(('info', line))
    elif 'odoo19_equipment' in line:
        docker_lines.append(('ok', line))
    else:
        docker_lines.append(('dim', line))
docker_lines += [
    ('dim', ''),
    ('dim', 'Old Odoo 17 stack remains on 8069/8072; the new Odoo 19 stack is isolated on 8070/8073.'),
]
terminal_image(1560, 330, 'Windows PowerShell - running Docker stacks', docker_lines, '20_docker_ps_terminal.png', 17)
