# The rule of rust_rules.py for the cycles between the modules of a crate. It takes all files and yields the RustFile
# before the node. A module depends on another where its code names a path into it, in a use or in place, in the code
# that a macro takes too. A declaration of a module is no such path. An inline module counts as a part of its file. The
# files for each operating system count at once.
import collections

from rust_syntax import COMMENTS, USE, text_of

SOURCE = "/src/"
ROOTS = {("main",), ("lib",)}
NAMES = {"crate", "self", "super", "identifier", "type_identifier"}
SEPARATOR = "::"


# The folder of the crate that holds the file at the path, and the names of the modules down to that of the file, which
# are none for the root of the crate. A file outside of the source folder is a module without others.
def place(path):
    folder, _, inner = path.rpartition(SOURCE)
    names = tuple(inner.removesuffix(".rs").split("/"))
    return folder, () if names in ROOTS else names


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


# The first node of each module that names a path into another, by the two modules.
def dependencies(modules):
    found = {}

    for module, file in modules.items():
        uses = [use for clause in file.of(USE) for use in imported(clause.child_by_field_name("argument"), [])]

        for node, names in [*uses, *written(list(tokens(file.root)))]:
            other = target(names, holder_of(node, module), modules)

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


# No module depends on one that depends on it, directly or through others.
def module_cycle(files):
    crates = collections.defaultdict(dict)

    for file in files:
        folder, module = place(file.path)
        crates[folder][module] = file

    for modules in crates.values():
        found = dependencies(modules)

        for (module, other), node in found.items():
            if module in reached(other, found):
                yield modules[module], node, f"{shown(module)} depends on {shown(other)}"
