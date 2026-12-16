# lldebug - отладочная информация (-g) для бэкенда llvm.py: строки
# исходника Modest, по которым отладчик ставит брейкпоинты и шагает.
#
# Узлы метаданных кладет в LModule (md), номера раздает он же. Функции -
# !DISubprogram (LFunction.dbg), инструкции - !DILocation оператора, из
# которого вышли (LFunction.loc, его копирует LFunction.add):
#   define i32 @main() !dbg !5 {
#   	%1 = call i32 @f(), !dbg !9      ; !9 = !DILocation(line: 7, ...)
#
# Ни HLIR, ни состояния llvm.py здесь нет: на входе LFunction и ti.

import os


_module = None  # LModule, в который идут узлы; None - отладка выключена
_cu = None      # номер !DICompileUnit
_files = {}     # абсолютный путь исходника -> номер !DIFile


# Узлы на весь модуль: исходник, единица компиляции и вывески на них
#   !llvm.dbg.cu = !{!1}
#   !1 = distinct !DICompileUnit(file: !0, ...)
def init(module_ir, source, enabled):
	global _module, _cu
	_files.clear()
	_module = None
	_cu = None
	if not enabled:
		return
	_module = module_ir
	f = _file(source)
	_cu = _module.md(
		'!DICompileUnit(language: DW_LANG_C11, file: !%d, producer: "modest", '
		'isOptimized: false, runtimeVersion: 0, emissionKind: FullDebug)' % f,
		distinct=True)
	_module.md_named('llvm.dbg.cu', [_cu])
	_module.md_named('llvm.module.flags', [
		_module.md('!{i32 7, !"Dwarf Version", i32 4}'),
		_module.md('!{i32 2, !"Debug Info Version", i32 3}'),
	])


# !DISubprogram функции ir (name - имя в исходнике, ti - ее определение);
# пролог получает строку заголовка
def subprogram(ir, name, ti):
	p = _pos(ti)
	if _module == None or p == None:
		return
	source, line, col = p
	f = _file(source)
	types = _module.md('!{null}')
	stype = _module.md('!DISubroutineType(types: !%d)' % types)
	sp_flags = 'DISPFlagDefinition'
	if ir.linkage in ('internal', 'private'):
		sp_flags = 'DISPFlagLocalToUnit | ' + sp_flags
	ir.dbg = _module.md(
		'!DISubprogram(name: %s, linkageName: %s, scope: !%d, file: !%d, '
		'line: %d, type: !%d, scopeLine: %d, flags: DIFlagPrototyped, '
		'spFlags: %s, unit: !%d)' % (
			_md_str(name), _md_str(ir.signature.name), f, f,
			line, stype, line, sp_flags, _cu),
		distinct=True)
	set_loc(ir, ti)


# Локация для следующих инструкций ir; без позиции в исходнике остается
# прежняя. Возвращает прежнюю, чтобы вернуть ее после оператора: переход
# в начало цикла - на строке while, а не его последнего оператора
#   loc = lldebug.set_loc(ir, x.ti) ... lldebug.restore_loc(ir, loc)
def set_loc(ir, ti):
	prev = ir.loc
	p = _pos(ti)
	if ir.dbg != None and p != None:
		ir.loc = _module.md('!DILocation(line: %d, column: %d, scope: !%d)' % (
			p[1], p[2], ir.dbg))
	return prev


def restore_loc(ir, prev):
	ir.loc = prev



#
# Helpers
#

def _file(path):
	path = os.path.abspath(path)
	n = _files.get(path)
	if n == None:
		n = _module.md('!DIFile(filename: %s, directory: %s)' % (
			_md_str(os.path.basename(path)), _md_str(os.path.dirname(path))))
		_files[path] = n
	return n


# (файл, строка, колонка) начала ti; None - нет позиции в исходнике
def _pos(ti):
	if ti == None:
		return None
	t = ti.getLeftTokenInfo()
	if t == None or t.line == 0 or t.source.startswith('<'):
		return None
	return (t.source, t.line, t.fpos - t.lpos + 1)


# строка метаданных: '\' и '"' - escape-кодом, как в LLVM
def _md_str(s):
	return '"%s"' % s.replace('\\', '\\5C').replace('"', '\\22')

