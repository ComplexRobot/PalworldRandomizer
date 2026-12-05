# Style

`.editorconfig` holds the formatting rules. The Tests run checks most of the rules below.

- C# lines are 120 characters at most. Split a long string with `+` where its meaning breaks.
- Every C# type and member has a `///` comment with a summary, private ones too.
- A comment states only what the code does. Read the code before writing it.
- In C#, put an empty line before a statement that opens a block (`if`, `for`, `foreach`, `while`, `do`, `switch`, `try`, `using`, `lock`, `fixed`, `checked`, `unchecked` or a bare `{ }` block). Not when it is first in its block, follows a `case` or `default` label or is an `else if`. A comment above the statement stays with it, below the empty line.
- Keep each file's line endings and byte order mark as they are.
- Indent with four spaces, two in workflow files.
