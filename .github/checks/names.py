# Reads the names that the tracked files declare and the text of their string literals, for the check American
# spelling of writing.py, and the declared names with their kinds for abbreviations.py. Reads the files that prose.py
# reads, and leaves out the same license files.
#
# A declared name is a name that a declaration in the file introduces, in the file's own language. A name that the
# file only uses is not read, such as a method that a call names or a key that a framework defines. The rule names of
# the csharp-rules tool reads the C# files with Roslyn. The ast module of Python reads the declared names of the
# Python files, and Tree-sitter reads their string literals and both the names and the string literals of JavaScript,
# shell and CSS. Tree-sitter also reads the ids that HTML declares, the Name, x:Name and x:Key values of AXAML and
# every string of JSON, the keys and the values. PyYAML reads the YAML files: every scalar value is a string literal,
# and a workflow declares the ids of its jobs and steps and the names of its environment variables, inputs, outputs
# and matrix variables. The other file types that prose.py reads give no text. Markdown, plain text and the Git and
# EditorConfig files have no string literals, and the XML of MSBuild, the solution and the manifest holds element and
# attribute names and values that no parser tells apart from those the SDK and Windows define.
#
# Each name and each string literal becomes a text, a triple of the path, the line it starts on and its text. A string
# literal keeps its line breaks, and an escape sequence, an interpolation and a URL in it become code, as in prose.py.
# Each declared name also has a kind: the kind of its declaration that the csharp-rules tool finds for a C# name, the
# kind in PYTHON_KINDS or ATTRIBUTE for a Python name and NAME for the names of the other languages, whose readers tell
# no kinds apart.
#
# Prints the counts of each language. Fails when Tree-sitter, one of its grammars or PyYAML is not installed, when
# files.txt lists no file, when a file type has no reader, when a file has a syntax error, when the csharp-rules tool
# fails or hands over no text for a C# file and when no name or string literal is read.
import ast
import collections
import functools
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

# The captures of the Tree-sitter queries: a declared name and a string literal.
NAME = "name"
STRING = "string"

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
# The key id of a step declares its value.
MATRIX = "matrix"
MATRIX_LISTS = {"include", "exclude"}
WORKFLOW_DECLARING = {"jobs", "env", "inputs", "outputs", MATRIX, *MATRIX_LISTS}
STEP_ID = "id"


# A language that Tree-sitter reads: its parser and the query that captures its declared names and string literals.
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
    [(string) (raw_string) (ansi_c_string) (heredoc_body)] @string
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
JSON = Grammar(tree_sitter_json.language(), "(string) @string")
PYTHON = Grammar(tree_sitter_python.language(), "(string) @string")
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)

# The kind of a Python name by the type of the node that declares it, and the kind of an attribute that a method
# assigns to its first parameter.
PYTHON_KINDS = {
    ast.FunctionDef: "function",
    ast.AsyncFunctionDef: "function",
    ast.ClassDef: "class",
    ast.arg: "parameter",
    ast.Name: "variable",
    ast.ExceptHandler: "exception variable",
    ast.alias: "import alias",
    ast.MatchAs: "pattern variable",
    ast.MatchStar: "pattern variable",
    ast.MatchMapping: "pattern variable",
}
ATTRIBUTE = "attribute"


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


# The declared names and the string literals of a file that Tree-sitter reads, each name as a triple of line, text
# and the kind NAME and each string literal as a pair of line and text.
def parsed(grammar, path, text):
    tree = grammar.parser.parse(text.encode())
    if tree.root_node.has_error:
        raise prose.Unreadable(f"{path}: Tree-sitter finds a syntax error")
    captures = QueryCursor(grammar.query).captures(tree.root_node)
    names, strings = ([(node.start_point.row + 1, node_text(node)) for node in captures.get(kind, [])]
        for kind in (NAME, STRING))
    return with_kind_name(names), strings


# The pairs of line and name as triples of line, name and the kind NAME.
def with_kind_name(names):
    return [(line, name, NAME) for line, name in names]


# The names that a Python module declares, each as a triple of line, name and kind: the names of functions, classes,
# parameters and assigned variables, the names that except, import and match clauses bind, and the attributes that a
# method of a class assigns to its first parameter, such as self.
def python_names(module):
    for node in ast.walk(module):
        match node:
            case (ast.FunctionDef(name=name) | ast.AsyncFunctionDef(name=name) | ast.ClassDef(name=name)
                    | ast.arg(arg=name) | ast.Name(id=name, ctx=ast.Store()) | ast.ExceptHandler(name=str(name))
                    | ast.alias(asname=str(name)) | ast.MatchAs(name=str(name)) | ast.MatchStar(name=str(name))
                    | ast.MatchMapping(rest=str(name))):
                yield node.lineno, name, PYTHON_KINDS[type(node)]
        if isinstance(node, ast.ClassDef):
            yield from instance_attributes(node)


def instance_attributes(class_node):
    for method in class_node.body:
        parameters = method.args.posonlyargs + method.args.args if isinstance(method, FUNCTIONS) else []
        for node in ast.walk(method) if parameters else []:
            match node:
                case ast.Attribute(value=ast.Name(id=instance), ctx=ast.Store()) if instance == parameters[0].arg:
                    yield node.lineno, node.attr, ATTRIBUTE


def python(path, text):
    try:
        module = ast.parse(text)
    except SyntaxError as error:
        raise prose.Unreadable(f"{path}: Python finds a syntax error on line {error.lineno}") from None
    return list(python_names(module)), parsed(PYTHON, path, text)[1]


# The declared names and the string literals of a YAML file. Every scalar value is a string literal, except the id of
# a step, which a workflow declares as a name, as it does the keys of each mapping under a key of WORKFLOW_DECLARING.
def yaml_texts(path, text):
    try:
        root = yaml.compose(text)
    except yaml.YAMLError as error:
        raise prose.Unreadable(f"{path}: PyYAML finds an error: {' '.join(str(error).split())}") from None
    found = {NAME: [], STRING: []}
    for kind, node in scalars(root, None, path.startswith(WORKFLOWS)):
        found[kind].append((node.start_mark.line + 1, text[node.start_mark.index:node.end_mark.index]))
    return with_kind_name(found[NAME]), found[STRING]


# Each scalar of the node that is a declared name or a string literal, as a pair of its kind and the node. The key is
# the key of the mapping that holds the node, or of the list that holds it.
def scalars(node, key, workflow):
    if isinstance(node, yaml.MappingNode):
        for name, value in node.value:
            if workflow and key in WORKFLOW_DECLARING and not (key == MATRIX and name.value in MATRIX_LISTS):
                yield NAME, name
            if workflow and name.value == STEP_ID and isinstance(value, yaml.ScalarNode):
                yield NAME, value
            else:
                yield from scalars(value, name.value, workflow)
    elif isinstance(node, yaml.SequenceNode):
        for item in node.value:
            yield from scalars(item, key, workflow)
    elif isinstance(node, yaml.ScalarNode):
        yield STRING, node


# The declared names and the string literals of each C# file by its path, from the rule names of the csharp-rules
# tool.
def csharp_texts():
    return {item["Path"]: ([(text["Line"], text["Text"], text["Kind"]) for text in item["Names"]],
        [(text["Line"], text["Text"]) for text in item["Strings"]]) for item in prose.handed_over("names")}


def nothing(path, text):
    return [], []


# The language and the reader of each file type by file name and by extension. A reader takes the path and the text
# of a file and returns its declared names, as a list of triples of line, text and kind, and its string literals, as a
# list of pairs of line and text. The C# files are read with the csharp-rules tool.
READERS = {
    ".py": ("Python", python),
    ".js": ("JavaScript", functools.partial(parsed, JAVASCRIPT)),
    ".sh": ("shell", functools.partial(parsed, SHELL)),
    ".css": ("CSS", functools.partial(parsed, CSS)),
    ".html": ("HTML", functools.partial(parsed, HTML)),
    ".axaml": ("AXAML", functools.partial(parsed, AXAML)),
    ".yml": ("YAML", yaml_texts),
    ".yaml": ("YAML", yaml_texts),
    ".md": ("Markdown", nothing),
    ".json": ("JSON", functools.partial(parsed, JSON)),
    ".csproj": ("MSBuild", nothing),
    ".props": ("MSBuild", nothing),
    ".pubxml": ("MSBuild", nothing),
    ".slnx": ("solution", nothing),
    ".manifest": ("application manifest", nothing),
    ".txt": ("plain text", nothing),
    ".editorconfig": ("EditorConfig", nothing),
    ".gitattributes": ("Git attributes", nothing),
    ".gitignore": ("Git ignore patterns", nothing),
    ".gitmodules": ("Git submodules", nothing),
}
CSHARP = "C#"


# The language, the declared names and the string literals of one file.
def file_texts(path, csharp):
    if path.endswith(".cs"):
        if path not in csharp:
            raise prose.Unreadable(f"{path}: the csharp-rules tool handed over no text")
        return CSHARP, *csharp[path]
    name = os.path.basename(path)
    language, read = READERS.get(name) or READERS.get(os.path.splitext(name)[1]) or (None, None)
    if not read:
        raise prose.Unreadable(f"{path}: no reader for this file type")
    with open(path, encoding="utf-8") as file:
        return language, *read(path, file.read())


# The text with each URL as code.
def urls_as_code(text):
    return URL.sub(lambda match: prose.code(match.group()), text)


# The path, the language, the declared names and the string literals of each file of files.txt.
def read_files():
    files, _ = prose.tracked()
    csharp = csharp_texts()
    counts = collections.defaultdict(collections.Counter)
    read = []
    problems = []
    for path in files:
        try:
            language, names, strings = file_texts(path, csharp)
        except prose.Unreadable as problem:
            problems.append(str(problem))
            continue
        counts[language].update(files=1, names=len(names), strings=len(strings))
        read.append((path, language, names, strings))
    for language, count in sorted(counts.items()):
        print(f"{language}: {count['files']} files read, with {count['names']} declared names and "
            f"{count['strings']} string literals.")
    prose.fail_on_unreadable(problems)
    if not any(names or strings for _, _, names, strings in read):
        prose.fail("No declared name or string literal read")
    return read


# Every declared name and string literal of the files of files.txt as a triple of path, line and text.
def texts():
    found = []
    for path, _, names, strings in read_files():
        found.extend((path, line, urls_as_code(text)) for line, text, _ in names)
        found.extend((path, line, urls_as_code(text)) for line, text in strings)
    return found


# Every declared name of the files of files.txt as a tuple of path, line, name, language and kind.
def declared():
    return [(path, line, name, language, kind) for path, language, names, _ in read_files()
        for line, name, kind in names]
