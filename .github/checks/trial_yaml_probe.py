# Trial, not to land. Prints which Python YAML libraries the runner's python can import, with
# no install step, and never fails: the interpreter, each library's version and file or the
# exception, whether PyYAML has CSafeLoader and gives node lines and styles, pip list, and the
# system package that owns PyYAML's file.
import importlib
import importlib.metadata
import shutil
import subprocess
import sys
import traceback

SAMPLE = """shared: &shared echo from the anchor
steps:
    - run: echo plain
    - run: |
        echo literal
    - run: >
        echo folded
    - run: *shared
"""


def section(title):
    print(f"\n===== {title} =====", flush=True)


def command(arguments):
    print("$ " + " ".join(arguments), flush=True)
    try:
        result = subprocess.run(arguments, capture_output=True, text=True, timeout=120)
        print(result.stdout, end="")
        print(result.stderr, end="")
        print(f"(exit code {result.returncode})", flush=True)
    except Exception as error:
        print(f"failed: {type(error).__name__}: {error}", flush=True)


def report(name):
    try:
        module = importlib.import_module(name)
    except BaseException as error:
        print(f"{name}: not importable: {type(error).__name__}: {error}", flush=True)
        return None
    version = getattr(module, "__version__", None)
    try:
        distribution = importlib.metadata.version("PyYAML" if name == "yaml" else name)
    except Exception as error:
        distribution = f"no metadata ({type(error).__name__}: {error})"
    print(f"{name}: importable, __version__ {version}, distribution version {distribution}, "
        f"file {getattr(module, '__file__', None)}", flush=True)
    return module


def walk(node, found):
    import yaml
    if isinstance(node, yaml.MappingNode):
        for key, value in node.value:
            if isinstance(key, yaml.ScalarNode) and key.value == "run":
                found.append(value)
            walk(value, found)
    elif isinstance(node, yaml.SequenceNode):
        for item in node.value:
            walk(item, found)


def pyyaml_details(yaml):
    print(f"yaml.CSafeLoader exists: {hasattr(yaml, 'CSafeLoader')}", flush=True)
    print(f"yaml.__with_libyaml__: {getattr(yaml, '__with_libyaml__', None)}", flush=True)
    print("Sample:")
    print(SAMPLE, end="")
    try:
        root = yaml.compose(SAMPLE)
        found = []
        walk(root, found)
        for node in found:
            print(f"run value {node.value!r}: style {node.style!r}, start_mark.line {node.start_mark.line}, "
                f"start_mark.column {node.start_mark.column}", flush=True)
    except BaseException:
        traceback.print_exc(file=sys.stdout)
    if hasattr(yaml, "CSafeLoader"):
        try:
            root = yaml.compose(SAMPLE, Loader=yaml.CSafeLoader)
            found = []
            walk(root, found)
            for node in found:
                print(f"CSafeLoader run value {node.value!r}: style {node.style!r}, "
                    f"start_mark.line {node.start_mark.line}", flush=True)
        except BaseException:
            traceback.print_exc(file=sys.stdout)


try:
    section("Interpreter")
    print(f"sys.executable: {sys.executable}")
    print(f"sys.version: {sys.version}")
    print("sys.path:")
    for entry in sys.path:
        print(f"    {entry!r}")
    for name in ("python", "python3", "pip", "pip3", "ruby", "dpkg"):
        print(f"which {name}: {shutil.which(name)}")
    section("Libraries")
    modules = {name: report(name) for name in ("yaml", "ruamel.yaml", "ruyaml", "strictyaml", "oyaml")}
    yaml = modules["yaml"]
    if yaml is not None:
        section("PyYAML details")
        pyyaml_details(yaml)
    section("pip list")
    if shutil.which("pip") or shutil.which("pip3"):
        command([sys.executable, "-m", "pip", "list"])
        command([shutil.which("pip") or shutil.which("pip3"), "list"])
    else:
        print("no pip on PATH")
        command([sys.executable, "-m", "pip", "list"])
    section("dpkg")
    if shutil.which("dpkg"):
        if yaml is not None:
            command(["dpkg", "-S", yaml.__file__])
            command(["dpkg-query", "-W", "-f=${Package} ${Version}\\n", "python3-yaml"])
            if shutil.which("apt-cache"):
                command(["apt-cache", "rdepends", "--installed", "python3-yaml"])
        else:
            print("yaml did not import, so there is no file to look up")
    else:
        print("no dpkg on PATH")
except BaseException:
    traceback.print_exc(file=sys.stdout)
sys.exit(0)
