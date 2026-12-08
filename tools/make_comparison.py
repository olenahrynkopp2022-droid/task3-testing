"""Будує порівняльну таблицю результатів (для звіту) з performance_report.json.
Використання: python tools/make_comparison.py [performance_report.json]"""
import json
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "performance_report.json"
with open(path, encoding="utf-8") as f:
    rows = json.load(f)["results"]

print("| Пристрій | Браузер | Час завантаж., мс | SPARQL, мс | Горизонт. скрол | Тест |")
print("|---|---|---|---|---|---|")
for r in rows:
    scroll = "ні" if r.get("horizontal_scroll") is False else "ТАК" if r.get("horizontal_scroll") else "—"
    ok = "✅" if r.get("load_ms", 1e9) < 5000 and r.get("horizontal_scroll") is not True else "❌"
    print(f"| {r['device']} ({r['viewport']}) | {r['browser']} | {r.get('load_ms', '—')} "
          f"| {r.get('sparql_ms', '—')} | {scroll} | {ok} |")
