# Usage: python3 -B .github/checks/app_changes.py <desktop or browser>, in a checkout that holds the merge of the pull
# request and its first parent.
# Sets the output changed to yes when the pull request changes a file on which the start of the app or the comparison of
# its start with that of an earlier app depends, and prints whether it does. system_checks.py asks the same for the
# desktop app.
import os
import subprocess
import sys

from file_kinds import DESKTOP_HOST, RENDERER
from text_files import ENCODING

CHECKS = ".github/checks"

# The files that reach neither app. Every other one counts, so that a new one does until it is listed here or below.
NO_APP_FILES = (":!.github/", ":!*.md", ":!*.test.ts", ":!*.test.tsx", f":!{RENDERER}/Lint/",
    f":!{RENDERER}/RendererTests/")

# The files of the comparison of either app.
SHARED_FILES = (f"{CHECKS}/start_speed.py", f"{CHECKS}/base_app*")

# The pathspecs of the files of each app and of those of its comparison.
FILES = {
    "desktop": ((".", *NO_APP_FILES, ":!PalworldRandomizer.Browser/"), (f"{CHECKS}/desktop_*", *SHARED_FILES)),
    "browser": ((".", *NO_APP_FILES, f":!{DESKTOP_HOST}/", f":!{RENDERER}/Tauri/"),
        (f"{CHECKS}/browser_speed.py", f"{CHECKS}/browser_publish*", f"{CHECKS}/browser_app.py",
        f"{CHECKS}/browser_chromium.py", f"{CHECKS}/browser_page.py",
        f"{CHECKS}/platform-tests/browsers/publication_*", *SHARED_FILES)),
}


# Whether the pull request changes one of those files. Says so too when git fails, because the steps of the comparison
# then tell why.
def changes_app(app):
    return any(subprocess.run(["git", "diff", "--quiet", "HEAD^1", "HEAD", "--", *files]).returncode
        for files in FILES[app])


# Prints whether the start of the app must be compared, and sets the output when it must.
def main(app):
    if not changes_app(app):
        print(f"The pull request changes nothing on which the start of the {app} app depends.")
        return

    print(f"The pull request changes a file on which the start of the {app} app or its comparison depends.")

    with open(os.environ["GITHUB_OUTPUT"], "a", encoding=ENCODING) as output:
        print("changed=yes", file=output)


if __name__ == "__main__":
    main(*sys.argv[1:])
