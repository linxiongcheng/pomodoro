from openpyxl import Workbook
import json, os

root = os.path.dirname(os.path.dirname(__file__))
_tasks_file = os.path.join(root, 'pomodoro_tasks.json')
if os.path.exists(_tasks_file):
    try:
        data = json.load(open(_tasks_file, 'r', encoding='utf-8'))
        tasks = data.get('tasks', [])
    except Exception:
        tasks = []
else:
    tasks = [{'time':'2026-01-24T00:00:00','task':'sample','duration_min':1}]

wb = Workbook()
ws = wb.active
ws.append(['time','task','duration_min'])
for e in tasks:
    ws.append([e.get('time',''), e.get('task',''), e.get('duration_min','')])
out = os.path.join(root, 'test_export.xlsx')
wb.save(out)
print('WROTE:', out)
