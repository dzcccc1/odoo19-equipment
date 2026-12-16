# Odoo 19: Educational Equipment Management

**Лабораторный проект по дисциплине «Методология программной инженерии»**  
**Вариант № 4 — Оборудование: инвентаризация, выдача, возврат**

| | |
|---|---|
| Студент | Дай Чжичэн, группа ПРИм-126 |
| Преподаватель | доцент, к.т.н. Салех Х.М. |
| Университет | ВлГУ, кафедра информационных систем и программной инженерии |
| Стек | Odoo 19 Community · Python 3.12 · PostgreSQL 16 · XML/QWeb · Docker Compose |
| Модуль | `edu_equipment` — Educational Equipment Management |
| Версия | `19.0.1.0.0` |
| Репозиторий | <https://github.com/dzcccc1/odoo19-equipment> |

---

## 1. Что реализовано

Собственный модуль Odoo 19 для учёта оборудования и заявок на его выдачу:

- **Инвентаризация**: карточка оборудования с инвентарным и серийным номером,
  категорией, местоположением, датой и стоимостью закупки, состоянием и статусом
  (`available`, `issued`, `maintenance`, `retired`).
- **Заявки**: сотрудник создаёт заявку на выдачу оборудования с целью и ожидаемой
  датой возврата; номер заявки формируется последовательностью `EQ-00001`, `EQ-00002`, …
- **Согласование**: руководитель назначает специалиста и утверждает заявку; без
  специалиста утверждение невозможно.
- **Выдача и возврат**: назначенный специалист (или руководитель) выдаёт оборудование,
  фиксирует состояние при выдаче, принимает возврат и фиксирует состояние при возврате.
- **Контроль сроков**: вычисляемые `is_overdue`, `overdue_days`, `return_status`;
  просроченные и возвращённые с опозданием заявки подсвечиваются в списке и Kanban.
- **Жизненный цикл оборудования**: `available → maintenance → available`,
  `available → retired → available`; повреждённый при возврате предмет автоматически
  уходит в `maintenance`.
- **Разграничение доступа**: 3 роли, 9 ACL-правил, 3 Record Rules; проверки выполняются
  на сервере, а не только скрытием кнопок.
- **QWeb-отчёт** «Equipment Handover Act» (PDF) с данными выдачи и возврата.
- **16 автоматизированных тестов** и 18 функциональных сценариев, включая негативные.
- **Docker Compose** с изолированными контейнерами Odoo 19 и PostgreSQL 16.
- **Полный отчёт** в `report/` (DOCX + PDF), диаграммы и реальные скриншоты.

Старый учебный стенд **Odoo 17** на портах `8069/8072` не затрагивается: новый проект
поднимается отдельно на `8070/8073`, со своими контейнерами, сетью и томами.

---

## 2. Быстрый старт (Windows PowerShell)

Требования: Windows 10/11, Docker Desktop (WSL 2), свободные порты `8070` и `8073`.

```powershell
cd Odoo19_Equipment

# 1. Поднять PostgreSQL
docker compose up -d db

# 2. Установить модуль в новую базу equipment_lab
docker compose run --rm odoo -d equipment_lab -i edu_equipment `
    --without-demo=all --stop-after-init --no-http

# 3. Создать демонстрационные данные (пользователи, 14 единиц оборудования, 11 заявок)
Get-Content -Raw -Encoding UTF8 scripts\seed_demo.py |
    docker compose run --rm -T odoo odoo shell -d equipment_lab --no-http

# 4. Запустить Odoo
docker compose up -d odoo
docker compose ps

# 5. Открыть в браузере
Start-Process 'http://localhost:8070'
```

В Linux/macOS шаг 3 выглядит так:

```bash
cat scripts/seed_demo.py | docker compose run --rm -T odoo odoo shell -d equipment_lab --no-http
```

> Если порт `8070` занят, скопируйте `.env.example` в `.env` и измените `ODOO_PORT`.
> Для стандартного порта Odoo используйте `ODOO_PORT=8069` (при условии, что он свободен).

### Учётные записи демонстрационной базы

| Логин | Пароль | Роль |
|---|---|---|
| `admin` | `EquipmentAdmin2026!` | администратор Odoo + Equipment Manager (для установки) |
| `manager` | `Equipment2026!` | Equipment Manager — руководитель |
| `specialist1` | `Equipment2026!` | Equipment Specialist — Алексей Смирнов |
| `specialist2` | `Equipment2026!` | Equipment Specialist — Мария Кузнецова |
| `employee1` | `Equipment2026!` | Equipment Requester — Пётр Иванов |
| `employee2` | `Equipment2026!` | Equipment Requester — Анна Соколова |

Пароли предназначены **только для локального учебного стенда**.

---

## 3. Автоматические тесты

Тесты запускаются в отдельной базе `equipment_test`:

```powershell
docker compose run --rm odoo -d equipment_test -u edu_equipment `
    --test-enable --test-tags /edu_equipment --stop-after-init --no-http
```

Фактический результат: **16 post-tests, 0 failed, 0 error(s)**; полный журнал —
[`docs/evidence/automated_tests.log`](docs/evidence/automated_tests.log).

Проверка безопасности на уровне ORM (`with_user`, без интерфейса):

```powershell
Get-Content -Raw -Encoding UTF8 scripts\security_demo.py |
    docker compose run --rm -T odoo odoo shell -d equipment_lab --no-http
```

Фактический результат: **12 запрещённых операций отклонены**, видимость заявок
`employee1=7`, `employee2=4`, `specialist1=4`, `specialist2=3`, `manager=11`, `admin=11`.
Журнал — [`docs/evidence/security_check.log`](docs/evidence/security_check.log).

---

## 4. Роли и безопасность

| Группа | XML ID | Наследует | Назначение |
|---|---|---|---|
| Equipment Requester | `edu_equipment.group_equipment_user` | `base.group_user` | создание и просмотр собственных заявок, чтение каталога |
| Equipment Specialist | `edu_equipment.group_equipment_specialist` | Equipment Requester | обработка назначенных заявок, выдача/возврат, инвентарные действия |
| Equipment Manager | `edu_equipment.group_equipment_manager` | Equipment Requester | все заявки, утверждение, назначение, отмена, управление каталогом и категориями |

Руководитель **не** входит в группу специалиста и не может быть назначен исполнителем.
Специалист может создать собственную заявку (через группу заявителя); руководитель
видит все заявки, специалист — только назначенные, заявитель — только свои.

Record Rules для `edu.equipment.request`:

- `rule_request_requester`: `[('employee_id', '=', user.id)]`;
- `rule_request_specialist`: `[('specialist_id', '=', user.id)]`;
- `rule_request_manager`: `[(1, '=', 1)]`.

Подробная матрица прав, 9 ACL-правил и 12 проверенных запретов — в отчёте, раздел 14,
и в [`docs/evidence/security_check.log`](docs/evidence/security_check.log).

---

## 5. Структура проекта

```text
Odoo19_Equipment/
├─ compose.yaml                 Odoo 19 + PostgreSQL 16, проект odoo19-equipment
├─ .env / .env.example          локальные параметры (порт 8070, БД equipment_lab)
├─ config/odoo.conf             конфигурация Odoo (db_host, addons_path, report.url)
├─ addons/edu_equipment/        собственный модуль Odoo
│  ├─ __manifest__.py           19.0.1.0.0, depends: base, web
│  ├─ models/
│  │  ├─ category.py            edu.equipment.category
│  │  ├─ equipment.py           edu.equipment.item + инвентарные действия
│  │  └─ request.py             edu.equipment.request + состояния, SLA, проверки
│  ├─ security/
│  │  ├─ equipment_security.xml 3 группы, 3 Record Rules
│  │  └─ ir.model.access.csv    9 ACL-правил
│  ├─ data/
│  │  ├─ ir_sequence_data.xml   нумерация EQ-00001
│  │  └─ equipment_data.xml     6 категорий
│  ├─ views/                    List, Form, Kanban, Search, меню, действия
│  ├─ report/                   QWeb PDF «Equipment Handover Act»
│  ├─ tests/test_equipment.py   16 автоматических тестов
│  └─ static/description/       иконка приложения
├─ scripts/
│  ├─ seed_demo.py              воспроизводимые демо-данные
│  ├─ security_demo.py          ORM-проверка ACL/Record Rules
│  ├─ capture_screenshots.py    Playwright-снимки реального интерфейса
│  ├─ build_diagrams.py         архитектура, ER, состояния, уровни доступа
│  ├─ build_terminal_figures.py графические фрагменты журналов
│  └─ make_icon.py              иконка модуля
├─ docs/
│  ├─ screenshots/              17 UI-скриншотов, акт выдачи и 3 консольных свидетельства
│  ├─ diagrams/                 architecture.png, er_diagram.png, state_diagram.png, access_layers.png
│  ├─ evidence/                 журналы тестов, security-проверки, docker ps
│  └─ Handover_Act_*.pdf        сгенерированные акты выдачи/возврата
├─ report/
│  ├─ Odoo19_Equipment_Report_Dai_Zhicheng.docx
│  └─ Odoo19_Equipment_Report_Dai_Zhicheng.pdf
├─ backup/                      дамп демонстрационной БД (локально, не в Git)
├─ logs/                        журналы запусков (локально, не в Git)
└─ README.md
```

---

## 6. Модель данных и жизненный цикл

**Модели:** `edu.equipment.category` (1) → `edu.equipment.item` (N) →
`edu.equipment.request` (N); заявка ссылается на `res.users` как на заявителя,
исполнителя и аудиторских пользователей.

**Состояния заявки:** `new → approved → issued → returned`; из `new` и `approved`
возможен переход в `cancelled` (только руководитель). Возврат в предыдущее состояние
не предусмотрен; повторная выдача оформляется новой заявкой.

**Ключевые инварианты:**

- на единицу оборудования допускается только одна открытая заявка
  (`new`/`approved`/`issued`);
- выдать можно только доступное оборудование (`available`) с состоянием не `damaged`;
- утверждение требует назначенного специалиста из группы `Equipment Specialist`;
- исполнитель и руководитель определяются сервером; заявитель не может подменить
  `employee_id`;
- `number`, `employee_id`, `approved_*`, `issued_*`, `actual_issue_date`,
  `condition_on_issue`, `actual_return_date`, `returned_*` защищены от прямой записи;
- при возврате `condition_on_return = damaged` переводит оборудование в `maintenance`,
  иначе — в `available`;
- `return_status`: `met` / `failed` для возвращённых, `on_time` / `overdue` для выданных.

**SLA/срок возврата** считается в календарных днях:

```text
is_overdue   = (state == 'issued') and (today > expected_return_date)
overdue_days = max(0, (actual_return_date or today) - expected_return_date)
```

---

## 7. Артефакты и отчёт

- Отчёт: [`report/Odoo19_Equipment_Report_Dai_Zhicheng.pdf`](report/Odoo19_Equipment_Report_Dai_Zhicheng.pdf)
  (редактируемая версия `.docx` — рядом).
- Диаграммы: [`docs/diagrams/`](docs/diagrams/).
- Скриншоты: [`docs/screenshots/`](docs/screenshots/).
- Акты выдачи: [`docs/Handover_Act_EQ-00007.pdf`](docs/Handover_Act_EQ-00007.pdf),
  [`docs/Handover_Act_EQ-00008.pdf`](docs/Handover_Act_EQ-00008.pdf),
  [`docs/Handover_Act_EQ-00002.pdf`](docs/Handover_Act_EQ-00002.pdf).
- Журналы: [`docs/evidence/`](docs/evidence/).

Повторная генерация иллюстраций (при запущенном стенде и установленном Python с
библиотеками Playwright и Pillow):

```powershell
# демо-данные создаются внутри Odoo shell
Get-Content -Raw -Encoding UTF8 scripts\seed_demo.py |
    docker compose run --rm -T odoo odoo shell -d equipment_lab --no-http

# скриншоты и графика
python scripts\capture_screenshots.py
python scripts\build_diagrams.py
python scripts\build_terminal_figures.py
```

---

## 8. GitHub и Git

Публичный репозиторий: **<https://github.com/dzcccc1/odoo19-equipment>**

![GitHub repository](docs/evidence/github_repo.png)

Ветка `main`; история коммитов отражает этапы разработки: каркас и модели; безопасность,
представления и тесты; демо-данные, диаграммы и скриншоты; отчёт; финализация документации.

```bash
git clone https://github.com/dzcccc1/odoo19-equipment.git
cd odoo19-equipment
```

В репозитории хранятся исходники модуля, Docker-конфигурация, тесты, скрипты,
диаграммы, скриншоты, журналы и отчёт. Локальные `.env`, дампы БД и логи исключены
через `.gitignore`.

---

## 9. Примечания

- Проект использует **Odoo 19 Community** (`odoo:19.0`) и **PostgreSQL 16**.
- Старый стенд Odoo 17 (`D:\odoo`, порт `8069`) не изменялся и продолжает работать;
  новый проект имеет имя Compose `odoo19-equipment`, собственные контейнеры
  `odoo19_equipment_app` / `odoo19_equipment_db`, сеть и тома.
- Для PDF-отчёта `report.url` задаётся скриптом `seed_demo.py` как
  `http://127.0.0.1:8069` — внутренний адрес Odoo внутри контейнера, чтобы
  `wkhtmltopdf` мог загрузить CSS. Если демо-данные не запускались, параметр можно
  установить вручную в Settings → Technical → System Parameters.
- Модуль учебный: SLA считается в календарных днях, без производственного календаря,
  праздников и приостановки; уведомления по e-mail и интеграции не реализованы.
- Лицензия: LGPL-3.
