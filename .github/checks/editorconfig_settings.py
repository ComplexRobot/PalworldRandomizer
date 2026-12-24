# The settings that the .editorconfig files of the working tree give tracked files, for the checks that enforce an
# EditorConfig property. Asks the EditorConfig library for the settings of each file's own path, so nested files and
# every section form count. Needs the EditorConfig package from PyPI on the PYTHONPATH.
import collections
import os

from report import not_installed

try:
    import editorconfig
except ModuleNotFoundError as missing:
    not_installed(missing)

CONFIG = ".editorconfig"

# The values that a check supports for a property: read turns a value into the one the check uses and raises
# Unsupported for any other value, and description names the supported values.
Supported = collections.namedtuple("Supported", ["read", "description"])


# A value of a property that is missing or that the check does not support, with the value as a report shows it.
class Unsupported(ValueError):
    pass


# The values among the choices, each of which read returns unchanged.
def choice(*choices):
    # Fails with Unsupported for a value that is none of them.
    def read(value):
        if value not in choices:
            raise Unsupported(repr(value))
        return value
    *others, last = choices
    return Supported(read, f"{', '.join(others)} or {last}" if others else last)


# Reads a whole number above zero as the number.
def read_count(value):
    if not value.isdecimal() or int(value) == 0:
        raise Unsupported(repr(value))
    return int(value)


COUNT = Supported(read_count, "a whole number above zero")


# The value of the property among the declared settings, as the supported values read it. Raises Unsupported when it is
# missing or not supported.
def read_value(declared, name, supported):
    if name not in declared:
        raise Unsupported("missing")
    return supported.read(declared[name])


# The values that .editorconfig gives the file at the path for the properties, by property, and a line for each value
# that is missing or that the check does not support. properties maps each property to the values the check supports.
def file_settings(path, properties):
    try:
        declared = editorconfig.get_properties(os.path.abspath(path))
    except editorconfig.EditorConfigError as error:
        return {}, [f"{path}: the EditorConfig library cannot read the settings: {error}"]
    values = {}
    unsettled = []

    for name, supported in properties.items():
        try:
            values[name] = read_value(declared, name, supported)
        except Unsupported as unsupported:
            unsettled.append(f"{path}: {name} is {unsupported}, not {supported.description}")
    return values, unsettled


# The values that .editorconfig gives each path for the properties, by path and then by property, and a line for each
# value that is missing or that the check does not support, as file_settings gives them. A path with any such value, or
# whose settings the library cannot read, is left out of the values.
def settings(paths, properties):
    values = {}
    unsettled = []

    for path in paths:
        file_values, file_unsettled = file_settings(path, properties)
        unsettled += file_unsettled

        if not file_unsettled:
            values[path] = file_values
    return values, unsettled
