# The rules of rust_rules.py for the layout of a Rust file. Each rule takes a RustFile and yields each node that breaks
# it, with the text of its report.
from rust_syntax import ABOVE, COMMENTS, USE, expression, last_row, macro_texts, parts, placeholders

# The expressions that open a block when they stand as a statement, with the words that name them.
OPENING = {
    "if_expression": "if",
    "match_expression": "match",
    "for_expression": "for",
    "while_expression": "while",
    "loop_expression": "loop",
    "unsafe_block": "unsafe",
    "async_block": "async",
    "const_block": "const",
    "block": "block",
}

FILE = "source_file"
# The items that may stand above a use: other uses and the declarations of modules and crates, which have no body.
ABOVE_USES = {USE, "mod_item", "extern_crate_declaration"}


# The word for a statement that opens a block, or None for any other statement.
def opening(statement):
    return OPENING.get(expression(statement).type)


# The first row of the comments and attributes on the lines directly above the statement, or of the statement itself,
# and whether an empty line parts the statement from the comment above it.
def top_of(file, statement):
    top = statement.start_point.row
    commented = False
    node = statement.prev_named_sibling

    while node is not None and node.type in ABOVE and file.starts_line(node) and last_row(node) == top - 1:
        top = node.start_point.row
        commented = commented or node.type in COMMENTS
        node = node.prev_named_sibling
    parted = not commented and node is not None and node.type in COMMENTS and file.starts_line(node)
    return top, parted


# What is wrong with the empty lines above the statement, or None. is_first tells whether it is the first of its block.
def fault_above(file, statement, is_first):
    word = opening(statement)

    if not word or not file.starts_line(statement):
        return None
    top, parted = top_of(file, statement)

    if parted:
        return f"{word} below an empty line that parts it from its comment"
    return None if is_first or file.is_blank(top - 1) else f"{word} without an empty line above it"


# Each statement that opens a block and starts its line has an empty line above it or above its comments and attributes,
# unless it is the first of its block, and no empty line between it and its comment. An if, a match or another block
# whose value goes to a let, a call or a return is no such statement, and neither is a let with an else.
def blank_before_block(file):
    for block in file.of("block"):
        for index, statement in enumerate(parts(block)):
            fault = fault_above(file, statement, index == 0)

            if fault:
                yield statement, fault


# Each statement below a statement that ends with a block, such as an if, a loop or a nested function, has an empty line
# between the two. A statement that opens a block itself is left to blank_before_block().
def blank_after_block(file):
    for block in file.of("block"):
        statements = parts(block)

        for above, statement in zip(statements, statements[1:]):
            ends_with_block = above.type == "function_item" or (opening(above) and above.children[-1].type != ";")

            if ends_with_block and not opening(statement) and not file.is_blank(last_row(above) + 1):
                yield statement, "statement without an empty line below the block above it"


# No line holds only an opening brace, except that of a bare block.
def brace_on_own_line(file):
    for brace in file.of("{"):
        block = brace.parent
        bare = block.type == "block" and block.parent.type in ("block", "expression_statement")

        if file.lines[brace.start_point.row].strip() == "{" and block.type != "token_tree" and not bare:
            yield brace, "opening brace on a line of its own"


# Each use stands at the top of its file or inline module, in one group without an empty line.
def use_placement(file):
    for use in file.of(USE):
        above = [item for item in parts(use.parent) if item.end_byte <= use.start_byte]
        at_top = use.parent.type in (FILE, "declaration_list") and all(
            item.type in ABOVE_USES and item.child_by_field_name("body") is None for item in above)

        if not at_top:
            yield use, "use below other code"
        elif any(item.type == USE for item in above) and (above[-1].type != USE or any(
                file.is_blank(row) for row in range(last_row(above[-1]) + 1, use.start_point.row))):
            yield use, "use apart from the use above it"


# Whether white space stands around the argument of a placeholder or at the end of its format. An argument is a name or
# a number, so that the braces of another text, such as JSON, are no placeholder.
def is_spaced(argument, form):
    name = argument.strip()
    return (name.isidentifier() or name.isdigit()) and (name != argument or form != form.rstrip())


# No placeholder of a format text, as in {name}, has a space within its braces.
def spaced_placeholder(file):
    for literal in macro_texts(file.of("string_literal", "raw_string_literal")):
        for argument, form in placeholders(literal):
            if is_spaced(argument, form):
                yield literal, f"space within the braces of {argument.strip()}"
