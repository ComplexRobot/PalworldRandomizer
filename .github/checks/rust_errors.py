# The rules of rust_rules.py for errors. Each rule takes a RustFile and yields each node that breaks it, with the text
# of its report.
import re

from rust_syntax import COMMENTS, IDENTIFIER, expression, last_name, parts, text_of, within

OK = "Ok"
ERR = "Err"

# The code that does nothing by itself, and the code that does nothing about an error when no part of it does.
NOTHING = ("unit_expression", "empty_statement")
HOLDERS = ("block", "else_clause", "return_expression", "break_expression", "continue_expression")

# The parts of a pattern that tell no value from another: these nodes, the _ and the names of variables.
UNSPECIFIC = {*COMMENTS, "mutable_specifier", "remaining_field_pattern"}
VARIABLE = re.compile(r"_|[a-z]\w*")


# The patterns within the pattern that match the case of a Result, which is OK or ERR.
def cases(pattern, case):
    return [node for node in within(pattern)
        if node.type == "tuple_struct_pattern" and last_name(node.child_by_field_name("type")) == case]


# Whether the pattern of an Err names the errors that it takes, as Err(RecvTimeoutError::Timeout) does.
def names_error(error):
    leaves = [part for held in error.named_children[1:] for part in within(held)
        if part.is_named and not part.children and part.type not in UNSPECIFIC]
    return any(leaf.type != IDENTIFIER or not VARIABLE.fullmatch(text_of(leaf)) for leaf in leaves)


# Whether the pattern takes an Err without naming the error.
def takes_any_error(pattern):
    return any(not names_error(error) for error in cases(pattern, ERR))


# Whether the code does nothing about an error: it is (), an empty statement or Ok(()), a return, a break or a continue
# without another value, or a block of nothing else. A comment does nothing.
def does_nothing(node):
    code = expression(node)

    if code.type == "call_expression" and last_name(code.child_by_field_name("function")) == OK:
        return all(map(does_nothing, parts(code.child_by_field_name("arguments"))))
    return code.type in NOTHING or (code.type in HOLDERS and all(map(does_nothing, parts(code))))


# The pattern of the match arm without its condition, and the condition, or None for an arm that has none.
def pattern_of(arm):
    pattern = arm.child_by_field_name("pattern")
    return pattern.children[0], pattern.child_by_field_name("condition")


# Whether the condition of a match arm reads a name of its pattern.
def reads(condition, pattern):
    if condition is None:
        return False
    read, bound = ({node.text for node in within(part) if node.type == IDENTIFIER} for part in (condition, pattern))
    return bool(read & bound)


# The arms of the match that do nothing about an Err. Such an arm takes an Err that neither its pattern nor its
# condition tells from others, or it takes every value that is left and no arm without a condition takes each Err.
def dropping_arms(match):
    arms = [(arm, *pattern_of(arm)) for arm in parts(match.child_by_field_name("body"))]
    has_result = any(cases(pattern, OK) or cases(pattern, ERR) for _, pattern, _ in arms)
    has_rest = has_result and not any(
        takes_any_error(pattern) and condition is None for _, pattern, condition in arms)
    return [arm for arm, pattern, condition in arms if does_nothing(arm.child_by_field_name("value")) and (
        (takes_any_error(pattern) and not reads(condition, pattern))
        or (has_rest and VARIABLE.fullmatch(text_of(pattern))))]


# The patterns of each let in the condition of the if or the while.
def let_patterns(holder):
    condition = holder.child_by_field_name("condition")
    terms = condition.children if condition.type == "let_chain" else [condition]
    return [term.child_by_field_name("pattern") for term in terms if term.type == "let_condition"]


# Whether the if or the while matches an Err and does nothing about it, or matches an Ok and has no else that does
# something about the Err. A while has no else.
def drops_error(holder):
    patterns = let_patterns(holder)
    body = holder.child_by_field_name("consequence") or holder.child_by_field_name("body")
    alternative = holder.child_by_field_name("alternative")
    return (any(cases(pattern, ERR) for pattern in patterns) and does_nothing(body)) or (
        any(cases(pattern, OK) and not cases(pattern, ERR) for pattern in patterns)
        and (alternative is None or does_nothing(alternative)))


# No match, no if let, no while let and no let with an else drops an Err.
def dropped_error(file):
    for match in file.of("match_expression"):
        for arm in dropping_arms(match):
            yield arm, "match arm that drops an Err"

    for holder in file.of("if_expression", "while_expression"):
        if drops_error(holder):
            yield holder, f"{holder.type.removesuffix('_expression')} let that drops an Err"

    for binder in file.of("let_declaration"):
        alternative = binder.child_by_field_name("alternative")

        if alternative is not None and cases(binder.child_by_field_name("pattern"), OK) and does_nothing(alternative):
            yield binder, "let with an else that drops an Err"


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
