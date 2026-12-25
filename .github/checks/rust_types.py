# The rules of rust_rules.py for the types that the Rust files declare. second_public_type() takes a RustFile and yields
# each node that breaks it, with the text of its report. grouping_struct() takes all files and yields the RustFile
# before the node.
from rust_declarations import public_types
from rust_syntax import last_name, parts, text_of


# A file or an inline module holds one type with a pub at most.
def second_public_type(file):
    for holder in file.of("source_file", "mod_item"):
        types = public_types(holder.child_by_field_name("body") or holder)

        if len(types) > 1:
            yield types[1], f"{len(types)} public types"


# No struct without fields only groups functions: when its impls hold functions, one of them takes self or one of the
# impls is of a trait.
def grouping_struct(files):
    impls = [impl for file in files for impl in file.of("impl_item")]

    for file in files:
        for struct in file.of("struct_item"):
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
