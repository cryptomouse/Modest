# src/textinfo.py
#
# Where a piece of source text is: TokenInfo for one token, TextInfo for
# a span (start, mid, end).  The lexer makes them, the parser spans them,
# error.py prints the source line under them; AST and HLIR nodes carry
# them as .ti.  Imports nothing of the compiler.


class TokenInfo:
	def __init__(self, source: str, fpos: int, line: int, lpos: int, spaces: int, tabs: int, length: int):
		self.source = source
		self.fpos = fpos  # позиция начала токена в файле
		self.line = line  # номер строки
		self.lpos = lpos  # позиция начала строки с этим токеном в файле
		self.spaces = spaces  # смещение до начала токена (количество символов ' ')
		self.tabs = tabs      # смещение до начала токена (количество символов '\t')
		self.length = length  # длина токена (в символах)


class TextInfo:
	def __init__(self, start: TextInfo | TokenInfo, mid: TextInfo | TokenInfo, end: TextInfo | TokenInfo):
		assert(isinstance(start, TextInfo) or isinstance(start, TokenInfo))
		assert(isinstance(mid, TextInfo) or isinstance(mid, TokenInfo))
		assert(isinstance(end, TextInfo) or isinstance(end, TokenInfo))
		self.start = start
		self.mid = mid
		self.end = end

	def getLeftTokenInfo(self):
		if self.start == None:
			return None
		if isinstance(self.start, TokenInfo):
			return self.start
		return self.start.getLeftTokenInfo()

	def getMidTokenInfo(self):
		if self.mid == None:
			return None
		if isinstance(self.mid, TokenInfo):
			return self.mid
		return self.mid.getLeftTokenInfo()

	def getRightTokenInfo(self):
		if self.end == None:
			return None
		if isinstance(self.end, TokenInfo):
			return self.end
		return self.end.getLeftTokenInfo()


# позиция всего, что компилятор создал сам, а не прочел в исходнике
_xti = TokenInfo(
	source = '<builtin>',
	fpos = 0,
	line = 0,
	lpos = 0,
	spaces = 0,
	tabs = 0,
	length = 0
)
builtin_ti = TextInfo(start=_xti, mid=_xti, end=_xti)
