# Style

`.editorconfig` holds the formatting rules. The Tests run checks most of the rules below.

- C# lines are 120 characters at most. Split a long string with `+` where its meaning breaks.
- Every C# type and member has a `///` comment with a summary, private ones too.
- A comment states only what the code does. Read the code before writing it.
- In C#, put an empty line before a statement that opens a block (`if`, `for`, `foreach`, `while`, `do`, `switch`, `try`, `using`, `lock`, `fixed`, `checked`, `unchecked` or a bare `{ }` block). Not when it is first in its block, follows a `case` or `default` label or is an `else if`. A comment above the statement stays with it, below the empty line.
- Line endings are LF. No byte order mark.
- Indent with four spaces, two in workflow files.

## Design

- Don't repeat yourself (DRY). Each rule, value and piece of logic is written in one place and used from there. Code that only looks alike and would change for different reasons is not a repeat.
- You aren't gonna need it (YAGNI). Write only what the current task needs: no option, parameter, guard or abstraction for a case that doesn't exist yet.
- Single-responsibility principle (SRP). A class has one reason to change. Code that changes for the same reason sits together, and code that changes for different reasons sits apart.
- Cohesion. Every member of a class serves that class's one purpose. A member that doesn't moves to the class it belongs to.
- Loose coupling. A class uses other classes through their public members and keeps its own fields and working details private, so that one class can change without edits in the others.
- A file holds one main class. A small helper type that only that class uses may stay in its file. Split a class when it has taken on a second responsibility.
