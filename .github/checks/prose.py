# Reads the prose that the writing checks judge: the comments in the files of files.txt, the tracked files that
# .gitattributes declares text, and the text of the Markdown documents and the HTML files among them. Leaves out the
# license files: the root LICENSE and every file whose name ends in LICENSE.txt. The rule comments of the csharp-rules
# tool reads the comments of the C# files with Roslyn. READERS names the reader of each other file type that the lexer
# of Pygments for its file name does not read: markdown-it-py reads the Markdown documents, html() reads the HTML
# files, the lexer of Pygments for XML reads the XML types that Pygments knows no lexer for, the lexer of Pygments for
# INI reads .gitmodules, and the files that no parser library reads, such as .gitignore, are read line by line. The
# lexer of Pygments for the file name reads every other file.
#
# Each file becomes texts, each a pair of the line it starts on and its text. A text keeps the characters of the prose
# and every line break. White space between comments stays, comment delimiters become spaces and code becomes CODE.
# Marked code, a URL and a stretch between straight double quotes within the prose become CODE as well. So a pattern
# matches across the lines of a comment and across comments with only white space between them, but never across
# code or inside it, and a match lies on the line of its text plus the line breaks before it in the text.
#
# Prints the number of files read and left out. Fails when markdown-it-py or Pygments is not installed, when files.txt
# lists no file, when a file type has no reader, when the csharp-rules tool fails or hands over no text for a C# file
# and when no text holds a letter or digit.
import functools
import json
import os
import re
import subprocess
import sys
import tempfile


def fail(message):
    print(f"::error::{message}")
    sys.exit(1)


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
    fail(f"The Python library {missing.name} is not installed. The install step of the job must provide it.")

TEMP = os.environ["RUNNER_TEMP"]
CODE = "\0"
LICENSE = "LICENSE"
LICENSE_SUFFIX = "LICENSE.txt"

# A URL, which names.py reads as code too.
URL = r"\w+://[^\s\0]+"

# Marked code between backticks, a URL and a stretch between straight double quotes, each within one line.
MARKED = re.compile(rf"`[^`\0\n]*`|{URL}|\"[^\"\0\n]*\"")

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
def lexed(lexer, text):
    return [(1, lexed_text(lexer, text))]


# HTML as read with the Pygments lexer for HTML: comments and the text between tags are prose, and the tags with their
# names, attributes and attribute values are code.
def html(text):
    return lexed_text(HtmlLexer(), text, Text)


# The HTML file as one text read as html() reads it.
def html_file(text):
    return [(1, html(text))]


# The file as one text in which each line that starts with # is a comment.
def hash_lines(text):
    lines = text.splitlines(keepends=True)
    pieces = [blank_delimiters(line) if line.lstrip().startswith("#") else uncommented(line) for line in lines]
    return [(1, "".join(pieces))]


def xml(text):
    return lexed(XmlLexer(), text)


def ini(text):
    return lexed(IniLexer(), text)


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
            state.tokens[-1].meta["breaks"] = state.src.count("\n", start, state.pos)
        return found
    return counted


# Each paragraph, heading, table cell and HTML block of the document as a text. Text and the alt text of an image are
# prose, a code span is code, HTML is read as html() reads it, and of the markup of links and emphasis only the line
# breaks stay. Code blocks are not read.
def markdown(text):
    parser = markdown_it.MarkdownIt("commonmark").enable("table")
    parser.inline.ruler.at("backticks", counting(backtick, "code_inline"))
    parser.inline.ruler.at("link", counting(link, "link_close", 0))
    parser.inline.ruler.at("image", counting(image, "image", 1))
    blocks = [token for token in parser.parse(text) if token.type in ("inline", "html_block")]
    return [(token.map[0] + 1, inline(token.children) if token.type == "inline" else html(token.content))
        for token in blocks]


# The text of the inline tokens. The link_close of an autolink notes no line breaks, since an autolink spans one line.
def inline(children):
    parts = []
    for child in children:
        if child.type == "text":
            parts.append(child.content)
        elif child.type in ("softbreak", "hardbreak"):
            parts.append("\n")
        elif child.type == "code_inline":
            parts.append(CODE + "\n" * child.meta["breaks"])
        elif child.type == "html_inline":
            parts.append(html(child.content))
        elif child.type == "image":
            parts.append(inline(child.children or []) + "\n" * child.meta["breaks"])
        elif child.type == "link_close":
            parts.append("\n" * child.meta.get("breaks", 0))
    return "".join(parts)


# The readers of the file types that are not read with the Pygments lexer for their file name, by file name and by
# extension.
READERS = {
    ".gitattributes": hash_lines,
    ".gitignore": hash_lines,
    ".gitmodules": ini,
    "ui-condition-exceptions.txt": hash_lines,
    ".md": markdown,
    ".html": html_file,
    ".axaml": xml,
    ".csproj": xml,
    ".manifest": xml,
    ".props": xml,
    ".pubxml": xml,
    ".slnx": xml,
}


# The items that a rule of the csharp-rules tool hands over for the writing checks, one for each C# file, from the
# lines of JSON that it writes.
def handed_over(rule):
    with tempfile.TemporaryDirectory(dir=TEMP) as folder:
        output = os.path.join(folder, f"{rule}.jsonl")
        if subprocess.run(["bash", ".github/checks/csharp_rules.sh", rule, output]).returncode:
            fail(f"The rule {rule} of the csharp-rules tool failed, so the C# files cannot be read")
        with open(output, encoding="utf-8") as file:
            return [json.loads(line) for line in file]


# The texts of each C# file by its path, from the runs of prose, blank and code that the rule comments of the
# csharp-rules tool writes. Comment delimiters in the prose become spaces.
def csharp_texts():
    kinds = {"prose": blank_delimiters, "blank": lambda text: re.sub(r"[^\n]", " ", text), "code": code}
    return {item["Path"]: [(1, "".join(kinds[kind](text) for kind, text in item["Runs"]))]
        for item in handed_over("comments")}


# A file that the check cannot read.
class Unreadable(Exception):
    pass


# Fails with the list of the files that cannot be read, unless the list is empty.
def fail_on_unreadable(problems):
    if problems:
        print(f"::error::{len(problems)} files cannot be read")
        print("\n".join(problems))
        sys.exit(1)


# The texts of one file, the texts of a C# file from those that the csharp-rules tool handed over.
def file_texts(path, csharp):
    if path.endswith(".cs"):
        if path not in csharp:
            raise Unreadable(f"{path}: the csharp-rules tool handed over no text")
        return csharp[path]
    name = os.path.basename(path)
    read = READERS.get(name) or READERS.get(os.path.splitext(name)[1])
    if not read:
        try:
            read = functools.partial(lexed, get_lexer_for_filename(name))
        except ClassNotFound:
            raise Unreadable(f"{path}: no reader for this file type") from None
    with open(path, encoding="utf-8") as file:
        return read(file.read())


# The text with marked code, URLs and quoted stretches as code.
def marked_as_code(text):
    return MARKED.sub(lambda match: code(match.group()), text)


# The files of files.txt without the license files, and the license files.
def tracked():
    with open(os.path.join(TEMP, "files.txt"), encoding="utf-8") as list_file:
        listed = [line.strip() for line in list_file if line.strip()]
    if not listed:
        fail("files.txt lists no text file")
    licenses = [path for path in listed if path == LICENSE or path.endswith(LICENSE_SUFFIX)]
    return [path for path in listed if path not in licenses], licenses


# Every text of the files of files.txt as a triple of path, line and text.
def texts():
    files, licenses = tracked()
    csharp = csharp_texts()
    found = []
    problems = []
    for path in files:
        try:
            found.extend((path, line, marked_as_code(text)) for line, text in file_texts(path, csharp))
        except Unreadable as problem:
            problems.append(str(problem))
    with_prose = {path for path, _, text in found if re.search(r"\w", text)}
    print(f"{len(files)} text files read, {len(with_prose)} of them with prose, and {len(licenses)} license files "
        "left out.")
    fail_on_unreadable(problems)
    if not with_prose:
        fail("No prose read")
    return found
