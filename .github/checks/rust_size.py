# The rules of rust_rules.py for the size of functions: their length and their nesting, which these rules judge as
# MethodLength.cs and Nesting.cs of the csharp-rules tool do, and functions without any code. Each rule takes a RustFile
# and yields each node that breaks it, with the text of its report.
from function_limits import MOST_LEVELS, MOST_LINES
from rust_syntax import NOT_PARTS, last_row, parts, text_of

# The parts of each expression or statement that put their statements one level down, by the names of their fields.
NESTING = {
    "if_expression": ("consequence", "alternative"),
    "match_expression": ("body",),
    "for_expression": ("body",),
    "while_expression": ("body",),
    "loop_expression": ("body",),
    "let_declaration": ("alternative",),
}


# The lines of each function count from its first modifier or its fn, below its attributes and its documentation
# comment, to its closing brace. A closure counts toward the function that holds it.
def function_length(file):
    for function in file.of("function_item"):
        lines = last_row(function) - function.start_point.row + 1

        if lines > MOST_LINES:
            yield function, f"{text_of(function.child_by_field_name('name'))} is {lines} lines"


# No function and no closure has a block without a statement or a comment.
def empty_function(file):
    for function in file.of("function_item", "closure_expression"):
        body = function.child_by_field_name("body")

        if body.type == "block" and not body.named_children:
            name = function.child_by_field_name("name")
            yield function, "closure" if name is None else text_of(name)


# Whether the child is a part of the node that puts its statements one level down. The if of an else if stays at the
# level of the first if of its chain.
def adds_level(node, child):
    if node.type == "if_expression" and node.parent.type == "else_clause":
        return False
    return any(node.child_by_field_name(field) == child for field in NESTING.get(node.type, ()))


# The if or the match that the block or the match arm is a branch of, or None.
def branched(node):
    if node.type == "match_arm":
        return node.parent.parent
    holder = node.parent

    if holder.type == "match_arm":
        return branched(holder)

    if holder.type == "else_clause":
        return holder.parent
    return holder if holder.type == "if_expression" else None


# Whether the value of an if or a match goes to other code, as that of ?: and of a switch expression in C#.
def is_value(node):
    holder = node.parent

    if holder.type == "else_clause":
        return is_value(holder.parent)

    if holder.type == "match_arm":
        return is_value(branched(holder))
    return holder.type not in ("block", "expression_statement")


# Whether the child is a statement: one that a block holds, or the expression of a match arm without a block. The value
# that a branch gives an if or a match whose value goes to other code is none.
def is_statement(node, child):
    if node.type not in ("block", "match_arm"):
        return False
    choice = branched(node)
    gives_value = choice is not None and is_value(choice)

    if node.type == "match_arm":
        return child == node.child_by_field_name("value") and child.type != "block" and not gives_value

    if not child.is_named or child.type in NOT_PARTS:
        return False
    ends_block = child == parts(node)[-1] and child.type not in ("expression_statement", "let_declaration")
    return not (gives_value and ends_block)


# Each statement within the node with its level. A statement directly in a function is at level 0. A closure or a nested
# function goes on from the level where it is written, and an unsafe or a bare block adds none.
def leveled(node, level):
    for child in node.children:
        inner = level + 1 if adds_level(node, child) else level

        if is_statement(node, child):
            yield child, inner
        yield from leveled(child, inner)


# No statement stands deeper than MOST_LEVELS.
def nesting(file):
    for statement, level in leveled(file.root, 0):
        if level > MOST_LEVELS:
            yield statement, f"level {level}"
