<p align="center">
  <img src="res/logo/modest_logo_cropped_blue_mouse_transparent.png" alt="Modest" width="500" style="max-width: 100%; height: auto;">
</p>

Modest is a Swift-like programming language, created for low level system programming and embedded development.

* Modern syntax for clear and readable code
* Strong type system protects your code from occasional bugs
* Low level language (like C) - makes it suitable for system and embedded development

Strong typed, concise syntax, low level programming language, that you can translate to LLVM IR or C language output (just choose preferred backend).
Now language and compiler on research & development stage.

If you are interested with the project, write to me what you thought about it.
You can contact me by telegram: t.me/@alexbalan.


## Documentation

| Where | What |
| :-- | :-- |
| `lang/` | [Language reference](lang/README.md) — one page per construct: Form, Semantics, Examples |
| `CHEATSHEET.md` | [Cheat sheet](CHEATSHEET.md) — the whole language on one page |
| `EBNF.txt` | [the grammar](EBNF.txt), kept in step with the parser |
| `INSTALL.md` | [Installation](INSTALL.md) — Python 3.11, Clang, environment |
| `USAGE.md` | [Usage](USAGE.md) — invoking `modest`, flags, backends, config |
| `compiler/` | [How the compiler works](compiler/README.md) — pipeline, module map, where to make a change |
| `todo/` | [Design TODO](todo/TODO.md) — planned work, not yet decided in code |
| `agents/claude/` | notes for AI assistants: task index and HLIR internals |

### What is not settled yet

The project is at the research stage, and three lists say what is unfinished —
each entry carries a tag you can copy into a search:

| Where | What | Tag |
| :-- | :-- | :-- |
| [`BUGS.md`](BUGS.md) | the compiler does not do what the language says | `BUG#20` |
| [`lang/QUESTIONS.md`](lang/QUESTIONS.md) | the language has not decided, so there is nothing to be wrong about yet | `QUESTION#4` |
| [`DOUBTS.md`](DOUBTS.md) | it works, but the shape inside is wrong | `DOUBT#2` |


