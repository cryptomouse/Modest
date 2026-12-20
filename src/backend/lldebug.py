# lldebug - отладочная информация (-g) для бэкенда llvm.py: строки
# исходника Modest, по которым отладчик ставит брейкпоинты и шагает, и
# переменные с их типами, которые он показывает.
#
# Узлы метаданных кладет в LModule (md), номера раздает он же. Функции -
# !DISubprogram (LFunction.dbg_subprogram), инструкции - !DILocation
# оператора, из которого вышли (LFunction.dbg_loc, его копирует
# LFunction.add):
#   define i32 @main() !dbg !5 {
#   	%1 = call i32 @f(), !dbg !9      ; !9 = !DILocation(line: 7, ...)
#
# Переменная - !DILocalVariable, привязанный к ее слоту:
#   call void @llvm.dbg.declare(metadata ptr %x, metadata !12, metadata !DIExpression())
#
# Состояния llvm.py здесь нет: на входе LFunction, ti и типы HLIR.

import os

from hlir import TYPE_RECORD_LAYOUT_UNION
from backend.llshape import LRaw, LInstrDbgDeclare, LInstrDbgValue
import layout
import printer
from utils.bits import align_bits_up


_module = None  # LModule, в который идут узлы; None - отладка выключена
_cu = None      # номер !DICompileUnit
_globals = None # номер списка глобальных переменных единицы компиляции
_global_vars = []  # его элементы: номера !DIGlobalVariableExpression
_files = {}     # абсолютный путь исходника -> номер !DIFile
_types = {}     # ключ типа (_type_key) -> номер узла типа, None - нет описания
_keep = []      # типы, чьи id() служат ключами: живут, пока жив модуль

# глубже - указатель на `void`: цепочка указателей на записи, которые
# HLIR повторяет копиями, а не одним объектом, иначе не кончится
_MAX_TYPE_DEPTH = 16


# Узлы на весь модуль: исходник, единица компиляции и вывески на них
#   !llvm.dbg.cu = !{!1}
#   !1 = distinct !DICompileUnit(file: !0, ...)
def init(module_ir, source, enabled):
	global _module, _cu, _globals
	_files.clear()
	_types.clear()
	_keep.clear()
	_global_vars.clear()
	_module = None
	_cu = None
	_globals = None
	if not enabled:
		return
	_module = module_ir
	_module.add(LRaw('\ndeclare void @llvm.dbg.declare(metadata, metadata, metadata)'))
	_module.add(LRaw('\ndeclare void @llvm.dbg.value(metadata, metadata, metadata)\n'))
	f = _file(source)
	# глобальные переменные LLVM находит только по этому списку, а он
	# известен лишь к концу модуля: номер сейчас, текст - в global_var
	_globals = _module.md_reserve()
	_module.md_set(_globals, '!{}')
	_cu = _module.md(
		'!DICompileUnit(language: DW_LANG_C11, file: !%d, producer: "modest", '
		'isOptimized: false, runtimeVersion: 0, emissionKind: FullDebug, '
		'globals: !%d)' % (f, _globals),
		distinct=True)
	_module.md_named('llvm.dbg.cu', [_cu])
	_module.md_named('llvm.module.flags', [
		_module.md('!{i32 7, !"Dwarf Version", i32 4}'),
		_module.md('!{i32 2, !"Debug Info Version", i32 3}'),
	])


# есть ли у функции ir отладочная информация (тогда llvm.py заводит
# параметрам и let-значениям слоты, к которым ее можно привязать)
def enabled(ir):
	return ir.dbg_subprogram != None


# !DISubprogram функции ir (name - имя в исходнике, ti - ее определение,
# ftype - TypeFunc); пролог получает строку заголовка
def subprogram(ir, name, ti, ftype):
	p = _pos(ti)
	if _module == None or p == None:
		return
	source, line, col = p
	f = _file(source)
	sp_flags = 'DISPFlagDefinition'
	if ir.linkage in ('internal', 'private'):
		sp_flags = 'DISPFlagLocalToUnit | ' + sp_flags
	ir.dbg_subprogram = _module.md(
		'!DISubprogram(name: %s, linkageName: %s, scope: !%d, file: !%d, '
		'line: %d, type: !%d, scopeLine: %d, flags: DIFlagPrototyped, '
		'spFlags: %s, unit: !%d)' % (
			_md_str(name), _md_str(ir.signature.name), f, f,
			line, _subroutine_type(ftype), line, sp_flags, _cu),
		distinct=True)
	ir.dbg_scope = ir.dbg_subprogram
	# с указателем кадра, как у clang -g: без него lldb на `ret` не
	# находит вызывающую функцию и `next` с `}` встает на нее же еще раз.
	# Атрибуты функции идут до section/align - их llvm.py добавит позже
	ir.ll_attrs.append('"frame-pointer"="non-leaf"')
	set_loc(ir, ti)


# Локация для следующих инструкций ir; без позиции в исходнике остается
# прежняя. Возвращает прежнюю, чтобы вернуть ее после оператора: переход
# в начало цикла - на строке while, а не его последнего оператора
#   loc = lldebug.set_loc(ir, x.ti) ... lldebug.restore_loc(ir, loc)
def set_loc(ir, ti):
	prev = ir.dbg_loc
	p = _pos(ti)
	if ir.dbg_subprogram != None and p != None:
		ir.dbg_loc = _module.md('!DILocation(line: %d, column: %d, scope: !%d)' % (
			p[1], p[2], ir.dbg_scope))
	return prev


def restore_loc(ir, prev):
	ir.dbg_loc = prev


# Блок `{ ... }` - своя область видимости: переменная внутренняя видна
# отладчику только в нем, и одноименные из соседних блоков не путаются
#   scope = lldebug.push_scope(ir, s.ti) ... lldebug.pop_scope(ir, scope)
def push_scope(ir, ti):
	prev = ir.dbg_scope
	p = _pos(ti)
	if ir.dbg_subprogram != None and p != None:
		ir.dbg_scope = _module.md(
			'!DILexicalBlock(scope: !%d, file: !%d, line: %d, column: %d)' % (
				prev, _file(p[0]), p[1], p[2]),
			distinct=True)
	return prev


def pop_scope(ir, prev):
	ir.dbg_scope = prev


# Глобальная переменная или хранимая константа g (LGlobal) - name типа t,
# ti - ее определение:
#   @counter = global i32 0, !dbg !7
#   !7 = !DIGlobalVariableExpression(var: !6, expr: !DIExpression())
def global_var(g, name, t, ti):
	if _module != None:
		_global_var(g, name, _type(t), ti)


# Строковая константа g - массив из count символов типа char_t (с
# завершающим нулем): отладчик печатает ее текстом
#   const greeting = "hi"  ->  (Char8[3]) greeting = "hi"
def global_string(g, name, char_t, count, ti):
	if _module != None:
		_global_var(g, name, _array_node(_type(char_t), count, count * _bits(char_t)), ti)


# Переменная name типа t (ti - ее определение) лежит по адресу ptr (LOp);
# arg - номер параметра с 1, 0 - локальная. Тип без описания - не видна
def declare(ir, name, t, ptr, ti, arg=0):
	if ir.dbg_subprogram == None:
		return
	var = _local_var(ir, name, _type(t), ti, arg)
	if var != None:
		ir.add(LInstrDbgDeclare(ptr, var))


# `let` с generic-литералом (t - Integer, Rational, ...): слота у него нет,
# отладчику - само значение op (LOp: i64 или double, см. literal_bits)
#   let k = 5   ->   call void @llvm.dbg.value(metadata i64 5, metadata !12, ...)
def value(ir, name, t, op, ti):
	if ir.dbg_subprogram == None:
		return
	var = _local_var(ir, name, _literal_type(t), ti)
	if var != None:
		ir.add(LInstrDbgValue(op, var))


# Ширина generic-литерала для value: в памяти его нет, так что не по
# значению, как у Integer (_bits), а с запасом - 64 бита; 'double' -
# дробный. None - такой литерал не описать (строка, массив, > 64 бит)
def literal_bits(t, asset):
	if t.is_rational() or t.is_float():
		return 'double'
	if t.is_integer() and -2**63 <= asset < 2**63:
		return 64
	if t.is_generic_word() and 0 <= asset < 2**64:
		return 64
	return None



#
# Helpers
#

# !DILocalVariable name типа ty (номер узла) в текущем блоке ir;
# None - нет типа или позиции
def _local_var(ir, name, ty, ti, arg=0):
	p = _pos(ti)
	if ty == None or p == None:
		return None
	s_arg = ''
	if arg != 0:
		s_arg = ', arg: %d' % arg
	return _module.md(
		'!DILocalVariable(name: %s%s, scope: !%d, file: !%d, line: %d, type: !%d)' % (
			_md_str(name), s_arg, ir.dbg_scope, _file(p[0]), p[1], ty))


# тип значения generic-литерала, как его передает value: 64 бита
#   let k = 5      ->  (Integer) k = 5
#   let r = 1.5    ->  (Rational) r = 1.5
def _literal_type(t):
	if t.is_float() and not t.is_rational():
		return _type(t)
	encoding = 'DW_ATE_signed'
	if t.is_rational():
		encoding = 'DW_ATE_float'
	elif t.is_generic_word():
		encoding = 'DW_ATE_unsigned'
	name = _md_str(_type_name(t))
	base = _module.md('!DIBasicType(name: %s, size: 64, encoding: %s)' % (name, encoding))
	return _module.md('!DIDerivedType(tag: DW_TAG_typedef, name: %s, baseType: !%d)' % (name, base))


# g - описание типа ty (номер узла) для отладчика; см. global_var
def _global_var(g, name, ty, ti):
	p = _pos(ti)
	if ty == None or p == None:
		return
	f = _file(p[0])
	is_local = 'false'
	if g.linkage in ('internal', 'private'):
		is_local = 'true'
	# без linkageName: с ним lldb показывает имя символа (m_total), а не
	# переменной (total); адрес он и так берет из DWARF
	var = _module.md(
		'!DIGlobalVariable(name: %s, scope: !%d, file: !%d, '
		'line: %d, type: !%d, isLocal: %s, isDefinition: true)' % (
			_md_str(name), _cu, f, p[1], ty, is_local),
		distinct=True)
	g.dbg_var = _module.md('!DIGlobalVariableExpression(var: !%d, expr: !DIExpression())' % var)
	_global_vars.append(g.dbg_var)
	_module.md_set(_globals, '!{%s}' % ', '.join('!%d' % n for n in _global_vars))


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


# ссылка на узел типа; None (Unit, неописуемый тип) - `null`, то есть void
def _ref(n):
	if n == None:
		return 'null'
	return '!%d' % n


# !{результат, параметры...}: `null` на месте результата - Unit
def _subroutine_type(ftype, depth=0):
	types = [_type(ftype.to, depth + 1)]
	for param in ftype.params:
		if not param.type.is_va_list():
			types.append(_type(param.type, depth + 1))
	return _module.md('!DISubroutineType(types: !{%s})' % ', '.join(_ref(n) for n in types))


# Именованная запись - по ее Id, общему у определения и всех упоминаний
# типа; остальное - по объекту. Так `type Node = {next: *Node}` описывается
# один раз, и указатель внутри ссылается на ту же запись
def _type_key(t):
	if t.is_record() and getattr(t, 'id', None) != None:
		return ('record', id(t.id))
	_keep.append(t)
	return id(t)


# номер узла типа t; None - описания нет (Unit, VLA, va_list, ...)
def _type(t, depth=0):
	if depth > _MAX_TYPE_DEPTH:
		return None
	key = _type_key(t)
	if key in _types:
		return _types[key]
	if t.is_record() and not t.is_unit():
		return _record_type(t, key, depth)
	n = _type_node(t, depth)
	_types[key] = n
	return n


def _type_node(t, depth):
	if t.is_pointer():
		to = None
		if t.to.is_func():
			to = _subroutine_type(t.to, depth)
		elif t.to.is_unsized_array():
			# *[]T - как T* в C: строку (*Str8) lldb печатает текстом, а
			# по указателю индексирует (p xs[2])
			to = _type(t.to.of, depth + 1)
		elif not t.is_free_pointer():
			to = _type(t.to, depth + 1)
		return _module.md('!DIDerivedType(tag: DW_TAG_pointer_type, baseType: %s, size: %d)' % (
			_ref(to), t.width))
	if t.is_array():
		return _array_type(t, depth)
	encoding = _encoding(t)
	if encoding == None:
		return None
	# lldb называет базовый тип по-сишному (int, double), а typedef - как
	# написано: (Int32) i = 0, а не (int) i = 0
	name = _md_str(_type_name(t))
	base = _module.md('!DIBasicType(name: %s, size: %d, encoding: %s)' % (
		name, _bits(t), encoding))
	return _module.md('!DIDerivedType(tag: DW_TAG_typedef, name: %s, baseType: !%d)' % (
		name, base))


def _encoding(t):
	if t.is_bool():
		return 'DW_ATE_boolean'
	if t.is_char():
		if t.width <= 8:
			return 'DW_ATE_unsigned_char'
		return 'DW_ATE_UTF'
	if t.is_float():
		return 'DW_ATE_float'
	if t.is_int() or t.is_fixed() or t.is_integer():
		return 'DW_ATE_signed'
	if t.is_nat() or t.is_word() or t.is_variant():
		return 'DW_ATE_unsigned'
	return None


# [N]T: count - число элементов, -1 - неизвестно ([]T за указателем, VLA)
def _array_type(t, depth):
	if not t.is_vla() and t.volume.is_immediate():
		count = t.volume.asset
		return _array_node(_type(t.of, depth + 1), count, count * _bits(t.of))
	return _array_node(_type(t.of, depth + 1), -1, None)


# массив из count элементов типа of (номер узла) размером bits
def _array_node(of, count, bits):
	if of == None:
		return None
	size = ''
	if bits != None:
		size = ', size: %d' % bits
	subrange = _module.md('!DISubrange(count: %d)' % count)
	return _module.md('!DICompositeType(tag: DW_TAG_array_type, baseType: !%d%s, elements: !{!%d})' % (
		of, size, subrange))


# Номер записи раздается до полей: поле-указатель может вести на нее же
def _record_type(t, key, depth):
	n = _module.md_reserve()
	_types[key] = n
	tag = 'DW_TAG_structure_type'
	if t.layout == TYPE_RECORD_LAYOUT_UNION:
		tag = 'DW_TAG_union_type'
	members = []
	for field in t.fields:
		members.append(_module.md(
			'!DIDerivedType(tag: DW_TAG_member, name: %s, scope: !%d, baseType: %s, size: %d, offset: %d)' % (
				_md_str(field.id.str), n, _ref(_type(field.type, depth + 1)),
				layout.size_of(field.type) * 8, layout.offset_of(t, field) * 8)))
	name = ''
	if getattr(t, 'id', None) != None:
		name = 'name: %s, ' % _md_str(t.id.str)
	_module.md_set(n,
		'!DICompositeType(tag: %s, %ssize: %d, elements: !{%s})' % (
			tag, name, layout.size_of(t) * 8, ', '.join('!%d' % m for m in members)),
		distinct=True)
	return n


# размер в битах, как его хранит бэкенд: generic-целое (элемент
# `const table = [1, 2, 3]`) - по ширине, выровненной до степени двойки
#   [3]Integer  ->  [3 x i8]
def _bits(t):
	if t.is_integer() or t.is_generic_word():
		return align_bits_up(t.width)
	return layout.size_of(t) * 8


def _type_name(t):
	if t.is_integer():
		return 'Integer'
	if t.is_rational():
		return 'Rational'
	if t.is_generic_word():
		return 'GenericWord'
	if getattr(t, 'id', None) != None and t.id.str != None:
		return t.id.str
	return printer.str_type(t)

