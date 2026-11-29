#!/usr/bin/env python3
"""Regenerates docs/raw_errors.md — every error()/fatal()/warning()/note()/
info() call in src/ (src/error.py excluded).

    misc/raw_errors.py           rewrite docs/raw_errors.md in place
    misc/raw_errors.py --stdout  print it instead
    misc/raw_errors.py --json    the calls as JSON (file, line, level, func, msg)

The appendix from `## Приложение` to the end of the page is written by
hand (debug print()s are not found automatically): it is kept as it is.
docs/error_classes.md is hand-made too; regenerate this page first and
re-link that one against it.
"""
import ast, os, sys, json, re
from collections import Counter, OrderedDict

LEVELS = ['fatal', 'error', 'warning', 'note', 'info']
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = os.path.join(root, 'src')


def collect():
	out = []
	for dp, dn, fn in os.walk(src):
		dn[:] = sorted(d for d in dn if d not in ['__pycache__'])
		for f in sorted(fn):
			if not f.endswith('.py'):
				continue
			path = os.path.join(dp, f)
			rel = os.path.relpath(path, root)
			if rel == 'src/error.py':
				continue
			text = open(path).read()
			tree = ast.parse(text)

			def walk(node, func):
				for ch in ast.iter_child_nodes(node):
					if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
						walk(ch, ch.name)
						continue
					lvl = None
					if isinstance(ch, ast.Call) and ch.args:
						if isinstance(ch.func, ast.Name) and ch.func.id in LEVELS:
							lvl = ch.func.id
						elif isinstance(ch.func, ast.Attribute) and ch.func.attr in LEVELS and isinstance(ch.func.value, ast.Name) and ch.func.value.id == 'error':
							lvl = ch.func.attr
					if lvl != None:
						seg = ast.get_source_segment(text, ch.args[0])
						seg = re.sub(r'\s*\n\s*', ' ', seg)
						out.append({'file': rel, 'line': ch.lineno, 'level': lvl, 'func': func, 'msg': seg})
					walk(ch, func)
			walk(tree, None)
	return out


def code(s):
	s = s.replace('|', '\\|')
	if '`' in s:
		return '`` %s ``' % s
	return '`%s`' % s


def link(c):
	short = c['file'][len('src/'):]
	return '[%s:%d](../%s#L%d)' % (short, c['line'], c['file'], c['line'])


calls = collect()
calls.sort(key=lambda c: (c['file'], c['line']))
if '--json' in sys.argv:
	json.dump(calls, sys.stdout, ensure_ascii=False, indent=1)
	sys.exit(0)

lv = Counter(c['level'] for c in calls)
files = Counter(c['file'] for c in calls)
file_order = sorted(files, key=lambda f: (-files[f], f))

o = []
o.append('<!-- {% raw %} -->')
o.append('# Raw errors — обзор сообщений компилятора')
o.append('')
o.append('Автоматически собранный список всех вызовов `error()`, `fatal()`, `warning()`, `note()`, `info()` из `src/` (кроме самого `src/error.py`). Сообщение приведено как Python-выражение из исходника (f-строки / `%`-форматирование как есть). Закомментированные вызовы не включены. Обновляется скриптом `misc/raw_errors.py`.')
o.append('')
o.append('## Сводка')
o.append('')
o.append('| Уровень | Кол-во |')
o.append('|---|---|')
for l in LEVELS:
	o.append('| %s | %d |' % (l, lv[l]))
o.append('| **всего** | **%d** |' % len(calls))
o.append('')
o.append('| Файл | Кол-во |')
o.append('|---|---|')
for f in file_order:
	o.append('| [%s](../%s) | %d |' % (f, f, files[f]))
o.append('')
o.append('## По файлам')
for f in file_order:
	o.append('')
	o.append('### %s' % f)
	o.append('')
	o.append('| Где | Уровень | Функция | Сообщение |')
	o.append('|---|---|---|---|')
	for c in calls:
		if c['file'] == f:
			fn = '`%s`' % c['func'] if c['func'] else '—'
			o.append('| %s | %s | %s | %s |' % (link(c), c['level'], fn, code(c['msg'])))
o.append('')
o.append('## Повторяющиеся сообщения')
o.append('')
o.append('Одинаковый текст в нескольких местах — кандидаты на объединение/уточнение.')
o.append('')
o.append('| Сообщение | Раз | Где |')
o.append('|---|---|---|')
groups = OrderedDict()
for f in file_order:
	for c in calls:
		if c['file'] == f:
			groups.setdefault(c['msg'], []).append(c)
dups = [(m, cs) for m, cs in groups.items() if len(cs) > 1]
dups.sort(key=lambda mc: -len(mc[1]))
for m, cs in dups:
	o.append('| %s | %d | %s |' % (code(m), len(cs), ', '.join(link(c) for c in cs)))
o.append('')

page = os.path.join(root, 'docs', 'raw_errors.md')
appendix = '<!-- {% endraw %} -->\n'
if os.path.exists(page):
	old = open(page).read()
	at = old.find('## Приложение')
	if at >= 0:
		appendix = old[at:]
text = '\n'.join(o) + '\n' + appendix

if '--stdout' in sys.argv:
	sys.stdout.write(text)
else:
	open(page, 'w').write(text)
