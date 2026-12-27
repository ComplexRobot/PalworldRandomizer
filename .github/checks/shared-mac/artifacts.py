# The names of the artifacts through which the Macs, the coordinator and the Tests runs hand files to each other.

# The browser version of the app, which tests.yml uploads.
PUBLICATION = "browser-publication"

# The scripts with which the shared cases read the page of that app, and the file in which tests.yml names the commit of
# the base branch into which GitHub merged the head for them.
PAGE_REPORT_SCRIPTS = "page-report-scripts"
BASE_COMMIT = "BaseCommit.txt"


# The artifact with the result of the test with the name.
def result_name(test_name: str) -> str:
    return f"result-{test_name}"


# The artifact with the output of the test with the name, which is also the name of its one file.
def log_name(test_name: str) -> str:
    return f"checks-macOS-{test_name}.txt"