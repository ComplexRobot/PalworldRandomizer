# The rules of rust_rules.py for the types, the state, the errors and the functions of the Rust files. A rule that reads
# one file takes a RustFile and yields each node that breaks it, with the text of its report. changeable_static() and
# grouping_struct() take all files and yield the RustFile before the node.
from rust_syntax import ABOVE, COMMENTS, expression, format_names, last_name, parts, text_of, within

STRUCT = "struct_item"
TYPES = (STRUCT, "enum_item", "union_item", "type_item")
PUBLIC_TYPES = (*TYPES, "trait_item")

# The types of the standard library whose value changes through a shared reference.
CHANGEABLE = {
    "Cell", "OnceCell", "RefCell", "SyncUnsafeCell", "UnsafeCell", "Condvar", "Mutex", "Once", "OnceLock",
    "ReentrantLock", "RwLock", "AtomicBool", "AtomicI8", "AtomicI16", "AtomicI32", "AtomicI64", "AtomicIsize",
    "AtomicPtr", "AtomicU8", "AtomicU16", "AtomicU32", "AtomicU64", "AtomicUsize",
}

BINDING = "identifier"
# The nodes whose field pattern binds names.
BINDERS = ("parameter", "let_declaration", "for_expression", "let_condition", "match_arm")


# A file or an inline module holds one type with a pub at most.
def public_types(file):
    for holder in file.of("source_file", "mod_item"):
        body = holder.child_by_field_name("body") or holder
        types = [item for item in parts(body) if item.type in PUBLIC_TYPES
            and any(child.type == "visibility_modifier" for child in item.children)]

        if len(types) > 1:
            yield types[1], f"{len(types)} public types"


# The names of the types in the node.
def type_names(node):
    return {text_of(name) for name in within(node) if name.type == "type_identifier"}


# The names of the types whose value can change behind a shared reference: those of CHANGEABLE and each type of the
# files that holds one of them.
def changeable_types(files):
    held = [(text_of(item.child_by_field_name("name")), type_names(item)) for file in files for item in file.of(*TYPES)]
    found = set(CHANGEABLE)

    while added := {name for name, names in held if names & found} - found:
        found |= added
    return found


# No static can be assigned: none is mut, none has a type whose value can change behind a shared reference, and none is
# in a thread_local!.
def changeable_static(files):
    changeable = changeable_types(files)

    for file in files:
        for item in file.of("static_item"):
            if any(child.type == "mutable_specifier" for child in item.children) or (
                    type_names(item.child_by_field_name("type")) & changeable):
                yield file, item, f"static {text_of(item.child_by_field_name('name'))}"

        for macro in file.of("macro_invocation"):
            if last_name(macro.child_by_field_name("macro")) == "thread_local":
                yield file, macro, "thread_local!"


# No attribute path gives a module another file than the one its name asks for, also within a cfg_attr.
def module_path(file):
    for attribute in file.of("attribute_item"):
        item = attribute.next_named_sibling

        while item is not None and item.type in ABOVE:
            item = item.next_named_sibling

        if item is not None and item.type == "mod_item" and any(
                node.type == BINDING and node.text == b"path" and node.next_sibling is not None
                and node.next_sibling.type == "=" for node in within(attribute)):
            yield attribute, f"path of the module {text_of(item.child_by_field_name('name'))}"


# Whether the pattern matches an Err.
def matches_error(pattern):
    return any(node.type == "tuple_struct_pattern" and last_name(node.child_by_field_name("type")) == "Err"
        for node in within(pattern))


# Whether the code does nothing: it is (), an empty statement or a block of nothing else. A comment does nothing.
def does_nothing(node):
    code = expression(node)
    return code.type in ("unit_expression", "empty_statement") or (
        code.type == "block" and all(does_nothing(part) for part in parts(code)))


# No match arm and no if let drops an Err.
def dropped_error(file):
    for arm in file.of("match_arm"):
        if matches_error(arm.child_by_field_name("pattern")) and does_nothing(arm.child_by_field_name("value")):
            yield arm, "match arm that drops an Err"

    for condition in file.of("if_expression"):
        patterns = [node.child_by_field_name("pattern") for node in within(condition.child_by_field_name("condition"))
            if node.type == "let_condition"]

        if any(matches_error(pattern) for pattern in patterns) and (
                does_nothing(condition.child_by_field_name("consequence"))):
            yield condition, "if let that drops an Err"


# No function and no closure has a block without a statement or a comment.
def empty_function(file):
    for function in file.of("function_item", "closure_expression"):
        body = function.child_by_field_name("body")

        if body.type == "block" and not body.named_children:
            name = function.child_by_field_name("name")
            yield function, "closure" if name is None else text_of(name)


# Whether the type of an error is a text or (), which hold no cause.
def is_text(error):
    if error.type == "reference_type":
        error = error.child_by_field_name("type")
    return error.type == "unit_type" or last_name(error) in ("String", "str")


# No Result has a text or () as its error.
def text_error(file):
    for result in file.of("generic_type"):
        arguments = [node for node in result.child_by_field_name("type_arguments").named_children
            if node.type not in COMMENTS and node.type != "lifetime"]

        if last_name(result) == "Result" and len(arguments) > 1 and is_text(arguments[1]):
            yield result, f"Result with the error {text_of(arguments[1])}"


# No struct without fields only groups functions: when its impls hold functions, one of them takes self or one of the
# impls is of a trait.
def grouping_struct(files):
    impls = [impl for file in files for impl in file.of("impl_item")]

    for file in files:
        for struct in file.of(STRUCT):
            name = text_of(struct.child_by_field_name("name"))
            fields = struct.child_by_field_name("body")
            own = [impl for impl in impls if last_name(impl.child_by_field_name("type")) == name]
            functions = [item for impl in own for item in parts(impl.child_by_field_name("body"))
                if item.type == "function_item"]

            if (fields is None or not parts(fields)) and functions and not any(
                    impl.child_by_field_name("trait") for impl in own) and not any(map(takes_self, functions)):
                yield file, struct, f"struct {name}"


# Whether the function takes self, also with a type of its own, as in self: Rc<Self>.
def takes_self(function):
    return any(node.type == "self" for parameter in function.child_by_field_name("parameters").children
        for node in parameter.children)


# The number of the element that the code reads of the tuple that the identifier names, as 0 for pair.0, or None where
# it does anything else with the name. The arguments of a macro are tokens that follow one another.
def element(identifier):
    holder = identifier.parent
    number = None

    if holder.type == "field_expression":
        number = holder.child_by_field_name("field")
    elif holder.type == "token_tree" and identifier.next_sibling.type == ".":
        number = identifier.next_sibling.next_sibling
    return text_of(number) if number is not None and number.type == "integer_literal" else None


# The nodes in which the name that a let or a for binds can be read: the rest of the block, or the body of the loop.
def scope(binder):
    if binder.type == "for_expression":
        return list(within(binder.child_by_field_name("body")))
    return [node for part in parts(binder.parent) if part.start_byte >= binder.end_byte for node in within(part)]


# No let and no for binds a tuple to one name when the code only reads two or more of its elements by number.
def packed_tuple(file):
    for binder in file.of("let_declaration", "for_expression"):
        pattern = binder.child_by_field_name("pattern")

        if pattern.type == BINDING:
            nodes = scope(binder)
            elements = {element(node) for node in nodes if node.type == BINDING and node.text == pattern.text}

            if len(elements) > 1 and None not in elements and text_of(pattern) not in format_names(nodes):
                yield binder, f"tuple {text_of(pattern)}"


# The variables that the patterns among the nodes bind. An identifier with a capital in a pattern is a type or a case.
def variables(nodes):
    patterns = [node if node.type == "closure_parameters" else node.child_by_field_name("pattern")
        for node in nodes if node.type in (*BINDERS, "closure_parameters")]
    names = {text_of(node) for pattern in patterns if pattern is not None for node in within(pattern)
        if node.type in (BINDING, "shorthand_field_identifier")}
    return {name for name in names if not name[0].isupper()}


# The function that holds the node, or the file.
def function_of(node):
    while node.parent is not None and node.type != "function_item":
        node = node.parent
    return node


# No let names a closure that reads no variable of the function around it, since a function can take its place.
def named_closure(file):
    for binder in file.of("let_declaration"):
        closure = binder.child_by_field_name("value")

        if closure is not None and closure.type == "closure_expression":
            inside = list(within(closure))
            outside = [node for node in within(function_of(binder))
                if node.start_byte < closure.start_byte or node.end_byte > closure.end_byte]
            read = {text_of(node) for node in inside if node.type in (BINDING, "self")} | format_names(inside)

            if not read & {"self", *variables(outside)}:
                yield binder, f"closure {text_of(binder.child_by_field_name('pattern'))}"
