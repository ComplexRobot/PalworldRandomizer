# The names that a Rust file declares, for rust_names.py: the query of Tree-sitter that captures them, the kind of
# declaration of each and the names that a declaration only takes over. The names of items, such as functions, types and
# constants, of fields, parameters, generic parameters, lifetimes and labels are declared names, and so are the aliases
# of use and the names that patterns bind. Tree-sitter reads no declaration inside the call or the body of a macro. The
# rules of rust_rules.py take the kinds of types and the public types from here.
#
# Rust or a library dictates these names, which are no declared names: main in the files that Rust starts at, the
# members of an impl of a trait, which the trait declares, and the items of an extern block. A trait of the repo gives
# the names of its members where it declares them.
#
# In a pattern that may fail to match, such as that of a match arm, a name that stands alone either binds a variable or
# names a constant. It names a constant when the file declares a constant or a struct without fields of that name or
# imports the name, or when it is None, and it binds a variable otherwise.
import os

from rust_syntax import parts, text_of

# The kinds of declaration. As in C#, a constant and a static count as fields, except inside a function, where they are
# locals. Only pub makes a field public, because pub(crate) is what C# calls internal. The fields of an enum case and
# the constants of a trait take no pub and are public. A variable is a loop counter when a for loop over a range binds
# it, a pattern variable when a pattern that may fail to match binds it, and a local otherwise.
TYPE = "type"
TRAIT = "trait"
ENUM_CASE = "enum case"
TYPE_PARAMETER = "type parameter"
CONSTANT_PARAMETER = "constant parameter"
LIFETIME = "lifetime"
FUNCTION = "function"
MODULE = "module"
MACRO = "macro"
ALIAS = "alias"
PUBLIC_FIELD = "public field"
PRIVATE_FIELD = "private field"
LOCAL = "local"
PARAMETER = "parameter"
LAMBDA_PARAMETER = "lambda parameter"
LOOP_COUNTER = "loop counter"
PATTERN_VARIABLE = "pattern variable"
LABEL = "label"

# The node types of Tree-sitter whose field name holds the name that they declare: the types and traits, all items of
# one kind each, and the fields and constants.
TYPE_ITEMS = {"struct_item": TYPE, "enum_item": TYPE, "union_item": TYPE, "type_item": TYPE, "trait_item": TRAIT}
ITEMS = {
    **TYPE_ITEMS,
    "associated_type": TYPE,
    "enum_variant": ENUM_CASE,
    "type_parameter": TYPE_PARAMETER,
    "const_parameter": CONSTANT_PARAMETER,
    "function_item": FUNCTION,
    "function_signature_item": FUNCTION,
    "mod_item": MODULE,
    "macro_definition": MACRO,
}
FIELDS = ("field_declaration", "const_item", "static_item")

# The kinds of the names whose parent node is no item and no pattern.
PLAIN_PARENTS = {"use_as_clause": ALIAS, "lifetime": LIFETIME, "label": LABEL}

# The node types of the patterns that hold other patterns: those of which every identifier binds a name, and the
# others.
BINDING_PATTERNS = ("tuple_pattern", "slice_pattern", "reference_pattern", "ref_pattern", "mut_pattern",
    "captured_pattern", "or_pattern")
PATTERNS = {*BINDING_PATTERNS, "tuple_struct_pattern", "struct_pattern", "field_pattern"}
LABELED = ("loop_expression", "while_expression", "for_expression", "block")

# The capture of the declared names, and that of the names that stand for a constant in a pattern.
NAME = "name"
IN_SCOPE = "in_scope"

# The mark before a name that is also a keyword, which is no part of the name.
RAW_NAME = "r#"

# The query for the declared names, which it captures as NAME, and for the names of IN_SCOPE. The first identifier of a
# pattern of a tuple struct is the type, and an identifier after the pattern of a match arm is its condition.
QUERY = f"""
    {" ".join(f"({item} name: _ @name)" for item in (*ITEMS, *FIELDS))}
    {" ".join(f"({pattern} (identifier) @name)" for pattern in BINDING_PATTERNS)}
    {" ".join(f"({labeled} (label (identifier) @name))" for labeled in LABELED)}
    [(parameter pattern: (identifier) @name) (closure_parameters (identifier) @name)
        (let_declaration pattern: (identifier) @name) (let_condition pattern: (identifier) @name)
        (for_expression pattern: (identifier) @name) (match_pattern . (identifier) @name)
        (tuple_struct_pattern type: _ (identifier) @name) (field_pattern pattern: (identifier) @name)
        (field_pattern name: (shorthand_field_identifier) @name)]
    [(lifetime_parameter name: (lifetime (identifier) @name)) (for_lifetimes (lifetime (identifier) @name))
        (use_as_clause alias: (identifier) @name)]
    [(source_file (const_item name: (identifier) @{IN_SCOPE})) (block (const_item name: (identifier) @{IN_SCOPE}))
        (source_file (struct_item name: (type_identifier) @{IN_SCOPE} !body))
        (use_declaration argument: (scoped_identifier name: (identifier) @{IN_SCOPE}))
        (use_list (identifier) @{IN_SCOPE}) (use_list (scoped_identifier name: (identifier) @{IN_SCOPE}))
        (use_as_clause alias: (identifier) @{IN_SCOPE})]
"""

# The function that Rust starts at and the files in which it does, the name that binds nothing and the constant that
# every file has in scope.
MAIN = b"main"
MAIN_FILES = {"main.rs", "build.rs"}
DISCARD = b"_"
NONE = b"None"

PUBLIC = b"pub"
# The methods that turn a range into another sequence of numbers to count with.
COUNTING_METHODS = {b"rev", b"step_by"}


# Whether Rust starts at the file at the path, which gives the file its name.
def is_main_file(path):
    return os.path.basename(path) in MAIN_FILES


# The types and traits directly in the file or the body of a module that have a pub of any kind, also a pub(crate).
def public_types(holder):
    return [item for item in parts(holder) if item.type in TYPE_ITEMS
        and any(child.type == "visibility_modifier" for child in item.children)]


# Whether the item is marked as public to every crate.
def is_public(item):
    return any(child.type == "visibility_modifier" and child.text == PUBLIC for child in item.children)


# The node of the impl, the trait, the extern block or the module that holds the item, or None for any other item.
def owner(item):
    return item.parent.parent if item.parent.type == "declaration_list" else None


# The kind of a field, a constant or a static.
def field_kind(item):
    if item.parent.type == "block":
        return LOCAL
    holder = owner(item) or item.parent.parent
    always_public = holder is not None and holder.type in ("trait_item", "enum_variant")
    return PUBLIC_FIELD if always_public or is_public(item) else PRIVATE_FIELD


# Whether a for loop over the value counts: the value is a range, also in reverse or with a step.
def is_range(value):
    if value.type == "parenthesized_expression":
        return is_range(value.named_children[0])

    if value.type == "call_expression":
        called = value.child_by_field_name("function")
        method = called.child_by_field_name("field")
        return method is not None and method.text in COUNTING_METHODS and is_range(called.child_by_field_name("value"))
    return value.type == "range_expression"


# The kind of a name that a pattern binds, by the node that holds the whole pattern. A let with an else has a pattern
# that may fail to match.
def binding_kind(name):
    holder = name.parent

    while holder.type in PATTERNS:
        holder = holder.parent

    if "closure_parameters" in (holder.type, holder.parent.type):
        return LAMBDA_PARAMETER

    if holder.type == "parameter":
        return PARAMETER

    if holder.type in ("match_pattern", "let_condition") or holder.child_by_field_name("alternative") is not None:
        return PATTERN_VARIABLE
    counts = name.parent.type == "for_expression" and is_range(holder.child_by_field_name("value"))
    return LOOP_COUNTER if counts else LOCAL


# The kind of declaration of a captured name.
def kind(name):
    item = name.parent

    if item.type in FIELDS:
        return field_kind(item)
    return ITEMS.get(item.type) or PLAIN_PARENTS.get(item.type) or binding_kind(name)


# Whether Rust or a library dictates the name in the file at the path.
def is_dictated(name, path):
    item = name.parent

    if name.text == MAIN and item.type == "function_item" and item.parent.type == "source_file":
        return is_main_file(path)
    holder = owner(item)
    return holder is not None and (
        holder.type == "foreign_mod_item" or holder.child_by_field_name("trait") is not None)


# Whether the captured name is one that the file at the path declares, where in_scope holds the captures of IN_SCOPE.
def declares(name, path, in_scope):
    if name.text == DISCARD or is_dictated(name, path):
        return False
    constants = {NONE, *(constant.text for constant in in_scope)}
    return name.text not in constants or kind(name) != PATTERN_VARIABLE


# The names that the file declares, each as the line it starts on, its kind and its text.
def declared_names(file):
    captures = file.captured(QUERY)
    in_scope = captures.get(IN_SCOPE, [])
    return [(name.start_point.row + 1, kind(name), text_of(name).removeprefix(RAW_NAME))
        for name in captures.get(NAME, []) if declares(name, file.path, in_scope)]
