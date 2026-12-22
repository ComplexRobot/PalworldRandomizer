# Reads the names that the tracked files declare and the text of their string literals, for the check American
# spelling of writing.py, and the declared names with the kinds of their declarations, for abbreviations.py. Reads the
# files that prose.py reads, and leaves out the same license files and the lockfiles, which npm and Cargo generate.
#
# A declared name is a name that a declaration in the file introduces, in the file's own language. A name that the file
# only uses is not read as a declared name, such as a method that a call names or a key that a framework defines. The
# rule names of the csharp-rules tool reads the C# files with Roslyn. The ast module of Python reads the declared names
# of the Python files, and Tree-sitter reads their string literals and both the names and the string literals of
# JavaScript, TypeScript, shell and CSS. Tree-sitter reads each identifier key of a JavaScript or TypeScript object
# literal and each shorthand name of a destructuring pattern of either as a string literal, because an outside API
# defines many of these keys, except a key of OUTSIDE_KEYS, which a named outside package requires. In TypeScript, the
# names of the members of classes, interfaces and object types are declared names, as are the names of the types and the
# other declarations that TYPESCRIPT_QUERY lists, and a template literal type and the text between two tags of JSX are
# string literals. Tree-sitter also reads the ids that HTML declares, every other attribute value of HTML as a string
# literal, the Name, x:Name and x:Key values of AXAML, every string of JSON, the keys and the values, and every string
# of TOML. In Rust it reads the names of the items, such as functions, types, fields and constants, the names that
# patterns bind and the string literals. In the XML of MSBuild, the solution and the manifest, Tree-sitter reads the
# name of each element as a declared name, which takes in the names that the SDK and Windows define, and each attribute
# value and each element text as a string literal. In shell, the variables that read, mapfile, readarray and printf -v
# assign are declared names, and each word without quotes that a command takes as an argument is a string literal,
# except an option and a declared name. PyYAML reads the YAML files: every scalar value is a string literal, and a
# workflow declares the ids of its jobs and steps and the names of its inputs, outputs and matrix variables. The other
# file types that prose.py reads give no text: Markdown, plain text and the Git and EditorConfig files have no string
# literals.
#
# An environment variable that a shell script or the env of a workflow assigns is a declared name only when a file of
# the repo reads it from the environment, and is otherwise declared outside the repo, such as DISPLAY. Python reads
# it with os.environ or os.getenv, C# with GetEnvironmentVariable and a workflow with the context env. A shell
# script, or the script of a step of a workflow that bash or sh runs, reads it from the environment where the script
# reads it before the end of its first assignment in the script or never assigns it, in an expansion, in an arithmetic
# expression or with the test -v. In a shell script, a variable that the script exports or assigns for one command is
# an environment variable.
#
# Each name, each string literal and each regex pattern becomes a text, a triple of the path, the line it starts on and
# its text. A string literal keeps its line breaks, and an interpolation and a URL in it become code, as in prose.py.
# Its text is the one its language reads: each escape that its kind of string takes stands for the text it gives, a
# line break in that text becomes a space, and a backslash that starts no such escape stays, as in \c of Python. A
# string that takes no escapes keeps each backslash: a Python string with an r prefix, a shell string in single quotes
# or a heredoc with a quoted delimiter, a JavaScript or TypeScript template that String.raw tags and a YAML scalar that
# is plain, in single quotes or a block. The rule names gives the C# texts as Roslyn reads them. HTML and XML keep
# their character references as written.
#
# A regex pattern is a string that the code passes as the pattern to a function of the module re of Python, a
# JavaScript or TypeScript regex literal or a string passed to RegExp, the regex of a bash test with =~ and, from the
# rule names, a C# string that a Regex or a GeneratedRegex attribute takes as its pattern. In a regex pattern each
# REGEX_ESCAPE is code as well, so \b, \d, \w and \s separate the words before and after them.
#
# Prints the counts of each language and the environment variables read and skipped. Fails when Tree-sitter, one of
# its grammars or PyYAML is not installed, when files.txt lists no file, when a file type has no reader, when a file
# has a syntax error, when the csharp-rules tool fails or hands over no text for a C# file and when no name or string
# literal is read.
import ast
import collections
import functools
import json
import math
import re
import string
import sys

import prose
import report
from file_kinds import CARGO_LOCKFILE, NPM_LOCKFILE

try:
    import tree_sitter_bash
    import tree_sitter_css
    import tree_sitter_html
    import tree_sitter_javascript
    import tree_sitter_json
    import tree_sitter_python
    import tree_sitter_rust
    import tree_sitter_toml
    import tree_sitter_typescript
    import tree_sitter_xml
    import yaml
    from tree_sitter import Language, Parser, Query, QueryCursor
except ModuleNotFoundError as missing:
    report.not_installed(missing)

URL = re.compile(prose.URL)
WORKFLOWS = ".github/workflows/"

# The kinds of text that a reader finds: a declared name, a string literal, a regex pattern, an environment variable
# that the file assigns and one that it reads from the environment. The Tree-sitter queries capture the texts of each
# kind but VARIABLE under the name of the kind. The shell query also captures as EXPORTED the variables that the
# script exports or assigns for one command, and shell_texts() gives the kind VARIABLE to each declared name among
# them.
NAME = "name"
STRING = "string"
PATTERN = "pattern"
VARIABLE = "variable"
READ = "read"
KINDS = (NAME, STRING, PATTERN, VARIABLE, READ)
EXPORTED = "exported"
# The capture of the JavaScript and TypeScript queries for an identifier key of an object literal, which is a string
# literal unless OUTSIDE_KEYS holds it.
KEY = "key"

# The identifier keys of object literals that an outside package requires, each with the package and what in it
# defines the key. Each is read as no text where it is such a key, and as a string literal anywhere else. The keys are
# keyword arguments, which this module reads as no text, as it reads no other name that a file only uses.
OUTSIDE_KEYS = dict(
    prev="@stylistic/eslint-plugin, an option of the rule padding-line-between-statements",
)

# A text that a reader finds: the line it starts on, its text and, for a declared name, the kind of its declaration,
# which is None for every other text. The kind of a C# name is the one that the rule names hands over, of a Python name
# the type of the node of the ast module that declares it and of an AXAML name the attribute that holds it. A
# JavaScript or TypeScript name has the kind CONSTANT when a const declaration binds it and it has no lowercase letter,
# as in MAX_RELOADS, the name of a TypeScript interface has the kind INTERFACE, which is the kind that the rule names
# gives a C# interface, and the other JavaScript and TypeScript names have the kind NAME. The other names have the kind
# NAME, because their readers tell no kinds apart.
Found = collections.namedtuple("Found", ("line", "text", "declaration"), defaults=(None,))

# The node types of Tree-sitter that a string literal holds as code: interpolations and expansions.
CODE_NODES = {
    "interpolation",
    "template_substitution",
    "template_type",
    "simple_expansion",
    "expansion",
    "command_substitution",
    "arithmetic_expansion",
    "process_substitution",
}

# The keys of a workflow whose mapping declares its keys: job ids, environment variables, inputs, outputs and matrix
# variables. The keys include and exclude of a matrix hold lists of combinations, whose keys are matrix variables too.
# The key id of a step declares its value, and the key run holds a script. The key shell of a step and the key shell
# under defaults and run of a job or of the workflow set the shell of the script, which is bash when none sets it.
# Tree-sitter parses the scripts of bash and sh, with or without arguments after the shell.
ENV = "env"
MATRIX = "matrix"
MATRIX_LISTS = {"include", "exclude"}
WORKFLOW_DECLARING = {"jobs", ENV, "inputs", "outputs", MATRIX, *MATRIX_LISTS}
STEP_ID = "id"
RUN = "run"
SHELL_KEY = "shell"
DEFAULTS = "defaults"
DEFAULT_SHELL = "bash"
PARSED_SHELLS = {"bash", "sh"}

# An expression of a workflow, which a script holds as a word of PLACEHOLDER characters of the same length, so that its
# line breaks and the lines and columns after it stay, and an environment variable that a value of a workflow reads
# through the context env.
EXPRESSION = re.compile(r"\$\{\{.*?\}\}", re.DOTALL)
PLACEHOLDER = "_"
ENV_CONTEXT = re.compile(r"\benv\.(\w+)")

# The accesses of Python that read an environment variable by its name: a subscript of the first and a call of the
# others.
ENVIRON = "os.environ"
ENVIRONMENT_GETTERS = {"os.environ.get", "os.getenv"}


# An escape of a regex pattern: a backslash and the character after it, which the regex syntax of Python, .NET,
# JavaScript and bash reads as one, such as \b or \d.
REGEX_ESCAPE = re.compile(r"\\.", re.DOTALL)


# The escapes that a kind of string literal takes: the pattern that finds each escape and the function that gives the
# text an escape stands for.
class Escapes:
    def __init__(self, pattern, value):
        self._pattern = re.compile(pattern, re.DOTALL)
        self._value = value

    # The text with each escape as the text it stands for, in which a line break becomes a space. The line breaks of
    # the escape itself stay, so that the lines of the text stay those of the file.
    def decoded(self, text):
        return self._pattern.sub(
            lambda escape: self._value(escape.group()).replace("\n", " ") + "\n" * escape.group().count("\n"), text)


# The escapes of a Python bytes literal and of a Python string literal, which also takes \N, \u and \U, as Python reads
# them.
PYTHON_BYTES_ESCAPE = r"\\(?:\n|[\\'\"abfnrtv]|[0-7]{1,3}|x[0-9a-fA-F]{2})"
PYTHON_BYTES = Escapes(PYTHON_BYTES_ESCAPE, lambda escape: ast.literal_eval(f'b"{escape}"').decode("latin-1"))
PYTHON_STRING = Escapes(
    rf"{PYTHON_BYTES_ESCAPE}|\\(?:N\{{[^}}]+\}}|u[0-9a-fA-F]{{4}}|U[0-9a-fA-F]{{8}})",
    lambda escape: ast.literal_eval(f'"{escape}"'),
)


# The escapes that a Python string literal takes by its prefix: none with r, and those of bytes with b.
def python_escapes(node):
    prefix = node.child(0).text.decode().lower()
    return None if "r" in prefix else PYTHON_BYTES if "b" in prefix else PYTHON_STRING


# The text that an escape of JavaScript without a hexadecimal or octal code gives: a control character for some
# letters, nothing for a line break and the character itself for any other.
JAVASCRIPT_CHARACTERS = {
    "b": "\b",
    "f": "\f",
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "v": "\v",
    "\n": "",
    "\r": "",
    "\r\n": "",
    "\u2028": "",
    "\u2029": "",
}


# The text of an escape of a JavaScript string or template: a hexadecimal or octal code, or a character.
def javascript_escape(escape):
    body = escape[1:]
    if body[0] in "xu" and len(body) > 1:
        return chr(int(body[1:].strip("{}"), 16))
    if body[0] in string.octdigits:
        return chr(int(body, 8))
    return JAVASCRIPT_CHARACTERS.get(body, body)


JAVASCRIPT_ESCAPES = Escapes(
    r"\\(?:x[0-9a-fA-F]{2}|u\{[0-9a-fA-F]+\}|u[0-9a-fA-F]{4}|[0-3][0-7]{0,2}|[4-7][0-7]?|\r\n|.)", javascript_escape)
RAW_TAG = b"String.raw"
# The node types of JavaScript and TypeScript whose text takes no escapes.
PLAIN_NODES = {"regex_pattern", "jsx_text"}


# The escapes that a JavaScript or TypeScript text takes: none in a node of PLAIN_NODES and in a template that
# String.raw tags.
def javascript_escapes(node):
    tag = node.parent.child_by_field_name("function") if node.parent.type == "call_expression" else None
    return None if node.type in PLAIN_NODES or (tag and tag.text == RAW_TAG) else JAVASCRIPT_ESCAPES


# The text of an escape of shell in double quotes or in a heredoc: the character after the backslash, or nothing for a
# line break.
def shell_quoted(escape):
    return escape[1:].replace("\n", "")


# The escapes of shell. In double quotes and in a heredoc whose delimiter has no quotes, a backslash escapes $, ` and
# \ and removes a line break after it, and in double quotes it also escapes ". In a word without quotes it escapes
# every character. A string $'...' takes the escapes of C.
SHELL_DOUBLE_QUOTED = Escapes(r'\\[$`"\\\n]', shell_quoted)
SHELL_HEREDOC = Escapes(r"\\[$`\\\n]", shell_quoted)
SHELL_WORD = Escapes(r"\\.", shell_quoted)
# The masks that bash applies in a string $'...': it keeps the low byte of the code of an octal escape, and \c gives the
# character whose code is the five low bits of the code of the character after it.
LOW_BYTE = 0xFF
CONTROL_BITS = 0x1F
ANSI_C_CHARACTERS = {
    "a": "\a",
    "b": "\b",
    "e": "\x1b",
    "E": "\x1b",
    "f": "\f",
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "v": "\v",
}


# The text of an escape of a string $'...': a hexadecimal or octal code, a control character or a character.
def ansi_c_escape(escape):
    body = escape[1:]
    if body[0] in "xuU":
        return chr(int(body[1:], 16))
    if body[0] in string.octdigits:
        return chr(int(body, 8) & LOW_BYTE)
    if body[0] == "c":
        return chr(ord(body[1]) & CONTROL_BITS)
    return ANSI_C_CHARACTERS.get(body, body)


ANSI_C = Escapes(
    r"\\(?:[abeEfnrtv\\'\"?]|[0-7]{1,3}|x[0-9a-fA-F]{1,2}|u[0-9a-fA-F]{1,4}|U[0-9a-fA-F]{1,8}|c.)", ansi_c_escape)
WORD = "word"
SHELL_ESCAPES = {"string": SHELL_DOUBLE_QUOTED, "ansi_c_string": ANSI_C, WORD: SHELL_WORD}
QUOTED_DELIMITER = re.compile(r"['\"\\]")


# The escapes that a shell text takes by its kind: none in single quotes and in a heredoc whose delimiter is quoted.
def shell_escapes(node):
    if node.type == "heredoc_body":
        start = next(child for child in node.parent.children if child.type == "heredoc_start")
        return None if QUOTED_DELIMITER.search(start.text.decode()) else SHELL_HEREDOC
    return SHELL_ESCAPES.get(node.type)


# The replacement character of Unicode.
REPLACEMENT_CHARACTER = "\ufffd"


# The text of an escape of CSS: up to six hexadecimal digits with one white space after them give the character of that
# code, or REPLACEMENT_CHARACTER for zero or a code past the last code point, a line break gives nothing and any
# other character gives itself.
def css_escape(escape):
    body = escape[1:]
    if body[0] in string.hexdigits:
        code = int(body.rstrip(), 16)
        return chr(code) if 0 < code <= sys.maxunicode else REPLACEMENT_CHARACTER
    return body.replace("\n", "")


CSS_ESCAPES = Escapes(r"\\(?:[0-9a-fA-F]{1,6}[ \t\n]?|.)", css_escape)

# The escapes of a JSON string, as JSON reads them.
JSON_ESCAPES = Escapes(r'\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4})', lambda escape: json.loads(f'"{escape}"'))

# The escapes of a YAML scalar in double quotes, as PyYAML reads them. A plain scalar, one in single quotes and a block
# scalar take none.
YAML_ESCAPES = Escapes(
    r"\\(?:[0abt\tnvfre \"/\\N_LP\n]|x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8})",
    lambda escape: yaml.safe_load(f'"{escape}"'),
)
DOUBLE_QUOTED = '"'

# The escapes of a TOML string in double quotes, which are those of JSON and one with eight digits. One in single quotes
# takes none.
TOML_ESCAPES = Escapes(
    r'\\(?:["\\bfnrt]|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8})', lambda escape: ast.literal_eval(f'"{escape}"'))


# The text of an escape of a Rust string: a hexadecimal code, nothing for a line break with the white space after it, or
# a character.
def rust_escape(escape):
    body = escape[1:]
    if body[0] in "xu":
        return chr(int(body[1:].strip("{}").replace("_", ""), 16))
    return "" if body.isspace() else {"n": "\n", "r": "\r", "t": "\t", "0": "\0"}.get(body, body)


RUST_ESCAPES = Escapes(r"\\(?:x[0-7][0-9a-fA-F]|u\{[0-9a-fA-F_]+\}|\n\s*|.)", rust_escape)


# A language that Tree-sitter reads: its parser, the query that captures its texts by their kind, the function that
# gives the escapes that a captured node takes, or None, and the function that gives the kind of declaration of a
# captured name.
class Grammar:
    def __init__(self, language, query, escapes=lambda node: None, declaration=lambda node: NAME):
        self._parser = Parser(Language(language))
        self._query = Query(self._parser.language, query)
        self._escapes = escapes
        self._declaration = declaration

    # The nodes of a file by the capture of the query that found them.
    def captured(self, path, text):
        tree = self._parser.parse(text.encode())
        if tree.root_node.has_error:
            raise prose.Unreadable(f"{path}: Tree-sitter finds a syntax error")
        return QueryCursor(self._query).captures(tree.root_node)

    # The text of a node as the language reads it: each node of CODE_NODES within it is code, and each escape that the
    # node takes stands for its text.
    def text(self, node):
        escapes = self._escapes(node)
        return escapes.decoded(node_text(node)) if escapes else node_text(node)

    # The kind of declaration of a captured name.
    def declaration(self, node):
        return self._declaration(node)


# The words as the list of strings in double quotes that the predicate #any-of? of a query takes.
def quoted(words):
    return " ".join(f'"{word}"' for word in words)


# The node types of a JavaScript string and template. A regex literal and a string or template that RegExp takes as its
# first argument are regex patterns.
JAVASCRIPT_STRING = "[(string) (template_string)]"
# The node types of the destructuring patterns of JavaScript, which can hold a name that a declaration binds.
JAVASCRIPT_PATTERNS = {"array_pattern", "object_pattern", "pair_pattern", "assignment_pattern", "rest_pattern"}
CONSTANT = "constant"
INTERFACE = "interface"


# The kind of declaration of a JavaScript or TypeScript name: CONSTANT when a const declaration binds it, also through
# a destructuring pattern, and it has no lowercase letter, and NAME otherwise.
def javascript_declaration(node):
    declarator = node.parent
    while declarator.type in JAVASCRIPT_PATTERNS:
        declarator = declarator.parent
    bound = declarator.type == "variable_declarator" and declarator.parent.type == "lexical_declaration"
    constant = bound and declarator.parent.child_by_field_name("kind").type == "const"
    return CONSTANT if constant and not prose.has_lowercase(node.text.decode()) else NAME


# The part of the queries of JavaScript and TypeScript that captures the same nodes in both grammars, which differ in
# the node types of class names, fields and parameters.
ECMASCRIPT_QUERY = f"""
    (variable_declarator name: (identifier) @name)
    (pair_pattern value: (identifier) @name)
    (array_pattern (identifier) @name)
    (assignment_pattern left: (identifier) @name)
    (rest_pattern (identifier) @name)
    (function_declaration name: (identifier) @name)
    (function_expression name: (identifier) @name)
    (generator_function_declaration name: (identifier) @name)
    (method_definition name: [(property_identifier) (private_property_identifier)] @name)
    (arrow_function parameter: (identifier) @name)
    (catch_clause parameter: (identifier) @name)
    (for_in_statement kind: _ left: (identifier) @name)
    (import_specifier alias: (identifier) @name)
    (import_clause (identifier) @name)
    (namespace_import (identifier) @name)
    (labeled_statement label: (statement_identifier) @name)
    {JAVASCRIPT_STRING} @string
    (pair key: (property_identifier) @key)
    [(shorthand_property_identifier) (shorthand_property_identifier_pattern)] @string
    (regex pattern: (regex_pattern) @pattern)
    ([(new_expression constructor: (identifier) @constructor arguments: (arguments . {JAVASCRIPT_STRING} @pattern))
        (call_expression function: (identifier) @constructor arguments: (arguments . {JAVASCRIPT_STRING} @pattern))]
        (#eq? @constructor "RegExp"))
"""
JAVASCRIPT = Grammar(tree_sitter_javascript.language(), ECMASCRIPT_QUERY + """
    (class_declaration name: (identifier) @name)
    (class name: (identifier) @name)
    (field_definition property: [(property_identifier) (private_property_identifier)] @name)
    (formal_parameters (identifier) @name)
""", javascript_escapes, javascript_declaration)


# The kind of declaration of a TypeScript name: INTERFACE for the name of an interface, and otherwise the kind that
# javascript_declaration() gives.
def typescript_declaration(node):
    return INTERFACE if node.parent.type == "interface_declaration" else javascript_declaration(node)


# Besides the names of ECMASCRIPT_QUERY, TypeScript declares the names of classes and parameters, of the members of
# classes, interfaces and object types, of function overloads, interfaces, type aliases, enums and their members,
# namespaces and modules, type parameters, the key of an index signature, the type of a mapped type and of an infer
# clause, the labels of a tuple type and the alias of an import assignment. A template literal type is a string literal.
TYPESCRIPT_MEMBER = "[(property_identifier) (private_property_identifier)]"
TYPESCRIPT_QUERY = ECMASCRIPT_QUERY + f"""
    [(class_declaration name: (type_identifier) @name) (abstract_class_declaration name: (type_identifier) @name)
        (class name: (type_identifier) @name)]
    [(public_field_definition name: {TYPESCRIPT_MEMBER} @name) (property_signature name: {TYPESCRIPT_MEMBER} @name)
        (method_signature name: {TYPESCRIPT_MEMBER} @name) (abstract_method_signature name: {TYPESCRIPT_MEMBER} @name)]
    [(required_parameter pattern: (identifier) @name) (optional_parameter pattern: (identifier) @name)
        (required_parameter name: (identifier) @name) (optional_parameter name: (identifier) @name)]
    (function_signature name: (identifier) @name)
    [(interface_declaration name: (type_identifier) @name) (type_alias_declaration name: (type_identifier) @name)]
    [(enum_declaration name: (identifier) @name) (enum_body name: (property_identifier) @name)
        (enum_assignment name: (property_identifier) @name)]
    [(internal_module name: (identifier) @name) (module name: (identifier) @name)]
    [(type_parameter name: (type_identifier) @name) (mapped_type_clause name: (type_identifier) @name)
        (infer_type . (type_identifier) @name)]
    (index_signature name: (identifier) @name)
    [(import_alias . (identifier) @name) (import_require_clause (identifier) @name)]
    (template_literal_type) @string
"""
TYPESCRIPT = Grammar(tree_sitter_typescript.language_typescript(), TYPESCRIPT_QUERY, javascript_escapes,
    typescript_declaration)
# TypeScript with JSX, whose text between two tags is a string literal.
TSX = Grammar(tree_sitter_typescript.language_tsx(), TYPESCRIPT_QUERY + "(jsx_text) @string", javascript_escapes,
    typescript_declaration)

# The builtins of bash that assign the variables that their arguments name: the letters of the options that take a
# value, the letters of those whose value names a variable and whether the arguments after the options name variables.
Assigning = collections.namedtuple("Assigning", ("valued", "naming", "operands"))
MAPFILE = Assigning("CcdnOsu", "", True)
ASSIGNING = {"read": Assigning("adinNptu", "a", True), "mapfile": MAPFILE, "readarray": MAPFILE,
    "printf": Assigning("v", "v", False)}
ASSIGNING_COMMAND = "assigning"

# A variable that an arithmetic expression of shell reads, in (( )) or $(( )): a variable name or the array of a
# subscript, in each place but the left side of an assignment with =.
ARITHMETIC_OPERAND = "[(variable_name) @read (subscript name: (variable_name) @read)]"
ARITHMETIC = ("unary_expression", "postfix_expression", "ternary_expression", "parenthesized_expression",
    "compound_statement", "arithmetic_expansion")
SHELL = Grammar(tree_sitter_bash.language(), f"""
    (variable_assignment name: (variable_name) @name)
    (declaration_command (variable_name) @name)
    (for_statement variable: (variable_name) @name)
    (function_definition name: (word) @name)
    ((command name: (command_name) @command) @{ASSIGNING_COMMAND}
        (#any-of? @command {quoted(ASSIGNING)}))
    (declaration_command "export" (variable_name) @exported)
    (declaration_command "export" (variable_assignment name: (variable_name) @exported))
    (command (variable_assignment name: (variable_name) @exported))
    [(simple_expansion (variable_name) @read) (expansion (variable_name) @read)]
    (binary_expression left: {ARITHMETIC_OPERAND} operator: _ @operator (#not-eq? @operator "="))
    (binary_expression right: {ARITHMETIC_OPERAND})
    {" ".join(f"({expression} {ARITHMETIC_OPERAND})" for expression in ARITHMETIC)}
    (unary_expression operator: (test_operator) @operator (word) @read (#eq? @operator "-v"))
    [(string) (raw_string) (ansi_c_string) (heredoc_body)] @string
    (command argument: (word) @string (#not-match? @string "^-"))
    (regex) @pattern
""", shell_escapes)
CSS = Grammar(tree_sitter_css.language(), """
    (class_name) @name
    (keyframes_name) @name
    ((property_name) @name (#match? @name "^--"))
    (string_value) @string
""", lambda node: CSS_ESCAPES)
# The value of an attribute id is a declared name, and the value of any other attribute is a string literal.
HTML = Grammar(tree_sitter_html.language(), """
    (attribute (attribute_name) @key [(attribute_value) (quoted_attribute_value (attribute_value))] @name
        (#eq? @key "id"))
    (attribute (attribute_name) @key [(attribute_value) @string (quoted_attribute_value (attribute_value) @string)]
        (#not-eq? @key "id"))
""")
# The attributes of AXAML whose values are declared names: AXAML_NAMES and x:Key. A value in braces is a markup
# extension, which uses names. The kind of declaration of a name is the attribute that holds it.
AXAML_NAMES = ("Name", "x:Name")
AXAML_DECLARING = (*AXAML_NAMES, "x:Key")
AXAML = Grammar(tree_sitter_xml.language_xml(), f"""
    (Attribute (Name) @key (AttValue) @name (#any-of? @key {quoted(AXAML_DECLARING)}) (#not-match? @name "^.[{{]"))
""", declaration=lambda node: node.prev_named_sibling.text.decode())
# The XML of MSBuild, the solution and the manifest. The text between two tags is read when it holds more than white
# space.
XML = Grammar(tree_sitter_xml.language_xml(), r"""
    [(STag (Name) @name) (EmptyElemTag (Name) @name)]
    (AttValue) @string
    ((CharData) @string (#match? @string "\\S"))
    (CData) @string
""")
JSON = Grammar(tree_sitter_json.language(), "(string) @string", lambda node: JSON_ESCAPES)
TOML = Grammar(tree_sitter_toml.language(), "(string) @string",
    lambda node: TOML_ESCAPES if node.text.startswith(b'"') else None)
# The declarations of Rust whose field name holds the name that they declare, and the patterns whose identifiers bind
# names. The first identifier of a pattern of a tuple struct is the type.
RUST_ITEMS = ("function_item", "function_signature_item", "const_item", "static_item", "mod_item", "struct_item",
    "enum_item", "enum_variant", "union_item", "type_item", "associated_type", "trait_item", "field_declaration",
    "type_parameter", "const_parameter", "macro_definition")
RUST_PATTERNS = ("tuple_pattern", "slice_pattern", "reference_pattern", "ref_pattern", "mut_pattern",
    "captured_pattern", "closure_parameters")
RUST = Grammar(tree_sitter_rust.language(), f"""
    {" ".join(f"({item} name: _ @name)" for item in RUST_ITEMS)}
    {" ".join(f"({pattern} (identifier) @name)" for pattern in RUST_PATTERNS)}
    [(parameter pattern: (identifier) @name) (let_declaration pattern: (identifier) @name)
        (for_expression pattern: (identifier) @name) (tuple_struct_pattern type: _ (identifier) @name)
        (use_as_clause alias: (identifier) @name)]
    [(string_literal) (raw_string_literal)] @string
""", lambda node: RUST_ESCAPES if node.type == "string_literal" else None)
# A string that a function of the module re takes as its first argument or as its argument pattern is a regex pattern,
# also as a part of strings that are written one after the other.
REGEX_CALL = """function: (attribute object: (identifier) @module attribute: (identifier) @function) (#eq? @module "re")
    (#any-of? @function "compile" "search" "match" "fullmatch" "split" "findall" "finditer" "sub" "subn")"""
REGEX_ARGUMENT = "[(string) @pattern (concatenated_string (string) @pattern)]"
PYTHON = Grammar(tree_sitter_python.language(), f"""
    (string) @string
    (call {REGEX_CALL} arguments: (argument_list . {REGEX_ARGUMENT}))
    (call {REGEX_CALL} arguments: (argument_list (keyword_argument name: (identifier) @keyword value: {REGEX_ARGUMENT}))
        (#eq? @keyword "pattern"))
""", python_escapes)
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


# The text of a node, in which each node of CODE_NODES within it is code.
def node_text(node):
    pieces = []
    end = node.start_byte
    for inner in code_within(node):
        pieces.append(node.text[end - node.start_byte:inner.start_byte - node.start_byte].decode())
        pieces.append(prose.code(inner.text.decode()))
        end = inner.end_byte
    pieces.append(node.text[end - node.start_byte:].decode())
    return "".join(pieces)


def code_within(node):
    for child in node.children:
        if child.type in CODE_NODES:
            yield child
        else:
            yield from code_within(child)


# No text of any kind, as a reader returns it.
def empty():
    return {kind: [] for kind in KINDS}


def nothing(path, text):
    return empty()


# The texts of the nodes, which are all of one kind, each as a Found. A declared name has the kind of declaration that
# the grammar gives it.
def texts_of(grammar, nodes, kind):
    return [Found(node.start_point.row + 1, grammar.text(node), grammar.declaration(node) if kind == NAME else None)
        for node in nodes]


# The texts of the captures by their kind, each as a Found. A string that the query also captures as a regex pattern
# is a pattern only, and an identifier key of an object literal is a string literal unless OUTSIDE_KEYS holds it.
def by_kind(grammar, captures):
    patterns = set(captures.get(PATTERN, []))
    keys = [node for node in captures.get(KEY, []) if node_text(node) not in OUTSIDE_KEYS]
    found = {kind: texts_of(grammar, captures.get(kind, []), kind) for kind in KINDS}
    strings = [node for node in captures.get(STRING, []) + keys if node not in patterns]
    found[STRING] = texts_of(grammar, strings, STRING)
    return found


# The texts of a file that Tree-sitter reads by their kind, each as a Found.
def parsed(grammar, path, text):
    return by_kind(grammar, grammar.captured(path, text))


# The words of a command of ASSIGNING that name the variables it assigns. The options end at the first argument that is
# no option, or after --. The first letter of an option that takes a value takes the rest of the option as its value,
# or the next argument when it ends the option.
def assigned_names(command):
    assigning = ASSIGNING[command.child_by_field_name("name").text.decode()]
    arguments = command.children_by_field_name("argument")
    index = 0
    while index < len(arguments) and is_option(arguments[index]):
        letters = arguments[index].text.decode()[1:]
        index += 1
        if letters == "-":
            break
        valued = next((position for position, letter in enumerate(letters) if letter in assigning.valued), None)
        if valued == len(letters) - 1 and index < len(arguments):
            if letters[valued] in assigning.naming and arguments[index].type == WORD:
                yield arguments[index]
            index += 1
    if assigning.operands:
        yield from (argument for argument in arguments[index:] if argument.type == WORD)


def is_option(argument):
    return argument.type == WORD and argument.text.startswith(b"-") and argument.text != b"-"


# The end of an assignment of a name: the end of the command, the declaration or the assignment that holds the name,
# because the shell expands each word of it before it assigns.
ASSIGNMENT_HOLDERS = {"variable_assignment", "command", "declaration_command"}


def assignment_end(name):
    while name.parent.type in ASSIGNMENT_HOLDERS:
        name = name.parent
    return name.end_byte


# The texts of a shell script. The assignments of an environment variable are of the kind VARIABLE and the others of
# the kind NAME, among them the variables that a command of ASSIGNING names, whose words are no string literals. A
# variable is read from the environment where the script reads it before the end of the first assignment or
# declaration of that name in the script.
def shell_texts(path, text):
    captures = SHELL.captured(path, text)
    captures[NAME] = captures.get(NAME, []) + [
        name for command in captures.get(ASSIGNING_COMMAND, []) for name in assigned_names(command)]
    names = set(captures[NAME])
    captures[STRING] = [node for node in captures.get(STRING, []) if node not in names]
    found = by_kind(SHELL, captures)
    exported = {node.text for node in captures.get(EXPORTED, [])}
    first = collections.defaultdict(lambda: math.inf)
    for node in captures[NAME]:
        first[node.text] = min(first[node.text], assignment_end(node))
    found[NAME] = texts_of(SHELL, [node for node in captures[NAME] if node.text not in exported], NAME)
    found[VARIABLE] = texts_of(SHELL, [node for node in captures[NAME] if node.text in exported], VARIABLE)
    reads = [node for node in captures.get(READ, []) if node.start_byte < first[node.text]]
    found[READ] = texts_of(SHELL, reads, READ)
    return found


# The names that a Python module declares, each as a Found: the names of functions, classes, parameters and assigned
# variables, the names that except and match clauses bind, the aliases that import clauses bind, such as d in import c
# as d, and the attributes that a method of a class assigns to its first parameter, such as self. The kind of
# declaration of a name is the type of the node that declares it.
def python_names(module):
    for node in ast.walk(module):
        match node:
            case (ast.FunctionDef(name=name) | ast.AsyncFunctionDef(name=name) | ast.ClassDef(name=name)
                    | ast.arg(arg=name) | ast.Name(id=name, ctx=ast.Store()) | ast.ExceptHandler(name=str(name))
                    | ast.alias(asname=str(name)) | ast.MatchAs(name=str(name)) | ast.MatchStar(name=str(name))
                    | ast.MatchMapping(rest=str(name))):
                yield Found(node.lineno, name, type(node).__name__)
        if isinstance(node, ast.ClassDef):
            yield from instance_attributes(node)


def instance_attributes(class_node):
    for method in class_node.body:
        parameters = method.args.posonlyargs + method.args.args if isinstance(method, FUNCTIONS) else []
        for node in ast.walk(method) if parameters else []:
            match node:
                case ast.Attribute(value=ast.Name(id=instance), ctx=ast.Store()) if instance == parameters[0].arg:
                    yield Found(node.lineno, node.attr, type(node).__name__)


# The environment variables that a Python module reads by a name in a string literal, each as a Found.
def python_reads(module):
    for node in ast.walk(module):
        match node:
            case ast.Subscript(value=accessed, slice=ast.Constant(value=str(name)), ctx=ast.Load()) if (
                    ast.unparse(accessed) == ENVIRON):
                yield Found(node.lineno, name)
            case ast.Call(func=called, args=[ast.Constant(value=str(name)), *_]) if (
                    ast.unparse(called) in ENVIRONMENT_GETTERS):
                yield Found(node.lineno, name)


def python_texts(path, text):
    try:
        module = ast.parse(text)
    except SyntaxError as error:
        raise prose.Unreadable(f"{path}: Python finds a syntax error on line {error.lineno}") from None
    found = parsed(PYTHON, path, text)
    found[NAME] = list(python_names(module))
    found[READ] = list(python_reads(module))
    return found


# The texts of a YAML file, in which every scalar value is a string literal, except the id of a step, which a workflow
# declares as a name. A workflow also declares as names the keys of each mapping under a key of WORKFLOW_DECLARING,
# and the keys of a mapping under env are environment variables. The other keys are no texts. A workflow reads
# environment variables in its expressions and in its scripts.
def yaml_texts(path, text):
    try:
        root = yaml.compose(text)
    except yaml.YAMLError as error:
        raise prose.Unreadable(f"{path}: PyYAML finds an error: {' '.join(str(error).split())}") from None
    workflow = path.startswith(WORKFLOWS)
    found = empty()
    for kind, node in scalars(root, None, workflow, DEFAULT_SHELL):
        line = node.start_mark.line + 1
        declaration = NAME if kind == NAME else None
        found[STRING if kind == RUN else kind].append(Found(line, yaml_text(node, text), declaration))
        if workflow:
            found[READ].extend(Found(line, name) for name in ENV_CONTEXT.findall(node.value))
        if kind == RUN:
            script = EXPRESSION.sub(
                lambda expression: prose.NOT_LINE_BREAK.sub(PLACEHOLDER, expression.group()), node.value)
            found[READ].extend(Found(line, read.text) for read in shell_texts(path, script)[READ])
    return found


# The text of a scalar as YAML reads it: its source, in which a scalar in double quotes takes the escapes of YAML.
def yaml_text(node, text):
    source = text[node.start_mark.index:node.end_mark.index]
    return YAML_ESCAPES.decoded(source) if node.style == DOUBLE_QUOTED else source


# Each scalar value within the node with its kind: NAME, STRING or RUN for the script of a step that bash or sh runs.
# In a workflow, each key of a mapping under a key of WORKFLOW_DECLARING comes too, as NAME or, under env, VARIABLE,
# and no other key comes. The key is the key of the mapping that holds the node, or of the list that holds it, and the
# shell is the shell of the run scripts within the node.
def scalars(node, key, workflow, shell):
    if isinstance(node, yaml.MappingNode):
        shell = run_shell(node, shell)
        for key_node, value in node.value:
            if workflow and key in WORKFLOW_DECLARING and not (key == MATRIX and key_node.value in MATRIX_LISTS):
                yield VARIABLE if key == ENV else NAME, key_node
            if workflow and key_node.value == STEP_ID and isinstance(value, yaml.ScalarNode):
                yield NAME, value
            else:
                yield from scalars(value, key_node.value, workflow, shell)
    elif isinstance(node, yaml.SequenceNode):
        for item in node.value:
            yield from scalars(item, key, workflow, shell)
    elif isinstance(node, yaml.ScalarNode):
        yield RUN if workflow and key == RUN and next(iter(shell.split()), None) in PARSED_SHELLS else STRING, node


# The shell of the run scripts within a mapping of a workflow: the shell that a step sets for its script or that the
# defaults of a job or of the workflow set, or else the shell of the mapping that holds the mapping.
def run_shell(mapping, shell):
    set_shell = value_of(mapping, SHELL_KEY) or value_of(value_of(value_of(mapping, DEFAULTS), RUN), SHELL_KEY)
    return set_shell.value if isinstance(set_shell, yaml.ScalarNode) else shell


# The value of the key in a mapping, or None when the node is no mapping or holds no such key.
def value_of(node, key):
    pairs = node.value if isinstance(node, yaml.MappingNode) else []
    return next((value for key_node, value in pairs if key_node.value == key), None)


# The texts of each C# file by its path, from the rule names of the csharp-rules tool, which hands over the kind of
# declaration of each name.
def csharp_texts():
    handed = {NAME: "Names", STRING: "Strings", PATTERN: "Patterns", READ: "Reads"}
    return {item[prose.PATH_KEY]: empty() | {kind: [Found(text["Line"], text["Text"], text.get("Kind"))
        for text in item[key]] for kind, key in handed.items()} for item in prose.handed_over("names")}


# The languages of the readers that abbreviations.py names. CSHARP below is the language of the C# files.
PYTHON_LANGUAGE = "Python"
JAVASCRIPT_LANGUAGE = "JavaScript"
TYPESCRIPT_LANGUAGE = "TypeScript"
SHELL_LANGUAGE = "shell"
AXAML_LANGUAGE = prose.XML_LANGUAGES[prose.AXAML_EXTENSION]

# The language and the reader of each file type by file name and by extension. A reader takes the path and the text
# of a file and returns its texts by their kind, each as a list of Found. The XML file types and their languages are
# those of prose.XML_LANGUAGES, and AXAML has a grammar of its own. The C# files are read with the csharp-rules tool.
READERS = {
    ".py": (PYTHON_LANGUAGE, python_texts),
    ".js": (JAVASCRIPT_LANGUAGE, functools.partial(parsed, JAVASCRIPT)),
    ".ts": (TYPESCRIPT_LANGUAGE, functools.partial(parsed, TYPESCRIPT)),
    ".tsx": (TYPESCRIPT_LANGUAGE, functools.partial(parsed, TSX)),
    ".sh": (SHELL_LANGUAGE, shell_texts),
    ".css": ("CSS", functools.partial(parsed, CSS)),
    ".html": ("HTML", functools.partial(parsed, HTML)),
    **dict.fromkeys((".yml", ".yaml"), ("YAML", yaml_texts)),
    ".md": ("Markdown", nothing),
    ".json": ("JSON", functools.partial(parsed, JSON)),
    **{extension: (language, functools.partial(parsed, XML))
        for extension, language in prose.XML_LANGUAGES.items()},
    prose.AXAML_EXTENSION: (AXAML_LANGUAGE, functools.partial(parsed, AXAML)),
    ".rs": ("Rust", functools.partial(parsed, RUST)),
    ".toml": ("TOML", functools.partial(parsed, TOML)),
    ".txt": ("plain text", nothing),
    ".editorconfig": ("EditorConfig", nothing),
    ".gitattributes": ("Git attributes", nothing),
    ".gitignore": ("Git ignore patterns", nothing),
    ".gitmodules": ("Git submodules", nothing),
}
CSHARP = "C#"


# A reader that returns the language with the texts that the reader returns.
def with_language(language, reader):
    return lambda path, text: (language, reader(path, text))


# The readers of READERS as prose.read_all takes them, each of which returns the language and the texts of a file.
LANGUAGE_READERS = {key: with_language(language, reader) for key, (language, reader) in READERS.items()}

# The key of the count of the files read in the counts of a language.
FILES = "files"


# The path, the language and the texts by their kind of each file of files.txt but the lockfiles of npm and Cargo.
def read_files():
    files = [path for path in prose.tracked()[0] if path not in (NPM_LOCKFILE, CARGO_LOCKFILE)]
    csharp = {path: (CSHARP, found) for path, found in csharp_texts().items()}
    by_file, problems = prose.read_all(files, csharp, LANGUAGE_READERS)
    counts = collections.defaultdict(collections.Counter)
    for _, (language, found) in by_file:
        counts[language].update({kind: len(found[kind]) for kind in KINDS} | {FILES: 1})
    for language, count in sorted(counts.items()):
        print(f"{language}: {count[FILES]} files read, with {count[NAME]} declared names, {count[VARIABLE]} "
            f"assignments of environment variables, {count[STRING]} string literals and {count[PATTERN]} regex "
            "patterns.")
    prose.fail_on_unreadable(problems)
    return [(path, language, found) for path, (language, found) in by_file]


# The declared names, the string literals and the regex patterns of the files of files.txt, each as a triple of path,
# line and text. An environment variable that the files assign is a declared name when one of them reads it from the
# environment.
def texts():
    by_kind = empty()
    for path, _, found in read_files():
        found[PATTERN] = [pattern._replace(text=prose.matches_as_code(REGEX_ESCAPE, pattern.text))
            for pattern in found[PATTERN]]
        for kind in KINDS:
            by_kind[kind].extend((path, line, prose.matches_as_code(URL, text)) for line, text, _ in found[kind])
    environment = {text for _, _, text in by_kind[READ]}
    assigned = {text for _, _, text in by_kind[VARIABLE]}
    print(f"Environment variables read as declared names: {', '.join(sorted(assigned & environment))}.")
    print(f"Environment variables skipped as declared outside the repo: {', '.join(sorted(assigned - environment))}.")
    variables = [variable for variable in by_kind[VARIABLE] if variable[2] in environment]
    texts_found = by_kind[NAME] + variables + by_kind[STRING] + by_kind[PATTERN]
    if not texts_found:
        report.fail("No declared name, string literal or regex pattern read")
    return texts_found


# The declared names of the files of files.txt, each as a tuple of path, line, name, language and the kind of its
# declaration.
def declared():
    return [(path, name.line, name.text, language, name.declaration) for path, language, found in read_files()
        for name in found[NAME]]
