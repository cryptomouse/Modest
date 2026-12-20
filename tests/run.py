#!/usr/bin/env python3
"""Modest test runner — positive tests.

A test is a single .modest file whose leading comment block declares what is
expected of it.  The runner compiles it with each requested backend, links
the result with clang, runs the binary and checks the outcome.

Everything a case produces lands next to its test, in
<leaf>/out/<backend>/<test>/, and stays there: the generated .c/.ll is at
hand after a failure, and a binary that came out byte-identical to last
time's is not replaced - macOS validates every new executable on its first
run, and this way the runner only ever hands it an executable it has seen.

    ./run.py                    run everything
    ./run.py while              run tests whose path contains "while"
    ./run.py -b c11             only the C11 backend
    ./run.py -v                 show the command output of failing tests
    ./run.py --list             list discovered tests and exit

See README.md for the directive reference.
"""

import argparse
import filecmp
import os
import re
import shutil
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field


TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(TESTS_DIR)
MODEST = os.path.join(ROOT_DIR, 'modest')

# Where a case builds: <leaf>/OUT_DIR/<backend>/<test>/.  Skipped by discovery,
# since the `modest` backend leaves .modest files there.
OUT_DIR = 'out'

# Where a library-relative LINK is looked up.  The compiler reads MODEST_LIB
# for the same purpose; run.py falls back to the lib of the tree it lives in,
# so the suite works in a shell that has not exported anything.
LIB_DIR = os.getenv('MODEST_LIB') or os.path.join(ROOT_DIR, 'lib')

# A hung compiler must fail the suite, not stall it — modest used to spin on a
# malformed file, and a stalled run tells you nothing (BUG#8, fixed).
TIMEOUT_COMPILE = 30
TIMEOUT_LINK = 60
TIMEOUT_RUN = 10

CLANG_C_FLAGS = [
	'-std=c11', '-Wall', '-Wextra', '-pedantic',
	'-Wno-unused-variable', '-Wno-unused-parameter',
]

# A C file named by LINK is the other side of a C boundary.  It is optimized
# so that it trusts its caller the way a real library does: at -O0 clang
# spills an `int8_t` argument and reloads it, which hides a caller that
# forgot to extend it.
CLANG_C_HELPER_FLAGS = CLANG_C_FLAGS + ['-O2']

# Backends that emit source we can hand to clang, and the extension they use.
COMPILABLE = {'c11': '.c', 'llvm': '.ll'}
GENERATE_ONLY = {'modest': '.modest'}
ALL_BACKENDS = list(COMPILABLE) + list(GENERATE_ONLY)

DEFAULT_BACKENDS = ['c11', 'llvm']

PASS, FAIL, XFAIL, XPASS, SKIP = 'pass', 'fail', 'xfail', 'xpass', 'skip'



# ---------------------------------------------------------------- test model

@dataclass
class Test:
	path: str                             # absolute path to the .modest file
	name: str                             # path relative to tests/, for display
	mode: str = 'run'                     # run | build
	backends: list = field(default_factory=lambda: list(DEFAULT_BACKENDS))
	expect_exit: int = 0
	expect_out: list = field(default_factory=list)
	expect_error: list = field(default_factory=list)  # diagnostics a `reject` test must produce
	expect_error_count: int = None        # exact number of errors, None = any
	expect_code: dict = field(default_factory=dict)  # backend (or '*') -> substrings of the generated source
	link: list = field(default_factory=list)   # extra sources to link in, resolved
	flags: list = field(default_factory=list)  # extra modest flags
	cflags: list = field(default_factory=list)  # extra clang flags, c11 only
	xfail: dict = field(default_factory=dict)  # backend (or '*') -> reason

	def xfail_reason(self, backend):
		"""Why this test is expected to fail under `backend`, or None."""
		return self.xfail.get(backend) or self.xfail.get('*')

	def out_dir(self, backend):
		"""Where this test builds under `backend`: <leaf>/out/<backend>/<test>/."""
		leaf, fn = os.path.split(self.path)
		return os.path.join(leaf, OUT_DIR, backend, os.path.splitext(fn)[0])


@dataclass
class Result:
	test: Test
	backend: str
	status: str
	reason: str = ''      # one line: what went wrong
	where: list = field(default_factory=list)  # a few lines: where it went wrong
	log: str = ''         # everything, shown under -v



# ------------------------------------------------------------------ directives

# KEY: value, or KEY(backend, ...): value to scope it to some backends.
DIRECTIVE = re.compile(r'^//\s*([A-Z][A-Z-]*)\s*(?:\(([^)]*)\))?\s*:\s*(.*)$')


def parse_test(path):
	"""Read the leading comment block of a .modest file into a Test."""
	name = os.path.relpath(path, TESTS_DIR)
	t = Test(path=path, name=name)

	with open(path, encoding='utf-8') as f:
		for line in f:
			line = line.strip()
			if line == '' or line.startswith('//'):
				m = DIRECTIVE.match(line)
				if m:
					scope = [s.strip() for s in (m.group(2) or '').split(',') if s.strip()]
					apply_directive(t, m.group(1), scope, m.group(3).strip(), name)
				continue
			break  # first line of real code ends the header

	return t


def resolve_link(spec, test_dir):
	"""Where a LINK source lives.

	The rule is the one `import` already uses: a path that starts with `./`
	or `../` is relative to the test, anything else is relative to the
	library.  So a test links a library module the same way its own source
	imports it — `misc/crc32.modest` against `import "misc/crc32"` — and
	never has to spell out how deep under tests/ it happens to sit.
	"""
	if os.path.isabs(spec):
		return spec
	if spec.startswith('./') or spec.startswith('../'):
		return os.path.normpath(os.path.join(test_dir, spec))
	return os.path.normpath(os.path.join(LIB_DIR, spec))


def apply_directive(t, key, scope, value, name):
	for b in scope:
		if b not in ALL_BACKENDS:
			fatal("%s: unknown backend '%s' in %s(...)" % (name, b, key))

	if key == 'TEST':
		if value not in ('run', 'build', 'reject'):
			fatal("%s: unknown TEST mode '%s' (expected run|build|reject)" % (name, value))
		t.mode = value
	elif key == 'BACKENDS':
		t.backends = [b.strip() for b in value.split(',') if b.strip()]
		for b in t.backends:
			if b not in ALL_BACKENDS:
				fatal("%s: unknown backend '%s'" % (name, b))
	elif key == 'EXPECT-EXIT':
		t.expect_exit = int(value)
	elif key == 'EXPECT-OUT':
		t.expect_out.append(value)
	elif key == 'EXPECT-ERROR':
		t.expect_error.append(value)
	elif key == 'EXPECT-CODE':
		for b in (scope or ['*']):
			t.expect_code.setdefault(b, []).append(value)
	elif key == 'EXPECT-ERROR-COUNT':
		t.expect_error_count = int(value)
	elif key == 'LINK':
		test_dir = os.path.dirname(t.path)
		t.link += [resolve_link(s.strip(), test_dir)
		           for s in value.split(',') if s.strip()]
	elif key == 'FLAGS':
		t.flags += value.split()
	elif key == 'CFLAGS':
		t.cflags += value.split()
	elif key == 'EXPECTED-FAIL':
		reason = value or 'no reason given'
		for b in (scope or ['*']):
			t.xfail[b] = reason
	# Unknown ALL-CAPS keys are ignored on purpose: a test file may carry
	# comments of its own, and a typo in a directive is caught by the fact
	# that the expectation it was meant to express simply never fires.



# ------------------------------------------------------- locating the failure

# modest and clang both colour their output whether or not a terminal is
# listening, so the captured text has to be cleaned before it is read.
ANSI = re.compile(r'\x1b\[[0-9;]*m')

# clang puts the whole diagnostic on one line; modest puts the location on its
# own line and the message on the next.
CLANG_ERROR = re.compile(r'^(.+?):(\d+):(\d+):\s*(?:fatal\s+)?error:\s*(.*)$')
MODEST_LOCATION = re.compile(r'^(.+?):(\d+):(\d+):$')
MODEST_MESSAGE = re.compile(r'^(?:fatal\s+)?error:\s*(.*)$')


def first_error(log):
	"""The first compiler diagnostic, as one short `file:line: message`."""
	lines = log.splitlines()
	for i, line in enumerate(lines):
		m = CLANG_ERROR.match(line)
		if m:
			return '%s:%s: %s' % (os.path.basename(m.group(1)), m.group(2), m.group(4))

		m = MODEST_LOCATION.match(line)
		if m and i + 1 < len(lines):
			msg = MODEST_MESSAGE.match(lines[i + 1])
			if msg:
				return '%s:%s: %s' % (os.path.basename(m.group(1)), m.group(2), msg.group(1))
	return None


def last_output(log, n=3):
	"""The last few non-empty lines a program printed before it failed."""
	return [l for l in log.splitlines() if l.strip()][-n:]



# -------------------------------------------------------------------- running

def run(cmd, cwd, timeout):
	"""Run a command; return (exit_code, combined_output). -1 on timeout."""
	try:
		p = subprocess.run(
			cmd, cwd=cwd, timeout=timeout,
			stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
		return p.returncode, ANSI.sub('', p.stdout)
	except subprocess.TimeoutExpired:
		return -1, 'TIMEOUT after %ds: %s' % (timeout, ' '.join(cmd))


def run_case(t, backend):
	"""Compile / link / run one test under one backend."""
	workdir = t.out_dir(backend)
	os.makedirs(workdir, exist_ok=True)
	# The directory is tracked, its contents are not: a .gitkeep is what
	# makes git hold on to it.
	open(os.path.join(workdir, '.gitkeep'), 'a').close()
	return do_case(t, backend, workdir)


def install(new, binary):
	"""Put a freshly linked executable in place - unless it is already there.

	clang is deterministic, so most runs relink exactly the bytes that are
	already in `binary`.  Keeping that file rather than replacing it with its
	twin matters on macOS, which checks every executable it has not run
	before: a suite of ~200 fresh binaries spends longer on those checks
	than on modest and clang together, while re-running a known file is
	free.  Which of the two the kernel keys on - content or file - does not
	matter here: the untouched file satisfies both.
	"""
	if os.path.isfile(binary) and filecmp.cmp(new, binary, shallow=False):
		os.remove(new)
	else:
		os.replace(new, binary)


def output_names(sources):
	"""What each source is called after code generation.

	Its own basename, since that is the header an `import` asks for:
	`import "misc/crc32"` includes `crc32.h`, so a linked module cannot be
	renamed.  The test itself is imported by nobody, so when its basename
	is taken by a linked module it is the one that moves — the backend
	names a module's self-include and include guard after `-o` (BUG#68).
	"""
	names = [os.path.splitext(os.path.basename(s))[0] for s in sources]
	if names[0] in names[1:]:
		names[0] += '_test'
	return names


def do_reject(t, backend, sources, workdir, result):
	"""Compile the sources expecting modest to refuse one of them."""
	for src, name in zip(sources, output_names(sources)):
		prefix = os.path.join(workdir, name)
		cmd = [MODEST] + t.flags + ['-o', prefix, '-mbackend=' + backend, src]
		code, out = run(cmd, workdir, TIMEOUT_COMPILE)
		if code == 0:
			continue  # this one was fine; a later source may be the bad one

		# The point of a negative test is *which* diagnostic came out, not
		# merely that something did - a crash also exits non-zero.  And a
		# crash after the right diagnostics is still a crash.
		if 'Traceback (most recent call last)' in out:
			return result(FAIL, 'modest crashed', last_output(out), out)
		rest = out
		for n, want in enumerate(t.expect_error):
			i = rest.find(want)
			if i < 0:
				where = ['matched %d of %d diagnostics, stopped before this one'
				         % (n, len(t.expect_error))]
				return result(FAIL, 'diagnostics missing %r' % want,
				              where + last_output(out), out)
			rest = rest[i + len(want):]

		# The right diagnostics followed by a cascade of bogus ones is a
		# failure of recovery, which is what this count is there to catch.
		if t.expect_error_count is not None:
			got = len(re.findall(r'^error: ', out, re.M))
			if got != t.expect_error_count:
				return result(FAIL, '%d errors, expected %d' % (got, t.expect_error_count),
				              last_output(out), out)
		return result(PASS)

	return result(FAIL, 'modest accepted it, expected it to be rejected')


def do_case(t, backend, workdir):
	def result(status, reason='', where=None, log=''):
		return Result(t, backend, status, reason, where or [], log)

	def compiler_failed(what, code, out):
		# The diagnostic itself is what the reader needs, not the exit code.
		err = first_error(out)
		return result(FAIL, '%s failed (exit %d)' % (what, code),
		              [err] if err else last_output(out), out)

	for s in [t.path] + t.link:
		if not os.path.isfile(s):
			return result(FAIL, 'missing source %s' % s)

	# C files skip modest and go straight to clang
	c_sources = [s for s in t.link if s.endswith('.c')]
	sources = [t.path] + [s for s in t.link if s not in c_sources]

	# A `reject` test is the negative of all the rest: nothing is built or
	# run, modest simply has to refuse the source - and for the stated reason.
	if t.mode == 'reject':
		return do_reject(t, backend, sources, workdir, result)

	# 1. Modest -> backend source
	names = output_names(sources)
	clash = [n for n in names if names.count(n) > 1]
	if clash:
		# Two linked modules with the same basename: an importer includes
		# both as the same `<name>.h`, and one would generate on top of the
		# other (BUG#122).  Say so here rather than let the linker guess.
		return result(FAIL, "two sources are both named '%s.modest'" % clash[0])

	generated = []
	for src, name in zip(sources, names):
		prefix = os.path.join(workdir, name)
		cmd = [MODEST] + t.flags + ['-o', prefix, '-mbackend=' + backend, src]
		code, out = run(cmd, workdir, TIMEOUT_COMPILE)
		if code != 0:
			return compiler_failed('modest', code, out)

		ext = COMPILABLE.get(backend) or GENERATE_ONLY[backend]
		if not os.path.isfile(prefix + ext):
			return result(FAIL, 'modest produced no %s' % ext, last_output(out), out)
		generated.append(prefix + ext)

	# What a running program cannot show (a `volatile` access looks like any
	# other) is checked in the source the backend generated for the test
	# itself, not for the modules it links.
	want = t.expect_code.get(backend, []) + t.expect_code.get('*', [])
	if want:
		with open(generated[0], encoding='utf-8') as f:
			code_text = without_header(f.read())
		missing = find_in_order(code_text, want)
		if missing is not None:
			n, line = missing
			where = ['matched %d of %d expectations, stopped before this one'
			         % (n, len(want)), 'in ' + generated[0]]
			return result(FAIL, 'generated code missing %r' % line, where)

	if backend in GENERATE_ONLY:
		# Nothing to link or run: the `modest` backend is the formatter, and
		# what it gives back must be a fixed point — modest accepts it, and
		# formatting it once more changes nothing.  A formatter that drops
		# or rewrites something (`let p: Ptr = &gv` -> `let p = &gv`, a
		# different type) shows up as the second pass disagreeing.
		problem = round_trip(t, generated[0], workdir)
		if problem is not None:
			return result(FAIL, problem[0], problem[1])
		return result(PASS)

	# 2. backend source -> executable
	if shutil.which('clang') is None:
		return result(SKIP, 'clang not found')

	objects = []
	for src in c_sources:
		# `<name>.c.o`: a module of the same name may sit next to it
		obj = os.path.join(workdir, os.path.basename(src) + '.o')
		code, out = run(['clang'] + CLANG_C_HELPER_FLAGS + ['-c', src, '-o', obj],
		                workdir, TIMEOUT_LINK)
		if code != 0:
			return compiler_failed('clang', code, out)
		objects.append(obj)

	binary = os.path.join(workdir, 'a.out')
	flags = CLANG_C_FLAGS + t.cflags if backend == 'c11' else []
	code, out = run(['clang'] + flags + generated + objects + ['-o', binary + '.new'],
	                workdir, TIMEOUT_LINK)
	if code != 0:
		return compiler_failed('clang', code, out)
	install(binary + '.new', binary)

	if t.mode == 'build':
		return result(PASS)

	# 3. run it
	code, out = run([binary], workdir, TIMEOUT_RUN)
	if code == -1:
		return result(FAIL, 'timeout after %ds' % TIMEOUT_RUN, last_output(out), out)
	if code != t.expect_exit:
		# A self-checking test prints why it gave up just before it does.
		return result(FAIL, 'exit %d, expected %d' % (code, t.expect_exit),
		              last_output(out), out)

	missing = find_in_order(out, t.expect_out)
	if missing is not None:
		n, want = missing
		where = ['matched %d of %d expectations, stopped before this one'
		         % (n, len(t.expect_out))]
		return result(FAIL, 'output missing %r' % want, where + last_output(out), out)

	return result(PASS)


def round_trip(t, generated, workdir):
	"""None if `generated` (the formatter's output for test `t`) formats
	to itself; otherwise (what went wrong, lines to show).

	It is compiled in place of the test: under the test's own name (a
	`module "..."` must match it) and next to the test's `_*` fixtures,
	which its relative imports (`import "./_lib/point"`) look for."""
	rt = os.path.join(workdir, 'round_trip')
	shutil.rmtree(rt, ignore_errors=True)
	os.makedirs(rt)
	srcdir = os.path.dirname(os.path.abspath(t.path))
	for entry in os.listdir(srcdir):
		if entry.startswith('_'):
			os.symlink(os.path.join(srcdir, entry), os.path.join(rt, entry))
	src = os.path.join(rt, os.path.basename(t.path))
	shutil.copy(generated, src)

	again = os.path.join(rt, 'again')
	cmd = [MODEST] + t.flags + ['-o', again, '-mbackend=modest', src]
	code, out = run(cmd, rt, TIMEOUT_COMPILE)
	if code != 0:
		err = first_error(out)
		return ('modest refused its own output', [err] if err else last_output(out))

	with open(generated, encoding='utf-8') as f:
		first = f.read().splitlines()
	with open(again + '.modest', encoding='utf-8') as f:
		second = f.read().splitlines()
	for n, (a, b) in enumerate(zip(first, second), 1):
		if a != b:
			return ('formatting the output again changed line %d' % n,
			        ['was:   ' + a.strip(), 'now:   ' + b.strip(), 'in ' + generated])
	if len(first) != len(second):
		return ('formatting the output again changed its length: %d -> %d lines'
		        % (len(first), len(second)), ['in ' + generated])
	return None


def without_header(code):
	"""`code` without the test's own header.  The `modest` backend prints
	the source's header back, and the header is where the expectations are
	written: `// EXPECT-CODE(modest): module "x"` would find itself.  So
	the comment block the code opens with goes, and so does any line that
	quotes an EXPECT-CODE elsewhere — real code never does."""
	lines = code.splitlines(keepends=True)
	i = 0
	while i < len(lines) and lines[i].lstrip().startswith('//'):
		i += 1
	return ''.join(l for l in lines[i:] if 'EXPECT-CODE' not in l)


def find_in_order(text, wanted):
	"""None if every string of `wanted` is in `text`, one after another;
	otherwise (how many were found, the first one that was not)."""
	rest = text
	for n, want in enumerate(wanted):
		i = rest.find(want)
		if i < 0:
			return n, want
		rest = rest[i + len(want):]
	return None



# --------------------------------------------------------------------- report

def color(s, c, enabled):
	return '\033[%dm%s\033[0m' % (c, s) if enabled else s


STATUS_COLOR = {PASS: 32, FAIL: 91, XFAIL: 33, XPASS: 91, SKIP: 90}


class Progress:
	"""A line per finished case, so the suite is watchable while it runs.

	Cases finish out of order under -j, hence the counter: it says how far
	along we are, the name says what has just been decided.
	"""

	def __init__(self, total, tty):
		self.total = total
		self.tty = tty
		self.done = 0
		self.lock = threading.Lock()

	def finish(self, r):
		with self.lock:
			self.done += 1
			tag = color('%-5s' % r.status, STATUS_COLOR[r.status], self.tty)
			print('[%*d/%d] %s %s [%s]' % (len(str(self.total)), self.done,
			                               self.total, tag, r.test.name, r.backend),
			      flush=True)


def report(results, verbose, tty):
	counts = dict.fromkeys([PASS, FAIL, XFAIL, XPASS, SKIP], 0)
	print()

	for r in results:
		counts[r.status] += 1
		if r.status == PASS:
			continue

		tag = color('%-5s' % r.status.upper(), STATUS_COLOR[r.status], tty)
		line = '%s %s [%s]' % (tag, r.test.name, r.backend)
		if r.reason:
			line += ' — ' + r.reason
		print(line)

		# Where it went wrong: the compiler's own diagnostic, or the last
		# thing the program managed to print.  Without this a failure says
		# only that something broke, not what.
		for w in r.where:
			print('      %s' % color(w, 90, tty))
		if r.status == FAIL:
			# The generated .c/.ll a diagnostic points at is here.
			print('      %s' % color('in ' + os.path.relpath(r.test.out_dir(r.backend), TESTS_DIR), 90, tty))

		if r.status == XPASS:
			print('      passes now; drop EXPECTED-FAIL (%s)'
			      % r.test.xfail_reason(r.backend))
		if verbose and r.log:
			print(indent(r.log))

	summary = '%d passed' % counts[PASS]
	for st in (FAIL, XPASS, XFAIL, SKIP):
		if counts[st]:
			summary += ', %d %s' % (counts[st], st)
	ok = counts[FAIL] == 0 and counts[XPASS] == 0
	print(color(summary, 32 if ok else 91, tty))

	if not ok and not verbose:
		print(color('  -v for full output', 90, tty))
	return ok


def indent(text):
	return '\n'.join('      | ' + l for l in text.rstrip().splitlines())


def fatal(msg):
	print('run.py: %s' % msg, file=sys.stderr)
	sys.exit(2)



# ----------------------------------------------------------------------- main

def discover(filt):
	tests = []
	for dirpath, dirnames, filenames in os.walk(TESTS_DIR):
		dirnames[:] = sorted(d for d in dirnames
		                     if not d.startswith(('_', '.')) and d != OUT_DIR)
		for fn in sorted(filenames):
			if not fn.endswith('.modest'):
				continue
			path = os.path.join(dirpath, fn)
			if filt and filt not in os.path.relpath(path, TESTS_DIR):
				continue
			tests.append(parse_test(path))

	# A file pulled in via LINK is part of another test, not a test itself.
	linked = {s for t in tests for s in t.link}
	return [t for t in tests if t.path not in linked]


def resolve(r):
	"""An expected failure that failed is fine; one that passed is news."""
	if r.test.xfail_reason(r.backend):
		r.status = XFAIL if r.status == FAIL else XPASS if r.status == PASS else r.status
	return r


def main():
	ap = argparse.ArgumentParser(description='Run the Modest test suite.')
	ap.add_argument('filter', nargs='?', help='only tests whose path contains this')
	ap.add_argument('-b', '--backend', action='append', choices=ALL_BACKENDS,
	                help='restrict to a backend (repeatable)')
	ap.add_argument('-j', '--jobs', type=int, default=os.cpu_count() or 4)
	ap.add_argument('-v', '--verbose', action='store_true',
	                help='show compiler/program output for failures')
	ap.add_argument('--list', action='store_true', help='list tests and exit')
	args = ap.parse_args()

	if not os.path.isfile(MODEST):
		fatal('compiler not found at %s' % MODEST)
	os.environ.setdefault('MODEST_DIR', ROOT_DIR)
	os.environ.setdefault('MODEST_LIB', os.path.join(ROOT_DIR, 'lib') + os.sep)

	tests = discover(args.filter)
	if not tests:
		fatal('no tests found' + (' matching %r' % args.filter if args.filter else ''))

	if args.list:
		for t in tests:
			print('%-40s %s [%s]' % (t.name, t.mode, ', '.join(t.backends)))
		return 0

	cases = [(t, b) for t in tests for b in t.backends
	         if not args.backend or b in args.backend]
	if not cases:
		fatal('no cases to run for the selected backends')

	tty = sys.stdout.isatty()
	progress = Progress(len(cases), tty)

	def one(case):
		r = resolve(run_case(case[0], case[1]))
		progress.finish(r)
		return r

	with ThreadPoolExecutor(max_workers=args.jobs) as pool:
		results = list(pool.map(one, cases))

	ok = report(results, args.verbose, tty)
	return 0 if ok else 1


if __name__ == '__main__':
	sys.exit(main())
