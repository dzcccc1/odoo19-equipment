# -*- coding: utf-8 -*-
"""Build the Russian laboratory report (DOCX) for the Odoo 19 Equipment module."""
import json
import os
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / 'report'
REPORT_DIR.mkdir(exist_ok=True)
DOCX_PATH = REPORT_DIR / 'Odoo19_Equipment_Report_Dai_Zhicheng.docx'
TOC_FILE = REPORT_DIR / 'report_toc_pages.json'

FONT = 'Times New Roman'
SIZE = 14
INDENT = Cm(1.25)
JUSTIFY = WD_ALIGN_PARAGRAPH.JUSTIFY
CENTER = WD_ALIGN_PARAGRAPH.CENTER
LEFT = WD_ALIGN_PARAGRAPH.LEFT
RIGHT = WD_ALIGN_PARAGRAPH.RIGHT

TOC_PAGES = {}
if TOC_FILE.exists():
    TOC_PAGES = json.loads(TOC_FILE.read_text(encoding='utf-8'))

NAVY = RGBColor(23, 54, 93)
BLACK = RGBColor(0, 0, 0)

# Short names for media used in the report.
D = ROOT / 'docs'
SCR = D / 'screenshots'
DIA = D / 'diagrams'
REP = D / 'evidence'


def set_rfonts(rpr):
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts')
        rpr.insert(0, rfonts)
    for attr in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
        rfonts.set(qn(attr), FONT)
    for attr in ('w:asciiTheme', 'w:hAnsiTheme', 'w:eastAsiaTheme', 'w:cstheme'):
        if rfonts.get(qn(attr)) is not None:
            del rfonts.attrib[qn(attr)]


def set_run(run, bold=False, italic=False, size=SIZE, color=BLACK):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    set_rfonts(rpr)
    lang = rpr.find(qn('w:lang'))
    if lang is None:
        lang = OxmlElement('w:lang')
        rpr.append(lang)
    lang.set(qn('w:val'), 'ru-RU')
    lang.set(qn('w:eastAsia'), 'ru-RU')
    lang.set(qn('w:bidi'), 'ar-SA')


def para_format(p, align=JUSTIFY, first_indent=INDENT, left_indent=None,
                line_spacing=1.5, before=0, after=0, keep=False, page_break=False):
    pf = p.paragraph_format
    pf.alignment = align
    pf.first_line_indent = first_indent
    if left_indent is not None:
        pf.left_indent = left_indent
    pf.line_spacing = line_spacing
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.keep_with_next = keep
    if page_break:
        pf.page_break_before = True


def add_segments(p, segments, size=SIZE):
    if isinstance(segments, str):
        segments = [(segments, '')]
    for text, fmt in segments:
        run = p.add_run(text)
        set_run(run, bold=('b' in fmt), italic=('i' in fmt), size=size)


def add_para(segments, style='Normal', indent=INDENT, align=JUSTIFY, before=0, after=0,
             line_spacing=1.5, keep=False, page_break=False, left_indent=None, size=SIZE):
    p = doc.add_paragraph(style=style)
    para_format(p, align=align, first_indent=indent, left_indent=left_indent,
                line_spacing=line_spacing, before=before, after=after,
                keep=keep, page_break=page_break)
    add_segments(p, segments, size=size)
    return p


def p(text, **kwargs):
    return add_para([(text, '')], **kwargs)


def lead(label, text, **kwargs):
    return add_para([(label, 'b'), (text, '')], **kwargs)


def bullet(segments, size=SIZE):
    if isinstance(segments, str):
        segments = [(segments, '')]
    segments = [('• ', 'b')] + list(segments)
    return add_para(segments, indent=Pt(0), align=JUSTIFY, before=0, after=2,
                    line_spacing=1.35, left_indent=Cm(0.75), size=size)


def h1(text, page_break=True):
    p = doc.add_paragraph(style='Heading 1')
    para_format(p, align=CENTER, first_indent=Pt(0), line_spacing=1.35,
                before=0, after=14, keep=True, page_break=page_break)
    run = p.add_run(text.upper())
    set_run(run, bold=True, size=14)
    return p


def h2(text):
    p = doc.add_paragraph(style='Heading 2')
    para_format(p, align=LEFT, first_indent=Pt(0), line_spacing=1.35,
                before=14, after=6, keep=True)
    run = p.add_run(text)
    set_run(run, bold=True, size=14)
    return p


def h3(text):
    p = doc.add_paragraph(style='Heading 3')
    para_format(p, align=LEFT, first_indent=Pt(0), line_spacing=1.35,
                before=10, after=4, keep=True)
    run = p.add_run(text)
    set_run(run, bold=True, size=13)
    return p


def page_break():
    doc.add_page_break()


def caption(text, keep=True, size=12):
    return add_para([(text, '')], indent=Pt(0), align=CENTER, before=5, after=7,
                    line_spacing=1.1, keep=keep, size=size)


def note(text, size=11):
    return add_para([(text, '')], indent=Pt(0), align=LEFT, before=2, after=8,
                    line_spacing=1.15, size=size)


def shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill)
    tcPr.append(shd)


def cell_text(cell, text, bold=False, align=LEFT, size=10.5, color=BLACK):
    if isinstance(text, (list, tuple)):
        lines = list(text)
    else:
        lines = [text]
    first = True
    for line in lines:
        line_bold = bold
        if isinstance(line, tuple):
            line_text, line_bold = line
        else:
            line_text = line
        if first:
            para = cell.paragraphs[0]
            first = False
        else:
            para = cell.add_paragraph()
        para.style = doc.styles['Normal']
        pf = para.paragraph_format
        pf.alignment = align
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(0)
        pf.line_spacing = 1.0
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        run = para.add_run(str(line_text))
        set_run(run, bold=line_bold, size=size, color=color)


def add_table(caption_text, headers, rows, widths, center_cols=(), first_col_bold=False,
              size=10.5, keep_together=False):
    if caption_text:
        caption(caption_text)
    table = doc.add_table(rows=0, cols=len(widths))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.allow_autofit = False

    tblPr = table._tbl.tblPr
    tblW = tblPr.find(qn('w:tblW'))
    if tblW is None:
        tblW = OxmlElement('w:tblW')
        tblPr.append(tblW)
    tblW.set(qn('w:w'), str(int(sum(widths) * 567)))
    tblW.set(qn('w:type'), 'dxa')
    layout = OxmlElement('w:tblLayout')
    layout.set(qn('w:type'), 'fixed')
    tblPr.append(layout)

    grid = table._tbl.tblGrid
    for col, width in zip(grid.findall(qn('w:gridCol')), widths):
        col.set(qn('w:w'), str(int(width * 567)))

    def add_row(values, is_header=False):
        row = table.add_row()
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement('w:cantSplit'))
        if is_header:
            trPr.append(OxmlElement('w:tblHeader'))
        for idx, value in enumerate(values):
            cell = row.cells[idx]
            cell.width = Cm(widths[idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            align = CENTER if idx in center_cols else LEFT
            cell_text(cell, value, bold=is_header or (first_col_bold and idx == 0),
                      align=align, size=size)
            if is_header:
                shade_cell(cell, 'DCE6F2')
            elif idx == 0 and first_col_bold:
                shade_cell(cell, 'F5F8FC')

    add_row(headers, True)
    for row in rows:
        add_row(row, False)
    if keep_together:
        for row in table.rows[:-1]:
            for cell in row.cells:
                for para in cell.paragraphs:
                    para.paragraph_format.keep_with_next = True
    return table


def add_hyperlink(paragraph, url, text, size=SIZE):
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement('w:hyperlink')
    hyperlink.set(qn('r:id'), r_id)
    run = OxmlElement('w:r')
    rPr = OxmlElement('w:rPr')
    rFonts = OxmlElement('w:rFonts')
    for attr in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
        rFonts.set(qn(attr), FONT)
    rPr.append(rFonts)
    color = OxmlElement('w:color')
    color.set(qn('w:val'), '1F4E79')
    rPr.append(color)
    underline = OxmlElement('w:u')
    underline.set(qn('w:val'), 'single')
    rPr.append(underline)
    sz = OxmlElement('w:sz')
    sz.set(qn('w:val'), str(int(size * 2)))
    rPr.append(sz)
    run.append(rPr)
    t = OxmlElement('w:t')
    t.set(qn('xml:space'), 'preserve')
    t.text = text
    run.append(t)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)
    return hyperlink


def code_block(text, caption_text=None, size=9.5):
    if caption_text:
        caption(caption_text)
    p = doc.add_paragraph(style='Normal')
    pf = p.paragraph_format
    pf.alignment = LEFT
    pf.first_line_indent = Pt(0)
    pf.left_indent = Cm(0.2)
    pf.line_spacing = 1.0
    pf.space_before = Pt(2)
    pf.space_after = Pt(6)
    pf.keep_together = True
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), 'F2F2F2')
    pPr.append(shd)
    for index, line in enumerate(text.splitlines()):
        if index:
            p.add_run().add_break()
        run = p.add_run(line if line else ' ')
        run.font.name = 'Consolas'
        run.font.size = Pt(size)
        run.font.color.rgb = RGBColor(0x20, 0x20, 0x20)
        rpr = run._element.get_or_add_rPr()
        rfonts = rpr.find(qn('w:rFonts'))
        if rfonts is None:
            rfonts = OxmlElement('w:rFonts')
            rpr.insert(0, rfonts)
        for attr in ('w:ascii', 'w:hAnsi', 'w:cs'):
            rfonts.set(qn(attr), 'Consolas')
    return p


def figure(path, caption_text, width_cm=15.2, new_page=True, keep=True):
    p = doc.add_paragraph(style='Normal')
    para_format(p, align=CENTER, first_indent=Pt(0), line_spacing=1.0,
                before=0, after=0, keep=keep, page_break=new_page)
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    caption(caption_text, keep=False)


def add_page_number(paragraph):
    paragraph.alignment = CENTER
    pf = paragraph.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    run = paragraph.add_run()
    set_run(run, size=12)
    fld_begin = OxmlElement('w:fldChar')
    fld_begin.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = ' PAGE '
    fld_sep = OxmlElement('w:fldChar')
    fld_sep.set(qn('w:fldCharType'), 'separate')
    text = OxmlElement('w:t')
    text.text = '2'
    fld_end = OxmlElement('w:fldChar')
    fld_end.set(qn('w:fldCharType'), 'end')
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(text)
    run._r.append(fld_end)


def setup_styles():
    normal = doc.styles['Normal']
    normal.font.name = FONT
    normal.font.size = Pt(SIZE)
    normal.paragraph_format.alignment = JUSTIFY
    normal.paragraph_format.first_line_indent = INDENT
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)
    set_rfonts(normal.element.get_or_add_rPr())
    for name in ('Heading 1', 'Heading 2', 'Heading 3'):
        st = doc.styles[name]
        st.font.name = FONT
        st.font.size = Pt(SIZE)
        st.font.bold = True
        st.font.italic = False
        st.font.color.rgb = BLACK
        st.paragraph_format.first_line_indent = Pt(0)
        st.paragraph_format.line_spacing = 1.35
        st.paragraph_format.keep_with_next = True
        set_rfonts(st.element.get_or_add_rPr())


def title_line(text, bold=False, italic=False, before=0, after=0, align=CENTER,
               spacing=1.0, size=SIZE):
    p = doc.add_paragraph(style='Normal')
    pf = p.paragraph_format
    pf.alignment = align
    pf.first_line_indent = Pt(0)
    pf.line_spacing = spacing
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    run = p.add_run(text)
    set_run(run, bold=bold, italic=italic, size=size)
    return p


doc = Document()
setup_styles()
section = doc.sections[0]
section.page_width = Cm(21)
section.page_height = Cm(29.7)
section.left_margin = Cm(3)
section.right_margin = Cm(1.5)
section.top_margin = Cm(2)
section.bottom_margin = Cm(2)
section.header_distance = Cm(1.25)
section.footer_distance = Cm(1.25)
section.different_first_page_header_footer = True
add_page_number(section.footer.paragraphs[0])

doc.core_properties.title = 'Разработка собственного модуля Odoo: служба учёта оборудования'
doc.core_properties.subject = ('Лабораторная работа по дисциплине «Методология программной инженерии». '
                               'Вариант 4 — оборудование: инвентаризация, выдача, возврат')
doc.core_properties.author = 'Дай Чжичэн'
doc.core_properties.language = 'ru-RU'
doc.core_properties.keywords = 'Odoo 19, Helpdesk, оборудование, инвентаризация, выдача, возврат, Docker, ACL'

# ===========================================================================
# TITLE PAGE
# ===========================================================================
title_line('МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ', after=0)
title_line('РОССИЙСКОЙ ФЕДЕРАЦИИ', after=4)
title_line('Федеральное государственное бюджетное образовательное учреждение', after=0)
title_line('высшего образования', after=0)
title_line('«Владимирский государственный университет', after=0)
title_line('имени Александра Григорьевича и Николая Григорьевича Столетовых»', after=0)
title_line('(ВлГУ)', after=18)
title_line('Кафедра информационных систем и программной инженерии', after=30, bold=True)

title_line('ОТЧЁТ', bold=True, after=4, size=16)
title_line('по лабораторной работе', after=2)
title_line('по дисциплине «Методология программной инженерии»', after=26)
title_line('Тема:', after=2)
title_line('«Разработка собственного модуля Odoo:', bold=True, after=0)
title_line('служба учёта оборудования', bold=True, after=0)
title_line('(инвентаризация, выдача, возврат)»', bold=True, after=8)
title_line('Вариант № 4', bold=True, after=28)
title_line('Направление подготовки 09.04.04 «Программная инженерия»', after=38)

title_line('Выполнил: студент группы ПРИк-126', align=RIGHT, after=0)
title_line('Дай Чжичэн', align=RIGHT, after=18)
title_line('Проверил: доцент, к.т.н.', align=RIGHT, after=0)
title_line('Салех Х.М.', align=RIGHT, after=80)
title_line('Владимир, 2026', after=0)

# ===========================================================================
# CONTENTS
# ===========================================================================
page_break()
h = doc.add_paragraph(style='Normal')
para_format(h, align=CENTER, first_indent=Pt(0), line_spacing=1.35,
            before=0, after=18, keep=True)
run = h.add_run('СОДЕРЖАНИЕ')
set_run(run, bold=True, size=14)

TOC_ITEMS = [
    ('2. ЦЕЛЬ И ПОСТАНОВКА ЗАДАЧИ', 'sec2', True),
    ('3. ПРЕДМЕТНАЯ ОБЛАСТЬ', 'sec3', True),
    ('4. ФУНКЦИОНАЛЬНЫЕ ТРЕБОВАНИЯ', 'sec4', True),
    ('5. АРХИТЕКТУРА', 'sec5', True),
    ('6. ER-ДИАГРАММА', 'sec6', True),
    ('7. ДИАГРАММА СОСТОЯНИЙ', 'sec7', True),
    ('8. МАТРИЦА РОЛЕЙ', 'sec8', True),
    ('9. СТРУКТУРА КОДА', 'sec9', True),
    ('10. БИЗНЕС-ЛОГИКА', 'sec10', True),
    ('11. СКРИНШОТЫ', 'sec11', True),
    ('12. ИНСТРУКЦИЯ УСТАНОВКИ', 'sec12', True),
    ('13. ФУНКЦИОНАЛЬНЫЕ ТЕСТЫ', 'sec13', True),
    ('14. ПРОВЕРКА БЕЗОПАСНОСТИ', 'sec14', True),
    ('15. ССЫЛКА НА GITHUB', 'sec15', True),
    ('16. ЗАКЛЮЧЕНИЕ', 'sec16', True),
    ('СПИСОК ИСТОЧНИКОВ', 'sources', True),
]
for text, key, top in TOC_ITEMS:
    pp = doc.add_paragraph(style='Normal')
    pf = pp.paragraph_format
    pf.alignment = LEFT
    pf.first_line_indent = Pt(0)
    pf.left_indent = Cm(0)
    pf.line_spacing = 1.25
    pf.space_before = Pt(4)
    pf.space_after = Pt(2)
    pf.tab_stops.add_tab_stop(Cm(16.5), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    rr = pp.add_run(text)
    set_run(rr, bold=True)
    rr2 = pp.add_run('\t' + str(TOC_PAGES.get(key, '00')))
    set_run(rr2, bold=True)

# ===========================================================================
# 2. GOAL AND PROBLEM STATEMENT
# ===========================================================================
h1('2. Цель и постановка задачи')

h2('2.1. Цель работы')
p('Цель работы — получить практические навыки проектирования и разработки корпоративных '
  'программных приложений на платформе Odoo и самостоятельно реализовать, установить и '
  'протестировать собственный модуль Odoo 19 для варианта № 4 «Оборудование». Модуль должен '
  'автоматизировать инвентаризацию оборудования, оформление заявок на выдачу, согласование, '
  'выдачу и возврат, а также контроль сроков возврата.')

h2('2.2. Задачи работы')
for text in (
    'изучить архитектуру Odoo и назначение компонентов модуля (модели, представления, '
    'действия, меню, безопасность, данные, отчёты, тесты);',
    'освоить структуру каталогов модуля и механизм его загрузки через addons_path и __manifest__.py;',
    'спроектировать модели данных, связи, состояния и роли пользователей для предметной области '
    '«оборудование»;',
    'реализовать бизнес-логику на Python с использованием ORM: создание заявок, переходы '
    'состояний, проверки ролей и ограничений, вычисляемые поля, контроль просрочки;',
    'разработать пользовательский интерфейс на XML: List, Form, Kanban и Search для заявок и '
    'инвентаря, меню и действия;',
    'настроить ACL и Record Rules, обеспечить серверную проверку безопасности и подтвердить её '
    'тестами и ORM-проверками;',
    'реализовать контроль срока возврата (SLA) в календарных днях и печатный QWeb-отчёт;',
    'развернуть изолированный стенд Docker Compose с Odoo 19 и PostgreSQL 16, установить модуль, '
    'выполнить автоматические тесты, снять реальные скриншоты;',
    'подготовить отчёт, диаграммы, журналы и Git-репозиторий с публичной ссылкой.'):
    bullet(text)

h2('2.3. Объект, предмет и границы')
p('Объект исследования — процесс учёта оборудования в подразделении организации: ведение '
  'инвентарного реестра, выдача оборудования сотрудникам и его возврат. Предмет — методы и '
  'средства разработки собственного бизнес-приложения на Odoo 19: ORM-модели, XML-представления, '
  'серверная бизнес-логика, разграничение доступа и автоматизированное тестирование.')
p('Границы работы: Odoo 19 Community Edition, PostgreSQL 16, Docker Compose, Python 3.12, '
  'XML/QWeb. Внешние интеграции (1С, Active Directory, e-mail-уведомления), бухгалтерский учёт, '
  'амортизация, штрихкодирование и мобильное приложение в рамки лабораторной работы не входят. '
  'Срок возврата считается в календарных днях без производственного календаря, праздников и '
  'приостановки — это соответствует методическим указаниям.')

h2('2.4. Соответствие минимальным требованиям')
p('В таблице 2.1 сопоставлены минимальные требования индивидуального задания и фактическая '
  'реализация. Все пункты выполнены с превышением минимального объёма.')
add_table(
    'Таблица 2.1 — Соответствие минимальным требованиям',
    ['Требование', 'Реализация в проекте'],
    [
        ['Две собственные модели и связи', 'Три модели: edu.equipment.category, edu.equipment.item, edu.equipment.request; связи 1:N и N:1, включая ссылки на res.users'],
        ['Три роли', 'Equipment Requester, Equipment Specialist, Equipment Manager; группы, ACL, Record Rules'],
        ['Четыре состояния', 'Пять состояний: New → Approved → Issued → Returned; Cancelled — отмена руководителем'],
        ['Серверная логика Python', 'create(), write(), action_approve/issue/return/cancel, инвентарные действия, проверки ролей и запретов'],
        ['Вычисляемые поля и ограничения', 'is_overdue, overdue_days, return_status, related category_id, агрегаты; UNIQUE, CHECK, @api.constrains, серверные проверки'],
        ['List, Form, Kanban, Search', 'Для заявок и оборудования; поиск, фильтры, группировки, подсветка просрочек'],
        ['ACL и Record Rules', '9 ACL-правил, 3 Record Rules; дополнительно серверные проверки в write()'],
        ['Десять сценариев, включая негативные', '18 функциональных сценариев, из них 10 негативных; таблица 13.1'],
        ['Пять автоматизированных тестов', '16 автоматических тестов, 0 failed, 0 error(s)'],
        ['Docker', 'Docker Compose: odoo:19.0 + postgres:16, отдельный проект odoo19-equipment'],
        ['Git', 'Локальный Git-репозиторий и публичный GitHub: github.com/dzcccc1/odoo19-equipment'],
        ['Отчёт и скриншоты', 'DOCX/PDF-отчёт, 14 UI-скриншотов в отчёте, диаграммы, журналы, PDF-акт'],
    ],
    widths=[5.2, 11.3],
    first_col_bold=True,
)

# ===========================================================================
# 3. DOMAIN
# ===========================================================================
h1('3. Предметная область')

h2('3.1. Организация процесса')
p('Служба оборудования университета ведёт реестр материальных ценностей: ноутбуков, мониторов, '
  'проекторов, сетевого оборудования, камер, гарнитур, принтеров и аксессуаров. Сотрудники '
  'оформляют заявки на выдачу оборудования для командировок, мероприятий, учебных занятий и '
  'проектов. Руководитель службы проверяет обоснованность заявки, назначает специалиста и '
  'утверждает её. Специалист склада выдаёт оборудование, фиксирует его состояние, а затем '
  'принимает возврат и проверяет сохранность. Если оборудование возвращено повреждённым, оно '
  'переводится в обслуживание; руководитель может списать (вывести из эксплуатации) устаревшую '
  'единицу.')
p('Автоматизация должна исключить двойную выдачу, потерю истории, выдачу повреждённого или '
  'списанного оборудования, а также обеспечить разграничение доступа: заявитель не должен видеть '
  'чужие заявки, специалист — обрабатывать не назначенные ему обращения, а руководитель — '
  'контролировать весь процесс.')

h2('3.2. Участники и объекты')
for segments in (
    [('Заявитель (Equipment Requester). ', 'b'),
     ('Сотрудник, которому нужно оборудование. Создаёт заявку, указывает предмет, цель и ожидаемую '
      'дату возврата, отслеживает своё обращение. Не может изменять заявку после создания, '
      'утверждать её или видеть чужие заявки.', '')],
    [('Специалист (Equipment Specialist). ', 'b'),
     ('Сотрудник склада. Видит только назначенные ему заявки, выдаёт оборудование, фиксирует '
      'состояние при выдаче и возврате, принимает возврат, управляет инвентарными статусами '
      '(обслуживание/восстановление). Может создать собственную заявку как заявитель.', '')],
    [('Руководитель (Equipment Manager). ', 'b'),
     ('Отвечает за согласование и контроль. Видит все заявки, назначает специалиста, утверждает и '
      'отменяет заявки, выдаёт и принимает возврат при необходимости, управляет каталогом и '
      'категориями, выводит оборудование из эксплуатации.', '')],
    [('Единица оборудования. ', 'b'),
     ('Уникальная материальная ценность с инвентарным номером, серийным номером, категорией, '
      'местоположением, стоимостью, состоянием и статусом доступности.', '')],
    [('Заявка (обращение). ', 'b'),
     ('Документ, связывающий сотрудника, оборудование и специалиста; хранит цель, сроки, состояние '
      'жизненного цикла и историю действий.', '')],
):
    bullet(segments)

h2('3.3. Бизнес-правила')
for text in (
    'каждая единица оборудования имеет уникальный инвентарный номер и уникальный серийный номер; '
    'стоимость закупки не может быть отрицательной, дата закупки — будущей;',
    'по одной единице оборудования допускается только одна открытая заявка в состояниях new, '
    'approved или issued; повторная заявка блокируется до завершения или отмены текущей;',
    'утверждать и отменять заявку может только руководитель; исполнитель должен принадлежать '
    'группе Equipment Specialist; руководитель не может быть назначен исполнителем;',
    'выдавать и принимать возврат может назначенный специалист или руководитель; заявитель этого '
    'делать не может;',
    'состояния меняются только по разрешённым переходам; системные даты, номер, заявитель и '
    'пользователи аудита защищены от прямой записи;',
    'выдача переводит оборудование в issued, возврат — в available или maintenance (при '
    'повреждении); повреждённый предмет нельзя выдать или восстановить без фиксации исправного '
    'состояния;',
    'списание и возврат в эксплуатацию выполняет только руководитель; специалист управляет '
    'обслуживанием и восстановлением.',
):
    bullet(text)

h2('3.4. Основные сценарии')
p('Сквозной сценарий: сотрудник создаёт заявку → руководитель назначает специалиста и утверждает '
  '→ специалист выдаёт оборудование → сотрудник возвращает → специалист фиксирует состояние и '
  'принимает возврат. Дополнительные сценарии: отмена заявки руководителем, просрочка возврата, '
  'возврат с повреждением и последующий ремонт, вывод оборудования из эксплуатации, печать акта '
  'приёма-передачи. Негативные сценарии (недопустимый переход, чужая заявка, попытка подменить '
  'заявителя, прямая запись системной даты, выдача неисправного оборудования) вынесены в '
  'разделы 13–14.')

# ===========================================================================
# 4. FUNCTIONAL REQUIREMENTS
# ===========================================================================
h1('4. Функциональные требования')

h2('4.1. Функциональные требования')
add_table(
    'Таблица 4.1 — Функциональные требования',
    ['ID', 'Требование', 'Реализация и подтверждение'],
    [
        ['FR-01', 'Ведение инвентарного реестра оборудования: наименование, инвентарный и серийный номера, категория, местоположение, закупка, состояние, статус',
         'Модель edu.equipment.item; уникальные индексы; List/Form/Kanban/Search; тесты 09–11; рисунки 11.2–11.4'],
        ['FR-02', 'Управление категориями оборудования',
         'Модель edu.equipment.category; 6 предустановленных категорий; CRUD только у руководителя; ACL и Record Rules'],
        ['FR-03', 'Создание заявки сотрудником с выбором оборудования, цели и ожидаемой даты возврата',
         'create() с принудительным employee_id, последовательность EQ-00001, проверка доступности; тесты 01, 02, 08, 09'],
        ['FR-04', 'Согласование заявки и назначение исполнителя руководителем',
         'action_approve(); specialist_id обязателен и проверяется по группе; тест 04; рисунок 11.5'],
        ['FR-05', 'Выдача оборудования назначенным специалистом или руководителем',
         'action_issue(); фактические дата/время, состояние, статус оборудования issued; тесты 03, 05; рисунок 11.6'],
        ['FR-06', 'Приём возврата с фиксацией состояния и примечания',
         'action_return(); available/maintenance, return_status; тесты 03, 12; рисунок 11.7'],
        ['FR-07', 'Автоматический контроль срока возврата и просрочки',
         'is_overdue, overdue_days, return_status; поиск и фильтры; тест 13; рисунки 11.6–11.9'],
        ['FR-08', 'Разграничение доступа по трём ролям',
         '3 группы, 9 ACL-правил, 3 Record Rules, серверные проверки; тесты 05, 06, 14, 15; раздел 14'],
        ['FR-09', 'Поиск, фильтрация и группировка заявок и оборудования',
         'Search views: поля, фильтры, group_by; тесты поиска; рисунки 11.8, 11.9'],
        ['FR-10', 'Представления List, Form, Kanban',
         '11 XML-представлений; Kanban заявок по состояниям и Kanban инвентаря по статусам; рисунки 11.2–11.4, 11.10'],
        ['FR-11', 'Печатный акт приёма-передачи оборудования',
         'QWeb-отчёт Equipment Handover Act; PDF; тесты 03, 16; рисунок 11.14'],
        ['FR-12', 'Управление жизненным циклом оборудования (обслуживание, восстановление, списание)',
         'action_set_maintenance/restore/retire/unretire; тест 11; рисунок 11.4'],
    ],
    widths=[1.45, 5.85, 9.2],
    center_cols=(0,),
    size=9.8,
)

h2('4.2. Нефункциональные требования')
add_table(
    'Таблица 4.2 — Нефункциональные требования',
    ['Категория', 'Требование', 'Выполнение'],
    [
        ['Безопасность', 'Все ограничения проверяются на сервере, а не только скрытием кнопок', 'ACL, Record Rules, проверки в write()/action_*; 12 запрещённых ORM-операций отклонены'],
        ['Целостность', 'Ссылочная целостность, уникальность, транзакционность', 'ondelete=restrict, UNIQUE, CHECK, @api.constrains, транзакции PostgreSQL'],
        ['Воспроизводимость', 'Одинаковое развёртывание на другой машине', 'Docker Compose, фиксированные версии odoo:19.0 и postgres:16, seed-скрипт'],
        ['Сопровождаемость', 'Понятная структура, комментарии, единый стиль', 'Разделение models/security/views/report/tests; docstring; README; 1985 строк в 18 файлах модуля'],
        ['Тестируемость', 'Автоматическая проверка бизнес-правил и прав', '16 тестов, 0 failed; отдельная БД equipment_test; ORM-проверка с with_user'],
        ['Наблюдаемость', 'Диагностика и подтверждение результатов', 'Журналы tests/security/docker ps, скриншоты, отчёт, Git-история'],
    ],
    widths=[2.8, 5.6, 8.1],
    first_col_bold=True,
    size=10.2,
)

h2('4.3. Допущения и ограничения')
p('Лабораторный стенд не предназначен для промышленной эксплуатации: пароли демонстрационных '
  'пользователей хранятся в репозитории, SLA считается в календарных днях, уведомления и '
  'интеграции отсутствуют. Вместе с тем архитектура (ORM-модели, ACL, Record Rules, QWeb, Docker, '
  'тесты) соответствует промышленным приёмам Odoo и может быть расширена без переписывания '
  'ядра. Для рассылки уведомлений достаточно подключить модуль mail и унаследовать модель заявки '
  'от mail.thread; для штрихкодирования — добавить поле и виджет; для производственного '
  'календаря — вычислять срок по ресурсному календарю.')

# ===========================================================================
# 5. ARCHITECTURE
# ===========================================================================
h1('5. Архитектура')

h2('5.1. Общая архитектура решения')
p('Модуль встраивается в трёхуровневую архитектуру Odoo: уровень представления (веб-клиент Owl '
  'и XML-представления), уровень приложения (сервер Odoo и ORM-модели модуля) и уровень данных '
  '(PostgreSQL). Дополнительно исходники и инфраструктура оформлены как воспроизводимый стенд '
  'Docker Compose. На рисунке 5.1 показаны контейнеры, порты, состав серверной части и поток '
  'данных.')
figure(DIA / 'architecture.png', 'Рисунок 5.1 — Архитектура модуля edu_equipment в Odoo 19', width_cm=16.3, new_page=False)

h2('5.2. Компоненты модуля')
p('Состав модуля соответствует методическим указаниям: модели, представления, действия, меню, '
  'безопасность, данные, отчёты, статические ресурсы, тесты и манифест. Отдельные HTTP-контроллеры '
  'не разрабатывались: стандартного веб-клиента Odoo и ORM-методов достаточно для всех сценариев, '
  'а собственные маршруты увеличили бы поверхность атаки без практической необходимости.')
add_table(
    'Таблица 5.1 — Компоненты модуля',
    ['Компонент', 'Файлы / технология', 'Назначение'],
    [
        ['Manifest', '__manifest__.py', 'Метаданные, зависимости (base, web), порядок загрузки данных, application=True'],
        ['Models', 'models/category.py, equipment.py, request.py', 'Три ORM-модели, вычисляемые поля, ограничения, состояния, бизнес-логика'],
        ['Views', 'views/*.xml (11 представлений)', 'List, Form, Kanban, Search; кнопки действий, статусная строка, подсветка'],
        ['Actions / Menus', 'views/*_views.xml, equipment_menus.xml', 'Три действия act_window и четыре пункта меню; иконка приложения'],
        ['Security', 'security/equipment_security.xml, ir.model.access.csv', 'Три группы, три Record Rules, девять ACL-правил'],
        ['Data', 'data/ir_sequence_data.xml, equipment_data.xml', 'Последовательность EQ-00001 и шесть категорий оборудования'],
        ['Reports', 'report/equipment_report*.xml (QWeb)', 'PDF-акт приёма-передачи с данными выдачи и возврата'],
        ['Static', 'static/description/icon.png', 'Иконка приложения для меню и карточки Apps'],
        ['Tests', 'tests/test_equipment.py', 'Шестнадцать автоматических тестов (post_install)'],
        ['Scripts', 'scripts/seed_demo.py и др.', 'Демо-данные, ORM-проверка безопасности, скриншоты, диаграммы, отчёт'],
        ['Infrastructure', 'compose.yaml, config/odoo.conf, .env', 'Odoo 19 + PostgreSQL 16, отдельный проект и порт 8070'],
    ],
    widths=[2.8, 5.4, 8.3],
    first_col_bold=True,
    size=9.8,
)

h2('5.3. Взаимодействие слоёв')
p('Пользователь работает с представлениями в браузере. Действия кнопок и сохранение форм '
  'передаются в сервер Odoo по стандартному RPC-протоколу. Сервер последовательно применяет ACL, '
  'Record Rules, проверки бизнес-логики и только затем выполняет SQL в рамках транзакции '
  'PostgreSQL. Для вычисляемых полей используются кэш ORM и механизм depends; для поиска по '
  'несохраняемым полям is_overdue и return_status реализованы методы _search_is_overdue и '
  '_search_return_status.')
for text in (
    'веб-клиент: List/Form/Kanban/Search, статусная строка, кнопки Approve / Issue / Return / Cancel;',
    'ORM: create(), write(), action_*; проверки ролей, переходов, доступности оборудования и '
    'защищённых полей;',
    'безопасность: группы res.groups → ACL → Record Rules → бизнес-проверки → ORM → PostgreSQL;',
    'отчётность: QWeb-шаблон и ir.actions.report; PDF формируется wkhtmltopdf внутри контейнера;',
    'инфраструктура: приложение и БД в отдельных контейнерах, данные — в именованных томах.'):
    bullet(text)

h2('5.4. Развёртывание и изоляция стенда')
p('Проект развёрнут в отдельном Compose-проекте odoo19-equipment. Контейнер odoo19_equipment_app '
  'использует образ odoo:19.0 и опубликован на 127.0.0.1:8070 (внутренний порт 8069), контейнер '
  'odoo19_equipment_db — образ postgres:16. Созданы собственные сеть odoo19_equipment_net и тома '
  'odoo19_equipment_pg_data, odoo19_equipment_odoo_data. Каталог addons монтируется в '
  '/mnt/extra-addons, конфигурация — в /etc/odoo/odoo.conf, журналы — в /var/log/odoo.')
p('Старый учебный стенд Odoo 17 (проект odoo-labs, порты 8069/8072, база odoo_lab) не изменялся '
  'и продолжает работать: у него другие имена контейнеров, сети, томов и порты. Это важно, '
  'поскольку в соответствии с требованием пользователя старый Odoo должен оставаться доступным. '
  'Новый проект можно остановить командой docker compose down в его каталоге, не затрагивая '
  'старый стенд.')
add_table(
    'Таблица 5.2 — Параметры развёртывания',
    ['Параметр', 'Значение'],
    [
        ['Compose-проект', 'odoo19-equipment'],
        ['Контейнеры', 'odoo19_equipment_app (odoo:19.0); odoo19_equipment_db (postgres:16)'],
        ['Порты', '127.0.0.1:8070 → 8069; 127.0.0.1:8073 → 8072'],
        ['База данных', 'equipment_lab (тестовая — equipment_test)'],
        ['Тома', 'odoo19_equipment_pg_data; odoo19_equipment_odoo_data'],
        ['Сеть', 'odoo19_equipment_net (bridge)'],
        ['Монтирования', './addons → /mnt/extra-addons; ./config/odoo.conf → /etc/odoo/odoo.conf; ./logs → /var/log/odoo'],
        ['Старый стенд', 'Odoo 17, проект odoo-labs, 8069/8072 — не изменяется'],
    ],
    widths=[4.0, 12.5],
    first_col_bold=True,
    size=10.2,
)

h2('5.5. Жизненный цикл установки')
p('При установке Odoo обнаруживает модуль по addons_path, читает __manifest__.py, проверяет '
  'зависимости base и web, регистрирует Python-классы моделей, создаёт таблицы и ограничения в '
  'PostgreSQL, загружает XML/CSV в порядке, указанном в манифесте: сначала безопасность, затем '
  'ACL, данные, представления, меню и отчёт. После этого веб-клиент получает меню Equipment и '
  'действия. Обновление модуля (-u edu_equipment) повторяет загрузку данных и представлений без '
  'потери записей.')
for text in (
    'обнаружение модуля в addons_path → чтение манифеста → загрузка зависимостей;',
    'регистрация моделей и создание/обновление структуры PostgreSQL;',
    'загрузка групп, ACL, Record Rules, последовательности и категорий;',
    'загрузка представлений, действий, меню и QWeb-шаблонов;',
    'готовность веб-клиента; проверка установки через Apps и журнал Odoo.'):
    bullet(text)

h2('5.6. Обоснование архитектурных решений')
for text in (
    'выделение трёх моделей (категория, единица оборудования, заявка) соответствует предметной '
    'области и даёт естественные связи 1:N;',
    'поле category_id в заявке — related-поле от оборудования, сохраняемое в БД (store=True); это '
    'упрощает фильтрацию и группировку без денормализации вручную;',
    'все переходы состояний централизованы в write(), а кнопки лишь вызывают action_* — это '
    'исключает обход проверок через RPC;',
    'для инвентарных статусов использованы отдельные действия, а прямая запись status запрещена — '
    'статус меняется только согласованно с заявкой;',
    'Record Rules ограничивают выборку заявок, ACL — доступ к моделям; бизнес-проверки дополняют '
    'их там, где правило доступа не выражает семантику операции;',
    'QWeb-отчёт и печатная форма используются вместо внешнего генератора PDF — меньше зависимостей '
    'и единый источник данных.'):
    bullet(text)

# ===========================================================================
# 6. ER DIAGRAM
# ===========================================================================
h1('6. ER-диаграмма')

h2('6.1. Состав моделей')
p('В модуле три собственные модели. Категория объединяет оборудование по типам; единица '
  'оборудования хранит инвентарные данные и участвует во множестве заявок; заявка связывает '
  'сотрудника, оборудование и назначенного специалиста. Пользователи представлены стандартной '
  'моделью res.users, роли — группами res.groups.')
add_table(
    'Таблица 6.1 — Модели данных',
    ['Модель', 'Назначение', 'Ключевые связи'],
    [
        ['edu.equipment.category', 'Классификатор оборудования (ноутбуки, мониторы, сети, периферия, аудио/видео, офис)', '1:N с edu.equipment.item'],
        ['edu.equipment.item', 'Инвентарная единица: номера, категория, location, закупка, состояние, статус', 'N:1 к категории; 1:N к заявкам'],
        ['edu.equipment.request', 'Заявка на выдачу: заявитель, оборудование, специалист, сроки, состояние, возврат', 'N:1 к оборудованию и res.users; related category_id'],
        ['res.users', 'Сотрудники, специалисты, руководитель; исполнитель и аудиторские пользователи', 'N:1 со стороны заявки (employee_id, specialist_id, approved_by_id, issued_by_id, returned_by_id)'],
    ],
    widths=[4.2, 7.5, 4.8],
    first_col_bold=True,
    size=9.8,
)

h2('6.2. ER-диаграмма')
figure(DIA / 'er_diagram.png', 'Рисунок 6.1 — ER-диаграмма моделей модуля edu_equipment', width_cm=16.3, new_page=False)

h2('6.3. Ключевые атрибуты')
add_table(
    'Таблица 6.2 — Ключевые поля моделей',
    ['Модель', 'Поле', 'Тип', 'Назначение'],
    [
        ['category', 'name', 'Char, required', 'Название категории'],
        ['category', 'code', 'Char, unique', 'Короткий код (LAP, MON, NET, PER, AV, OFF)'],
        ['category', 'active', 'Boolean', 'Архивирование без удаления'],
        ['item', 'name', 'Char, required', 'Наименование оборудования'],
        ['item', 'inventory_number', 'Char, required, unique', 'Инвентарный номер; уникальность на уровне БД (SQL)'],
        ['item', 'serial_number', 'Char, unique', 'Серийный номер; допускается пустое значение'],
        ['item', 'category_id', 'Many2one → category', 'Категория; ondelete=restrict'],
        ['item', 'location', 'Char', 'Местоположение: склад, аудитория, лаборатория'],
        ['item', 'purchase_date / purchase_cost', 'Date / Float(12,2)', 'Дата и стоимость закупки; ограничения @api.constrains'],
        ['item', 'condition', 'Selection (new/good/fair/damaged)', 'Техническое состояние'],
        ['item', 'status', 'Selection (available/issued/maintenance/retired)', 'Статус доступности; изменяется только действиями'],
        ['request', 'number', 'Char, unique', 'Номер заявки из ir.sequence: EQ-00001, EQ-00002, …'],
        ['request', 'name / purpose', 'Char / Text, required', 'Тема и обоснование заявки'],
        ['request', 'employee_id', 'Many2one → res.users', 'Заявитель; для не-руководителя принудительно текущий пользователь'],
        ['request', 'equipment_id', 'Many2one → item, required', 'Запрашиваемое оборудование; ondelete=restrict'],
        ['request', 'category_id', 'Many2one, related, store=True', 'Категория оборудования для фильтрации и группировки'],
        ['request', 'expected_return_date', 'Date, required', 'Ожидаемая дата возврата; по умолчанию +7 дней'],
        ['request', 'specialist_id', 'Many2one → res.users', 'Назначенный специалист; обязателен при утверждении'],
        ['request', 'state', 'Selection (5 состояний)', 'Текущее состояние жизненного цикла'],
        ['request', 'actual_issue_date / actual_return_date', 'Date, readonly', 'Фактические даты выдачи и возврата; устанавливаются сервером'],
        ['request', 'condition_on_issue / condition_on_return', 'Selection (4 состояния)', 'Состояние при выдаче и при возврате'],
        ['request', 'return_status / is_overdue / overdue_days', 'Selection / Boolean / Integer, computed', 'Своевременность возврата и просрочка'],
        ['request', 'approved_by_id / issued_by_id / returned_by_id', 'Many2one → res.users', 'Аудит: кто утвердил, выдал, принял возврат'],
        ['request', 'approved_at / issued_at / returned_at', 'Datetime', 'Метки времени действий (UTC)'],
    ],
    widths=[2.2, 5.0, 4.5, 4.8],
    first_col_bold=False,
    size=9.3,
)

h2('6.4. Связи и целостность')
add_table(
    'Таблица 6.3 — Связи между моделями',
    ['Связь', 'Кардинальность', 'Поле', 'Поведение при удалении'],
    [
        ['category → item', '1:N', 'item.category_id', 'ondelete=restrict: категорию с оборудованием удалить нельзя'],
        ['item → request', '1:N', 'request.equipment_id', 'ondelete=restrict: историю заявок нельзя потерять'],
        ['res.users → request (заявитель)', '1:N', 'request.employee_id', 'ondelete=restrict, обязательное поле'],
        ['res.users → request (специалист)', '1:N', 'request.specialist_id', 'ondelete=restrict, необязательное до утверждения'],
        ['res.users → request (аудит)', '1:N', 'approved_by_id, issued_by_id, returned_by_id', 'ondelete=restrict, только чтение'],
    ],
    widths=[4.6, 2.4, 5.2, 4.3],
    size=9.5,
)
add_table(
    'Таблица 6.4 — Ограничения и правила целостности',
    ['Ограничение', 'Уровень', 'Содержание'],
    [
        ['UNIQUE(inventory_number)', 'PostgreSQL (models.Constraint)', 'Инвентарный номер уникален'],
        ['UNIQUE(serial_number)', 'PostgreSQL', 'Серийный номер уникален; пустые значения допустимы'],
        ['UNIQUE(number)', 'PostgreSQL', 'Номер заявки уникален; формируется последовательностью'],
        ['UNIQUE(code)', 'PostgreSQL', 'Код категории уникален'],
        ['CHECK / @api.constrains', 'ORM', 'purchase_cost ≥ 0; purchase_date ≤ сегодня; purchase_date может быть пустой'],
        ['Одна открытая заявка', 'Бизнес-логика create/write', 'На item допускается только одна заявка в new/approved/issued'],
        ['Доступность оборудования', 'Бизнес-логика', 'Статус available, не archived, condition ≠ damaged; нет другой открытой заявки'],
        ['Обязательность специалиста', 'Бизнес-логика', 'Утверждение невозможно без specialist_id из группы Equipment Specialist'],
    ],
    widths=[4.6, 4.0, 7.9],
    first_col_bold=True,
    size=9.5,
)
p('Связь заявки с пользователями реализована несколькими Many2one-полями: employee_id (заявитель), '
  'specialist_id (исполнитель) и аудиторские approved_by_id, issued_by_id, returned_by_id. '
  'Record Rules используют employee_id и specialist_id для ограничения видимости, а остальные '
  'поля носят аудиторский характер. Поле category_id в заявке — related-поле от '
  'equipment_id.category_id с store=True: оно не требует ручного заполнения и обновляется при '
  'смене оборудования.')

# ===========================================================================
# 7. STATE DIAGRAM
# ===========================================================================
h1('7. Диаграмма состояний')

h2('7.1. Состояния заявки')
p('Жизненный цикл заявки включает пять состояний. Четыре из них образуют основной маршрут '
  'New → Approved → Issued → Returned, пятое (Cancelled) позволяет руководителю отменить заявку '
  'до выдачи. Возврат в предыдущее состояние не предусмотрен: если оборудование нужно снова, '
  'оформляется новая заявка, что сохраняет историю и исключает «переоткрытие» закрытых '
  'документов.')
add_table(
    'Таблица 7.1 — Состояния заявки',
    ['Состояние', 'Смысл', 'Кто переводит', 'Что происходит с оборудованием'],
    [
        ['new', 'Заявка создана, ожидает рассмотрения', 'Заявитель (создание)', 'Остаётся available, но резервируется: вторая открытая заявка запрещена'],
        ['approved', 'Руководитель утвердил и назначил специалиста', 'Руководитель', 'Остаётся available; специалист видит заявку'],
        ['issued', 'Оборудование выдано сотруднику', 'Назначенный специалист или руководитель', 'Переходит в issued; фиксируются дата, состояние, кто выдал'],
        ['returned', 'Возврат принят, заявка завершена', 'Назначенный специалист или руководитель', 'Переходит в available или maintenance (если damaged)'],
        ['cancelled', 'Заявка отменена руководителем', 'Руководитель', 'Остаётся available; резерв снимается'],
    ],
    widths=[2.2, 4.7, 4.4, 5.2],
    first_col_bold=True,
    size=9.6,
)

h2('7.2. Диаграмма состояний')
figure(DIA / 'state_diagram.png', 'Рисунок 7.1 — Диаграмма состояний заявки и автоматические эффекты', width_cm=16.3, new_page=False)

h2('7.3. Разрешённые переходы')
add_table(
    'Таблица 7.2 — Переходы и проверки',
    ['Переход', 'Действие', 'Роль', 'Серверные проверки и эффекты'],
    [
        ['new → approved', 'action_approve()', 'Руководитель', 'Назначен specialist_id из группы специалистов; оборудование доступно; approved_by_id/at'],
        ['new → cancelled', 'action_cancel()', 'Руководитель', 'Заявка ещё не выдана; резерв снимается'],
        ['approved → issued', 'action_issue()', 'Назначенный специалист или руководитель', 'Оборудование available и не damaged; actual_issue_date, issued_by_id/at, condition_on_issue, condition_on_return; item.status=issued'],
        ['approved → cancelled', 'action_cancel()', 'Руководитель', 'Заявка не выдана; резерв снимается'],
        ['issued → returned', 'action_return()', 'Назначенный специалист или руководитель', 'Задан condition_on_return; actual_return_date, returned_by_id/at; item.status=available|maintenance; item.condition обновляется'],
        ['Прочие переходы', 'write({state: ...})', '—', 'ValidationError «Invalid state transition»; прямое изменение state в обход action_* также проверяется'],
    ],
    widths=[3.2, 3.6, 3.9, 5.8],
    first_col_bold=True,
    size=9.4,
)

h2('7.4. Статусы оборудования и контроль срока')
p('Статус оборудования — отдельная сущность: available (доступно), issued (выдано), maintenance '
  '(на обслуживании), retired (списано). Выдача и возврат меняют его автоматически; '
  'обслуживание, восстановление и списание выполняются действиями action_set_maintenance, '
  'action_restore, action_retire, action_unretire. Прямая запись status запрещена (AccessError).')
p('Контроль срока не является состоянием заявки: это вычисляемые признаки. Для выданной заявки '
  'is_overdue = (today > expected_return_date), overdue_days = today − expected_return_date. '
  'После возврата is_overdue = False, а return_status принимает met или failed в зависимости от '
  'того, превысила ли actual_return_date ожидаемую дату. Для новых, утверждённых и отменённых '
  'заявок return_status = False. Значения пересчитываются при изменении состояния, дат и при '
  'чтении; для фильтра «Overdue» и «Returned Late» реализованы серверные методы поиска.')
p('Инварианты: одна открытая заявка на оборудование; нельзя выдать unavailable, archived или '
  'damaged; нельзя принять возврат по невыданной заявке; нельзя изменить системные даты, номер, '
  'заявителя и аудиторских пользователей; нельзя перевести заявку в состояние вне таблицы '
  'переходов. Эти правила проверяются в write() и action_*, а также покрыты тестами 07, 08, 09, '
  '11, 12, 14.')

# ===========================================================================
# 8. ROLE MATRIX
# ===========================================================================
h1('8. Матрица ролей')

h2('8.1. Роли и группы')
p('Роли реализованы группами res.groups. Заявитель — базовая роль; специалист наследует '
  'заявителя, чтобы при необходимости создать собственную заявку; руководитель наследует '
  'заявителя, но не группу специалиста. Благодаря этому руководитель не может быть назначен '
  'исполнителем, а проверка «assignee must be a specialist» отвергает его кандидатуру.')
add_table(
    'Таблица 8.1 — Роли и группы',
    ['Роль', 'XML ID группы', 'Наследует', 'Основные возможности'],
    [
        ['Заявитель', 'edu_equipment.group_equipment_user', 'base.group_user', 'Создание заявки, просмотр собственных заявок, чтение каталога и категорий'],
        ['Специалист', 'edu_equipment.group_equipment_specialist', 'Equipment Requester', 'Просмотр назначенных заявок, выдача, приём возврата, обслуживание/восстановление оборудования'],
        ['Руководитель', 'edu_equipment.group_equipment_manager', 'Equipment Requester', 'Все заявки, утверждение, назначение, отмена, управление каталогом, категориями и списанием'],
    ],
    widths=[2.3, 5.3, 3.4, 5.5],
    first_col_bold=True,
    size=9.6,
)

h2('8.2. Матрица операций')
add_table(
    'Таблица 8.2 — Матрица прав доступа',
    ['Операция', 'Заявитель', 'Специалист', 'Руководитель'],
    [
        ['Создание заявки', 'Да', 'Да (как заявитель)', 'Да'],
        ['Просмотр собственных заявок', 'Да', 'Да', 'Да'],
        ['Просмотр назначенных заявок', '—', 'Да', 'Да (все)'],
        ['Просмотр всех заявок', '—', '—', 'Да'],
        ['Редактирование заявки после создания', '—', 'Только обработка назначенной', 'Да, с ограничениями по состоянию и системным полям'],
        ['Назначение специалиста', '—', '—', 'Да'],
        ['Утверждение / отмена заявки', '—', '—', 'Да'],
        ['Выдача оборудования', '—', 'Да (назначенные)', 'Да'],
        ['Приём возврата', '—', 'Да (назначенные)', 'Да'],
        ['Управление инвентарём (создание/изменение)', '—', 'Да (без удаления)', 'Да, включая удаление'],
        ['Обслуживание / восстановление', '—', 'Да', 'Да'],
        ['Списание / возврат в эксплуатацию', '—', '—', 'Да'],
        ['Управление категориями', '—', '—', 'Да'],
        ['Удаление заявок', '—', '—', '— (запрещено для аудита)'],
        ['Печать акта', 'Да (выданные/возвращённые)', 'Да', 'Да'],
    ],
    widths=[7.0, 3.0, 3.4, 3.1],
    center_cols=(1, 2, 3),
    size=9.8,
)

h2('8.3. Демонстрационные пользователи')
add_table(
    'Таблица 8.3 — Учётные записи стенда',
    ['Логин', 'Имя', 'Роль', 'Пароль'],
    [
        ['admin', 'Администратор', 'Руководитель (добавлен в seed) + системный администратор', 'EquipmentAdmin2026!'],
        ['manager', 'Игорь Волков', 'Equipment Manager', 'Equipment2026!'],
        ['specialist1', 'Алексей Смирнов', 'Equipment Specialist', 'Equipment2026!'],
        ['specialist2', 'Мария Кузнецова', 'Equipment Specialist', 'Equipment2026!'],
        ['employee1', 'Пётр Иванов', 'Equipment Requester', 'Equipment2026!'],
        ['employee2', 'Анна Соколова', 'Equipment Requester', 'Equipment2026!'],
    ],
    widths=[2.7, 4.4, 6.3, 3.1],
    first_col_bold=True,
    size=9.8,
)
p('Обычные пользователи не наделяются административными правами: каждая учётная запись '
  'принадлежит ровно одной прикладной роли (специалист дополнительно наследует заявителя). '
  'Администратор добавлен в группу руководителя только для удобства установки и демонстрации; '
  'в промышленной эксплуатации это назначение следует пересмотреть.')

h2('8.4. Серверная реализация ограничений')
for text in (
    'скрытие кнопок и полей по группам (groups=...) — только удобство интерфейса;',
    'ACL (ir.model.access.csv) запрещает операции CRUD на уровне модели: заявитель не может '
    'изменять заявки, специалист не может создавать заявки через свою роль (только как заявитель), '
    'удаление заявок запрещено всем;',
    'Record Rules ограничивают выборку записей: заявитель видит только свои, специалист — только '
    'назначенные (плюс собственные), руководитель — все;',
    'бизнес-логика write()/action_* проверяет роль, переход, оборудование, поля и заполненность;',
    'прямой вызов ORM в обход интерфейса приводит к AccessError/ValidationError; это подтверждено '
    'тестами 05, 06, 14, 15 и отдельной проверкой security_demo.py (раздел 14).'):
    bullet(text)
p('На рисунках 11.2, 11.11 и 11.12 показаны списки заявок для руководителя (11 из 11), '
  'заявителя (7 из 11) и специалиста (4 из 11): разная видимость обусловлена именно Record Rules, '
  'а не фильтром интерфейса. Для заявителя кнопки Approve/Issue/Return/Cancel отсутствуют, а '
  'любая попытка записи отклоняется ACL; для специалиста доступна кнопка Issue Equipment, для '
  'руководителя — Approve/Cancel.')

# ===========================================================================
# 9. CODE STRUCTURE
# ===========================================================================
h1('9. Структура кода')

h2('9.1. Дерево проекта')
code_block(
    'Odoo19_Equipment/\n'
    '├─ compose.yaml                  Odoo 19 + PostgreSQL 16 (проект odoo19-equipment)\n'
    '├─ .env / .env.example           порт 8070, БД equipment_lab\n'
    '├─ config/odoo.conf              db_host, addons_path, data_dir, workers=0\n'
    '├─ addons/edu_equipment/\n'
    '│  ├─ __init__.py                from . import models\n'
    '│  ├─ __manifest__.py            19.0.1.0.0; depends: base, web; application=True\n'
    '│  ├─ models/\n'
    '│  │  ├─ category.py             edu.equipment.category\n'
    '│  │  ├─ equipment.py            edu.equipment.item + инвентарные действия\n'
    '│  │  └─ request.py              edu.equipment.request + состояния и проверки\n'
    '│  ├─ security/\n'
    '│  │  ├─ equipment_security.xml  3 группы, 3 Record Rules\n'
    '│  │  └─ ir.model.access.csv     9 ACL-правил\n'
    '│  ├─ data/\n'
    '│  │  ├─ ir_sequence_data.xml    префикс EQ-, padding 5\n'
    '│  │  └─ equipment_data.xml      6 категорий\n'
    '│  ├─ views/                     category/equipment/request views + меню\n'
    '│  ├─ report/                    QWeb PDF «Equipment Handover Act»\n'
    '│  ├─ tests/test_equipment.py    16 тестов (post_install)\n'
    '│  └─ static/description/icon.png\n'
    '├─ scripts/                      seed_demo, security_demo, capture_screenshots, ...\n'
    '├─ docs/                         screenshots, diagrams, evidence, Handover_Act_*.pdf\n'
    '├─ report/                       Odoo19_Equipment_Report_Dai_Zhicheng.docx/.pdf\n'
    '├─ backup/                       дамп БД (локально)\n'
    '└─ README.md',
    caption_text='Листинг 9.1 — Структура проекта',
    size=8.6,
)

h2('9.2. Назначение файлов модуля')
add_table(
    'Таблица 9.1 — Файлы модуля и их ответственность',
    ['Файл', 'Содержание'],
    [
        ['__manifest__.py', 'Имя, версия 19.0.1.0.0, автор, лицензия, depends base/web, порядок data, application/installable'],
        ['models/category.py', 'Категория: name, code, description, active, equipment_ids, equipment_count; UNIQUE(code)'],
        ['models/equipment.py', 'Инвентарная единица: 17 полей, уникальные номера, ограничения закупки, действия обслуживания/списания, защита status'],
        ['models/request.py', 'Заявка: 25 полей, create/write, переходы, вычисления, проверки ролей, поиск is_overdue/return_status, печать акта'],
        ['security/equipment_security.xml', 'Три res.groups с implied_ids и три ir.rule для request'],
        ['security/ir.model.access.csv', 'Девять правил: category/item/request × user/specialist/manager'],
        ['data/*.xml', 'Последовательность запросов и шесть категорий; noupdate=1'],
        ['views/*.xml', 'List/Form/Kanban/Search, действия, меню, кнопки, статусная строка, подсветка'],
        ['report/*.xml', 'ir.actions.report и QWeb-шаблон акта; привязка к модели'],
        ['tests/test_equipment.py', '16 тестов: создание, жизненный цикл, переходы, доступ, ограничения, просрочка, отчёт'],
    ],
    widths=[5.5, 11.0],
    first_col_bold=True,
    size=9.6,
)

h2('9.3. Метрики кода')
add_table(
    'Таблица 9.2 — Количественные показатели модуля',
    ['Показатель', 'Значение'],
    [
        ['Собственные модели', '3 (category, item, request)'],
        ['Поля моделей', '48 (6 + 17 + 25)'],
        ['Файлы модуля (py/xml/csv)', '18; 1985 строк (1266 Python, 709 XML, 10 CSV)'],
        ['XML-представления', '11 (List/Form/Search × 3 модели + 2 Kanban)'],
        ['Группы / ACL / Record Rules', '3 / 9 / 3'],
        ['Действия / меню / отчёт', '3 act_window / 4 menuitem / 1 QWeb PDF'],
        ['Тесты', '16 методов; 0 failed, 0 error(s); 16 post-tests'],
        ['Демо-данные', '6 пользователей, 14 единиц оборудования, 11 заявок, 6 категорий'],
    ],
    widths=[6.0, 10.5],
    first_col_bold=True,
    size=10.0,
)

h2('9.4. Манифест и порядок загрузки')
p('Манифест задаёт зависимости и строгий порядок загрузки данных: сначала группы и Record Rules, '
  'затем ACL, последовательность, категории, представления, меню и отчёт. Нарушение порядка '
  'приводит к ошибкам «External ID not found» или «Model not found», поэтому он вынесен в '
  'отдельный контролируемый список.')
code_block(
    "{'name': 'Educational Equipment Management',\n"
    " 'version': '19.0.1.0.0',\n"
    " 'summary': 'Equipment inventory, issue and return management',\n"
    " 'author': 'Dai Zhicheng (Дай Чжичэн)', 'license': 'LGPL-3',\n"
    " 'category': 'Services', 'depends': ['base', 'web'],\n"
    " 'data': [\n"
    "     'security/equipment_security.xml',\n"
    "     'security/ir.model.access.csv',\n"
    "     'data/ir_sequence_data.xml',\n"
    "     'data/equipment_data.xml',\n"
    "     'views/category_views.xml',\n"
    "     'views/equipment_views.xml',\n"
    "     'views/request_views.xml',\n"
    "     'views/equipment_menus.xml',\n"
    "     'report/equipment_report.xml',\n"
    "     'report/equipment_report_templates.xml',\n"
    " ],\n"
    " 'application': True, 'installable': True, 'auto_install': False}",
    caption_text='Листинг 9.2 — Фрагмент __manifest__.py',
    size=9.2,
)

h2('9.5. Вспомогательные скрипты и документация')
for segments in (
    [('seed_demo.py — ', 'b'), ('воспроизводимо создаёт пользователей, категории, 14 единиц '
      'оборудования и 11 заявок в разных состояниях; очищает только демо-данные и сбрасывает '
      'последовательность.', '')],
    [('security_demo.py — ', 'b'), ('выполняет 12 запрещённых операций через with_user и выводит '
      'матрицу видимости; не изменяет демо-данные.', '')],
    [('capture_screenshots.py — ', 'b'), ('Playwright-сценарий съёмки реальных List/Form/Kanban/'
      'Search для менеджера, заявителя и специалиста.', '')],
    [('build_diagrams.py, build_terminal_figures.py — ', 'b'), ('генерация диаграмм и графических '
      'фрагментов журналов.', '')],
    [('build_report.py, map_report_pages.py — ', 'b'), ('сборка DOCX/PDF-отчёта и автоматическое '
      'определение номеров страниц для содержания.', '')]):
    bullet(segments)

# ===========================================================================
# 10. BUSINESS LOGIC
# ===========================================================================
h1('10. Бизнес-логика')

h2('10.1. Срок возврата и просрочка')
p('В предметной области «оборудование» аналогом SLA является срок возврата. Он рассчитывается в '
  'календарных днях: ожидаемая дата возврата задаётся при создании заявки (по умолчанию +7 дней) '
  'и может быть уточнена руководителем. Просрочка фиксируется только для выданного оборудования; '
  'после возврата определяется, уложился ли сотрудник в срок.')
code_block(
    'is_overdue   = (state == "issued") and (today > expected_return_date)\n'
    'overdue_days = max(0, (actual_return_date or today) - expected_return_date)\n'
    'return_status:\n'
    '    state == "issued"   -> "overdue" if today > expected_return_date else "on_time"\n'
    '    state == "returned" -> "failed"  if actual_return_date > expected_return_date else "met"\n'
    '    иначе               -> False\n',
    caption_text='Листинг 10.1 — Правила расчёта просрочки и своевременности',
    size=9.5,
)
add_table(
    'Таблица 10.1 — Примеры расчёта (демо-данные)',
    ['Сценарий', 'Ожидаемая дата', 'Фактическая дата / сегодня', 'Результат'],
    [
        ['Выдано, срок ещё не наступил', '19.12.2026', '17.12.2026', 'return_status = on_time, is_overdue = False, overdue_days = 0'],
        ['Выдано, срок прошёл', '15.12.2026', '17.12.2026', 'return_status = overdue, is_overdue = True, overdue_days = 2'],
        ['Возвращено вовремя', '21.12.2026', '17.12.2026', 'return_status = met, is_overdue = False, overdue_days = 0'],
        ['Возвращено с опозданием', '16.12.2026', '17.12.2026', 'return_status = failed, is_overdue = False, overdue_days = 1'],
        ['Новая / утверждённая / отменённая', '—', '—', 'return_status = False, is_overdue = False, overdue_days = 0'],
    ],
    widths=[5.3, 2.8, 4.0, 4.4],
    first_col_bold=True,
    size=9.6,
)

h2('10.2. Вычисляемые поля')
add_table(
    'Таблица 10.2 — Вычисляемые поля',
    ['Поле', 'Модель', 'Зависимости / механизм', 'Назначение'],
    [
        ['equipment_count', 'category', 'depends(equipment_ids), len', 'Число единиц в категории'],
        ['category_id', 'request', 'related(equipment_id.category_id), store', 'Категория заявки для поиска и группировки'],
        ['open_request_count', 'item', 'search request (new/approved/issued), sudo', 'Число открытых заявок'],
        ['current_request_id', 'item', 'то же, первая открытая заявка', 'Текущая заявка в карточке оборудования'],
        ['is_available', 'item', 'status == available and no open requests', 'Фактическая доступность'],
        ['is_overdue', 'request', 'state, expected_return_date, today; _search_is_overdue', 'Признак просрочки для активной выдачи'],
        ['overdue_days', 'request', 'state, даты; вычисляется в _compute_timeliness', 'Число дней просрочки'],
        ['return_status', 'request', 'state, expected/actual dates; _search_return_status', 'Своевременность возврата'],
        ['is_manager / is_specialist', 'request', 'depends_context(uid), has_group', 'Управление readonly-полями в форме'],
    ],
    widths=[3.4, 2.2, 5.6, 5.3],
    first_col_bold=True,
    size=9.3,
)

h2('10.3. Создание заявки')
p('Метод create() централизованно подготавливает значения: для не-руководителя подставляет '
  'текущего пользователя в employee_id; очищает служебные поля; проверяет доступность '
  'оборудования и отсутствие другой открытой заявки; формирует номер из ir.sequence. Даже если '
  'клиент попытается передать state=issued или чужого заявителя, значения будут перезаписаны.')
code_block(
    '@api.model_create_multi\n'
    'def create(self, vals_list):\n'
    '    manager = self._is_manager()\n'
    '    for vals in vals_list:\n'
    '        if not manager:\n'
    '            vals["employee_id"] = self.env.uid\n'
    '        equipment = self.env["edu.equipment.item"].browse(vals.get("equipment_id"))\n'
    '        self._validate_equipment_available(equipment)\n'
    '        vals.update({"number": self.env["ir.sequence"].next_by_code(\n'
    '                         "edu.equipment.request") or "NEW",\n'
    '                     "state": "new", "specialist_id": False, ...})\n'
    '    return super().create(vals_list)',
    caption_text='Листинг 10.2 — Фрагмент create()',
    size=9.2,
)

h2('10.4. Централизованная машина состояний')
p('Все переходы выполняются через write(). Кнопки action_approve, action_issue, action_return и '
  'action_cancel только вызывают write() с новым состоянием, поэтому проверки нельзя обойти, '
  'вызвав метод кнопки напрямую или отправив RPC-запрос. В начале write() проверяются роль и '
  'защищённые поля, затем для каждой записи — допустимость перехода и условия; после super().write() '
  'согласованно обновляется оборудование.')
code_block(
    'ALLOWED_TRANSITIONS = {\n'
    '    "new": ("approved", "cancelled"),\n'
    '    "approved": ("issued", "cancelled"),\n'
    '    "issued": ("returned",),\n'
    '    "returned": (), "cancelled": (),\n'
    '}\n'
    'SYSTEM_FIELDS = ("number", "employee_id", "approved_by_id", "approved_at",\n'
    '                 "issued_by_id", "issued_at", "actual_issue_date",\n'
    '                 "condition_on_issue", "actual_return_date",\n'
    '                 "returned_by_id", "returned_at")\n',
    caption_text='Листинг 10.3 — Таблица переходов и защищённые поля',
    size=9.2,
)
code_block(
    'if new_state != request.state:\n'
    '    if new_state not in ALLOWED_TRANSITIONS.get(request.state, ()):\n'
    '        raise ValidationError("Invalid state transition")\n'
    '...\n'
    'elif new_state == "issued" and request.state != "issued":\n'
    '    self._validate_equipment_available(request.equipment_id, exclude_ids=self.ids)\n'
    '    values.update({"actual_issue_date": today, "issued_by_id": self.env.uid,\n'
    '                   "condition_on_issue": request.equipment_id.condition, ...})\n'
    '    equipment_status = "issued"\n'
    '...\n'
    'super(EquipmentRequest, request).write(values)\n'
    'if equipment_status:\n'
    '    request.equipment_id.with_context(\n'
    '        equipment_status_action=True).write({"status": equipment_status})',
    caption_text='Листинг 10.4 — Фрагмент обработки перехода issued',
    size=9.2,
)

h2('10.5. Ролевые и полевые ограничения')
for text in (
    'заявитель (не руководитель и не специалист) не может изменять заявки: ACL write=0 и '
    'дополнительная проверка в write();',
    'специалист может менять только state, condition_on_return и return_note и только у '
    'назначенной ему заявки; попытка изменить name, equipment_id, specialist_id отклоняется;',
    'назначать и менять специалиста может только руководитель и только до выдачи; специалист '
    'обязан принадлежать группе Equipment Specialist;',
    'при утверждении проверяется наличие специалиста и доступность оборудования; при выдаче — '
    'статус available и отсутствие другой открытой заявки; при возврате — статус issued;',
    'прямая запись number, employee_id, approved_*, issued_*, actual_issue_date, '
    'condition_on_issue, actual_return_date, returned_* запрещена (AccessError);',
    'прямая запись item.status запрещена; статус меняется только действиями и согласованно с '
    'заявкой;',
    'condition_on_return обязателен при возврате; damaged переводит оборудование в maintenance, '
    'а action_restore требует предварительно обновить condition (нельзя восстановить damaged).'):
    bullet(text)

h2('10.6. Инвентарные действия')
p('Карточка оборудования поддерживает четыре действия. action_set_maintenance переводит '
  'available → maintenance и запрещён при наличии открытой заявки. action_restore возвращает '
  'maintenance → available, только если состояние не damaged. action_retire (только руководитель) '
  'переводит available/maintenance → retired при отсутствии открытых заявок. action_unretire '
  'возвращает retired → available. Все действия вызывают write() с контекстом '
  'equipment_status_action=True; без контекста запись status запрещена.')
p('При выдаче заявки оборудование получает status=issued, а при возврате — available или '
  'maintenance, при этом item.condition обновляется значением condition_on_return. Таким образом, '
  'инвентарный статус всегда отражает фактическое состояние и не может быть изменён вручную в '
  'обход процесса.')

h2('10.7. Пример сквозного сценария')
p('Сценарий из демо-базы: 17.12.2026 сотрудник Анна Соколова создаёт заявку EQ-00002 на ноутбук '
  'HP EliteBook 840 G9 с ожидаемой датой 15.12.2026; руководитель Игорь Волков назначает '
  'специалиста Марию Кузнецову и утверждает заявку; Мария выдаёт ноутбук. На 17.12.2026 заявка '
  'находится в состоянии issued, is_overdue=True, overdue_days=2, return_status=overdue. При '
  'возврате 17.12.2026 с состоянием good она получит return_status=failed, overdue_days=2, а '
  'оборудование вернётся в available. Для заявки EQ-00008 (iPad Air 5) возврат 17.12.2026 при '
  'ожидаемой дате 16.12.2026 и состоянии damaged даёт return_status=failed, overdue_days=1 и '
  'переводит оборудование в maintenance; восстановление возможно только после фиксации '
  'исправного состояния.')
p('Сценарий подтверждён тестами 03, 12, 13 и отображается на рисунках 11.6, 11.7, 11.9. '
  'Автоматический тест 14 проверяет, что прямые попытки записать системные поля или обойти '
  'машину состояний отклоняются.')

# ===========================================================================
# 11. SCREENSHOTS
# ===========================================================================
h1('11. Скриншоты')
p('Все приведённые ниже изображения получены автоматически из работающего экземпляра Odoo 19 '
  'по адресу http://localhost:8070 (Playwright + Microsoft Edge, headless), а не являются '
  'макетами. Использована демонстрационная база equipment_lab: 6 категорий, 14 единиц '
  'оборудования, 11 заявок в состояниях new (2), approved (2), issued (3), returned (2), '
  'cancelled (2). Полный набор снимков, включая дополнительные виды (карточка выданного '
  'оборудования, списанный монитор, форма заявителя, список категорий), находится в каталоге '
  'docs/screenshots репозитория.')

figure(SCR / '01_apps_installed.png',
       'Рисунок 11.1 — Приложение Educational Equipment Management установлено (Odoo Apps)',
       width_cm=15.4, new_page=False)
p('Поиск в Apps показывает одну карточку модуля с иконкой и кнопкой «Module Info», что '
  'соответствует установленному состоянию. Категория приложения — Services.')

figure(SCR / '02_requests_list.png',
       'Рисунок 11.2 — Список заявок глазами руководителя: 11 записей, цветовые статусы и просрочка',
       width_cm=15.4)
p('В списке одновременно видны все состояния: New, Approved, Issued, Returned, Cancelled. '
  'Заявка EQ-00002 подсвечена красным как просроченная (Overdue), EQ-00008 — как возвращённая '
  'с опозданием (Returned Late), возвращённые вовремя — зелёным. Руководитель видит 11 из 11 '
  'записей.')

figure(SCR / '03_inventory_list.png',
       'Рисунок 11.3 — Инвентарный реестр: 14 единиц, статусы, состояния и текущие заявки',
       width_cm=15.4)
p('Список инвентаря демонстрирует ключевые атрибуты: инвентарный номер, категорию, '
  'местоположение, состояние и статус. Для доступных единиц с открытой заявкой в колонке '
  'Current Request отображается резерв; для выданных — текущая заявка; для retired и '
  'maintenance — соответствующие статусы.')

figure(SCR / '05_equipment_form_maintenance.png',
       'Рисунок 11.4 — Карточка оборудования Apple iPad Air 5 после повреждённого возврата',
       width_cm=15.4)
p('После возврата с состоянием Damaged оборудование автоматически перешло в Under Maintenance. '
  'Руководителю доступны кнопки Restore to Available и Retire; вкладка Requests сохраняет '
  'историю заявки EQ-00008. Восстановление заблокировано, пока состояние остаётся Damaged.')

figure(SCR / '08_request_form_new_manager.png',
       'Рисунок 11.5 — Новая заявка EQ-00001 глазами руководителя: Approve, Cancel и назначение специалиста',
       width_cm=15.4)
p('Форма показывает полный набор полей заявки, статусную строку и кнопки руководителя. Поле '
  'Assigned Specialist доступно для редактирования; без выбранного специалиста сервер не '
  'разрешит утверждение. Кнопка Cancel доступна только руководителю.')

figure(SCR / '09_request_form_issued_overdue.png',
       'Рисунок 11.6 — Выданная заявка EQ-00002: просрочка 2 дня, кнопка Accept Return и акт',
       width_cm=15.4)
p('Заявка находится в состоянии Issued; блок Timeliness показывает Overdue, is_overdue=True и '
  'Overdue Days=2. Руководитель может принять возврат или напечатать акт; специалист видит '
  'аналогичную форму для назначенной ему заявки. Фактические даты и пользователи аудита '
  'заполнены сервером.')

figure(SCR / '10_request_form_returned_damaged.png',
       'Рисунок 11.7 — Возвращённая заявка EQ-00008: состояние Damaged, Returned Late и примечание',
       width_cm=15.4)
p('Специалист зафиксировал состояние Damaged и комментарий о повреждении; заявка завершена со '
  'статусом Returned Late (1 день просрочки). Оборудование переведено в Under Maintenance, '
  'что видно на рисунке 11.4. Кнопка Handover Act доступна для печати акта.')

figure(SCR / '11_search_filters_menu.png',
       'Рисунок 11.8 — Меню поиска: фильтры My Requests, Assigned to Me, Overdue, Returned Late и группировки',
       width_cm=15.4)
p('Меню Filters/Group By демонстрирует реализацию FR-09: предустановленные фильтры по ролям и '
  'срокам, а также группировку по состоянию, оборудованию, категории, сотруднику и специалисту. '
  'Те же фильтры доступны через серверный поиск.')

figure(SCR / '12_search_overdue_grouped.png',
       'Рисунок 11.9 — Фильтр Overdue и группировка по специалисту: одна просроченная заявка',
       width_cm=15.4)
p('После применения фильтра Overdue остаётся EQ-00002; группировка по специалисту показывает '
  'группу «Мария Кузнецова (1)». Фасеты фильтра и группировки отображаются в строке поиска, что '
  'позволяет комбинировать условия без ручного ввода домена.')

figure(SCR / '13_requests_kanban.png',
       'Рисунок 11.10 — Kanban заявок, сгруппированный по состояниям',
       width_cm=16.0)
p('Kanban отображает пять колонок состояний и карточки с номером, темой, сотрудником, '
  'оборудованием, специалистом, сроком и признаком своевременности. Перетаскивание отключено '
  '(records_draggable=false): переходы выполняются только бизнес-операциями через кнопки, '
  'чтобы нельзя было обойти проверки.')

figure(SCR / '14_employee_requests.png',
       'Рисунок 11.11 — Заявитель employee1 видит только собственные 7 заявок',
       width_cm=15.4)
p('Список содержит 7 из 11 заявок; чужие обращения недоступны благодаря Record Rule '
  'rule_request_requester. В меню отсутствует пункт Categories, а кнопки управления заявкой '
  'не отображаются. Аналогично employee2 видит только свои 4 заявки.')

figure(SCR / '16_specialist_requests.png',
       'Рисунок 11.12 — Специалист specialist1 видит только назначенные ему 4 заявки',
       width_cm=15.4)
p('Специалист видит назначенные ему заявки (EQ-00004, EQ-00006, EQ-00007, EQ-00010) и не видит '
  'заявки, назначенные specialist2 или не назначенные никому. Это подтверждает Record Rule '
  'rule_request_specialist; фильтрация выполняется на сервере, а не в клиенте.')

figure(SCR / '17_specialist_request_approved.png',
       'Рисунок 11.13 — Утверждённая заявка EQ-00004 глазами специалиста: кнопка Issue Equipment',
       width_cm=15.4)
p('Специалист видит назначенную заявку в состоянии Approved и кнопку Issue Equipment. Поля '
  'назначения и утверждения заполнены руководителем; специалист не может изменить имя, '
  'оборудование или специалиста — только выполнить выдачу. После выдачи он сможет принять '
  'возврат.')

figure(SCR / '21_handover_act.png',
       'Рисунок 11.14 — Сгенерированный PDF-акт Equipment Handover Act (заявка EQ-00008)',
       width_cm=11.6)
p('QWeb-отчёт содержит логотип и название организации, номер и дату акта, сотрудника, '
  'специалиста, оборудование, инвентарный и серийный номера, цель, срок, состояние при выдаче '
  'и (для возвращённой заявки) блок возврата с состоянием, примечанием и своевременностью, а '
  'также строки для подписей. PDF-файлы сохранены в docs/Handover_Act_EQ-*.pdf.')

# ===========================================================================
# 12. INSTALLATION
# ===========================================================================
h1('12. Инструкция установки')

h2('12.1. Требования')
add_table(
    'Таблица 12.1 — Требования к стенду',
    ['Компонент', 'Требование'],
    [
        ['ОС и виртуализация', 'Windows 10/11 с WSL 2 (или Linux/macOS) и включённой виртуализацией'],
        ['Docker', 'Docker Desktop с Docker Compose v2; проверено на Docker 29.10.1'],
        ['Ресурсы', 'Не менее 4 ГБ свободной оперативной памяти и 5 ГБ на образы/тома'],
        ['Порты', '8070 и 8073 свободны; старый Odoo 17 может занимать 8069/8072'],
        ['Образы', 'odoo:19.0 и postgres:16 (загружаются из Docker Hub)'],
        ['Клиент', 'Современный браузер; для скриншотов — Playwright + Microsoft Edge'],
    ],
    widths=[4.0, 12.5],
    first_col_bold=True,
    size=10.0,
)

h2('12.2. Установка из репозитория')
p('Команды приведены для PowerShell в каталоге проекта. В Linux/macOS достаточно заменить '
  'переносы строк и команду чтения файла. Перед установкой убедитесь, что старый стенд Odoo 17 '
  'не затрагивается: новый проект имеет имя odoo19-equipment и собственные порты.')
for step, lines in (
    ('Шаг 1. Клонирование и подготовка.', [
        'git clone https://github.com/dzcccc1/odoo19-equipment.git',
        'cd odoo19-equipment',
        'Copy-Item .env.example .env   # при необходимости изменить ODOO_PORT',
    ]),
    ('Шаг 2. Запуск PostgreSQL.', [
        'docker compose up -d db',
        'docker compose ps            # db должен быть healthy',
    ]),
    ('Шаг 3. Установка модуля в новую базу equipment_lab.', [
        'docker compose run --rm odoo -d equipment_lab -i edu_equipment `',
        '    --without-demo=all --stop-after-init --no-http',
    ]),
    ('Шаг 4. Демонстрационные данные.', [
        'Get-Content -Raw -Encoding UTF8 scripts\\seed_demo.py |',
        '    docker compose run --rm -T odoo odoo shell -d equipment_lab --no-http',
    ]),
    ('Шаг 5. Запуск веб-клиента.', [
        'docker compose up -d odoo',
        'docker compose ps',
        'Start-Process "http://localhost:8070"',
    ]),
    ('Шаг 6. Проверка.', [
        'docker compose logs --tail=50 odoo',
        '# в браузере: войти под manager / Equipment2026!, открыть Equipment → Requests',
    ]),
):
    h3(step)
    for line in lines:
        code_block(line, size=9.3)

p('Команда установки создаёт базу equipment_lab, регистрирует модуль, применяет безопасность, '
  'данные и представления. Повторный запуск с -u edu_equipment обновляет модуль после изменения '
  'кода. Для чистой переустановки удалите базу или выполните docker compose down -v (внимание: '
  'тома нового проекта будут удалены; старый Odoo 17 не затрагивается).')

h2('12.3. Учётные записи и роли')
add_table(
    'Таблица 12.2 — Демонстрационные учётные записи',
    ['Логин', 'Пароль', 'Роль', 'Назначение'],
    [
        ['admin', 'EquipmentAdmin2026!', 'Администратор + Equipment Manager', 'Установка, Apps, полный доступ к приложению'],
        ['manager', 'Equipment2026!', 'Equipment Manager', 'Утверждение, назначение, отмена, списание'],
        ['specialist1', 'Equipment2026!', 'Equipment Specialist', 'Выдача и возврат назначенных заявок'],
        ['specialist2', 'Equipment2026!', 'Equipment Specialist', 'Вторая учётная запись специалиста'],
        ['employee1', 'Equipment2026!', 'Equipment Requester', 'Создание и просмотр собственных заявок'],
        ['employee2', 'Equipment2026!', 'Equipment Requester', 'Создание и просмотр собственных заявок'],
    ],
    widths=[2.5, 4.0, 5.2, 4.8],
    first_col_bold=True,
    size=9.5,
)

h2('12.4. Запуск тестов и проверка безопасности')
code_block(
    '# Автоматические тесты в отдельной базе equipment_test\n'
    'docker compose run --rm odoo -d equipment_test -u edu_equipment `\n'
    '    --test-enable --test-tags /edu_equipment --stop-after-init --no-http\n'
    '\n'
    '# ORM-проверка безопасности на демо-базе\n'
    'Get-Content -Raw -Encoding UTF8 scripts\\security_demo.py |\n'
    '    docker compose run --rm -T odoo odoo shell -d equipment_lab --no-http',
    caption_text='Листинг 12.1 — Команды проверки',
    size=9.3,
)
p('Тесты используют TransactionCase и откатывают изменения после каждого метода; база '
  'equipment_test создаётся заново при первом запуске. Результат последнего запуска: 16 '
  'post-tests, 0 failed, 0 error(s); журнал — docs/evidence/automated_tests.log. Проверка '
  'безопасности не изменяет демо-данные: 12 запрещённых операций отклонены, матрица видимости '
  'совпадает с ожидаемой.')

h2('12.5. Обновление, резервное копирование, остановка')
for segments in (
    [('Обновление модуля: ', 'b'), ('docker compose run --rm odoo -d equipment_lab -u edu_equipment '
      '--stop-after-init --no-http; затем docker compose restart odoo.', '')],
    [('Резервная копия: ', 'b'), ('docker compose exec -T db pg_dump -U odoo -Fc equipment_lab > '
      'backup\\equipment_lab.dump; восстановление — pg_restore -U odoo -d equipment_lab --clean '
      '--if-exists < backup\\equipment_lab.dump.', '')],
    [('Остановка нового стенда: ', 'b'), ('docker compose down (в каталоге Odoo19_Equipment). '
      'Старый Odoo 17 в D:\\odoo продолжит работу.', '')],
    [('Остановка только Odoo: ', 'b'), ('docker compose stop odoo; база и данные сохраняются.', '')],
    [('Просмотр журналов: ', 'b'), ('docker compose logs -f odoo; при необходимости — '
      'docker compose logs db.', '')],
):
    bullet(segments)

h2('12.6. Диагностика типовых проблем')
add_table(
    'Таблица 12.3 — Типовые ошибки и решения',
    ['Симптом', 'Причина', 'Решение'],
    [
        ['Модуль не виден в Apps', 'Неверный addons_path или не обновлён список приложений', 'Проверить монтирование ./addons → /mnt/extra-addons; включить режим разработчика; Update Apps List'],
        ['Module not found', 'Каталог модуля или __manifest__.py', 'Каталог edu_equipment должен лежать в addons; проверить имя и синтаксис манифеста'],
        ['Model not found / External ID not found', 'Отсутствует импорт в __init__.py или нарушен порядок data', 'Импортировать models; загружать security → ACL → data → views → menus → report'],
        ['AccessError', 'Не назначена группа или сработали ACL/Record Rules', 'Проверить группу пользователя, ACL и ir.rule; для администратора — добавить группу Manager (seed)'],
        ['Порт 8070 занят', 'Другой процесс или старый стенд на 8069', 'Изменить ODOO_PORT в .env; не останавливать старый Odoo без необходимости'],
        ['PDF без стилей / ошибка wkhtmltopdf', 'report.url указывает на недоступный адрес', 'Установить системный параметр report.url = http://127.0.0.1:8069 (это делает seed_demo.py)'],
        ['Тесты не запускаются', 'Не передан --test-enable или неверный тег', 'Использовать -d equipment_test -u edu_equipment --test-enable --test-tags /edu_equipment'],
        ['Зависание/медленный старт', 'Мало памяти или одновременно подняты оба стенда', 'Остановить ненужный стенд; убедиться, что доступно ≥4 ГБ RAM; проверить docker compose ps'],
    ],
    widths=[4.5, 5.2, 6.8],
    first_col_bold=True,
    size=9.1,
)
figure(SCR / '20_docker_ps_terminal.png',
       'Рисунок 12.1 — Одновременно работают старый стенд Odoo 17 (8069/8072) и новый Odoo 19 (8070/8073)',
       width_cm=15.5, new_page=True)
p('Снимок подтверждает изоляцию: контейнеры odoo19_equipment_app/odoo19_equipment_db используют '
  'образы odoo:19.0 и postgres:16 и слушают 8070/8073; контейнеры odoo_app/odoo_db старого '
  'стенда продолжают работать на 8069/8072. Проект odoo19-equipment не разделяет тома и сеть со '
  'старым стендом.')

# ===========================================================================
# 13. FUNCTIONAL TESTS
# ===========================================================================
h1('13. Функциональные тесты')

h2('13.1. Подход к тестированию')
p('Использованы три взаимодополняющих уровня: (1) функциональные сценарии в интерфейсе Odoo на '
  'демонстрационной базе; (2) автоматические ORM-тесты в отдельной базе equipment_test; '
  '(3) отдельная ORM-проверка безопасности с with_user, имитирующая действия пользователей в '
  'обход интерфейса. Для каждого сценария определены ожидаемый результат и фактическое '
  'подтверждение. Тесты запускаются тегом post_install, чтобы данные и представления уже были '
  'загружены; каждый метод обёрнут в транзакцию и откатывается.')
p('Ниже приведены 18 сценариев, включая негативные: недопустимые переходы, попытки доступа к '
  'чужим заявкам, изменение системных полей, нарушение уникальности, выдача недоступного '
  'оборудования, повреждённый возврат. Это превышает минимальное требование «десять сценариев, '
  'включая негативные».')

h2('13.2. Функциональные сценарии')
add_table(
    'Таблица 13.1 — Функциональные сценарии и результаты',
    ['ID', 'Действие', 'Ожидаемый результат', 'Подтверждение'],
    [
        ['TC-01', 'Заявитель создаёт заявку на доступное оборудование', 'state=new, employee=текущий, номер EQ-…, category заполнен', 'test_01; рисунок 11.5'],
        ['TC-02', 'Категории оборудования: 6 предустановленных записей; права на изменение', 'Руководитель может изменять категории; заявитель и специалист только читают', 'data/equipment_data.xml; ACL, таблица 14.1'],
        ['TC-03', 'Руководитель создаёт заявку за сотрудника; заявитель пытается подменить employee_id', 'Руководитель может; заявитель получает себя', 'test_02'],
        ['TC-04', 'Утверждение без специалиста; назначение руководителя; утверждение специалистом', 'ValidationError / ValidationError / AccessError; с специалистом — approved', 'test_04'],
        ['TC-05', 'Полный цикл: создание → утверждение → выдача → возврат', 'issued → returned; оборудование available; return_status=met', 'test_03; рисунки 11.6, 11.7'],
        ['TC-06', 'Специалист2 пытается обработать заявку, назначенную специалисту1', 'AccessError; назначенная специалисту2 обрабатывается успешно', 'test_05'],
        ['TC-07', 'Заявитель изменяет/утверждает/удаляет свою заявку', 'AccessError на все операции', 'test_06; security_demo'],
        ['TC-08', 'Недопустимые переходы: new→issued, new→returned, approved→returned, issued→cancelled, returned→issued', 'ValidationError', 'test_07'],
        ['TC-09', 'Отмена заявки руководителем; повторная заявка на оборудование', 'cancelled; резерв снят; вторая заявка создаётся', 'test_08'],
        ['TC-10', 'Заявка на оборудование в maintenance/retired/damaged; вторая открытая заявка', 'ValidationError', 'test_09'],
        ['TC-11', 'Дубликат инвентарного номера; отрицательная стоимость; будущая дата закупки', 'IntegrityError / ValidationError', 'test_10'],
        ['TC-12', 'Действия инвентаря: maintenance, restore, retire, unretire; прямой write(status)', 'Разрешённые действия работают; запрещённые — AccessError/ValidationError', 'test_11'],
        ['TC-13', 'Возврат damaged; попытка restore; исправление condition и restore', 'maintenance; ValidationError; затем available', 'test_12'],
        ['TC-14', 'Просроченная выдача; возврат с опозданием; возврат вовремя', 'overdue → failed; met; поиск находит записи', 'test_13; рисунки 11.6, 11.7, 11.9'],
        ['TC-15', 'Прямая запись number/employee_id/actual_issue_date/issued_by/condition_on_issue; специалист меняет name/equipment', 'AccessError', 'test_14; security_demo'],
        ['TC-16', 'Видимость заявок для 5 пользователей и администратора', 'employee1=7, employee2=4, specialist1=4, specialist2=3, manager=11, admin=11', 'test_15; security_demo; рисунки 11.11, 11.12'],
        ['TC-17', 'Проверка QWeb-отчёта и его привязки', 'report_type=qweb-pdf, модель request, отчёт доступен', 'test_16; test_03'],
        ['TC-18', 'Печать акта для выданной/возвращённой заявки', 'PDF формируется, содержит данные выдачи/возврата и подписи', 'рисунок 11.14; docs/Handover_Act_*.pdf'],
    ],
    widths=[1.2, 5.7, 5.8, 3.8],
    center_cols=(0,),
    size=8.9,
)

h2('13.3. Автоматические тесты')
add_table(
    'Таблица 13.2 — Состав автоматических тестов',
    ['Метод', 'Что проверяет', 'Результат'],
    [
        ['test_01_create_request_defaults_and_sequence', 'Значения по умолчанию, номер, state=new, employee, оборудование, отсутствие возврата/просрочки', 'Пройден'],
        ['test_02_manager_can_create_for_another_employee', 'Руководитель создаёт за сотрудника; заявитель не может подменить employee_id', 'Пройден'],
        ['test_03_full_lifecycle_issue_and_return', 'Полный цикл, эффекты на оборудование, return_status, печать', 'Пройден'],
        ['test_04_approval_requires_specialist_and_manager', 'Утверждение без специалиста, назначение руководителя, запрет для специалиста', 'Пройден'],
        ['test_05_specialist_can_only_process_assigned_request', 'Доступ специалиста только к назначенным; обработка своей заявки', 'Пройден'],
        ['test_06_requester_cannot_modify_or_process', 'Заявитель не изменяет, не утверждает, не выдаёт, не возвращает, не удаляет', 'Пройден'],
        ['test_07_invalid_state_transitions', 'Шесть недопустимых переходов', 'Пройден'],
        ['test_08_cancellation_releases_equipment', 'Отмена освобождает оборудование и снимает резерв', 'Пройден'],
        ['test_09_equipment_availability_checks', 'maintenance, damaged, retired и вторая открытая заявка', 'Пройден'],
        ['test_10_inventory_constraints', 'Отрицательная стоимость, будущая закупка, дубликат инвентарного номера', 'Пройден'],
        ['test_11_equipment_inventory_actions', 'Обслуживание, восстановление, списание, возврат, запрет прямой записи status', 'Пройден'],
        ['test_12_damaged_return_requires_repair_before_restore', 'Повреждённый возврат, maintenance, запрет restore до исправления condition', 'Пройден'],
        ['test_13_overdue_detection_and_late_return', 'Просрочка 2 дня, late return, on-time, поиск is_overdue и failed', 'Пройден'],
        ['test_14_system_fields_and_role_field_guards', 'Защита системных полей, запрет смены имени/оборудования, direct status', 'Пройден'],
        ['test_15_record_rules_for_requests', 'Видимость для пяти пользователей и запрет чтения чужих заявок', 'Пройден'],
        ['test_16_states_and_report_for_demo_flow', 'Цикл с fair, действие отчёта и его параметры', 'Пройден'],
    ],
    widths=[6.2, 7.3, 2.5],
    center_cols=(2,),
    size=8.6,
)
p('Фактический запуск: 16 post-tests за 1,07 с, 1242 SQL-запроса, 0 failed, 0 error(s). Команда '
  'запуска и полный журнал приведены в разделах 12 и docs/evidence/automated_tests.log. '
  'Отрицательные проверки выделены в тестах 04–07, 09–11, 14–15; они подтверждают, что '
  'ограничения работают на сервере, а не только в интерфейсе.')
figure(SCR / '18_tests_terminal.png',
       'Рисунок 13.1 — Фрагмент журнала автоматических тестов: 16 методов, 0 failed, 0 error(s)',
       width_cm=15.5, new_page=True)

h2('13.4. Покрытие требований')
p('Требования FR-01–FR-12 покрыты функциональными сценариями и автоматическими тестами: '
  'FR-01/FR-12 — тесты 09–11; FR-02 — ACL и UI; FR-03 — тесты 01, 02, 08, 09; FR-04 — тест 04; '
  'FR-05 — тесты 03, 05; FR-06 — тесты 03, 12; FR-07 — тест 13; FR-08 — тесты 05, 06, 14, 15 и '
  'security_demo; FR-09 — UI и поиск; FR-10 — UI и представления; FR-11 — тесты 03, 16 и PDF. '
  'Негативные сценарии составляют более половины набора, что соответствует критериям '
  'оценивания раздела «Тестирование».')

# ===========================================================================
# 14. SECURITY CHECK
# ===========================================================================
h1('14. Проверка безопасности')

h2('14.1. Уровни серверной авторизации')
p('Безопасность модуля построена по принципу «эшелонированной защиты»: ACL отвечает на вопрос, '
  'разрешена ли операция над моделью; Record Rules ограничивают множество доступных записей; '
  'бизнес-логика проверяет допустимость полей, ролей и переходов; ORM и PostgreSQL обеспечивают '
  'транзакционность и целостность. Скрытие кнопки или поля в XML-представлении является лишь '
  'удобством интерфейса и не рассматривается как защита.')
figure(DIA / 'access_layers.png',
       'Рисунок 14.1 — Уровни серверной авторизации: ACL → Record Rules → бизнес-логика → ORM/БД',
       width_cm=16.2, new_page=False)

h2('14.2. ACL: доступ к моделям')
p('ACL заданы в security/ir.model.access.csv — девять правил, по три на модель. Обозначения: '
  'R — чтение, W — изменение, C — создание, D — удаление. Права пользователя объединяются по '
  'всем его группам; специалист и руководитель наследуют группу заявителя, поэтому специалист '
  'может создать заявку как заявитель, хотя отдельное правило specialist create=0.')
add_table(
    'Таблица 14.1 — ACL-правила (ir.model.access.csv)',
    ['Модель', 'Заявитель', 'Специалист', 'Руководитель'],
    [
        ['edu.equipment.category', 'R', 'R', 'R, W, C, D'],
        ['edu.equipment.item', 'R', 'R, W, C', 'R, W, C, D'],
        ['edu.equipment.request', 'R, C', 'R, W (create — через группу заявителя)', 'R, W, C'],
    ],
    widths=[5.2, 3.0, 4.8, 3.5],
    center_cols=(1, 2, 3),
    size=9.8,
)
p('Удаление заявок запрещено всем группам (perm_unlink=0): история обращений должна сохраняться. '
  'Руководитель может удалять оборудование и категории, специалист — создавать и изменять '
  'оборудование, но не удалять; заявитель получает только чтение каталога. Обычные пользователи '
  'не входят в base.group_system и не имеют административных прав.')

h2('14.3. Record Rules: доступ к записям')
p('Три правила для edu.equipment.request ограничивают выборку заявок. Правила групп '
  'объединяются по логическому ИЛИ; поскольку руководитель входит также в группу заявителя, он '
  'получает и правило «свои», и правило «все». Специалист получает «свои» + «назначенные». '
  'Правила применяются ко всем операциям чтения/записи, поэтому прямой read() чужой заявки '
  'вызывает AccessError, а не возвращает пустой результат.')
add_table(
    'Таблица 14.2 — Record Rules для заявок',
    ['Правило', 'Группа', 'Домен', 'Смысл'],
    [
        ['rule_request_requester', 'Equipment Requester', "[('employee_id', '=', user.id)]", 'Только собственные заявки'],
        ['rule_request_specialist', 'Equipment Specialist', "[('specialist_id', '=', user.id)]", 'Только назначенные специалисту'],
        ['rule_request_manager', 'Equipment Manager', "[(1, '=', 1)]", 'Все заявки без ограничений'],
    ],
    widths=[4.2, 3.7, 4.8, 3.8],
    first_col_bold=True,
    size=9.6,
)
p('Для оборудования и категорий отдельных Record Rules нет: ACL полностью покрывает требуемую '
  'модель доступа (каталог читают все внутренние пользователи, изменяет специалист/руководитель). '
  'Это сознательное решение: ограничение видимости каталога сломало бы выбор оборудования в '
  'форме заявки; защита истории и заявок обеспечивается правилами на request и бизнес-логикой.')

h2('14.4. Фактическая проверка через ORM')
p('Скрипт scripts/security_demo.py выполнен в Odoo shell на демонстрационной базе. Он не '
  'изменяет данные: выполняет только чтение и заведомо запрещённые операции через with_user, '
  'фиксируя AccessError/ValidationError. Результаты подтверждают, что ограничения работают на '
  'сервере, без участия браузера.')
add_table(
    'Таблица 14.3 — Видимость заявок (Record Rules)',
    ['Пользователь', 'Роль', 'Видно заявок', 'Ожидалось'],
    [
        ['employee1', 'Заявитель', '7', '7 (собственные)'],
        ['employee2', 'Заявитель', '4', '4 (собственные)'],
        ['specialist1', 'Специалист', '4', '4 (назначенные)'],
        ['specialist2', 'Специалист', '3', '3 (назначенные)'],
        ['manager', 'Руководитель', '11', '11 (все)'],
        ['admin', 'Руководитель + администратор', '11', '11 (все)'],
    ],
    widths=[3.2, 4.4, 4.1, 4.8],
    center_cols=(2, 3),
    first_col_bold=True,
    size=9.8,
)
add_table(
    'Таблица 14.4 — Запрещённые операции (ORM, with_user)',
    ['Проверяемая операция', 'Результат'],
    [
        ['employee1 читает EQ-00002 (заявка employee2)', 'AccessError (Record Rule)'],
        ['employee1 изменяет собственную новую заявку EQ-00001', 'AccessError (ACL write=0)'],
        ['employee1 утверждает собственную заявку EQ-00001', 'AccessError (ACL/роль)'],
        ['employee1 удаляет собственную заявку EQ-00001', 'AccessError (ACL unlink=0)'],
        ['specialist1 читает EQ-00002 (назначена specialist2)', 'AccessError (Record Rule)'],
        ['specialist1 выдаёт EQ-00002 (не назначена ему)', 'AccessError (Record Rule/роль)'],
        ['specialist1 переименовывает назначенную EQ-00004', 'AccessError (write: только state/возврат)'],
        ['specialist1 меняет специалиста в EQ-00004', 'AccessError (только руководитель)'],
        ['manager напрямую пишет actual_return_date в EQ-00006', 'AccessError (системное поле)'],
        ['manager напрямую пишет condition_on_issue в EQ-00006', 'AccessError (системное поле)'],
        ['manager напрямую пишет status оборудования INV-2026-002', 'AccessError (статус — только действиями)'],
        ['manager утверждает EQ-00001 без специалиста', 'ValidationError (бизнес-проверка)'],
    ],
    widths=[10.8, 5.7],
    first_col_bold=False,
    size=9.3,
)
p('Все 12 запрещённых операций отклонены; матрица видимости совпала с ожидаемой. Дополнительно '
  'подтверждены разрешённые операции: руководитель видит все 11 заявок, специалист1 — свои '
  'назначенные EQ-00004 и EQ-00006. Журнал выполнения — docs/evidence/security_check.log; '
  'графический фрагмент — рисунок 14.2.')
figure(SCR / '19_security_terminal.png',
       'Рисунок 14.2 — Результат ORM-проверки безопасности: 12 запретов и матрица видимости',
       width_cm=15.5, new_page=True)

h2('14.5. Почему скрытия кнопок недостаточно')
p('Кнопки Approve/Issue/Return/Cancel скрыты для заявителя, а поле специалиста доступно только '
  'руководителю. Однако пользователь может отправить RPC-запрос напрямую, изменить DOM или '
  'вызвать ORM-метод через XML-RPC/JSON-RPC. Поэтому каждая операция защищена на сервере: '
  'ACL, Record Rules, проверки в write() и action_*. Тесты 05, 06, 14, 15 и security_demo '
  'выполняют именно такие обходные вызовы через with_user и подтверждают отказ. Это соответствует '
  'требованию методических указаний «проверяйте запрещённые операции непосредственно через ORM, '
  'а не только через интерфейс».')
p('Дополнительно обеспечена защита от изменения системных полей: number, employee_id, '
  'approved_*, issued_*, actual_issue_date, condition_on_issue, actual_return_date, returned_*. '
  'Это исключает подмену истории и обход расчёта сроков. Поле status оборудования также '
  'защищено от прямой записи; его изменение возможно только через контекст '
  'equipment_status_action, который выставляют доверенные методы модуля.')

# ===========================================================================
# 15. GITHUB
# ===========================================================================
h1('15. Ссылка на GitHub')
p('Исходный код, Docker-конфигурация, тесты, скрипты, диаграммы, скриншоты, журналы и настоящий '
  'отчёт опубликованы в публичном репозитории GitHub:')
repo_p = doc.add_paragraph(style='Normal')
para_format(repo_p, align=CENTER, first_indent=Pt(0), line_spacing=1.3, before=6, after=10, keep=True)
add_hyperlink(repo_p, 'https://github.com/dzcccc1/odoo19-equipment',
              'https://github.com/dzcccc1/odoo19-equipment', size=14)
add_table(
    'Таблица 15.1 — Сведения о репозитории',
    ['Параметр', 'Значение'],
    [
        ['URL', 'https://github.com/dzcccc1/odoo19-equipment'],
        ['Владелец', 'dzcccc1 (Дай Чжичэн)'],
        ['Доступ', 'публичный'],
        ['Ветка', 'main'],
        ['Лицензия', 'LGPL-3'],
        ['Состав', 'addons/edu_equipment, compose.yaml, config, scripts, docs, report, README.md'],
        ['Исключено', '.env, logs, backup, __pycache__, временные файлы (см. .gitignore)'],
        ['История', 'коммиты по этапам: каркас и модели; безопасность, представления, тесты; демо-данные, диаграммы и скриншоты; отчёт и финализация'],
    ],
    widths=[3.2, 13.3],
    first_col_bold=True,
    size=9.8,
)
p('Для получения копии достаточно выполнить:')
code_block(
    'git clone https://github.com/dzcccc1/odoo19-equipment.git\n'
    'cd odoo19-equipment\n'
    'docker compose up -d db\n'
    'docker compose run --rm odoo -d equipment_lab -i edu_equipment `\n'
    '    --without-demo=all --stop-after-init --no-http\n'
    'docker compose up -d odoo',
    caption_text='Листинг 15.1 — Клонирование и запуск',
    size=9.2,
)
p('В репозитории находятся отчёт в форматах DOCX и PDF, акты выдачи, полный набор скриншотов и '
  'диаграмм, журналы тестирования и проверки безопасности. Пароли и токены в репозиторий не '
  'коммитятся; временный PAT использовался только для создания репозитория и первой отправки и '
  'был отозван после завершения работы. Для локального запуска используются демонстрационные '
  'пароли из раздела 12.')

# ===========================================================================
# 16. CONCLUSION
# ===========================================================================
h1('16. Заключение')
p('В ходе лабораторной работы спроектирован, реализован, установлен и протестирован собственный '
  'модуль Odoo 19 «Educational Equipment Management» для варианта № 4 «Оборудование». Цель '
  'работы достигнута: модуль автоматизирует инвентаризацию, выдачу и возврат оборудования, '
  'поддерживает три роли, пять состояний, серверные проверки, ACL и Record Rules, контроль '
  'срока возврата, печатный акт и воспроизводимое развёртывание в Docker.')
p('Получены следующие практические результаты:')
for segments in (
    [('Модель данных: ', 'b'), ('три собственные модели, 48 полей, связи 1:N и N:1, '
      'уникальные индексы, ограничения и история действий.', '')],
    [('Бизнес-логика: ', 'b'), ('централизованная машина состояний в write(), ролевые проверки, '
      'защита системных полей, автоматическое изменение статуса оборудования, вычисление '
      'просрочки и своевременности, печать QWeb-акта.', '')],
    [('Интерфейс: ', 'b'), ('List, Form, Kanban, Search для заявок и оборудования; кнопки '
      'действий, статусная строка, цветовая подсветка, поиск и группировки.', '')],
    [('Безопасность: ', 'b'), ('9 ACL-правил, 3 Record Rules, серверные проверки; 12 запрещённых '
      'ORM-операций отклонены, матрица видимости подтверждена.', '')],
    [('Качество: ', 'b'), ('16 автоматических тестов, 0 failed; 18 функциональных сценариев, '
      'включая негативные; журналы и воспроизводимые скрипты.', '')],
    [('Инфраструктура: ', 'b'), ('Docker Compose с Odoo 19 и PostgreSQL 16, отдельный проект на '
      '8070/8073; старый Odoo 17 на 8069/8072 не затронут.', '')],
    [('Документация: ', 'b'), ('отчёт с 21 рисунком и 28 таблицами, диаграммы, README, '
      'публичный GitHub-репозиторий.', '')]):
    bullet(segments)
p('Ограничения учебной реализации: срок возврата считается в календарных днях без '
  'производственного календаря; отсутствуют уведомления по e-mail, интеграции, штрихкодирование '
  'и мобильный клиент; пароли демонстрационных пользователей являются локальными. Эти '
  'ограничения не влияют на выполнение минимальных требований, но определяют направления '
  'развития: подключение mail.thread и activity, производственный календарь, заявки на ремонт '
  'и обслуживание, резервирование оборудования, REST/JSON-API для внешних систем, CI/CD и '
  'расширение отчётности.')
p('Практическая значимость работы состоит в том, что полученный модуль можно использовать как '
  'основу для реальной службы оборудования: он разделяет роли, сохраняет историю, не допускает '
  'двойной выдачи и повреждённого оборудования в эксплуатацию, а архитектура и тесты облегчают '
  'дальнейшее развитие. Все артефакты размещены в репозитории '
  'https://github.com/dzcccc1/odoo19-equipment, отчёт и исходники продублированы в папке '
  'Odoo19_Equipment на рабочем столе.')

# ===========================================================================
# SOURCES
# ===========================================================================
h1('Список источников')
sources = [
    'Методические указания к лабораторной работе Odoo. Разработка собственного модуля Odoo '
    '(Odoo 19 Community Edition). — Владимир: ВлГУ, 2026. — 21 с. (файл HMS_Odoo_Helpdesk_mod_Guide.pdf).',
    'Odoo 19 Documentation. Server framework 101. — URL: https://www.odoo.com/documentation/19.0/developer/tutorials/server_framework_101.html (дата обращения: 17.12.2026).',
    'Odoo 19 Documentation. ORM API. — URL: https://www.odoo.com/documentation/19.0/developer/reference/backend/orm.html (дата обращения: 17.12.2026).',
    'Odoo 19 Documentation. Security. — URL: https://www.odoo.com/documentation/19.0/developer/reference/backend/security.html (дата обращения: 17.12.2026).',
    'Odoo 19 Documentation. View architectures. — URL: https://www.odoo.com/documentation/19.0/developer/reference/user_interface/view_architectures.html (дата обращения: 17.12.2026).',
    'Odoo 19 Documentation. Testing. — URL: https://www.odoo.com/documentation/19.0/developer/reference/backend/testing.html (дата обращения: 17.12.2026).',
    'Odoo 19 source code. — URL: https://github.com/odoo/odoo/tree/19.0 (дата обращения: 17.12.2026).',
    'Docker Docs. Compose file reference. — URL: https://docs.docker.com/reference/compose-file/ (дата обращения: 17.12.2026).',
    'PostgreSQL 16 Documentation. — URL: https://www.postgresql.org/docs/16/ (дата обращения: 17.12.2026).',
    'Playwright Documentation. — URL: https://playwright.dev/python/ (дата обращения: 17.12.2026).',
    'Репозиторий проекта Odoo 19 Educational Equipment Management. — URL: https://github.com/dzcccc1/odoo19-equipment (дата обращения: 17.12.2026).',
]
for index, source in enumerate(sources, 1):
    p('%d. %s' % (index, source), indent=Pt(0), align=LEFT,
      before=0, after=6, line_spacing=1.3, left_indent=Cm(0.7),
      size=12)

# ===========================================================================
# SAVE
# ===========================================================================
doc.save(DOCX_PATH)
print('saved', DOCX_PATH)
print('toc pages known:', len(TOC_PAGES))



