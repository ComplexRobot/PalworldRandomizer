# The rules of rust_rules.py for the values that a let or a for binds to a name. Each rule takes a RustFile and yields
# each node that breaks it, with the text of its report.
from rust_syntax import IDENTIFIER, format_names, parts, text_of, within

# The nodes whose field pattern binds names.
BINDERS = ("parameter", "let_declaration", "for_expression", "let_condition", "match_arm")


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

        if pattern.type == IDENTIFIER:
            nodes = scope(binder)
            elements = {element(node) for node in nodes if node.type == IDENTIFIER and node.text == pattern.text}

            if len(elements) > 1 and None not in elements and text_of(pattern) not in format_names(nodes):
                yield binder, f"tuple {text_of(pattern)}"


# The variables that the patterns among the nodes bind. An identifier with a capital in a pattern is a type or a case.
def variables(nodes):
    patterns = [node if node.type == "closure_parameters" else node.child_by_field_name("pattern")
        for node in nodes if node.type in (*BINDERS, "closure_parameters")]
    names = {text_of(node) for pattern in patterns if pattern is not None for node in within(pattern)
        if node.type in (IDENTIFIER, "shorthand_field_identifier")}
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
            read = {text_of(node) for node in inside if node.type in (IDENTIFIER, "self")} | format_names(inside)

            if not read & {"self", *variables(outside)}:
                yield binder, f"closure {text_of(binder.child_by_field_name('pattern'))}"
