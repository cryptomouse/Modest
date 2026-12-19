# src/main.py

import os
import sys
import argparse
import importlib
import tomllib

import error
import semantic
from settings import merge_settings, get_setting, set_setting, backend_settings, add_feature

from version import *


def main():
	cwd = os.getcwd()

	path_lib = os.getenv('MODEST_LIB')
	if path_lib != None:
		set_setting('lib', path_lib)

	# Загружаем default config
	cfg_path = os.path.expandvars("${MODEST_DIR}/cfg/%s.toml" % 'default')
	apply_config(cfg_path)

	parser = argparse.ArgumentParser(
		prog = 'ProgramName',
		#description = 'What the program does',
		#epilog = 'Text at the bottom of help'
	)

	#parser.add_argument('filename', action='append', default=['main'])
	parser.add_argument('-i', '--include')
	parser.add_argument('-o', '--output')
	parser.add_argument('-L', '--lib')
	parser.add_argument('-f', '--feature', action='append', help='[paranoid, nofp]')
	parser.add_argument('-m', action='append', help='-m<var>=<value>')
	parser.add_argument('-d', action='append', help='-d<constant_name>="<value_expression>"')
	parser.add_argument('--config', help='--config=<./main.cfg>')
	parser.add_argument('-g', action='store_true', help='debug info (llvm backend)')
	parser.add_argument('--metrics', action='store_true', help='print a report about each source')
	parser.add_argument('--metrics-format', choices=['yaml', 'json'], help='--metrics-format=<yaml|json> (default: yaml)')
	#parser.add_argument('-s', '--setup', help='-setup=<value>')
	parser.add_argument('--verbose', action='store_true', help='log what the compiler does')
	#args = parser.parse_args()
	args, files = parser.parse_known_args()

	error.verbose_mode = args.verbose

	if len(files) == 0:
		script_name = sys.argv[0]
		print("modest v%s  (%s)" % (VERSION, script_name), flush=True)
		error.fatal("no input files")

	fdg = args.config
	if fdg != None:
		apply_config(os.path.join(cwd, fdg))

	libb = args.lib
	if libb != None:
		set_setting('lib', libb)

	if get_setting('lib', None) == None:
		error.fatal("required path to library")

	# parse features (ex. -fparanoid)
	if args.feature != None:
		for feature in args.feature:
			add_feature(feature)

	# parse modifiers (like -mbackend=c11, -mbackend.encoding=cp1251)
	# and change default settings
	if args.m != None:
		for mod in args.m:
			k, v = mod.split('=')
			# -mbackend=<name> — привычный алиас к backend.default
			if k == 'backend':
				k = 'backend.default'
			set_setting(k, v)

	if args.g:
		set_setting('debug', True)

	outname = args.output
	if outname == None:
		outname = "out"

	include_dir = args.include
	if args.include == None:
		include_dir = os.path.dirname(outname)
	set_setting('include_dir', include_dir)

	# --metrics-format сам по себе включает отчёт: просить формат для того,
	# что не печатается, никто не станет
	metrics_format = args.metrics_format
	metrics = args.metrics or metrics_format != None
	if metrics_format == None:
		metrics_format = 'yaml'

	# handle source files
	for src_filename in files:
		src_name = os.path.normpath(src_filename)
		do_file(src_name, outname, metrics=metrics, metrics_format=metrics_format)



def do_file(src_name, outname, metrics=False, metrics_format='yaml'):
	if not os.path.isfile(src_name):
		error.fatal("file \"%s\" not found" % src_name)

	semantic.init()
	module = semantic.translate(src_name)

	if error.get_errcnt() > 0 or module == None:
		exit(1)

	# --metrics: отчёт по исходнику, до генерации кода
	if metrics:
		import metrics as metrics_report
		metrics_report.run(module, metrics_format)

	# select & run backend
	name = get_setting('backend.default', None)
	if name == None:
		error.fatal("backend not specified (cfg: backend.default)")

	backend = importlib.import_module("backend." + name)
	backend.init(backend_settings(name))
	backend.run(module, outname)

	if error.get_errcnt() > 0:
		exit(1)



# применяет конфигурационный файл поверх существующей конфигурации
def apply_config(cfg_path):
	with open(cfg_path, "rb") as toml:
		config = tomllib.load(toml)
		merge_settings(config)



if __name__ == '__main__':
	main()

