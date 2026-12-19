# Reads the names that the tracked files declare and the text of their string literals, for the check American
# spelling of writing.py. Reads the files that prose.py reads, and leaves out the same license files.
#
# A declared name is a name that a declaration in the file introduces, in the file's own language. A name that the
# file only uses is not read, such as a method that a call names or a key that a framework defines. The rule names of
# the csharp-rules tool reads the C# files with Roslyn. The ast module of Python reads the declared names of the
# Python files, and Tree-sitter reads their string literals and both the names and the string literals of JavaScript,
# shell and CSS. Tree-sitter also reads the ids that HTML declares, the Name, x:Name and x:Key values of AXAML and
# every string of JSON, the keys and the values. In the XML of MSBuild, the solution and the manifest, Tree-sitter
# reads the name of each element as a declared name, which takes in the names that the SDK and Windows define, and
# each attribute value and each element text as a string literal. PyYAML reads the YAML files: every scalar value is
# a string literal, and a workflow declares the ids of its jobs and steps and the names of its inputs, outputs and
# matrix variables. The other file types that prose.py reads give no text: Markdown, plain text and the Git and
# EditorConfig files have no string literals.
#
# An environment variable that a shell script or the env of a workflow assigns is a declared name only when a file of
# the repo reads it from the environment, and is otherwise declared outside the repo, such as DISPLAY. Python reads
# it with os.environ or os.getenv, C# with GetEnvironmentVariable and a workflow with the context env. A shell
# script, or the script of a step of a workflow, reads it from the environment where the script reads it before its
# first assignment in the script or never assigns it. In a shell script, a variable that the script exports or
# assigns for one command is an environment variable.
#
# Each name and each string literal becomes a text, a triple of the path, the line it starts on and its text. A string
# literal keeps its line breaks, and an escape sequence, an interpolation and a URL in it become code, as in prose.py.
# A raw string literal keeps each backslash as written: a Python string with an r prefix, a C# verbatim or raw
# string, and every string of shell and YAML, whose parsers leave each backslash in the text.
#
# Prints the counts of each language and the environment variables read and skipped. Fails when Tree-sitter, one of
# its grammars or PyYAML is not installed, when files.txt lists no file, when a file type has no reader, when a file
# has a syntax error, when the csharp-rules tool fails or hands over no text for a C# file and when no name or string
# literal is read.
import ast
import collections
import functools
import math
import os
import re

import prose

try:
    import tree_sitter_bash
    import tree_sitter_css
    import tree_sitter_html
    import tree_sitter_javascript
    import tree_sitter_json
    import tree_sitter_python
    import tree_sitter_xml
    import yaml
    from tree_sitter import Language, Parser, Query, QueryCursor
except ModuleNotFoundError as missing:
    prose.fail(f"The Python library {missing.name} is not installed. The install step of the job must provide it.")

URL = re.compile(prose.URL)
WORKFLOWS = ".github/workflows/"

# The kinds of text that a reader finds, which are also the captures of the Tree-sitter queries: a declared name, a
# string literal, a raw string literal, an environment variable that the file assigns and one that it reads from the
# environment. A shell query also captures the variables that the script exports or assigns for one command.
NAME = "name"
STRING = "string"
RAW = "raw"
VARIABLE = "variable"
READ = "read"
KINDS = (NAME, STRING, RAW, VARIABLE, READ)
EXPORTED = "exported"

# The node types of Tree-sitter that a string literal holds as code: escape sequences, interpolations and expansions.
CODE_NODES = {
    "escape_sequence",
    "interpolation",
    "template_substitution",
    "simple_expansion",
    "expansion",
    "command_substitution",
    "arithmetic_expansion",
    "process_substitution",
}

# The keys of a workflow whose mapping declares its keys: job ids, environment variables, inputs, outputs and matrix
# variables. The keys include and exclude of a matrix hold lists of combinations, whose keys are matrix variables too.
# The key id of a step declares its value, and the key run holds a shell script.
ENV = "env"
MATRIX = "matrix"
MATRIX_LISTS = {"include", "exclude"}
WORKFLOW_DECLARING = {"jobs", ENV, "inputs", "outputs", MATRIX, *MATRIX_LISTS}
STEP_ID = "id"
RUN = "run"

# An expression of a workflow, which a script holds as spaces, and an environment variable that a value of a workflow
# reads through the context env.
EXPRESSION = re.compile(r"\$\{\{.*?\}\}", re.DOTALL)
ENV_CONTEXT = re.compile(r"\benv\.(\w+)")

# The accesses of Python that read an environment variable by its name: a subscript of the first and a call of the
# others.
ENVIRON = "os.environ"
ENVIRONMENT_GETTERS = {"os.environ.get", "os.getenv"}


# A language that Tree-sitter reads: its parser and the query that captures its texts by their kind.
class Grammar:
    def __init__(self, language, query):
        self.parser = Parser(Language(language))
        self.query = Query(self.parser.language, query)


JAVASCRIPT = Grammar(tree_sitter_javascript.language(), """
    (variable_declarator name: (identifier) @name)
    (pair_pattern value: (identifier) @name)
    (array_pattern (identifier) @name)
    (assignment_pattern left: (identifier) @name)
    (rest_pattern (identifier) @name)
    (function_declaration name: (identifier) @name)
    (function_expression name: (identifier) @name)
    (generator_function_declaration name: (identifier) @name)
    (class_declaration name: (identifier) @name)
    (class name: (identifier) @name)
    (method_definition name: [(property_identifier) (private_property_identifier)] @name)
    (field_definition property: [(property_identifier) (private_property_identifier)] @name)
    (formal_parameters (identifier) @name)
    (arrow_function parameter: (identifier) @name)
    (catch_clause parameter: (identifier) @name)
    (for_in_statement kind: _ left: (identifier) @name)
    (import_specifier alias: (identifier) @name)
    (import_clause (identifier) @name)
    (namespace_import (identifier) @name)
    (labeled_statement label: (statement_identifier) @name)
    [(string) (template_string)] @string
""")
SHELL = Grammar(tree_sitter_bash.language(), """
    (variable_assignment name: (variable_name) @name)
    (declaration_command (variable_name) @name)
    (for_statement variable: (variable_name) @name)
    (function_definition name: (word) @name)
    (declaration_command "export" (variable_name) @exported)
    (declaration_command "export" (variable_assignment name: (variable_name) @exported))
    (command (variable_assignment name: (variable_name) @exported))
    [(simple_expansion (variable_name) @read) (expansion (variable_name) @read)]
    [(string) (raw_string) (ansi_c_string) (heredoc_body)] @raw
""")
CSS = Grammar(tree_sitter_css.language(), """
    (class_name) @name
    (keyframes_name) @name
    ((property_name) @name (#match? @name "^--"))
    (string_value) @string
""")
HTML = Grammar(tree_sitter_html.language(), """
    (attribute (attribute_name) @key [(attribute_value) (quoted_attribute_value (attribute_value))] @name
        (#eq? @key "id"))
""")
# A value in braces is a markup extension, which uses names.
AXAML = Grammar(tree_sitter_xml.language_xml(), """
    (Attribute (Name) @key (AttValue) @name (#any-of? @key "Name" "x:Name" "x:Key") (#not-match? @name "^.[{]"))
""")
# The XML of MSBuild, the solution and the manifest. The text between two tags is read when it holds more than white
# space.
XML = Grammar(tree_sitter_xml.language_xml(), r"""
    [(STag (Name) @name) (EmptyElemTag (Name) @name)]
    (AttValue) @string
    ((CharData) @string (#match? @string "\\S"))
    (CData) @string
""")
JSON = Grammar(tree_sitter_json.language(), "(string) @string")
# A string whose prefix holds r is raw.
PYTHON = Grammar(tree_sitter_python.language(), """
    ((string (string_start) @prefix) @string (#not-match? @prefix "[rR]"))
    ((string (string_start) @prefix) @raw (#match? @prefix "[rR]"))
""")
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


# The nodes of a file that Tree-sitter reads, by the capture of the query that found them.
def captured(grammar, path, text):
    tree = grammar.parser.parse(text.encode())
    if tree.root_node.has_error:
        raise prose.Unreadable(f"{path}: Tree-sitter finds a syntax error")
    return QueryCursor(grammar.query).captures(tree.root_node)


def pairs(nodes):
    return [(node.start_point.row + 1, node_text(node)) for node in nodes]


# The texts of a file that Tree-sitter reads by their kind, each as a pair of line and text.
def parsed(grammar, path, text):
    captures = captured(grammar, path, text)
    return {kind: pairs(captures.get(kind, [])) for kind in KINDS}


# The texts of a shell script. The assignments of an environment variable are of the kind VARIABLE and the others of
# the kind NAME. A variable is read from the environment where the script reads it before the first assignment or
# declaration of that name in the script.
def shell(path, text):
    captures = captured(SHELL, path, text)
    found = {kind: pairs(captures.get(kind, [])) for kind in KINDS}
    exported = {node.text for node in captures.get(EXPORTED, [])}
    first = collections.defaultdict(lambda: math.inf)
    for node in captures.get(NAME, []):
        first[node.text] = min(first[node.text], node.start_byte)
    found[NAME] = pairs(node for node in captures.get(NAME, []) if node.text not in exported)
    found[VARIABLE] = pairs(node for node in captures.get(NAME, []) if node.text in exported)
    found[READ] = pairs(node for node in captures.get(READ, []) if node.start_byte < first[node.text])
    return found


# The names that a Python module declares, each as a pair of line and name: the names of functions, classes,
# parameters and assigned variables, the names that except, import and match clauses bind, and the attributes that a
# method of a class assigns to its first parameter, such as self.
def python_names(module):
    for node in ast.walk(module):
        match node:
            case (ast.FunctionDef(name=name) | ast.AsyncFunctionDef(name=name) | ast.ClassDef(name=name)
                    | ast.arg(arg=name) | ast.Name(id=name, ctx=ast.Store()) | ast.ExceptHandler(name=str(name))
                    | ast.alias(asname=str(name)) | ast.MatchAs(name=str(name)) | ast.MatchStar(name=str(name))
                    | ast.MatchMapping(rest=str(name))):
                yield node.lineno, name
        if isinstance(node, ast.ClassDef):
            yield from instance_attributes(node)


def instance_attributes(class_node):
    for method in class_node.body:
        parameters = method.args.posonlyargs + method.args.args if isinstance(method, FUNCTIONS) else []
        for node in ast.walk(method) if parameters else []:
            match node:
                case ast.Attribute(value=ast.Name(id=instance), ctx=ast.Store()) if instance == parameters[0].arg:
                    yield node.lineno, node.attr


# The environment variables that a Python module reads by a name in a string literal, each as a pair of line and name.
def python_reads(module):
    for node in ast.walk(module):
        match node:
            case ast.Subscript(value=accessed, slice=ast.Constant(value=str(name)), ctx=ast.Load()) if (
                    ast.unparse(accessed) == ENVIRON):
                yield node.lineno, name
            case ast.Call(func=called, args=[ast.Constant(value=str(name)), *_]) if (
                    ast.unparse(called) in ENVIRONMENT_GETTERS):
                yield node.lineno, name


def python(path, text):
    try:
        module = ast.parse(text)
    except SyntaxError as error:
        raise prose.Unreadable(f"{path}: Python finds a syntax error on line {error.lineno}") from None
    found = parsed(PYTHON, path, text)
    found[NAME] = list(python_names(module))
    found[READ] = list(python_reads(module))
    return found


# The texts of a YAML file, in which every scalar is a raw string literal, except the id of a step, which a workflow
# declares as a name, as it does the keys of each mapping under a key of WORKFLOW_DECLARING. The keys of a mapping
# under env are environment variables. A workflow reads environment variables in its expressions and in its scripts.
def yaml_texts(path, text):
    try:
        root = yaml.compose(text)
    except yaml.YAMLError as error:
        raise prose.Unreadable(f"{path}: PyYAML finds an error: {' '.join(str(error).split())}") from None
    workflow = path.startswith(WORKFLOWS)
    found = empty()
    for kind, node in scalars(root, None, workflow):
        line = node.start_mark.line + 1
        found[RAW if kind == RUN else kind].append((line, text[node.start_mark.index:node.end_mark.index]))
        if workflow:
            found[READ].extend((line, name) for name in ENV_CONTEXT.findall(node.value))
        if kind == RUN:
            script = EXPRESSION.sub(lambda expression: " " * len(expression.group()), node.value)
            found[READ].extend((line, name) for _, name in shell(path, script)[READ])
    return found


# Each scalar of the node with its kind: NAME, VARIABLE, RAW or RUN for the script of a step. The key is the key of
# the mapping that holds the node, or of the list that holds it.
def scalars(node, key, workflow):
    if isinstance(node, yaml.MappingNode):
        for name, value in node.value:
            if workflow and key in WORKFLOW_DECLARING and not (key == MATRIX and name.value in MATRIX_LISTS):
                yield VARIABLE if key == ENV else NAME, name
            if workflow and name.value == STEP_ID and isinstance(value, yaml.ScalarNode):
                yield NAME, value
            else:
                yield from scalars(value, name.value, workflow)
    elif isinstance(node, yaml.SequenceNode):
        for item in node.value:
            yield from scalars(item, key, workflow)
    elif isinstance(node, yaml.ScalarNode):
        yield RUN if workflow and key == RUN else RAW, node


# The texts of each C# file by its path, from the rule names of the csharp-rules tool.
def csharp_texts():
    handed = {NAME: "Names", STRING: "Strings", RAW: "RawStrings", READ: "Reads"}
    return {item["Path"]: empty() | {kind: [(text["Line"], text["Text"]) for text in item[key]]
        for kind, key in handed.items()} for item in prose.handed_over("names")}


# The language and the reader of each file type by file name and by extension. A reader takes the path and the text
# of a file and returns its texts by their kind, each as a list of pairs of line and text. The C# files are read with
# the csharp-rules tool.
READERS = {
    ".py": ("Python", python),
    ".js": ("JavaScript", functools.partial(parsed, JAVASCRIPT)),
    ".sh": ("shell", shell),
    ".css": ("CSS", functools.partial(parsed, CSS)),
    ".html": ("HTML", functools.partial(parsed, HTML)),
    ".axaml": ("AXAML", functools.partial(parsed, AXAML)),
    ".yml": ("YAML", yaml_texts),
    ".yaml": ("YAML", yaml_texts),
    ".md": ("Markdown", nothing),
    ".json": ("JSON", functools.partial(parsed, JSON)),
    ".csproj": ("MSBuild", functools.partial(parsed, XML)),
    ".props": ("MSBuild", functools.partial(parsed, XML)),
    ".pubxml": ("MSBuild", functools.partial(parsed, XML)),
    ".slnx": ("solution", functools.partial(parsed, XML)),
    ".manifest": ("application manifest", functools.partial(parsed, XML)),
    ".txt": ("plain text", nothing),
    ".editorconfig": ("EditorConfig", nothing),
    ".gitattributes": ("Git attributes", nothing),
    ".gitignore": ("Git ignore patterns", nothing),
    ".gitmodules": ("Git submodules", nothing),
}
CSHARP = "C#"


# The language and the texts of one file.
def file_texts(path, csharp):
    if path.endswith(".cs"):
        if path not in csharp:
            raise prose.Unreadable(f"{path}: the csharp-rules tool handed over no text")
        return CSHARP, csharp[path]
    name = os.path.basename(path)
    language, read = READERS.get(name) or READERS.get(os.path.splitext(name)[1]) or (None, None)
    if not read:
        raise prose.Unreadable(f"{path}: no reader for this file type")
    with open(path, encoding="utf-8") as file:
        return language, read(path, file.read())


# The text with each URL as code.
def urls_as_code(text):
    return URL.sub(lambda match: prose.code(match.group()), text)


# The declared names and the string literals that are not raw of the files of files.txt, and apart from them the raw
# string literals, each as a triple of path, line and text. An environment variable that the files assign is a declared
# name when one of them reads it from the environment.
def texts():
    files, _ = prose.tracked()
    csharp = csharp_texts()
    counts = collections.defaultdict(collections.Counter)
    found = empty()
    problems = []
    for path in files:
        try:
            language, read = file_texts(path, csharp)
        except prose.Unreadable as problem:
            problems.append(str(problem))
            continue
        counts[language].update({kind: len(read[kind]) for kind in KINDS} | {"files": 1})
        for kind in KINDS:
            found[kind].extend((path, line, urls_as_code(text)) for line, text in read[kind])
    for language, count in sorted(counts.items()):
        print(f"{language}: {count['files']} files read, with {count[NAME]} declared names, {count[VARIABLE]} "
            f"assignments of environment variables and {count[STRING] + count[RAW]} string literals, {count[RAW]} of "
            "them raw.")
    environment = {text for _, _, text in found[READ]}
    assigned = {text for _, _, text in found[VARIABLE]}
    print(f"Environment variables read as declared names: {', '.join(sorted(assigned & environment))}.")
    print(f"Environment variables skipped as declared outside the repo: {', '.join(sorted(assigned - environment))}.")
    prose.fail_on_unreadable(problems)
    plain = found[NAME] + [variable for variable in found[VARIABLE] if variable[2] in environment] + found[STRING]
    if not plain + found[RAW]:
        prose.fail("No declared name or string literal read")
    return plain, found[RAW]
