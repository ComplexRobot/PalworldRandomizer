# The syntax trees of the Rust files, as Tree-sitter reads them with the grammar that names.py uses, and what several
# rules of rust_rules.py read from them. Tree-sitter counts the rows of a file from 0.
import collections
import re
import string

import names

TREE = "tree"
GRAMMAR = names.Grammar(names.tree_sitter_rust.language(), f"(source_file) @{TREE}")

COMMENTS = {"line_comment", "block_comment"}
# What stands on the lines above a statement or an item and belongs to it.
ABOVE = {*COMMENTS, "attribute_item"}
NOT_PARTS = {*ABOVE, "inner_attribute_item", "label"}
USE = "use_declaration"

# The name of an argument that sets a width or a precision in the format of a placeholder, as in {text:>width$}.
FORMAT_ARGUMENT = re.compile(r"\w+(?=\$)")


# A Rust file with the nodes of its syntax tree by their type. Raises prose.Unreadable for a file with a syntax error.
class RustFile:
    def __init__(self, path, text):
        self.path = path
        self.lines = text.split("\n")
        [self.root] = GRAMMAR.captured(path, text)[TREE]
        self._nodes = collections.defaultdict(list)
        for node in within(self.root):
            self._nodes[node.type].append(node)

    # The nodes of the types, type by type and each type from the top of the file to its end.
    def of(self, *types):
        return [node for name in types for node in self._nodes[name]]

    def is_blank(self, row):
        return not self.lines[row].strip()

    # Whether only white space stands before the node on its first line.
    def starts_line(self, node):
        line = self.lines[node.start_point.row]
        return len(line) - len(line.lstrip()) == node.start_point.column


# The node and every node in it, each before the nodes in it and after those above it.
def within(node):
    pending = [node]
    while pending:
        found = pending.pop()
        yield found
        pending.extend(reversed(found.children))


# The last row of the node. A documentation comment ends at the start of the row below its text.
def last_row(node):
    end = node.end_point
    return end.row if end.column else end.row - 1


def text_of(node):
    return node.text.decode()


# The statements of a block or the items of a file or of a list of declarations.
def parts(node):
    return [child for child in node.named_children if child.type not in NOT_PARTS]


# The expression that a statement holds, or the statement itself when it is none of an expression.
def expression(statement):
    return statement.named_children[0] if statement.type == "expression_statement" else statement


# The last name of a path or of the type before type arguments, as Result of std::io::Result<T>.
def last_name(node):
    while node.type == "generic_type":
        node = node.child_by_field_name("type")
    name = node.child_by_field_name("name")
    return text_of(node if name is None else name)


# The string literals among the nodes that a macro or an attribute takes, each of which can be a format text.
def macro_texts(nodes):
    return [node for node in nodes
        if node.type in ("string_literal", "raw_string_literal") and node.parent.type == "token_tree"]


# The placeholders of a format text, each as what stands before its colon and what stands after it, and none for a text
# whose braces are no placeholders. The placeholders of Python have the same syntax.
def placeholders(literal):
    try:
        parsed = list(string.Formatter().parse(text_of(literal)))
    except ValueError:
        return []
    return [(argument, form) for _, argument, form, _ in parsed if argument is not None]


# The names that the format texts among the nodes read, as in {name} and {text:>width$}.
def format_names(nodes):
    found = [placeholder for literal in macro_texts(nodes) for placeholder in placeholders(literal)]
    return {argument.strip() for argument, _ in found} | {
        name for _, form in found for name in FORMAT_ARGUMENT.findall(form)}
