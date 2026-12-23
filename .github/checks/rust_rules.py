# Usage: python -B .github/checks/rust_rules.py, with the packages of writing.py from PyPI on the PYTHONPATH. Run it
# with -B, so that importing names.py writes no cache folder into the repo.
# Fails on each place in a Rust file of files.txt, the tracked files .gitattributes declares text, that breaks one of
# RULES, which judge the syntax tree of Tree-sitter. The code that a macro takes is no syntax tree but a list of tokens,
# so the rules read in it only what they name. Fails also when files.txt lists no Rust file and when a file has a syntax
# error.
import collections

import prose
import rust_layout
import rust_modules
import rust_size
import rust_structure
from file_kinds import RUST, has_extension
from report import at_line, exit_if_any, fail, report_any
from rust_syntax import RustFile
from text_files import ENCODING, LIST, text_files

# A rule: the function that takes the files and yields the file, the node and the text of each report, what breaks the
# rule and how to follow it.
Rule = collections.namedtuple("Rule", ("find", "what", "advice"))

PASSED = "No Rust file breaks a rule of rust_rules.py."


# The function of a rule that judges each file by itself with the check, which takes a file and yields nodes and texts.
def in_each(check):
    return lambda files: ((file, node, text) for file in files for node, text in check(file))


RULES = [
    Rule(in_each(rust_layout.blank_before_block), "statements that open a block without the empty line they need",
        "Put one empty line above the statement and above its comment, and none between the two."),
    Rule(in_each(rust_layout.blank_after_block), "statements right below a block", "Put an empty line above each."),
    Rule(in_each(rust_layout.brace_on_own_line), "opening braces on a line of their own",
        "Write the bounds of a where clause within the angle brackets, and name a long condition with a let."),
    Rule(in_each(rust_layout.use_placement), "use declarations outside the group at the top of their file",
        "Put every use below the mod declarations, without an empty line between them."),
    Rule(in_each(rust_layout.spaced_placeholder), "placeholders of a format text with a space within the braces",
        "Write {name}."),
    Rule(in_each(rust_size.function_length), "functions to split into functions of about 50 lines",
        "Count from the declaration through the closing brace, with empty lines and comments."),
    Rule(in_each(rust_size.nesting), "statements deeper than three levels",
        "Return early, or move the inner statements into a function."),
    Rule(in_each(rust_structure.public_types), "files with more than one public type",
        "Give each public type a file of its own."),
    Rule(rust_structure.changeable_static, "statics that can be assigned",
        "Keep the state in a value that the code which needs it takes."),
    Rule(in_each(rust_structure.module_path), "modules with an attribute path",
        "Name the file for its module and put it into the folder of the module above."),
    Rule(in_each(rust_structure.dropped_error), "places that drop an Err",
        "Handle the error, or return it with a question mark."),
    Rule(in_each(rust_structure.empty_function), "functions and closures with an empty block",
        "Remove each, or state in a comment what it does."),
    Rule(in_each(rust_structure.text_error), "results with a text or () as the error",
        "Return a type that implements Error."),
    Rule(rust_structure.grouping_struct, "structs without fields that only group functions",
        "Write the functions into the module, without the struct."),
    Rule(in_each(rust_structure.packed_tuple), "tuples read only by the numbers of their elements",
        "Bind a name to each element, as in let (first, second) = pair."),
    Rule(in_each(rust_structure.named_closure), "named closures that read no variable around them",
        "Write a function."),
    Rule(rust_modules.module_cycle, "dependencies in a cycle of modules",
        "Move what both modules need into a module that depends on neither."),
]


# The files at the paths. Fails when Tree-sitter finds a syntax error in one.
def read(paths):
    files = []
    for path in paths:
        with open(path, encoding=ENCODING) as source:
            try:
                files.append(RustFile(path, source.read()))
            except prose.Unreadable as problem:
                fail(str(problem))
    return files


# A line for each place in the files that breaks the rule.
def reports(rule, files):
    return [at_line(file.path, node.start_point.row + 1, text) for file, node, text in rule.find(files)]


def main():
    files = read(path for path in text_files() if has_extension(path, RUST))
    if not files:
        fail(f"{LIST} lists no Rust file")
    print(f"{len(files)} Rust files checked with {len(RULES)} rules.")
    exit_if_any([report_any(reports(rule, files), rule.what, rule.advice) for rule in RULES])
    print(PASSED)


if __name__ == "__main__":
    main()
