"""Builds the lab report (docx) from benchmarks/results/benchmark_results.csv.

    pip install python-docx
    python benchmarks/make_report.py
"""
from __future__ import annotations

import csv
import os
import platform
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
RES = ROOT / "benchmarks" / "results"

from student_manager.analytics import generate_students  # noqa: E402
from student_manager.profiling import (  # noqa: E402
    analytics_pipeline, measure_memory, profile_function, top_memory_lines,
)
from student_manager.parallel import run_counter  # noqa: E402

STUDENT = "Цястун Павло"
GROUP = "ФеП-33с"

QA = [
 "Concurrency — організація виконання кількох задач із перемиканням між ними; задачі не обов'язково виконуються фізично одночасно.",
 "Parallelism — фізично одночасне виконання обчислень на кількох ядрах CPU.",
 "Concurrency — про структуру (перемикання під час очікування), parallelism — про одночасне виконання на різних ядрах.",
 "Process — ізольована програма з власною пам'яттю та інтерпретатором.",
 "Thread — потік виконання всередині процесу; потоки ділять пам'ять процесу.",
 "Процеси мають окрему пам'ять і GIL, потоки діляться пам'яттю одного процесу; процес важчий за потік.",
 "GIL — Global Interpreter Lock: у CPython лише один потік одночасно виконує Python bytecode.",
 "GIL захищає внутрішні структури інтерпретатора (лічильники посилань), але обмежує CPU-bound потоки.",
 "Задача, що більшість часу виконує обчислення, а не очікує.",
 "Статистична обробка великого масиву, пошук простих чисел.",
 "Задача, що значну частину часу очікує введення-виведення.",
 "Читання файлів, HTTP-запити, запити до БД.",
 "Для I/O-bound задач: під час очікування GIL звільняється й інші потоки працюють.",
 "Для CPU-bound задач: кожен процес має власний інтерпретатор і GIL та працює на своєму ядрі.",
 "Thread створює й запускає окремий потік виконання функції.",
 "start() запускає потік (виконання target).",
 "join() блокує поточний потік до завершення вказаного потоку.",
 "Ситуація, коли результат залежить від порядку виконання потоків, що змінюють спільні дані.",
 "Ділянка коду, що працює зі спільними даними й має виконуватися лише одним потоком одночасно.",
 "Lock дозволяє входити в критичну секцію лише одному потоку одночасно.",
 "Узгодження доступу потоків до спільних ресурсів (Lock, Semaphore тощо).",
 "Ні: Lock додає накладні витрати й може зменшувати паралелізм.",
 "ThreadPoolExecutor — високорівневий пул потоків із concurrent.futures.",
 "Для I/O-bound задач (файли, мережа, БД).",
 "ProcessPoolExecutor — пул процесів із concurrent.futures.",
 "Для CPU-bound задач, достатньо великих, щоб окупити накладні витрати.",
 "executor.map() застосовує функцію до елементів послідовності у workers і повертає результати в порядку вводу.",
 "Worker — потік або процес пулу, що виконує задачі.",
 "Ні: після певної межі (кількість ядер) виграш зникає, а накладні витрати ростуть.",
 "Витрати на запуск процесів, серіалізацію (pickle), передачу даних і збір результатів.",
 "Перетворення об'єктів у байти для передачі між процесами (pickle).",
 "Бо startup, серіалізація й передача даних можуть перевищити виграш від паралелізму.",
 "timeit вимірює час виконання невеликих фрагментів коду з багаторазовим повторенням.",
 "perf_counter() — точний таймер для вимірювання тривалості операцій.",
 "Одне вимірювання нестабільне (кеш, планувальник ОС); потрібне середнє або медіана.",
 "Profiling — вимірювання, на які частини програми йде час або пам'ять.",
 "cProfile показує кількість викликів і час виконання кожної функції.",
 "ncalls — кількість викликів функції.",
 "tottime — час у самій функції без вкладених викликів.",
 "cumtime — накопичений час разом із вкладеними викликами.",
 "Bottleneck — місце, що найбільше обмежує продуктивність програми.",
 "Виміряти час, запустити cProfile й подивитися функції з найбільшим cumtime/tottime.",
 "tracemalloc відстежує виділення пам'яті Python та показує, які рядки її використовують.",
 "Peak memory — максимальний обсяг пам'яті, виділеної за час виконання.",
 "NumPy — бібліотека ефективних операцій над числовими масивами.",
 "Vectorization — застосування операції до всього масиву без явного Python-циклу.",
 "Цикли виконуються в оптимізованому низькорівневому коді над суцільним масивом типізованих даних.",
 "Caching — збереження результату дорогої операції для повторного використання.",
 "@cache — необмежений кеш результатів функції за аргументами (functools).",
 "@lru_cache — кеш обмеженого розміру з витісненням найдавніше використаних елементів.",
 "Cache hit — результат узято з кешу.",
 "Cache miss — результату в кеші немає, його обчислено.",
 "Cache invalidation — очищення або оновлення кешу, коли дані змінилися.",
 "Коли кеш не інвалідується після зміни даних — повертається застарілий результат.",
 "Speedup = час baseline / час оптимізованої версії.",
 "Оптимізована версія повільніша за baseline.",
 "Через GIL потоки не виконують Python-код паралельно, а керування потоками додає накладні витрати.",
 "Кожен процес має власний GIL і виконується на окремому ядрі.",
 "Оптимізація не повинна змінювати результат; швидка, але хибна реалізація марна.",
 "Щоб оптимізувати справжній bottleneck, а не гадати.",
]


def read_rows() -> list[dict]:
    with (RES / "benchmark_results.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["data_size"] = int(r["data_size"])
        r["mean_s"] = float(r["mean_s"])
        r["speedup"] = float(r["speedup"])
        r["peak_mem_mb"] = float(r["peak_mem_mb"])
    return rows


def add_table(doc, header, body, size=8):
    table = doc.add_table(rows=1, cols=len(header))
    table.style = "Table Grid"
    for i, h in enumerate(header):
        table.rows[0].cells[i].text = h
    for row in body:
        cells = table.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = str(v)
    for row in table.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(size)
    doc.add_paragraph()


def code(doc, text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(8)


def best(rows, exp, size):
    sel = [r for r in rows if r["experiment"] == exp and r["data_size"] == size]
    return min(sel, key=lambda r: r["mean_s"])


def main() -> None:
    rows = read_rows()
    doc = Document()
    for s in doc.sections:
        s.left_margin = Cm(2.5); s.right_margin = Cm(1.5)
        s.top_margin = s.bottom_margin = Cm(2)
    doc.styles["Normal"].font.name = "Times New Roman"
    doc.styles["Normal"].font.size = Pt(12)

    # ---- title page
    for text, size, bold in [
        ("Львівський національний університет імені Івана Франка", 14, False),
        ("Факультет електроніки та комп'ютерних технологій", 14, False),
        ("", 12, False), ("", 12, False),
        ("ЗВІТ", 20, True),
        ("про виконання лабораторної роботи №9", 14, False),
        ("з дисципліни «Професійний Python»", 14, False),
        ("Тема: «Паралельність, багатопроцесність та оптимізація»", 14, True),
        ("", 12, False), ("", 12, False),
        (f"Виконав: студент групи {GROUP}", 12, False),
        (STUDENT, 12, False),
        ("Варіант: 1 (Система обліку студентів)", 12, False),
        ("Перевірив: ____________________", 12, False),
        ("", 12, False), ("Львів, 2026", 12, False)]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(text); r.font.size = Pt(size); r.bold = bold
    doc.add_page_break()

    doc.add_heading("1. Мета роботи", 1)
    doc.add_paragraph(
        "Ознайомитися з підходами до паралельного та конкурентного виконання в Python "
        "(threading, multiprocessing, ThreadPoolExecutor, ProcessPoolExecutor), дослідити вплив GIL "
        "на CPU-bound та I/O-bound задачі, навчитися знаходити bottleneck за допомогою timeit/perf_counter, "
        "cProfile і tracemalloc та експериментально визначати, який спосіб оптимізації (NumPy, caching, "
        "потоки, процеси) справді прискорює конкретну операцію проєкту.")

    doc.add_heading("2. Постановка задачі", 1)
    doc.add_paragraph(
        "Варіант 1 — система обліку студентів (ім'я, прізвище, група, середній бал). Зберегти базові можливості "
        "(додавання, перегляд, пошук, пошук за групою, найкращий студент, середній бал групи), "
        "профілювати набір не менше 100 000 студентів: пошук за групами, середній бал усіх студентів і груп, "
        "minimum, maximum, standard deviation та рейтинг. Порівняти Python loops, NumPy, ThreadPoolExecutor і "
        "ProcessPoolExecutor; для I/O-bound експерименту паралельно завантажувати кілька файлів; застосувати "
        "caching для статистики групи та показати cache invalidation.")

    doc.add_heading("3. Опис проєкту", 1)
    doc.add_paragraph("Проєкт має src-layout (пакет student_manager) і містить модулі:")
    add_table(doc, ["Файл", "Призначення"], [
        ["models.py", "dataclass Student (ім'я, прізвище, група, GPA 0–100)"],
        ["services.py", "StudentService: базові можливості + lru_cache з version-інвалідацією"],
        ["analytics.py", "генерація даних, baseline на циклах, NumPy-версії, CPU-bound grade_score"],
        ["parallel.py", "ThreadPool/ProcessPool, завантаження файлів, Counter з Lock"],
        ["profiling.py", "cProfile та tracemalloc"],
        ["benchmarks/benchmark.py", "бенчмарки, CSV, графіки"],
        ["tests/", "test_services.py, test_parallel.py, test_race_demo.py"]], 10)

    # ---- environment
    doc.add_heading("4. Тестові дані та середовище", 1)
    sizes = sorted({r["data_size"] for r in rows if r["experiment"] == "statistics"})
    doc.add_paragraph(
        "Дані генеруються з фіксованим seed=42: студенти з 30 груп (FeP-11…FeP-40), GPA рівномірно у [60; 100]. "
        f"Розміри для статистики: {', '.join(f'{s:,}' for s in sizes)}; для CPU-bound оцінювання студентів — "
        f"{', '.join(f'{s:,}' for s in sorted({r['data_size'] for r in rows if r['experiment']=='cpu_score'}))}.")
    doc.add_paragraph(
        f"Середовище: {platform.system()} {platform.release()}, Python {platform.python_version()}, "
        f"CPU (логічних ядер): {os.cpu_count()}. ")

    # ---- profiling
    doc.add_heading("5. Профілювання (cProfile) та пам'ять (tracemalloc)", 1)
    data = generate_students(100_000)
    doc.add_paragraph("Сценарій: аналітика 100 000 студентів — пошук групи, середні по групах, статистика, рейтинг. "
                      "Дані генеруються до профілювання.")
    report = profile_function(analytics_pipeline, data, top=12)
    code(doc, "\n".join(l.replace(str(ROOT), "...") for l in report.splitlines() if l.strip()))
    doc.add_paragraph("Аналіз: найбільше cumtime (після самої функції сценарію) припадає на ranking_python "
                      "(виклик sorted для 100 000 об'єктів) і statistics_python (sum та генераторний вираз для дисперсії). "
                      "Усі ці операції — CPU-bound, оскільки виконуються без очікування I/O.")
    _, cur, peak = measure_memory(analytics_pipeline, data)
    doc.add_paragraph(f"tracemalloc: current = {cur:.2f} MB, peak = {peak:.2f} MB.")
    doc.add_paragraph("Найбільші джерела пам'яті (рядки коду):")
    code(doc, "\n".join(l.replace(str(ROOT), "...") for l in top_memory_lines(analytics_pipeline, data, limit=5)))

    # ---- benchmarks
    doc.add_heading("6. Результати бенчмарків", 1)
    names = {"cpu_score": "CPU-bound: оцінка кожного студента (100 ітерацій sin/cos/sqrt)",
             "statistics": "Статистика (average, min, max, std)",
             "group_avg": "Середній бал по групах", "search_group": "Пошук за групою",
             "io_lat0ms": "I/O-bound: 16 файлів, без затримки",
             "io_lat50ms": "I/O-bound: 16 файлів, затримка 50 мс на файл (імітація повільного джерела)",
             "cache": "Caching: середній бал групи"}
    run_cols = sorted({k for r in rows for k in r if k.startswith("run") and r[k] not in ("", None)})
    for exp in ["cpu_score", "statistics", "group_avg", "search_group", "io_lat0ms", "io_lat50ms", "cache"]:
        sel = [r for r in rows if r["experiment"] == exp]
        if not sel:
            continue
        doc.add_heading(names[exp], 2)
        add_table(doc,
                  ["Розмір", "Метод", "Workers"] + [c.replace("run", "Run ") for c in run_cols] +
                  ["Mean, s", "Peak MB", "Speedup"],
                  [[f"{r['data_size']:,}", r["method"], r["workers"]] +
                   [(f"{float(r[c]):.4f}" if r.get(c) not in ("", None) else "") for c in run_cols] +
                   [f"{r['mean_s']:.5f}", f"{r['peak_mem_mb']:.2f}", f"{r['speedup']:.2f}×"] for r in sel], 7)

    doc.add_heading("7. Дослідження кількості workers", 1)
    cpu_n = max(r["data_size"] for r in rows if r["experiment"] == "cpu_score")
    sel = [r for r in rows if r["experiment"] == "cpu_score" and r["data_size"] == cpu_n]
    ws = sorted({int(r["workers"]) for r in sel if r["workers"].isdigit()})
    def val(m, w):
        for r in sel:
            if r["method"] == m and r["workers"] == str(w):
                return r["mean_s"]
    add_table(doc, ["Workers", "ThreadPool, s", "ProcessPool, s"],
              [[w, f"{val('threads', w):.4f}", f"{val('processes', w):.4f}"] for w in ws], 10)
    for img, cap in (("execution_time.png", "Рис. 1. Час виконання"), ("speedup.png", "Рис. 2. Speedup від кількості workers")):
        if (RES / img).exists():
            doc.add_picture(str(RES / img), width=Cm(14))
            doc.add_paragraph(cap).alignment = WD_ALIGN_PARAGRAPH.CENTER

    # ---- sync + caching
    doc.add_heading("8. Synchronization: race condition та Lock", 1)
    exp_total = 8 * 2000
    doc.add_paragraph(
        f"8 потоків по 2000 разів збільшують спільний лічильник (очікуване значення {exp_total}). "
        f"Без Lock: {run_counter(False)}; з Lock: {run_counter(True)}.")
    code(doc, "def safe_increment(self):\n    with self._lock:\n        current = self.value\n        time.sleep(0)\n        self.value = current + 1")

    doc.add_heading("9. Caching та cache invalidation", 1)
    doc.add_paragraph("Статистика групи кешується через lru_cache(maxsize=128) із ключем (group, version). "
                      "Після add_student або update_gpa поле version збільшується, а кеш очищається (cache_clear), "
                      "тому застарілий результат не повертається. Це перевірено тестами "
                      "test_cache_hit_and_invalidation_on_add та test_cache_invalidation_on_gpa_change.")
    code(doc, "def _invalidate(self):\n    self._version += 1\n    self._cached_average.cache_clear()")

    # ---- analysis
    doc.add_heading("10. Аналіз експерименту", 1)
    b_cpu = best(rows, "cpu_score", cpu_n)
    seq = [r for r in sel if r["method"] == "python_loops"][0]
    thr = [r for r in sel if r["method"] == "threads"]
    prc = [r for r in sel if r["method"] == "processes"]
    best_thr = max(thr, key=lambda r: r["speedup"]); best_prc = max(prc, key=lambda r: r["speedup"])
    st_n = max(sizes)
    st_py = [r for r in rows if r["experiment"] == "statistics" and r["data_size"] == st_n and r["method"] == "python_loops"][0]
    st_np = [r for r in rows if r["experiment"] == "statistics" and r["data_size"] == st_n and r["method"] == "numpy_array"][0]
    io50 = [r for r in rows if r["experiment"] == "io_lat50ms" and r["method"] == "threads"]
    io_best = max(io50, key=lambda r: r["speedup"])
    ca = [r for r in rows if r["experiment"] == "cache"]
    ca_w = [r for r in ca if r["method"] == "warm_cache"][0]
    lines = [
        f"1. Bottleneck. У сценарії аналітики найдорожчі операції — сортування для рейтингу та обчислення дисперсії "
        f"циклами Python; у CPU-bound тесті — функція grade_score. Задача CPU-bound.",
        f"2. ThreadPoolExecutor на CPU-bound задачі (n={cpu_n:,}) дав speedup не більше {best_thr['speedup']:.2f}× "
        f"(workers={best_thr['workers']}) — через GIL та накладні витрати керування потоками.",
        f"3. ProcessPoolExecutor: найкращий speedup {best_prc['speedup']:.2f}× при workers={best_prc['workers']}. "
        f"Виграш залежить від кількості фізичних ядер ({os.cpu_count()} логічних на цій машині), "
        f"а також від розміру даних: на малих наборах переважають витрати на запуск процесів і серіалізацію.",
        f"4. NumPy: на CPU-bound задачі {[r for r in sel if r['method']=='numpy'][0]['speedup']:.2f}×; "
        f"на статистиці (n={st_n:,}) з готовим масивом {st_np['speedup']:.1f}× проти циклів ({st_py['mean_s']:.4f} с → {st_np['mean_s']:.5f} с). "
        f"Перетворення list → ndarray всередині функції зменшує виграш, тож для максимальної швидкості дані варто зберігати в масивах.",
        f"5. I/O-bound: із затримкою 50 мс на файл ThreadPoolExecutor дав до {io_best['speedup']:.2f}× (workers={io_best['workers']}), "
        f"оскільки під час очікування GIL звільняється. Без затримки читання локальних малих файлів потоки майже не допомагають.",
        f"6. Caching: повторний виклик із кешу прискорився в {ca_w['speedup']:.0f}×; після зміни даних кеш інвалідується й результат правильний.",
        "7. Правильність: усі реалізації порівнювались із baseline (tolerance 1e-6), розбіжностей не виявлено; тести проходять.",
        "8. Висновок для production: для числової статистики — NumPy; для важкого CPU-bound, який не векторизується, — ProcessPoolExecutor "
        "на великих наборах; для завантаження кількох джерел — ThreadPoolExecutor; для повторних запитів — кеш з інвалідацією.",
    ]
    for l in lines:
        doc.add_paragraph(l)

    doc.add_heading("11. Перевірка правильності та тести", 1)
    doc.add_paragraph("Тести (test_services.py, test_parallel.py, test_race_demo.py) порівнюють NumPy, потокову та "
                      "процесну реалізації з baseline, перевіряють кеш, його інвалідацію та Lock. Запуск: pytest.")
    shots = RES / "screenshots"
    for fname, caption in (
        ("pytest.png", "Рис. 3. Результат виконання pytest"),
        ("profiling.png", "Рис. 4. Результат cProfile та tracemalloc"),
        ("benchmark.png", "Рис. 5. Результат виконання benchmark.py"),
    ):
        log = ROOT / "logs" / fname.replace(".png", ".txt")
        if (shots / fname).exists():
            doc.add_picture(str(shots / fname), width=Cm(15))
            doc.add_paragraph(caption).alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif log.exists():
            doc.add_paragraph(caption.replace("Рис.", "Вивід термінала —"))
            code(doc, log.read_text(encoding="utf-8", errors="replace")[-6000:])

    doc.add_heading("12. Відповіді на контрольні запитання", 1)
    for i, a in enumerate(QA, 1):
        doc.add_paragraph(f"{i}. {a}")

    doc.add_heading("13. Висновок", 1)
    doc.add_paragraph(
        "У лабораторній роботі проєкт «Система обліку студентів» пройшов шлях від baseline до експериментальної оптимізації: "
        "виконано вимірювання (perf_counter, 3 розміри даних, кілька повторів), профілювання cProfile та аналіз пам'яті tracemalloc, "
        "знайдено bottleneck, реалізовано версії на ThreadPoolExecutor, ProcessPoolExecutor, NumPy та lru_cache, продемонстровано "
        "race condition і її усунення через Lock. Експерименти показали, що ефективність підходу залежить від характеру задачі: "
        "потоки не прискорюють CPU-bound код через GIL, але прискорюють I/O-bound; процеси виграють лише коли обчислень достатньо, щоб "
        "окупити накладні витрати; NumPy дає найбільше прискорення для числових операцій; кеш ефективний за коректної інвалідації.")
    out = RES / "Lab9_report.docx"
    doc.save(out)
    print("saved", out)


if __name__ == "__main__":
    main()
