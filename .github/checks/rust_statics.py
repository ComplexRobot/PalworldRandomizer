# The rule of rust_rules.py for the state that a static holds. It takes all files and yields the RustFile and each node
# that breaks the rule, with the text of its report.
from rust_declarations import TYPE, TYPE_ITEMS
from rust_syntax import last_name, text_of, within

# The items that declare a type, which a trait does not.
TYPES = [item for item, kind in TYPE_ITEMS.items() if kind == TYPE]

# The types of the standard library whose value changes through a shared reference.
CHANGEABLE = {
    "Cell", "OnceCell", "RefCell", "SyncUnsafeCell", "UnsafeCell", "Condvar", "Mutex", "Once", "OnceLock",
    "ReentrantLock", "RwLock", "AtomicBool", "AtomicI8", "AtomicI16", "AtomicI32", "AtomicI64", "AtomicIsize",
    "AtomicPtr", "AtomicU8", "AtomicU16", "AtomicU32", "AtomicU64", "AtomicUsize",
}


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
