# Coding standards

## Style

`.editorconfig` holds the formatting rules.

- **Line length:** Lines in every text file are 120 characters at most. In C#, split a long string with `+` where its
    meaning breaks.
- **Documentation comments:** Every C# type and member has a `///` comment with a summary, private ones too.
- **Comments:** A comment states only what the code does. Read the code before writing it.
- **Empty lines:** In C#, put an empty line before a statement that opens a block (`if`, `for`, `foreach`, `while`,
    `do`, `switch`, `try`, `using`, `lock`, `fixed`, `checked`, `unchecked` or a bare `{ }` block). Not when it is first
    in its block, follows a `case` or `default` label or is an `else if`. A comment above the statement stays with it,
    below the empty line.
- **Line endings:** Line endings are LF. No byte order mark.
- **Indentation:** Indent with four spaces, two in workflow files.
- **Collections:** In C#, use LINQ for work on collections. Write a loop only where LINQ cannot express the work.
- **Names:** Name a type, member or variable for what it is or does, and use one name for one concept everywhere. No
    abbreviations, and no single letters except loop counters, lambda parameters and pattern variables. When a change
    alters what it does, rename it.

## Scope

- **Don't repeat yourself (DRY):** Each rule, value and piece of logic is written once and used from there. A block of
    code needed in a second place becomes a method, and a literal needed in a second place becomes a named constant.
    Code that only looks alike and would change for different reasons is not a repeat.
- **You aren't gonna need it (YAGNI):** Write only what the current task needs: no option, parameter, guard or
    abstraction for a case that doesn't exist yet. Delete code that nothing uses; don't comment it out.

## Classes

- **Single-responsibility principle (SRP):** A class has one reason to change. Code that changes for the same reason
    sits together, and code that changes for different reasons sits apart.
- **Cohesion:** Every member of a class serves that class's one purpose. A member that doesn't moves to the class it
    belongs to.
- **Loose coupling:** A class uses other classes through their public methods and keeps its own fields and working
    details private. It does not set another class's data or reach through one object to get at another. Two classes
    never depend on each other in both directions.
- **Files:** A file holds one main class. A small helper type that only that class uses may stay in its file. Split a
    class when it has taken on a second responsibility.
- **Interfaces:** A class that reads or writes files, shows something to the user, holds shared state or is used from
    another area is reached through an interface and handed in; nothing creates or looks it up itself. Classes that only
    calculate are used directly. An interface covers one service, so that no implementation has to carry a member it
    cannot fulfil.
- **Events:** A class reports what happened by raising an event and does not call the code that reacts to it. The code
    that reacts subscribes. Use an event to announce, and a method call to ask for work or a result.
- **Read-only data:** Data that does not change after it is built has no setters, and a collection is handed out
    read-only.
- **One place per kind (open/closed principle):** Adding a new kind of something is a change in one place. When the same
    `switch` or `if` chain over a kind appears a second time, move what differs into a table, a data file or a type per
    kind.

## Methods

- **Methods:** A method does one job. Split it when it needs comments to mark off its parts, nests more than three
    levels deep or runs past about 50 lines.
- **State:** A method takes what it needs as parameters and returns its result. State that can change lives in an object
    handed to the code that needs it, never in a static member or a global instance.
- **Constants and enums:** A number or string that carries a meaning gets a named constant. A fixed set of choices is an
    enum, not a set of strings.
- **Errors:** Signal a failure with an exception, never with null or a special return value. Catch an exception only
    where the code can do something about it, and catch its specific type. Never leave a catch empty.

## User interface

- **Logic and user interface:** Logic code never touches a control, dialog or window: it takes its input as plain data
    and returns or reports its result. User interface code holds no rules, calculations or file work.
- **Threads:** Work that can take longer than a moment runs off the user interface thread. Only the user interface
    thread touches the user interface; background work reports progress and results back to it.
