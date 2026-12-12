# src/semantic/symtab.py

from hlir import *


class Symtab:
	def __init__(self, parent=None):
		self.parent = parent
		self.types = {}
		self.values = {}
		# what the module exports: its own public definitions plus what
		# came in through `public include`; a plain `include` lands only
		# in types/values, so importers of the module do not see it
		self.public_types = {}
		self.public_values = {}

	def type_add(self, id, t, is_public=False):
		self.types[id] = t
		if is_public:
			self.public_types[id] = t

	def value_add(self, id, v, is_public=False):
		self.values[id] = v
		if is_public:
			self.public_values[id] = v

	# Вообще этот метод всегда возвращает поверхностную копию типа
	# но в некоторых ситуациях (при определении типа) нам нужен именно оригинал
	# поэтому есть параметр as_copy
	# Но в случае когда тип incompleted мы всегда возвращаем сам тип (!)
	# Это нужно для ситуации когда определяем структуру включающую ссылку на себя
	def type_get(self, id, shallow=False):
		if id in self.types:
			return self.types[id]
		elif not shallow and self.parent != None:
			return self.parent.type_get(id)
		return None

	def value_get(self, id, shallow=False):
		if id in self.values:
			return self.values[id]
		elif not shallow and self.parent != None:
			return self.parent.value_get(id)
		return None

	def parent_get(self):
		return self.parent

	# печатает только указанную таблицу символов
	def show_table(table):
		for symbol in table.types:
			print(" # " + symbol)

		for symbol in table.values:
			print(" * " + symbol)

	# печатает весь стек таблиц символов
	def show_tables(self):
		print()
		self.show_table()
		if self.parent != None:
			self.parent.show_tables()

