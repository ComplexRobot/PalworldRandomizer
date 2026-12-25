# The rules of rust_rules.py for attributes, also for those within a cfg_attr. Each rule takes a RustFile and yields
# each node that breaks it, with the text of its report.
from rust_syntax import ABOVE, IDENTIFIER, text_of, within

# The attributes that switch off the lints they name, whatever reason they give.
LINT_SWITCHES = ("allow", "expect")


# No attribute path gives a module another file than the one its name asks for, also within a cfg_attr.
def module_path(file):
    for attribute in file.of("attribute_item"):
        item = attribute.next_named_sibling

        while item is not None and item.type in ABOVE:
            item = item.next_named_sibling

        if item is not None and item.type == "mod_item" and any(
                node.type == IDENTIFIER and node.text == b"path" and node.next_sibling is not None
                and node.next_sibling.type == "=" for node in within(attribute)):
            yield attribute, f"path of the module {text_of(item.child_by_field_name('name'))}"


# No attribute switches off a lint or rustfmt, for the item below it or for the code around it.
def switched_off(file):
    names = [node for attribute in file.of("attribute") for node in within(attribute)
        if node.type == IDENTIFIER and node.next_sibling is not None]

    for name in names:
        follower = name.next_sibling

        if text_of(name) in LINT_SWITCHES and follower.type == "token_tree":
            yield name, f"attribute {text_of(name)}"
        elif name.text == b"rustfmt" and follower.type == "::" and follower.next_sibling.text == b"skip":
            yield name, "attribute rustfmt::skip"
