# Coding standards

## Source and build

### Source

Allow handwritten JavaScript only as small snippets embedded in tests or probes, never as a whole file. Keep generated
JavaScript out of source control.

### Build

Fail Build and Publish on a compiler error, a lint warning or a violation of the applicable EditorConfig rules. Do not
suppress a diagnostic of a compiler or a linter in a source file. Install packages exactly as the lock files lock them.

## Style

`.editorconfig` holds the formatting and naming rules.

### Line length

Lines in every text file are 120 characters at most, except in `package-lock.json`. Split a long string where its
meaning breaks.

### Indentation

Indent with four spaces, two in workflow and action files. In a TypeScript documentation comment that spans several
lines, the star that starts each further line may sit one column right of the comment's opening slash.

### Line endings

Line endings are LF. No byte order mark.

### Documentation comments

Give every type, member and named function a documentation comment with a summary, private ones included, where the
language allows one.

### Comments

A comment states only what the code does or why it does it. Read the code before writing it.

### Empty lines

- Put an empty line before a statement that opens a block, such as an `if`, a loop or a `try`.
    - Leave the empty line out when the statement is first in its block, follows a `case` or `default` label or is an
        `else if`.
    - A comment above the statement stays below the empty line.

### Collections

Use LINQ, array methods or iterators for work on collections. Write a loop only where none of them can express the work.

### Names

- Name a type, member or variable for what it is or does, and use one name for one concept everywhere.
- When a change alters what it does, rename it.
- Case an abbreviation in a camelCase or PascalCase name as a word, as in `HtmlTag` and `XmlParser`. Keep both capitals
    of a two-letter abbreviation, as in `UIColor` and `IOStream`, and write it all lowercase at the start of a camelCase
    name, as in `ioStream`. Write ID and OK as `Id` and `Ok`.
- Use a single letter only for a loop counter, a lambda parameter, a generic parameter or a pattern variable.
- Keep the form of a name that a language or library dictates, such as `main`, the `use` prefix of a React hook or a
    method of a library's trait.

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

The rules for classes also apply to components, modules and structs, and the rules for interfaces also apply to traits.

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
- Modules must not depend on each other in a cycle, including through type-only imports.

### Files

- Give each file one responsibility and at most one public type.
- Name each file after its public type or its content and each folder after its content, in PascalCase, or in snake_case
    for Python and shell scripts and Python packages and in kebab-case for GitHub workflows and folders outside the
    projects.
- Keep a helper type private to its file unless another file needs that type.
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
past about 50 lines. Count from the declaration through the closing line, including blank lines and comments inside.

### State

A method takes what it needs as parameters and returns its result. Keep mutable state in objects passed to the code
that needs them. Do not store it in static members, module variables or global instances. Do not import a shared
service instance.

### Constants and choices

A number or string that carries a meaning gets a named constant. Represent a fixed set of choices with an enum, or in
TypeScript with a union of literal types.

### Game content

Read from the game files everything that they say, such as types, names and icons, so that a game update needs no
change in the code. Keep a list of game content in the code only for what the files don't say, and give the reason in a
comment.

### Errors

- Signal a failure with an exception or an `Err`, never with null or a special return value.
- Catch an exception only where the code can do something about it. In C#, catch its specific type.
- Never leave a catch block empty.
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

## User interface

TypeScript owns the screen and the user interface's state, rules and commands. C# does the game work and never decides
what is on the screen. The desktop host does what only the desktop version needs, such as opening the window and
unpacking embedded files, so that no code is written twice.

Keep TypeScript's state and rules in modules separate from the drawing code, so that tests can run them without a page.
Logic code never touches a control, dialog or window: it takes its input as plain data and returns or reports its
result. Drawing code holds no rules, calculations or file work. It draws what the state describes, reports user actions
and owns browser behavior such as focus, pointer capture and control cleanup. Define each behavior in one place.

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

Work that can take longer than a moment, game work included, never blocks the page or the window. It reports progress
and results back, and only the page's main thread changes the DOM.
