"""Determine the page number of every top-level report section from the PDF."""
import json
import re
import sys
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / 'report'
TOC_FILE = REPORT_DIR / 'report_toc_pages.json'

TARGETS = {
    'sec2': '2. ЦЕЛЬ И ПОСТАНОВКА ЗАДАЧИ',
    'sec3': '3. ПРЕДМЕТНАЯ ОБЛАСТЬ',
    'sec4': '4. ФУНКЦИОНАЛЬНЫЕ ТРЕБОВАНИЯ',
    'sec5': '5. АРХИТЕКТУРА',
    'sec6': '6. ER-ДИАГРАММА',
    'sec7': '7. ДИАГРАММА СОСТОЯНИЙ',
    'sec8': '8. МАТРИЦА РОЛЕЙ',
    'sec9': '9. СТРУКТУРА КОДА',
    'sec10': '10. БИЗНЕС-ЛОГИКА',
    'sec11': '11. СКРИНШОТЫ',
    'sec12': '12. ИНСТРУКЦИЯ УСТАНОВКИ',
    'sec13': '13. ФУНКЦИОНАЛЬНЫЕ ТЕСТЫ',
    'sec14': '14. ПРОВЕРКА БЕЗОПАСНОСТИ',
    'sec15': '15. ССЫЛКА НА GITHUB',
    'sec16': '16. ЗАКЛЮЧЕНИЕ',
    'sources': 'СПИСОК ИСТОЧНИКОВ',
}


def norm(text):
    return re.sub(r'\s+', ' ', text.replace('\u00ad', '')).strip()


def main():
    pdf_path = Path(sys.argv[1]) if len(sys.argv) > 1 else REPORT_DIR / 'Odoo19_Equipment_Report_Dai_Zhicheng.pdf'
    if not pdf_path.is_absolute():
        pdf_path = ROOT / pdf_path
    reader = PdfReader(str(pdf_path))
    pages = [norm((page.extract_text() or '')) for page in reader.pages]
    found = {}
    missing = []
    for key, target in TARGETS.items():
        target_norm = norm(target)
        candidate = target_norm
        page_no = None
        for index in range(2, len(pages)):  # skip title page and contents
            if candidate in pages[index]:
                page_no = index + 1
                break
        if page_no is None:
            # Fallback: without the numeric prefix.
            candidate = re.sub(r'^\d+\.\s*', '', target_norm)
            for index in range(2, len(pages)):
                if candidate in pages[index]:
                    page_no = index + 1
                    break
        if page_no is None:
            missing.append((key, target))
        else:
            found[key] = page_no
    print('pdf:', pdf_path)
    print('pages:', len(reader.pages))
    print('found:', json.dumps(found, ensure_ascii=False))
    if missing:
        print('MISSING:', missing)
    TOC_FILE.write_text(json.dumps(found, ensure_ascii=False, indent=2), encoding='utf-8')
    print('written:', TOC_FILE)


if __name__ == '__main__':
    main()
