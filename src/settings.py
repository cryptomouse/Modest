# src/settings.py

# Конфигурация компилятора: заполняется в main из cfg/*.toml, --config,
# -m и -f. Сами словарь и список наружу не отдаются — только через функции.

_settings = {}
_features = []


# значения для путей, которых может не оказаться в конфиге
DEFAULTS = {
	'encoding': 'utf-8',          # кодировка исходников
	'backend.encoding': 'utf-8',  # кодировка того, что пишет бекенд
	# бекенд modest: '{' тела и 'else' — на той же строке или на следующей
	'backend.modest.brace_style': 'same-line',
	'backend.modest.else_style': 'same-line',
}


# отличает «default не передан» от явного None:
#   get_setting('lib')        -> fatal, если lib нигде не задан
#   get_setting('lib', None)  -> None
_NO_DEFAULT = object()


# настройки для бекенда <name>: корневые ключи, общие ключи [backend]
# и собственная секция [backend.<name>], слитые в один плоский словарь —
# бекенд читает их все одинаково, как раньше
def backend_settings(name):
	cfg = {}
	for k, v in _settings.items():
		if k != 'backend':
			cfg[k] = v
	for k, v in get_setting('backend', {}).items():
		if not isinstance(v, dict):
			cfg[k] = v
	cfg.update(get_setting('backend.%s' % name, {}))
	return cfg


# накладывает config поверх существующих настроек, не затирая
# вложенные таблицы целиком (переопределяются только те ключи, что заданы)
def merge_settings(config):
	_merge(_settings, config)


def _merge(dst, src):
	for k, v in src.items():
		if isinstance(v, dict) and isinstance(dst.get(k), dict):
			_merge(dst[k], v)
		else:
			dst[k] = v


# читает настройку по точечному пути: backend.c11.int_width
# если путь обрывается (в конфиге нет секции или ключа) — отдаёт default,
# без него — значение из DEFAULTS, а если нет и там — fatal: опечатка
# в имени не должна молча превращаться в None
def get_setting(path, default=_NO_DEFAULT):
	x = _settings
	for k in path.split('.'):
		if not isinstance(x, dict) or k not in x:
			if default is not _NO_DEFAULT:
				return default
			if path in DEFAULTS:
				return DEFAULTS[path]
			# error сам импортирует settings — только ленивый импорт
			from error import fatal
			fatal("config: setting \"%s\" is not set\n" % path)
		x = x[k]
	return x


# устанавливает настройку по точечному пути: backend.c11.int_width=16
def set_setting(path, value):
	keys = path.split('.')
	d = _settings
	for k in keys[:-1]:
		if not isinstance(d.get(k), dict):
			d[k] = {}
		d = d[k]
	d[keys[-1]] = value


# включена ли фича (-f<name>, например -fparanoid)
def has_feature(name):
	return name in _features


def add_feature(name):
	if name not in _features:
		_features.append(name)

