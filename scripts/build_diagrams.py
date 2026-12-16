"""Generate architecture, ER, state-machine and access-control diagrams."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'diagrams'
OUT.mkdir(parents=True, exist_ok=True)

FONT_DIR = 'C:/Windows/Fonts'
NAVY = '#17365D'
BLUE = '#1F4E79'
MID = '#2E75B6'
LIGHT_BLUE = '#EAF2F8'
SKY = '#D9E2F3'
GREEN = '#2E7D32'
LIGHT_GREEN = '#E8F5E9'
ORANGE = '#B26A00'
LIGHT_ORANGE = '#FFF3E0'
PURPLE = '#5B3A8A'
LIGHT_PURPLE = '#F1EBF8'
RED = '#B71C1C'
LIGHT_RED = '#FDECEA'
GREY = '#555555'
LIGHT_GREY = '#F2F2F2'
TEXT = '#202020'
WHITE = '#FFFFFF'
LINE = '#44546A'


def font(size, bold=False, mono=False):
    if mono:
        name = 'consolab.ttf' if bold else 'consola.ttf'
    else:
        name = 'segoeuib.ttf' if bold else 'segoeui.ttf'
    return ImageFont.truetype(f'{FONT_DIR}/{name}', size)


def text_size(draw, text, fnt):
    box = draw.multiline_textbbox((0, 0), text, font=fnt, spacing=6)
    return box[2] - box[0], box[3] - box[1]


def wrap(draw, text, fnt, max_width):
    words = text.split()
    lines = []
    current = ''
    for word in words:
        candidate = (current + ' ' + word).strip()
        if not current or text_size(draw, candidate, fnt)[0] <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return '\n'.join(lines)


def rounded(draw, rect, fill, outline=None, width=2, radius=22, shadow=True):
    x0, y0, x1, y1 = rect
    if shadow:
        draw.rounded_rectangle(
            (x0 + 5, y0 + 6, x1 + 5, y1 + 6), radius=radius, fill='#D9D9D9'
        )
    draw.rounded_rectangle(
        rect, radius=radius, fill=fill, outline=outline, width=width
    )


def arrow(draw, start, end, color=LINE, width=4, head=18, dashed=False):
    x0, y0 = start
    x1, y1 = end
    if dashed:
        import math
        length = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(length // 22))
        for i in range(0, steps, 2):
            a = i / steps
            b = min(1, (i + 1) / steps)
            draw.line(
                [(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a),
                 (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)],
                fill=color, width=width,
            )
    else:
        draw.line([(x0, y0), (x1, y1)], fill=color, width=width)
    import math
    angle = math.atan2(y1 - y0, x1 - x0)
    left = (
        x1 - head * math.cos(angle - math.pi / 6),
        y1 - head * math.sin(angle - math.pi / 6),
    )
    right = (
        x1 - head * math.cos(angle + math.pi / 6),
        y1 - head * math.sin(angle + math.pi / 6),
    )
    draw.polygon([(x1, y1), left, right], fill=color)


def title(draw, text, subtitle=None, width=2200):
    draw.text((60, 28), text, font=font(44, True), fill=NAVY)
    if subtitle:
        draw.text((62, 88), subtitle, font=font(25), fill=GREY)
    draw.line([(60, 132), (width - 60, 132)], fill=SKY, width=4)


# ===========================================================================
# 1. Architecture
# ===========================================================================
def build_architecture():
    W, H = 2200, 1320
    img = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(img)
    title(
        d,
        'Архитектура модуля edu_equipment в Odoo 19',
        'Изолированный стенд Docker Compose: web-клиент → Odoo Server → PostgreSQL',
        W,
    )

    # Browser / presentation layer.
    rounded(d, (690, 165, 1510, 320), SKY, MID, 3, 26, False)
    d.text((720, 182), 'Web-клиент Odoo 19 (Owl)', font=font(30, True), fill=NAVY)
    d.text(
        (720, 228),
        'List · Form · Kanban · Search · статусная строка · кнопки действий',
        font=font(24), fill=TEXT,
    )
    d.text(
        (720, 268),
        'Роли: Equipment Requester · Equipment Specialist · Equipment Manager',
        font=font(23), fill=GREY,
    )
    arrow(d, (1100, 320), (1100, 390), MID, 5, 20)
    d.text((1120, 340), 'HTTP / RPC', font=font(22, True), fill=MID)

    # Docker boundary.
    d.rounded_rectangle((70, 390, 2130, 1130), radius=30, outline=BLUE, width=4)
    d.rectangle((70, 390, 2129, 448), fill=BLUE)
    d.text(
        (100, 402),
        'Docker Compose: odoo19-equipment  ·  отдельный проект, порт 127.0.0.1:8070',
        font=font(27, True), fill=WHITE,
    )

    # Odoo container.
    rounded(d, (110, 485, 1100, 1075), LIGHT_BLUE, MID, 3, 20, False)
    d.rectangle((110, 485, 1100, 548), fill=MID)
    d.text((138, 497), 'odoo19_equipment_app  ·  odoo:19.0', font=font(27, True), fill=WHITE)
    d.text((138, 560), 'Odoo Server 19.0 (Python)', font=font(28, True), fill=NAVY)

    items = [
        ('HTTP / Web', 'Контроллеры, QWeb-шаблоны, статические ресурсы', '#FFFFFF'),
        ('Models (ORM)', 'edu.equipment.category · edu.equipment.item · edu.equipment.request', '#FFFFFF'),
        ('Бизнес-логика', 'create/write, переходы состояний, проверки ролей, overdue, возврат', '#FFFFFF'),
        ('Безопасность', 'res.groups · ir.model.access.csv · ir.rule (3 правила)', '#FFFFFF'),
        ('Отчёты и тесты', 'QWeb PDF «Equipment Handover Act» · 16 автоматических тестов', '#FFFFFF'),
    ]
    y = 600
    for head, body, fill in items:
        d.rounded_rectangle((140, y, 1072, y + 76), radius=12, fill=fill, outline='#9DC3E6', width=2)
        d.text((160, y + 8), head, font=font(24, True), fill=NAVY)
        d.text((160, y + 42), body, font=font(21), fill=TEXT)
        y += 84
    d.text(
        (140, 1024),
        'addons/edu_equipment  →  /mnt/extra-addons  (bind mount)',
        font=font(21), fill=GREY,
    )

    # Database container.
    rounded(d, (1160, 485, 2090, 1075), LIGHT_GREEN, GREEN, 3, 20, False)
    d.rectangle((1160, 485, 2090, 548), fill=GREEN)
    d.text((1188, 497), 'odoo19_equipment_db  ·  postgres:16', font=font(27, True), fill=WHITE)
    d.text((1188, 560), 'PostgreSQL 16', font=font(28, True), fill=GREEN)
    d.text((1188, 610), 'База данных: equipment_lab', font=font(25, True), fill=TEXT)
    d.text((1188, 655), 'Таблицы:', font=font(24, True), fill=TEXT)
    y2 = 700
    for line in (
        '• edu_equipment_category',
        '• edu_equipment_item',
        '• edu_equipment_request',
        '• res_users / res_groups / ir_rule',
        '• ir_sequence (нумерация EQ-00001)',
        '• ir_attachment (PDF-отчёты)',
    ):
        d.text((1210, y2), line, font=font(23), fill=TEXT)
        y2 += 38
    d.text((1188, 955), 'Volume: odoo19_equipment_pg_data', font=font(22), fill=GREY)
    d.text((1188, 995), 'Volume: odoo19_equipment_odoo_data', font=font(22), fill=GREY)

    arrow(d, (1100, 750), (1160, 750), BLUE, 4, 18)
    arrow(d, (1160, 815), (1100, 815), BLUE, 4, 18)
    d.text((1100, 688), 'ORM / SQL', font=font(21, True), fill=BLUE)

    # Host note.
    d.text(
        (70, 1175),
        'Хост: Docker Desktop. Старый учебный стенд Odoo 17 остаётся на 8069/8072; новый модуль развёрнут отдельно на 8070/8073.',
        font=font(22), fill=GREY,
    )
    d.text(
        (70, 1215),
        'Поток данных: XML-представления → ORM-методы → ACL/Record Rules → бизнес-проверки → транзакция PostgreSQL.',
        font=font(22), fill=GREY,
    )

    img.save(OUT / 'architecture.png')
    print('written', OUT / 'architecture.png')


# ===========================================================================
# 2. ER diagram
# ===========================================================================
def er_box(draw, x, y, w, header, color, fill, fields, font_size=23):
    header_h = 56
    row_h = 31
    h = header_h + row_h * len(fields) + 18
    rounded(draw, (x, y, x + w, y + h), fill, color, 3, 16, False)
    draw.rectangle((x, y, x + w, y + header_h), fill=color)
    draw.text((x + 18, y + 11), header, font=font(27, True), fill=WHITE)
    yy = y + header_h + 10
    for field in fields:
        if isinstance(field, tuple):
            name, kind = field
            draw.text((x + 18, yy), name, font=font(font_size, True), fill=NAVY)
            name_w = text_size(draw, name, font(font_size, True))[0]
            draw.text((x + 18 + name_w + 8, yy), kind, font=font(font_size - 2), fill=GREY)
        else:
            draw.text((x + 18, yy), field, font=font(font_size), fill=TEXT)
        yy += row_h
    return (x, y, x + w, y + h)


def build_er():
    W, H = 2400, 1410
    img = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(img)
    title(
        d,
        'ER-диаграмма моделей модуля edu_equipment',
        'Две основные связи 1:N (категория → оборудование → заявка) и ссылки заявки на res.users',
        W,
    )

    cat_fields = [
        ('id', 'PK, integer'),
        ('name', 'Char, required'),
        ('code', 'Char, unique'),
        ('description', 'Text'),
        ('active', 'Boolean'),
        ('equipment_count', 'computed'),
    ]
    item_fields = [
        ('id', 'PK, integer'),
        ('name', 'Char, required'),
        ('inventory_number', 'Char, unique'),
        ('serial_number', 'Char, unique'),
        ('category_id', 'FK → category'),
        ('brand / model_name', 'Char'),
        ('location', 'Char'),
        ('purchase_date', 'Date'),
        ('purchase_cost', 'Float (12,2)'),
        ('condition', 'Selection (4)'),
        ('status', 'Selection (4)'),
        ('active', 'Boolean'),
    ]
    req_fields = [
        ('id', 'PK, integer'),
        ('number', 'Char, unique'),
        ('name', 'Char, required'),
        ('employee_id', 'FK → res.users'),
        ('equipment_id', 'FK → equipment'),
        ('specialist_id', 'FK → res.users'),
        ('category_id', 'related, stored'),
        ('purpose', 'Text, required'),
        ('expected_return_date', 'Date, required'),
        ('state', 'Selection (5)'),
        ('actual_issue_date', 'Date'),
        ('condition_on_issue', 'Selection (4)'),
        ('condition_on_return', 'Selection (4)'),
        ('actual_return_date', 'Date'),
        ('return_status', 'computed'),
        ('overdue_days', 'computed'),
        ('approved_by_id / approved_at', 'FK → res.users'),
        ('issued_by_id / issued_at', 'FK → res.users'),
        ('returned_by_id / returned_at', 'FK → res.users'),
    ]
    user_fields = [
        ('id', 'PK, integer'),
        ('name', 'Char (partner)'),
        ('login', 'Char, unique'),
        ('group_ids', 'M2M → res.groups'),
    ]

    cat = er_box(d, 60, 350, 390, 'edu.equipment.category', MID, LIGHT_BLUE, cat_fields)
    item = er_box(d, 600, 250, 520, 'edu.equipment.item', BLUE, '#F4F9FD', item_fields)
    req = er_box(d, 1280, 190, 650, 'edu.equipment.request', PURPLE, LIGHT_PURPLE, req_fields)
    user = er_box(d, 2070, 350, 320, 'res.users', GREEN, LIGHT_GREEN, user_fields)

    # Category -> Equipment.
    arrow(d, (450, 540), (600, 540), BLUE, 4, 18)
    d.text((462, 482), '1', font=font(28, True), fill=BLUE)
    d.text((556, 482), 'N', font=font(28, True), fill=BLUE)
    d.text((450, 552), 'category_id', font=font(21, True), fill=BLUE)

    # Equipment -> Request.
    arrow(d, (1120, 540), (1280, 540), PURPLE, 4, 18)
    d.text((1132, 482), '1', font=font(28, True), fill=PURPLE)
    d.text((1236, 482), 'N', font=font(28, True), fill=PURPLE)
    d.text((1130, 552), 'equipment_id', font=font(21, True), fill=PURPLE)

    # Request -> Users.
    arrow(d, (1930, 480), (2070, 480), GREEN, 4, 18)
    d.text((1940, 424), 'N : 1', font=font(24, True), fill=GREEN)
    d.text((1940, 500), 'employee_id', font=font(20), fill=GREEN)
    d.text((1940, 528), 'specialist_id', font=font(20), fill=GREEN)
    d.text((1940, 556), 'audit users', font=font(20), fill=GREEN)

    # Notes.
    d.rounded_rectangle((60, 980, 1680, 1090), radius=16, fill=LIGHT_GREY, outline='#BFBFBF', width=2)
    d.text((84, 996), 'Ключевые ограничения и правила:', font=font(25, True), fill=NAVY)
    d.text(
        (84, 1036),
        'UNIQUE(inventory_number) · UNIQUE(serial_number) · UNIQUE(number) · UNIQUE(code)   |   на оборудование — только одна открытая заявка (new/approved/issued)',
        font=font(21), fill=TEXT,
    )
    d.text(
        (60, 1130),
        'Роли реализованы группами res.groups: group_equipment_user (заявитель), group_equipment_specialist (специалист), group_equipment_manager (руководитель);',
        font=font(22), fill=GREY,
    )
    d.text(
        (60, 1170),
        'Record Rules ограничивают выборку заявок по employee_id / specialist_id, ACL — доступ к моделям. Поле category_id — related-поле от equipment_id.category_id.',
        font=font(22), fill=GREY,
    )
    d.text(
        (60, 1250),
        '1 : N — одна категория содержит много единиц оборудования; одна единица оборудования участвует во многих заявках (история выдач и возвратов).',
        font=font(23), fill=NAVY,
    )

    img.save(OUT / 'er_diagram.png')
    print('written', OUT / 'er_diagram.png')


# ===========================================================================
# 3. State machine
# ===========================================================================
def build_states():
    W, H = 2200, 1140
    img = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(img)
    title(
        d,
        'Диаграмма состояний заявки на оборудование',
        'Пять состояний, ролевые переходы и автоматические действия над оборудованием',
        W,
    )

    def state_box(x, y, name, desc, color, fill):
        rounded(d, (x, y, x + 310, y + 150), fill, color, 4, 24, True)
        d.text((x + 24, y + 18), name, font=font(32, True), fill=color)
        d.text((x + 24, y + 68), desc, font=font(21), fill=TEXT, spacing=6)

    state_box(80, 310, 'New', 'новая заявка;\nрезерв оборудования', MID, LIGHT_BLUE)
    state_box(520, 310, 'Approved', 'специалист назначен;\nожидает выдачи', PURPLE, LIGHT_PURPLE)
    state_box(960, 310, 'Issued', 'оборудование выдано;\nконтроль срока', ORANGE, LIGHT_ORANGE)
    state_box(1400, 310, 'Returned', 'возврат принят;\nзаявка завершена', GREEN, LIGHT_GREEN)
    state_box(800, 680, 'Cancelled', 'отмена руководителем;\nоборудование свободно', GREY, LIGHT_GREY)

    # New -> Approved.
    arrow(d, (390, 385), (520, 385), MID, 4, 18)
    d.text((402, 190), 'action_approve()', font=font(22, True), fill=MID)
    d.text((402, 222), 'руководитель', font=font(20), fill=GREY)
    d.text((402, 250), '[назначен специалист]', font=font(19), fill=GREY)

    # Approved -> Issued.
    arrow(d, (830, 385), (960, 385), PURPLE, 4, 18)
    d.text((842, 190), 'action_issue()', font=font(22, True), fill=PURPLE)
    d.text((842, 222), 'назначенный специалист', font=font(20), fill=GREY)
    d.text((842, 250), 'или руководитель', font=font(20), fill=GREY)
    d.text((842, 276), '[оборудование доступно]', font=font(19), fill=GREY)

    # Issued -> Returned.
    arrow(d, (1270, 385), (1400, 385), ORANGE, 4, 18)
    d.text((1282, 190), 'action_return()', font=font(22, True), fill=ORANGE)
    d.text((1282, 222), 'назначенный специалист', font=font(20), fill=GREY)
    d.text((1282, 250), 'или руководитель', font=font(20), fill=GREY)
    d.text((1282, 276), '[condition_on_return]', font=font(19), fill=GREY)

    # New -> Cancelled and Approved -> Cancelled.
    arrow(d, (300, 460), (850, 680), GREY, 4, 18)
    d.text((300, 540), 'action_cancel()', font=font(21, True), fill=GREY)
    d.text((300, 570), 'руководитель', font=font(20), fill=GREY)
    arrow(d, (730, 460), (980, 680), GREY, 4, 18)
    d.text((990, 615), 'action_cancel()', font=font(21, True), fill=GREY)
    d.text((990, 645), 'руководитель', font=font(20), fill=GREY)

    # Automatic effects side panel.
    d.rounded_rectangle((1770, 245, 2140, 805), radius=18, fill='#F7F9FC', outline=MID, width=2)
    d.text((1790, 260), 'Автоматические', font=font(24, True), fill=NAVY)
    d.text((1790, 292), 'эффекты', font=font(24, True), fill=NAVY)
    lines = [
        'При выдаче:',
        '• actual_issue_date = today',
        '• issued_by_id = пользователь',
        '• condition_on_issue = condition',
        '• condition_on_return = condition',
        '• equipment.status = issued',
        '',
        'При возврате:',
        '• actual_return_date = today',
        '• returned_by_id = пользователь',
        '• return_status = met / failed',
        '• damaged → maintenance',
        '• иначе → available',
        '',
        'Контроль срока:',
        '• is_overdue = today > expected',
        '• overdue_days = разница дат',
    ]
    yy = 338
    for line in lines:
        if line.endswith(':'):
            d.text((1790, yy), line, font=font(21, True), fill=NAVY)
        else:
            d.text((1790, yy), line, font=font(19), fill=TEXT)
        yy += 26

    # Legend / explanation.
    d.rounded_rectangle((80, 900, 2120, 1045), radius=18, fill=LIGHT_GREY, outline='#C9C9C9', width=2)
    d.text((104, 916), 'Легенда и инварианты:', font=font(24, True), fill=NAVY)
    d.text((104, 956),
           'Переходы выполняются только методами action_* → write(). write() проверяет роль, допустимость перехода, доступность оборудования и заполненность полей.',
           font=font(22), fill=TEXT)
    d.text((104, 994),
           'Кнопки скрываются по группам, но серверная проверка обязательна. Терминальные состояния — Returned и Cancelled; повторная выдача оформляется новой заявкой.',
           font=font(22), fill=TEXT)
    d.text((80, 1075),
           'Одна единица оборудования может иметь только одну открытую заявку (new / approved / issued). Номер заявки формируется ir.sequence: EQ-00001, EQ-00002, …',
           font=font(21), fill=GREY)

    img.save(OUT / 'state_diagram.png')
    print('written', OUT / 'state_diagram.png')


# ===========================================================================
# 4. Access-control layers
# ===========================================================================
def build_access_layers():
    W, H = 1900, 760
    img = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(img)
    title(
        d,
        'Уровни серверной авторизации',
        'Права проверяются последовательно; сокрытие кнопки в интерфейсе не является защитой',
        W,
    )

    boxes = [
        (70, 'ACL', 'ir.model.access.csv',
         'Можно ли выполнить\nоперацию CRUD\nнад моделью?',
         'user: read/create\nspecialist: read/write\nmanager: read/write/create', MID, LIGHT_BLUE),
        (500, 'Record Rules', 'ir.rule',
         'Доступна ли\nконкретная запись?',
         'employee_id = user.id\nspecialist_id = user.id\nmanager: (1 = 1)', PURPLE, LIGHT_PURPLE),
        (930, 'Бизнес-логика', 'write() / action_*',
         'Допустимы ли поля,\nроль и переход?',
         'валидация переходов,\nсистемные даты,\nусловие возврата', ORANGE, LIGHT_ORANGE),
        (1360, 'ORM / SQL', 'PostgreSQL',
         'Транзакция\nи целостность',
         'UNIQUE, ON DELETE RESTRICT,\nACID, аудит', GREEN, LIGHT_GREEN),
    ]
    for i, (x, head, sub, question, examples, color, fill) in enumerate(boxes):
        rounded(d, (x, 190, x + 360, 570), fill, color, 3, 22, False)
        d.rectangle((x, 190, x + 360, 260), fill=color)
        d.text((x + 20, 202), head, font=font(28, True), fill=WHITE)
        d.text((x + 20, 275), sub, font=font(20, True), fill=color)
        d.text((x + 20, 320), question, font=font(23), fill=TEXT, spacing=7)
        d.line([(x + 20, 420), (x + 340, 420)], fill=color, width=2)
        d.text((x + 20, 442), examples, font=font(20), fill=GREY, spacing=6)
        if i < 3:
            arrow(d, (x + 360, 380), (x + 430, 380), LINE, 4, 18)

    d.text((70, 620), 'Пример отказа: специалист не может изменить имя заявки, руководитель не может напрямую записать actual_return_date,',
           font=font(23), fill=TEXT)
    d.text((70, 658), 'заявитель не может утвердить или удалить заявку. Все ограничения проверяются на сервере и покрыты тестами.',
           font=font(23), fill=TEXT)
    d.text((70, 710), 'Дополнительно: QWeb-отчёт и кнопки «Approve / Issue / Return / Cancel» доступны только соответствующим группам.',
           font=font(21), fill=GREY)

    img.save(OUT / 'access_layers.png')
    print('written', OUT / 'access_layers.png')


if __name__ == '__main__':
    build_architecture()
    build_er()
    build_states()
    build_access_layers()
