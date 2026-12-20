# Reads the prose that the writing checks judge: the comments in the files of files.txt, the tracked files that
# .gitattributes declares text, and the text of the Markdown documents, the HTML files and the .txt files among them.
# Leaves out the license files: the root LICENSE and every file whose name ends in LICENSE.txt. The rule comments of
# the csharp-rules tool reads the comments of the C# files with Roslyn. READERS names the reader of each other file
# type that the lexer of Pygments for its file name does not read: markdown-it-py reads the Markdown documents, html()
# reads the HTML files, the lexer of Pygments for XML reads the XML types that Pygments knows no lexer for, the lexer
# of Pygments for INI reads .gitmodules, and the files that no parser library reads are read line by line. In
# .gitignore, .gitattributes and ui-condition-exceptions.txt a line that starts with # is a comment, and every line of
# any other .txt file is prose. The lexer of Pygments for the file name reads every other file.
#
# Each file becomes texts, each a pair of the line it starts on and its text. A text keeps the characters of the prose
# and every line break. White space between comments stays, comment delimiters become spaces and code becomes CODE.
# Marked code, a URL and a stretch between straight double quotes within the prose become CODE as well. A quoted
# stretch may hold code, such as a code span or a c element of a documentation comment. So a pattern matches across
# the lines of a comment and across comments with only white space between them, but never across code or inside it,
# and a match lies on the line of its text plus the line breaks before it in the text.
#
# Prints the number of files read and left out. Fails when markdown-it-py or Pygments is not installed, when files.txt
# lists no file, when a file type has no reader, when the csharp-rules tool fails or hands over no text for a C# file
# and when no text holds a letter, a digit or an underscore.
import functools
import json
import os
import re
import subprocess
import sys
import tempfile


# Prints the message as an error of GitHub Actions.
def print_error(message):
    print(f"::error::{message}")


def fail(message):
    print_error(message)
    sys.exit(1)


# Fails with the number of the items and what they are, then the items one per line and the advice, if any, unless
# the list of items is empty.
def fail_on_any(items, what, advice=None):
    if items:
        print_error(f"{len(items)} {what}")
        print("\n".join(items))
        if advice:
            print(advice)
        sys.exit(1)


# Fails on the error of an import that found no module, which names a library that the job did not install.
def not_installed(missing):
    fail(f"The Python library {missing.name} is not installed. The install step of the job must provide it.")


try:
    import markdown_it
    from markdown_it.rules_inline.backticks import backtick
    from markdown_it.rules_inline.image import image
    from markdown_it.rules_inline.link import link
    from pygments.lexers import get_lexer_for_filename
    from pygments.lexers.configs import IniLexer
    from pygments.lexers.html import HtmlLexer, XmlLexer
    from pygments.token import Comment, Text
    from pygments.util import ClassNotFound
except ModuleNotFoundError as missing:
    not_installed(missing)

TEMP = os.environ["RUNNER_TEMP"]
FILES_LIST = "files.txt"
ENCODING = "utf-8"
CODE = "\0"
LICENSE = "LICENSE"
LICENSE_SUFFIX = "LICENSE.txt"
CSHARP_EXTENSION = ".cs"
NOT_LINE_BREAK = re.compile(r"[^\n]")

# A run of letters, which writing.py and abbreviations.py read as a word of a name.
LETTER_RUN = r"[^\W\d_]+"

# A URL, which names.py reads as code too.
URL = r"\w+://[^\s\0]+"

# Marked code between backticks, a URL and a stretch between straight double quotes, each within one line. The quoted
# stretch may hold CODE.
MARKED = re.compile(rf"`[^`\0\n]*`|{URL}|\"[^\"\n]*\"")

# The delimiters of a comment that Pygments or the csharp-rules tool finds or of a line that starts with #: what starts
# each of its lines and what ends it.
DELIMITERS = re.compile(r"^[^\S\n]*(?:#+|/{2,}|/\*+|\*+(?!/)|<!--|;+)|(?:\*+/|-->)(?=\s*\Z)", re.MULTILINE)

# The token types of Pygments that derive from Comment but hold no comment: a doctype, an XML declaration or a
# preprocessor line, and the first line of a script that names its interpreter.
NOT_COMMENTS = (Comment.Preproc, Comment.Hashbang)


# Comment delimiters as spaces.
def blank_delimiters(comment):
    return DELIMITERS.sub(lambda match: " " * len(match.group()), comment)


# Code as one CODE character and the line breaks it holds.
def code(text):
    return CODE + "\n" * text.count("\n")


# Whether the text holds a lowercase letter.
def has_lowercase(text):
    return any(character.islower() for character in text)


# The text with each match of the pattern as code.
def matches_as_code(pattern, text):
    return pattern.sub(lambda match: code(match.group()), text)


# Text that is no comment: white space stays, and anything else is code.
def uncommented(text):
    return text if text.isspace() else code(text)


# The text as read with the Pygments lexer, in which the comment tokens and the tokens of type prose_kind are prose.
def lexed_text(lexer, text, prose_kind=None):
    pieces = []
    for _, kind, value in lexer.get_tokens_unprocessed(text):
        if kind in Comment and not any(kind in other for other in NOT_COMMENTS):
            value = blank_delimiters(value)
        elif kind is not prose_kind:
            value = uncommented(value)
        pieces.append(value)
    return "".join(pieces)


# The file as one text read with the Pygments lexer, in which the comment tokens are prose.
def lexed(lexer, path, text):
    return [(1, lexed_text(lexer, text))]


# HTML as read with the Pygments lexer for HTML: comments and the text between tags are prose, and the tags with their
# names, attributes and attribute values are code.
def html(text):
    return lexed_text(HtmlLexer(), text, Text)


# The HTML file as one text read as html() reads it.
def html_file(path, text):
    return [(1, html(text))]


# The file as one text in which each line that starts with # is a comment.
def hash_lines(path, text):
    lines = text.splitlines(keepends=True)
    pieces = [blank_delimiters(line) if line.lstrip().startswith("#") else uncommented(line) for line in lines]
    return [(1, "".join(pieces))]


# The file as one text in which every line is prose.
def prose_lines(path, text):
    return [(1, text)]


def xml(path, text):
    return lexed(XmlLexer(), path, text)


def ini(path, text):
    return lexed(IniLexer(), path, text)


# The types of the tokens of markdown-it-py that markdown() and inline() read, and the key of the meta of a token
# under which counting() notes line breaks.
INLINE = "inline"
CODE_INLINE = "code_inline"
LINK_CLOSE = "link_close"
IMAGE = "image"
BREAKS = "breaks"


# A rule of markdown-it-py that also notes, in the token of the given kind when the rule pushes it last, the line
# breaks of its source that the tokens leave out: every line break of a code span, whose token holds spaces in their
# place, and each line break after the label of a link or an image, such as one in its title. The label starts
# label_offset characters after the start of the source, and a rule without a label takes None.
def counting(rule, kind, label_offset=None):
    def counted(state, silent):
        start = state.pos
        count = len(state.tokens)
        found = rule(state, silent)
        if len(state.tokens) > count and state.tokens[-1].type == kind:
            if label_offset is not None:
                start = state.md.helpers.parseLinkLabel(state, start + label_offset)
            state.tokens[-1].meta[BREAKS] = state.src.count("\n", start, state.pos)
        return found
    return counted


# Each paragraph, heading, table cell and HTML block of the document as a text. Text and the alt text of an image are
# prose, a code span is code, HTML is read as html() reads it, and of the markup of links and emphasis only the line
# breaks stay. Code blocks are not read.
def markdown(path, text):
    parser = markdown_it.MarkdownIt("commonmark").enable("table")
    parser.inline.ruler.at("backticks", counting(backtick, CODE_INLINE))
    parser.inline.ruler.at("link", counting(link, LINK_CLOSE, 0))
    parser.inline.ruler.at("image", counting(image, IMAGE, 1))
    blocks = [token for token in parser.parse(text) if token.type in (INLINE, "html_block")]
    return [(token.map[0] + 1, inline(token.children) if token.type == INLINE else html(token.content))
        for token in blocks]


# The text of the inline tokens. The link_close of an autolink notes no line breaks, since an autolink spans one line.
def inline(children):
    parts = []
    for child in children:
        if child.type == "text":
            parts.append(child.content)
        elif child.type in ("softbreak", "hardbreak"):
            parts.append("\n")
        elif child.type == CODE_INLINE:
            parts.append(code("\n" * child.meta[BREAKS]))
        elif child.type == "html_inline":
            parts.append(html(child.content))
        elif child.type == IMAGE:
            parts.append(inline(child.children or []) + "\n" * child.meta[BREAKS])
        elif child.type == LINK_CLOSE:
            parts.append("\n" * child.meta.get(BREAKS, 0))
    return "".join(parts)


# The XML file types by extension, which prose.py reads with the lexer of Pygments for XML, with the language that
# names.py counts each under.
AXAML_EXTENSION = ".axaml"
XML_LANGUAGES = {
    AXAML_EXTENSION: "AXAML",
    **dict.fromkeys((".csproj", ".props", ".pubxml", ".targets"), "MSBuild"),
    ".manifest": "application manifest",
    ".slnx": "solution",
}

# The readers of the file types that are not read with the Pygments lexer for their file name, by file name and by
# extension. A reader takes the path and the text of a file.
READERS = {
    ".gitattributes": hash_lines,
    ".gitignore": hash_lines,
    ".gitmodules": ini,
    "ui-condition-exceptions.txt": hash_lines,
    ".md": markdown,
    ".html": html_file,
    **dict.fromkeys(XML_LANGUAGES, xml),
    ".txt": prose_lines,
}


# The items that a rule of the csharp-rules tool hands over for the writing checks, one for each C# file, from the
# lines of JSON that it writes.
def handed_over(rule):
    with tempfile.TemporaryDirectory(dir=TEMP) as folder:
        output = os.path.join(folder, f"{rule}.jsonl")
        if subprocess.run(["bash", ".github/checks/csharp_rules.sh", rule, output]).returncode:
            fail(f"The rule {rule} of the csharp-rules tool failed, so the C# files cannot be read")
        with open(output, encoding=ENCODING) as file:
            return [json.loads(line) for line in file]


# The keys of an item that the csharp-rules tool hands over for the path of its C# file and for the runs of prose, blank
# and code of the file, and the rule of the tool that hands over the comments.
PATH_KEY = "Path"
RUNS_KEY = "Runs"
COMMENTS_RULE = "comments"


# The texts of each C# file by its path, from the runs of prose, blank and code that the rule comments of the
# csharp-rules tool writes. Comment delimiters in the prose become spaces.
def csharp_texts():
    kinds = {"prose": blank_delimiters, "blank": lambda text: NOT_LINE_BREAK.sub(" ", text), "code": code}
    return {item[PATH_KEY]: [(1, "".join(kinds[kind](text) for kind, text in item[RUNS_KEY]))]
        for item in handed_over(COMMENTS_RULE)}


# A file that the check cannot read.
class Unreadable(Exception):
    pass


# Fails with Unreadable for a file whose type no reader reads.
def no_reader(path):
    raise Unreadable(f"{path}: no reader for this file type")


# Fails with the list of the files that cannot be read, unless the list is empty.
def fail_on_unreadable(problems):
    fail_on_any(problems, "files cannot be read")


# What one file gives, for prose.py and names.py. A C# file gives what csharp holds for its path, which the csharp-rules
# tool handed over. Any other file gives what the reader that readers holds for its file name or extension returns, or
# else the reader that other gives for its path. Fails with Unreadable when csharp holds nothing for a C# file or when
# no reader reads the file type.
def file_texts(path, csharp, readers, other=no_reader):
    if path.endswith(CSHARP_EXTENSION):
        if path not in csharp:
            raise Unreadable(f"{path}: the csharp-rules tool handed over no text")
        return csharp[path]
    name = os.path.basename(path)
    reader = readers.get(name) or readers.get(os.path.splitext(name)[1]) or other(path)
    with open(path, encoding=ENCODING) as file:
        return reader(path, file.read())


# What each file gives as file_texts() reads it, for prose.py and names.py: a list of pairs of the path and what the
# file gives, for the files that can be read, and the problems of those that cannot.
def read_all(files, csharp, readers, other=no_reader):
    found = []
    problems = []
    for path in files:
        try:
            found.append((path, file_texts(path, csharp, readers, other)))
        except Unreadable as problem:
            problems.append(str(problem))
    return found, problems


# The reader of a file type that READERS leaves out: the Pygments lexer for the file name. Fails as no_reader does when
# Pygments knows no lexer for the file name.
def pygments_reader(path):
    try:
        return functools.partial(lexed, get_lexer_for_filename(os.path.basename(path)))
    except ClassNotFound:
        no_reader(path)


# The files of files.txt without the license files, and the license files.
def tracked():
    with open(os.path.join(TEMP, FILES_LIST), encoding=ENCODING) as list_file:
        listed = [line.strip() for line in list_file if line.strip()]
    if not listed:
        fail(f"{FILES_LIST} lists no text file")
    licenses = [path for path in listed if path == LICENSE or path.endswith(LICENSE_SUFFIX)]
    return [path for path in listed if path not in licenses], licenses


# Every text of the files of files.txt but the license files, as a triple of path, line and text, with marked code,
# URLs and quoted stretches as code.
def texts():
    files, licenses = tracked()
    by_file, problems = read_all(files, csharp_texts(), READERS, pygments_reader)
    found = [(path, line, matches_as_code(MARKED, text)) for path, pairs in by_file for line, text in pairs]
    with_prose = {path for path, _, text in found if re.search(r"\w", text)}
    print(f"{len(files)} text files read, {len(with_prose)} of them with prose, and {len(licenses)} license files "
        "left out.")
    fail_on_unreadable(problems)
    if not with_prose:
        fail("No prose read")
    return found
