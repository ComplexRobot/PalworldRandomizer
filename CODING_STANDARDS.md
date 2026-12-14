# Coding standards

## Style

`.editorconfig` holds the formatting rules.

### Line length

Lines in every text file are 120 characters at most. In C#, split a long string with `+` where its meaning breaks.

### Documentation comments

Every C# type and member has a `///` comment with a summary, private ones too.

### Comments

A comment states only what the code does. Read the code before writing it.

### Empty lines

- In C#, put an empty line before a statement that opens a block (`if`, `for`, `foreach`, `while`, `do`, `switch`,
    `try`, `using`, `lock`, `fixed`, `checked`, `unchecked` or a bare `{ }` block).
- Not when it is first in its block, follows a `case` or `default` label or is an `else if`.
- A comment above the statement stays with it, below the empty line.

### Line endings

Line endings are LF. No byte order mark.

### Indentation

Indent with four spaces, two in workflow files.

### Collections

In C#, use LINQ for work on collections. Write a loop only where LINQ cannot express the work.

### Names

- Name a type, member or variable for what it is or does, and use one name for one concept everywhere.
- No abbreviations, and no single letters except loop counters, lambda parameters and pattern variables.
- When a change alters what it does, rename it.

### Markup

Write an `.axaml` file like code, with four spaces as one indentation step.

- Each start tag, end tag and comment begins its own line. The root element starts at the start of the line, an element
    starts one step deeper than the element it is inside, and an end tag starts at the depth of its start tag.
- A start tag that fits within 120 characters stays on one line, with one space before each attribute and before `/>`
    and none around `=`. Otherwise its name stands alone on the tag's first line, each attribute takes a line of its own
    one step deeper, and `>` or ` />` ends the last attribute's line.
- A comment sits directly above the element it describes, at that element's depth, or directly above another comment
    that does. One that fits within 120 characters is `<!-- text -->` on one line. A longer one puts `<!--` and `-->` on
    lines of their own at that depth and its text between them one step deeper. Each file opens with a comment that
    says what the file shows.
- Put an empty line before an element that holds other elements. Not when it is the root or the first element inside
    its parent. A comment above the element stays with it, below the empty line.
- An element's `Name` and a resource's `x:Key` follow the rules under Names, and so does a namespace prefix, except
    the usual `x` of the XAML namespace.
- Keep markup concise: an element with no content closes itself (`<Panel />`), and a resource whose `x:Key` nothing
    uses is deleted.

## Scope

### Don't repeat yourself (DRY)

- Each rule, value and piece of logic is written once and used from there.
- A block of code needed in a second place becomes a method, and a literal needed in a second place becomes a named
    constant.
- Code that only looks alike and would change for different reasons is not a repeat.

### You aren't gonna need it (YAGNI)

Write only what the current task needs: no option, parameter, guard or abstraction for a case that doesn't exist yet.
Delete code that nothing uses; don't comment it out.

### Keep it simple (KISS)

Of the designs that do the task and meet these standards, prefer the one that is easiest to understand and change. A
design is simpler when a change touches fewer places, a reader must know fewer other classes and the code relies on
fewer facts it does not show.

## Classes

### Single-responsibility principle (SRP)

A class has one reason to change. Code that changes for the same reason sits together, and code that changes for
different reasons sits apart.

### Open/closed principle (OCP)

- Prefer adding new behavior as new code, such as a class, a table entry or an event subscriber, over editing code that
    already works.
- Adding a new kind of something is a change in one place.
- When the same `switch` or `if` chain over a kind appears a second time, move what differs into a table, a data file or
    a type per kind.

### Liskov substitution principle (LSP)

A class that implements an interface or derives from a base class works everywhere that interface or base class is
expected. It accepts every input the base type accepts and does what the base type's documentation comments promise,
including how it fails.

### Interface segregation principle (ISP)

An interface covers one service, so that no implementation has to carry a member it cannot fulfil. When the classes that
use an interface fall into groups that call no member in common, give each group its own interface, so that none of them
depends on a member it does not use.

### Dependency inversion principle (DIP)

A class that reads or writes files, shows something to the user, holds shared state or is used from another area is
reached through an interface and handed in; nothing creates or looks it up itself. Classes that only calculate are used
directly.

### Cohesion

Every member of a class serves that class's one purpose. A member that doesn't moves to the class it belongs to.

### Loose coupling

- A class uses other classes through their public methods and keeps its own fields and working details private.
- It does not set another class's data or reach through one object to get at another.
- Two classes never depend on each other in both directions.

### Files

- A file holds one top-level type.
- A small helper type that only that type uses is nested in it.
- Split a class when it has taken on a second responsibility.

### Events

- A class reports what happened by raising an event and does not call the code that reacts to it.
- The code that reacts subscribes.
- Use an event to announce, and a method call to ask for work or a result.

### Read-only data

Data that does not change after it is built has no setters, and a collection is handed out read-only.

## Methods

A method does one job. Split it when it needs comments to mark off its parts, nests more than three levels deep or runs
past about 50 lines.

### State

A method takes what it needs as parameters and returns its result. State that can change lives in an object handed to
the code that needs it, never in a static member or a global instance.

### Constants and enums

A number or string that carries a meaning gets a named constant. A fixed set of choices is an enum, not a set of
strings.

### Errors

- Signal a failure with an exception, never with null or a special return value.
- Catch an exception only where the code can do something about it, and catch its specific type.
- Never leave a catch empty.

## User interface

Logic code never touches a control, dialog or window: it takes its input as plain data and returns or reports its
result. User interface code holds no rules, calculations or file work.

### Threads

Work that can take longer than a moment runs off the user interface thread. Only the user interface thread touches the
user interface; background work reports progress and results back to it.
