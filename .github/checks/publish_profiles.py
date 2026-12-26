# Fails when a publish profile of files.txt, the tracked files .gitattributes declares text, lacks a value of
# PROFILE_SETTINGS or names a property. Prints the number of profiles checked and each wrong value. Fails also when
# files.txt lists no profile.
from xml.etree import ElementTree

from report import fail_on_any
from text_files import files_of

PROFILE = (".pubxml",)

# What each publish profile sets in its own file. Visual Studio lists no profile without the first, and it tells the
# build no more than the values in the file, in which it leaves a property of the project empty.
PROFILE_SETTINGS = {"PublishProtocol": "FileSystem", "PublishSingleFile": "true"}


# What is wrong with the publish profile at the path.
def profile_faults(path):
    profile = ElementTree.parse(path)
    values = {element.tag: element.text or "" for element in profile.iterfind("PropertyGroup/*")}
    missing = [f"{path}: {name} is not {value}" for name, value in PROFILE_SETTINGS.items()
        if values.get(name) != value]
    return missing + [f"{path}: {name} names a property" for name, value in values.items() if "$(" in value]


# Checks the publish profiles, and exits with 1 when one has a wrong value.
def main():
    paths = files_of("publish profile", PROFILE)
    print(f"{len(paths)} publish profiles checked.")
    fail_on_any([fault for path in paths for fault in profile_faults(path)],
        "values of publish profiles with which Visual Studio publishes wrongly")


if __name__ == "__main__":
    main()
