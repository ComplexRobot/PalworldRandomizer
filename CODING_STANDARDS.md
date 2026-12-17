# Coding standards

## Source and build

### Source

Allow handwritten JavaScript only as small snippets embedded in tests or probes, never as a whole file. Keep generated
JavaScript out of source control.

### Build

Fail Build and Publish on a TypeScript error, a lint warning or a violation of the applicable EditorConfig rules.
Install npm packages exactly as `package-lock.json` locks them.

## Style

`.editorconfig` holds the formatting rules.

### Line length

Lines in every text file are 120 characters at most, except in `package-lock.json`. In C#, split a long string with
`+` where its meaning breaks.

### Indentation

Indent with four spaces, two in workflow files. In a TypeScript documentation comment that spans several lines, the
star that starts each further line may sit one column right of the comment's opening slash.

### Line endings

Line endings are LF. No byte order mark.

### Documentation comments

- Every C# type and member has a `///` comment with a summary, private ones too.
- Give every TypeScript class, interface, type alias, named function and member a TSDoc summary, including private
    members.

### Comments

A comment states only what the code does. Read the code before writing it.

### Empty lines

- In C#, put an empty line before a statement that opens a block (`if`, `for`, `foreach`, `while`, `do`, `switch`,
    `try`, `using`, `lock`, `fixed`, `checked`, `unchecked` or a bare `{ }` block).
    - Not when it is first in its block, follows a `case` or `default` label or is an `else if`.
    - A comment above the statement stays with it, below the empty line.
- In TypeScript, put a blank line before `if`, `for`, `while`, `do`, `switch`, `try` and standalone blocks. Keep
    leading comments with the statement. Skip the first statement in a block or case and the `if` in `else if`.

### Collections

- In C#, use LINQ for work on collections. Write a loop only where LINQ cannot express the work.
- In TypeScript, prefer array methods for transforming and filtering collections. Use a loop when it expresses the
    operation more clearly.

### Names

- Name a type, member or variable for what it is or does, and use one name for one concept everywhere.
- When a change alters what it does, rename it.
- Case an abbreviation in a camelCase or PascalCase name as a word, as in `HtmlTag` and `XmlParser`. Keep both capitals
    of a two-letter abbreviation, as in `UIColor` and `IOStream`, and write it all lowercase at the start of a camelCase
    name, as in `ioStream`. Write ID and OK as `Id` and `Ok`.
- In C#, no single letters except loop counters, lambda parameters, type parameters and pattern variables.
- In TypeScript, allow single letters only for loop counters, arrow function parameters and type parameters.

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

An interface covers one service, so that no implementation has to carry a member it cannot fulfill. When the classes
that use an interface fall into groups that call no member in common, give each group its own interface, so that none of
them depends on a member it does not use.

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
- TypeScript modules must not depend on each other in a cycle, including through type-only imports.

### Files

- In C#, a file holds one top-level type, and a small helper type that only that type uses is nested in it.
- Give each TypeScript module one responsibility. Keep helper types private to their module unless another module needs
    them.
- Split a class when it has taken on a second responsibility.

### Events

- A class reports what happened by raising an event and does not call the code that reacts to it.
- The code that reacts subscribes.
- Use an event to announce, and a method call to ask for work or a result.

### Read-only data

- Data that does not change after it is built has no setters, and a collection is handed out read-only.
- In TypeScript, mark fields that do not change after initialization as `readonly`. Expose collections that callers
    must not change through read-only types.

## Methods

A method does one job. Split it when it needs comments to mark off its parts, nests more than three levels deep or runs
past 50 lines. Keep 50 as the target and 60 as the hard limit for both languages. Count from the declaration through
the closing line, including blank lines and comments inside.

### State

A method takes what it needs as parameters and returns its result. Keep mutable state in objects passed to the code
that needs them. Do not store it in static members, module variables or global instances. Do not import a shared
service instance.

### Constants and choices

A number or string that carries a meaning gets a named constant. In TypeScript, represent a fixed set of choices with a
union of literal types. In C#, use an enum.

### Errors

- Signal a failure with an exception, never with null or a special return value.
- Catch an exception only where the code can do something about it. In C#, catch its specific type.
- Never leave a catch empty.
- In TypeScript, throw `Error` objects. Treat caught values as `unknown`, handle only the cases the code can resolve and
    rethrow the rest. A catch must contain more than comments or empty statements.

## TypeScript

### Types and null checks

- Enable strict TypeScript checks, checked indexed access and exact optional properties. Do not use `any`. Narrow
    unknown values before using them.
- Narrow values with checks instead of asserting that they are not null. Remove redundant assertions and conditions.
- Use optional chaining when only null or undefined should stop property access.
- Use nullish coalescing when only null or undefined should trigger a fallback.

### Variables, strings and callbacks

- Use `const` unless a variable is reassigned. Use `let` for reassignment. Do not use `var`.
- Use template literals to insert values into text rather than joining them with plus signs.
- Use an expression body when an arrow function only returns a value. Keep a block for actions that return nothing.
- Prefer arrow functions for anonymous callbacks when doing so preserves how they use `this` and `arguments`.
- Use shorthand when a property has the same name as its value. Use method syntax for methods.
- Await or return each promise, or attach a rejection handler. Do not apply a result after a newer request has
    superseded it.

### Imports and unused code

- Use type-only imports for names used only as types. Import a module for its side effects explicitly.
- Remove unused local variables, parameters and imported names. Do not exempt a name because it starts with an
    underscore.
- Remove unused exports and files. Count entry points loaded by the host, worker or browser as uses.
- Do not suppress TypeScript or ESLint diagnostics in source files.

## User interface

Logic code never touches a control, dialog or window: it takes its input as plain data and returns or reports its
result. User interface code holds no rules, calculations or file work.

Presentation defines the screen, application state and commands without framework types. The shared renderer owns
browser behavior such as focus, pointer capture and control cleanup. It reports user actions to presentation. Hosts
supply platform services. Define each behavior in one place.

A user interface project only translates: it draws what presentation describes, hands over input as its framework
reports it, and holds what belongs to its framework alone, such as the look of each role and the names of its keys.

### Messages

Validate incoming messages at runtime. Give each message kind a distinct literal tag and handle every kind. Reject
invalid messages before changing state.

### Text

Insert data as text or control values. Do not interpret data as HTML or executable code.

### Controls

Prefer native HTML controls. Give every interactive control an accessible name and role. Make actions available by
keyboard as well as by pointer.

### Updates

Preserve focus, text selection and scroll position when updating unrelated controls. Move focus only when the
interaction calls for it.

### Lifetime

Distinguish temporarily hidden controls from discarded ones. Release references, subscriptions, observers and timers
when their owner is discarded.

### Threads

Work that can take longer than a moment runs off the user interface thread. Only the user interface thread touches the
user interface; background work reports progress and results back to it.

Keep long-running work off the browser's main thread. Change the DOM only on that thread.
