# The rules of rust_rules.py for the crates and for the cycles between their modules. Both take all files and yield the
# RustFile before the node. A module depends on another where its code names a path into it, in a use or in place, in
# the code that a macro takes too. A declaration of a module is no such path. An inline module counts as a part of its
# file. The files for each operating system count at once. A module that a crate declares without a file in its folder
# depends on nothing here, as those of the desktop host in its tests, which its own crate shows.
import collections
import pathlib

from rust_syntax import COMMENTS, USE, text_of

# The names of the file at the root of a crate: the tests of the desktop host, a library and a program. A program beside
# a library is a crate of its own, which reaches the library by its name, so the library comes first and the program
# then counts as a module without a user.
ROOTS = ("HostTests.rs", "NativePart.rs", "lib.rs", "main.rs")
NAMES = {"crate", "self", "super", "identifier", "type_identifier"}
SEPARATOR = "::"


# The path of the file at the root of each crate, by its folder.
def roots(paths):
    found = {}

    for path in map(pathlib.PurePosixPath, paths):
        if path.name in ROOTS:
            found[path.parent] = min(path, found.get(path.parent, path), key=lambda root: ROOTS.index(root.name))
    return found


# The folder of the crate that holds the file at the path, which is the nearest one with a root, and the names of the
# modules down to that of the file, which are none for the root of the crate. Returns None for a file outside of each
# crate.
def place(path, crate_roots):
    path = pathlib.PurePosixPath(path)
    folder = next((folder for folder in path.parents if folder in crate_roots), None)

    if folder is None:
        return None
    return folder, () if path == crate_roots[folder] else path.relative_to(folder).with_suffix("").parts


# Each file with what place returns for it.
def placed(files):
    crate_roots = roots(file.path for file in files)
    return [(file, place(file.path, crate_roots)) for file in files]


# The nodes without a node in them, in their order, except those of a use.
def tokens(node):
    if node.type != USE:
        if not node.children:
            yield node

        for child in node.children:
            yield from tokens(child)


# The names that a clause of a use imports, each as the clause that ends in it and the names of its whole path.
def imported(clause, above):
    if clause.type == "use_list":
        for child in clause.named_children:
            yield from imported(child, above)
    elif clause.type == "scoped_use_list":
        path = clause.child_by_field_name("path")
        yield from imported(clause.child_by_field_name("list"), above if path is None else [*above, *names_in(path)])
    elif clause.type == "use_as_clause":
        yield from imported(clause.child_by_field_name("path"), above)
    elif clause.type not in COMMENTS:
        yield clause, [*above, *names_in(clause)]


# The names that stand in the path, in their order.
def names_in(path):
    return [text_of(token) for token in tokens(path) if token.type in NAMES]


# The paths of two names or more that the tokens hold, each as its first token and its names.
def written(found):
    for index, token in enumerate(found):
        if token.type in NAMES and (index == 0 or found[index - 1].type != SEPARATOR):
            end = index + 1

            while end + 1 < len(found) and found[end].type == SEPARATOR and found[end + 1].type in NAMES:
                end += 2

            if end > index + 1:
                yield token, [text_of(name) for name in found[index:end:2]]


# The names of the modules down to the one that holds the node, inline modules in the file included.
def holder_of(node, module):
    inline = []

    while node.parent is not None:
        node = node.parent

        if node.type == "mod_item":
            inline.insert(0, text_of(node.child_by_field_name("name")))
    return (*module, *inline)


# The module among the modules that the names lead into from the holder, or None for the path of another crate.
def target(names, holder, modules):
    if names[0] == "crate":
        found = ()
    elif names[0] in ("self", "super") or (*holder, names[0]) in modules:
        found = holder
    else:
        return None

    for name in names:
        if name == "super":
            found = found[:-1]
        elif (*found, name) in modules:
            found = (*found, name)
        elif name not in ("crate", "self"):
            break

    while found not in modules and found:
        found = found[:-1]
    return found if found in modules else None


# The modules that the file of the module declares, each of which has a file of its own.
def declared(file, module):
    return [(*holder_of(node, module), text_of(node.child_by_field_name("name"))) for node in file.of("mod_item")
        if node.child_by_field_name("body") is None]


# The first node of each module that names a path into another, by the two modules.
def dependencies(modules):
    known = {*modules, *(name for module, file in modules.items() for name in declared(file, module))}
    found = {}

    for module, file in modules.items():
        uses = [use for clause in file.of(USE) for use in imported(clause.child_by_field_name("argument"), [])]

        for node, names in [*uses, *written(list(tokens(file.root)))]:
            other = target(names, holder_of(node, module), known)

            if other not in (None, module):
                found.setdefault((module, other), node)
    return found


# The modules that a chain of dependencies leads to from the module.
def reached(module, found):
    reach = set()
    pending = {module}

    while pending:
        pending = {other for source, other in found if source in pending} - reach
        reach |= pending
    return reach


# The module as a report names it.
def shown(module):
    return SEPARATOR.join(module) or "crate"


# Each file belongs to a crate, because module_cycle cannot judge it otherwise.
def outside_crate(files):
    for file, found in placed(files):
        if found is None:
            yield file, file.root, "neither its folder nor one above it holds the root of a crate"


# No module depends on one that depends on it, directly or through others. Leaves a file outside of each crate to the
# rule above.
def module_cycle(files):
    crates = collections.defaultdict(dict)

    for file, found in placed(files):
        if found is not None:
            folder, module = found
            crates[folder][module] = file

    for modules in crates.values():
        found = dependencies(modules)

        for (module, other), node in found.items():
            if module in reached(other, found):
                yield modules[module], node, f"{shown(module)} depends on {shown(other)}"
